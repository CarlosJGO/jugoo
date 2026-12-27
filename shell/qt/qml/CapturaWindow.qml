import QtQuick
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import "components"

// Screenshots. Time stops: the frozen screen fills the window and an area is
// picked on it, as many times as needed, until Ctrl+C or Ctrl+S. Then a shutter
// shuts over the area and, when it opens, time goes on. For the whole screen
// nothing is frozen: only the shutter is seen, once it has already been taken.
Window {
    id: win
    objectName: "jugoo-qt-captura"
    title: "Jugoo Qt Captura"
    color: "transparent"
    visible: false
    transientParent: null
    // With nothing to choose, clicks and keys stay with whoever had them.
    flags: Qt.FramelessWindowHint | (choosing ? 0 : Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput)
    width: target ? target.geometry.width : 1366
    height: target ? target.geometry.height : 768
    // The bar's namespace for its own animations: Hyprland does not animate it.
    LayerShell.Window.scope: "shell-qt-stage"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom
                               | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
    LayerShell.Window.screen: target
    LayerShell.Window.activateOnShow: choosing
    LayerShell.Window.keyboardInteractivity: choosing ? LayerShell.Window.KeyboardInteractivityExclusive
                                                      : LayerShell.Window.KeyboardInteractivityNone

    property var target: null           // the screen
    property int session: -1
    property bool choosing: false       // open and answering
    property real veil: 0               // how dark it is around the area
    readonly property real density: frozen.implicitWidth > 0 ? frozen.implicitWidth / width : 1

    // ---- The area. Two opposite corners: dragging one past the other just turns it over.
    property bool chosen: false
    property real ax: 0
    property real ay: 0
    property real bx: 0
    property real by: 0
    readonly property rect area: chosen ? Qt.rect(Math.min(ax, bx), Math.min(ay, by), Math.abs(bx - ax), Math.abs(by - ay))
                                        : Qt.rect(0, 0, width, height)
    // In pixels of the picture, which are more than the window's on a scaled screen.
    readonly property var pixels: {
        var left = Math.round(area.x * density), top = Math.round(area.y * density)
        return [left, top, Math.round((area.x + area.width) * density) - left,
                Math.round((area.y + area.height) * density) - top]
    }
    function clampX(value) { return Math.max(0, Math.min(width, value)) }
    function clampY(value) { return Math.max(0, Math.min(height, value)) }
    function choose(x, y, w, h) {
        ax = clampX(x); ay = clampY(y); bx = clampX(x + w); by = clampY(y + h)
        chosen = true
    }
    function moveTo(x, y) {
        choose(Math.max(0, Math.min(width - area.width, x)), Math.max(0, Math.min(height - area.height, y)), area.width, area.height)
    }

    // What is under the pointer: sides are added up (a corner is two), inside is all of it.
    readonly property int left: 1
    readonly property int right: 2
    readonly property int top: 4
    readonly property int bottom: 8
    readonly property int inside: 16
    function grip(x, y) {
        if (!chosen) return 0
        var out = 12, a = area
        // In a small area the grips do not eat all the middle.
        var inX = Math.min(12, a.width / 4), inY = Math.min(12, a.height / 4)
        if (x < a.x - out || x > a.x + a.width + out || y < a.y - out || y > a.y + a.height + out) return 0
        var hit = (x <= a.x + inX ? left : x >= a.x + a.width - inX ? right : 0)
                + (y <= a.y + inY ? top : y >= a.y + a.height - inY ? bottom : 0)
        return hit || inside
    }
    function shapeFor(hit, held) {
        if (hit === inside) return held ? Qt.ClosedHandCursor : Qt.OpenHandCursor
        if (hit === left || hit === right) return Qt.SizeHorCursor
        if (hit === top || hit === bottom) return Qt.SizeVerCursor
        if (hit === left + top || hit === right + bottom) return Qt.SizeFDiagCursor
        if (hit) return Qt.SizeBDiagCursor
        return Qt.CrossCursor
    }

    function apply(text) {
        var next = JSON.parse(text)
        if (next.visible) {
            ending.stop(); fading.stop()
            session = next.session
            target = CenterApi.screenNamed(next.screen)
            chosen = false
            iris.open = 1
            frozen.source = next.image
            frozen.visible = true
            veil = 0
            choosing = true
            visible = true
            hand.forceActiveFocus()
            focusing.restart()
        } else if (next.shutter) {
            if (!visible) {
                target = CenterApi.screenNamed(next.screen)
                veil = 0
            }
            chosen = false
            shut()
        } else {
            leave()
        }
    }
    function take(kind) {
        if (!choosing) return
        // Copying with nothing chosen copies it all: `area` is then the whole screen.
        if (kind === "save" && !chosen || kind !== "full" && (pixels[2] < 1 || pixels[3] < 1)) { nudge.restart(); return }
        // The host answers "full" with the shutter; the others are already known.
        CenterApi.shotEvent(session, kind, pixels)
        if (kind !== "full") shut()
    }
    function leave() {
        if (!choosing) return
        CenterApi.shotEvent(session, "close", [])
        choosing = false
        frozen.visible = false          // time goes on at once
        fading.restart()
    }
    function shut() {
        choosing = false
        focusing.stop()
        if (Theme.animMs <= 0) { end(); return }
        visible = true
        ending.restart()
    }
    function end() {
        choosing = false
        visible = false
        frozen.source = ""
        chosen = false
        iris.open = 1
        veil = 0
    }

    ParallelAnimation {     // the viewfinder focuses
        id: focusing
        NumberAnimation { target: win; property: "veil"; from: 0; to: 1; duration: Theme.duration(120) }
        NumberAnimation { target: finder; property: "blurred"; from: 1; to: 0; duration: Theme.duration(170); easing.type: Easing.OutBack }
    }
    SequentialAnimation {
        id: ending
        NumberAnimation { target: iris; property: "open"; from: 1; to: 0; duration: Theme.duration(100); easing.type: Easing.InQuad }
        ScriptAction { script: frozen.visible = false }
        ParallelAnimation {
            NumberAnimation { target: iris; property: "open"; to: 1; duration: Theme.duration(140); easing.type: Easing.InOutQuad }
            NumberAnimation { target: win; property: "veil"; to: 0; duration: Theme.duration(110) }
        }
        ScriptAction { script: win.end() }
    }
    SequentialAnimation {
        id: fading
        NumberAnimation { target: win; property: "veil"; to: 0; duration: Theme.duration(100) }
        ScriptAction { script: win.end() }
    }
    Connections {
        target: CenterApi
        function onShotChanged(text) { win.apply(text) }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
        // Without the shell nobody would take it: do not leave the screen covered.
        function onConnectionChanged() { if (!CenterApi.connected && win.visible) win.end() }
    }
    Component.onCompleted: Theme.applyJson(CenterApi.themeJson)
    onClosing: function(close) { close.accepted = false; leave() }

    Image {
        id: frozen
        objectName: "captura-frozen"
        anchors.fill: parent
        cache: false
        asynchronous: false
        smooth: win.density !== 1
    }

    // The dark around the area, in four pieces.
    Repeater {
        model: 4
        Rectangle {
            required property int index
            readonly property rect a: win.chosen ? win.area : Qt.rect(0, 0, 0, 0)
            x: index === 1 ? a.x + a.width : 0
            y: index === 0 ? 0 : index === 3 ? a.y + a.height : a.y
            width: index === 2 ? a.x : index === 1 ? win.width - x : win.width
            height: index === 0 ? a.y : index === 3 ? win.height - y : a.height
            color: "#000000"
            opacity: (win.chosen ? 0.5 : 0.32) * win.veil
        }
    }

    // The viewfinder: around the whole screen until there is an area, and then around it.
    Item {
        id: finder
        property real blurred: 0
        readonly property real inset: win.chosen ? 0 : 26 + 34 * blurred
        x: win.area.x + inset; y: win.area.y + inset
        width: Math.max(0, win.area.width - 2 * inset); height: Math.max(0, win.area.height - 2 * inset)
        opacity: win.veil
        visible: win.choosing
        Rectangle {
            anchors.fill: parent
            visible: win.chosen
            color: "transparent"
            border.width: 1
            border.color: Qt.alpha(Theme.c("accent"), 0.9)
        }
        Repeater {      // corners
            model: 4
            Item {
                id: corner
                required property int index
                readonly property bool far: index % 2 === 1
                readonly property bool low: index > 1
                readonly property real arm: Math.min(win.chosen ? 18 : 34, finder.width / 2, finder.height / 2)
                x: far ? finder.width : 0
                y: low ? finder.height : 0
                Rectangle {
                    x: corner.far ? -corner.arm : -2; y: corner.low ? -1 : -2
                    width: corner.arm + 2; height: 3
                    color: Theme.c("text")
                }
                Rectangle {
                    x: corner.far ? -1 : -2; y: corner.low ? -corner.arm : -2
                    width: 3; height: corner.arm + 2
                    color: Theme.c("text")
                }
            }
        }
        Repeater {      // the middle of each side
            model: 4
            Rectangle {
                required property int index
                readonly property bool lying: index < 2
                readonly property real room: lying ? finder.width : finder.height
                visible: win.chosen && room > 80
                width: lying ? 18 : 3; height: lying ? 3 : 18
                x: lying ? (finder.width - width) / 2 : index === 2 ? -2 : finder.width - 1
                y: !lying ? (finder.height - height) / 2 : index === 0 ? -2 : finder.height - 1
                color: Theme.c("text")
            }
        }
    }

    Rectangle {
        id: size
        visible: win.choosing && win.chosen
        opacity: win.veil
        x: Math.max(4, Math.min(win.width - width - 4, win.area.x))
        y: win.area.y >= height + 10 ? win.area.y - height - 7 : win.area.y + 8
        width: measure.implicitWidth + 14; height: measure.implicitHeight + 6
        radius: Theme.r(6)
        color: Qt.alpha(Theme.c("surface"), 0.92)
        Text {
            id: measure
            objectName: "captura-size"
            anchors.centerIn: parent
            text: win.pixels[2] + " × " + win.pixels[3]
            color: Theme.c("text")
            font.pixelSize: 12
        }
    }

    Rectangle {
        id: hint
        readonly property bool below: win.area.y + win.area.height + height + 24 <= win.height
        readonly property bool above: win.area.y >= height + size.height + 30
        visible: win.choosing && !hand.pressed
        opacity: win.veil
        width: keys.implicitWidth + 24; height: keys.implicitHeight + 14
        x: Math.max(8, Math.min(win.width - width - 8, win.area.x + (win.area.width - width) / 2))
        y: win.chosen && below ? win.area.y + win.area.height + 14
           : win.chosen && above ? win.area.y - height - size.height - 14
           : win.height - height - 46
        radius: Theme.r(10)
        color: Qt.alpha(Theme.c("surface"), 0.94)
        border.width: 1
        border.color: Theme.c("border")
        SequentialAnimation {   // save with nothing chosen
            id: nudge
            NumberAnimation { target: hint; property: "scale"; to: 1.08; duration: 70; easing.type: Easing.OutQuad }
            NumberAnimation { target: hint; property: "scale"; to: 1; duration: 130; easing.type: Easing.OutBack }
        }
        Row {
            id: keys
            anchors.centerIn: parent
            spacing: 14
            Repeater {
                model: win.chosen
                    ? [["Ctrl+C", "copiar"], ["Ctrl+S", "guardar"], ["Esc", "salir"]]
                    : [["Arrastra", "elegir la zona"], ["Ctrl+C", "copiar todo"], ["Espacio", "guardar y copiar todo"], ["Esc", "salir"]]
                Row {
                    required property var modelData
                    spacing: 6
                    Rectangle {
                        width: cap.implicitWidth + 12; height: cap.implicitHeight + 6
                        radius: Theme.r(5)
                        color: Theme.c("surface_active")
                        Text { id: cap; anchors.centerIn: parent; text: modelData[0]; color: Theme.c("text"); font.pixelSize: 12; font.bold: true }
                    }
                    Text { anchors.verticalCenter: parent.verticalCenter; text: modelData[1]; color: Theme.c("text_muted"); font.pixelSize: 12 }
                }
            }
        }
    }

    Iris {
        id: iris
        objectName: "captura-iris"
        x: win.area.x; y: win.area.y
        width: win.area.width; height: win.area.height
    }

    MouseArea {
        id: hand
        objectName: "captura-hand"
        anchors.fill: parent
        enabled: win.choosing
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton
        focus: true
        property int held: 0            // what was grabbed
        property bool drawing: false    // a new area, once it is a drag and not a click
        property point from
        property rect was
        cursorShape: win.shapeFor(pressed ? (drawing ? 0 : held) : win.grip(mouseX, mouseY), pressed)
        onPressed: function(mouse) {
            held = win.grip(mouse.x, mouse.y)
            drawing = false
            from = Qt.point(mouse.x, mouse.y)
            was = win.area
            if (held && held !== win.inside)    // straight again, in case it was turned over
                win.choose(was.x, was.y, was.width, was.height)
        }
        onPositionChanged: function(mouse) {
            if (!pressed) return
            var dx = mouse.x - from.x, dy = mouse.y - from.y
            if (held === win.inside) { win.moveTo(was.x + dx, was.y + dy); return }
            if (held) {
                if (held & win.left) win.ax = win.clampX(was.x + dx)
                if (held & win.right) win.bx = win.clampX(was.x + was.width + dx)
                if (held & win.top) win.ay = win.clampY(was.y + dy)
                if (held & win.bottom) win.by = win.clampY(was.y + was.height + dy)
                return
            }
            if (!drawing && Math.abs(dx) < 4 && Math.abs(dy) < 4) return
            drawing = true
            win.choose(from.x, from.y, dx, dy)
        }
        Keys.onPressed: function(event) {
            event.accepted = true
            var ctrl = event.modifiers & Qt.ControlModifier
            if (event.key === Qt.Key_Escape) win.leave()
            else if (ctrl && event.key === Qt.Key_C) win.take("copy")
            else if (ctrl && event.key === Qt.Key_S) win.take("save")
            else if (event.key === Qt.Key_Space && !event.isAutoRepeat) win.take("full")
            else if (win.chosen && !pressed) {
                var dx = event.key === Qt.Key_Left ? -1 : event.key === Qt.Key_Right ? 1 : 0
                var dy = event.key === Qt.Key_Up ? -1 : event.key === Qt.Key_Down ? 1 : 0
                var a = win.area
                if (!dx && !dy) return
                if (event.modifiers & Qt.ShiftModifier)     // Shift: its size
                    win.choose(a.x, a.y, Math.max(1, a.width + dx), Math.max(1, a.height + dy))
                else win.moveTo(a.x + dx, a.y + dy)
            }
        }
    }
}
