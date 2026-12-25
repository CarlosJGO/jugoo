import QtQuick
import QtQuick.Controls
import QtQuick.Shapes
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0
import "components"

Window {
    id: win
    objectName: "jugoo-qt-radial"
    title: "Jugoo Qt Radial Launcher"
    color: "transparent"
    visible: false
    flags: Qt.FramelessWindowHint
    transientParent: null
    width: state.monitor ? state.monitor.width : 800
    height: state.monitor ? state.monitor.height : 600
    LayerShell.Window.scope: "shell-radial-launcher"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom
                               | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
    LayerShell.Window.screen: CenterApi.radialScreen
    LayerShell.Window.keyboardInteractivity: visible ? LayerShell.Window.KeyboardInteractivityExclusive
                                                     : LayerShell.Window.KeyboardInteractivityNone

    property var state: ({})
    property var apps: []
    property var geometry: ({positions: [], origin_x: 400, origin_y: 300, center_x: 400, center_y: 300})
    property int selected: 0
    property string selectedId: ""
    property int session: -1
    property bool opening: false
    property bool dispatched: false
    property real progress: 0
    readonly property real animatedX: geometry.origin_x + (geometry.center_x - geometry.origin_x) * progress
    readonly property real animatedY: geometry.origin_y + (geometry.center_y - geometry.origin_y) * progress
    readonly property real sectorScale: 0.48 + 0.52 * progress
    // The apps come in turning along their orbits (radians left to travel).
    readonly property real swirl: -0.7 * (1 - progress)
    readonly property real discRadius: apps.length ? Math.max.apply(null, (geometry.positions || []).map(function(p) { return p.outer_radius })) : 96
    // One orbit per ring of apps.
    readonly property var orbits: {
        var seen = []
        for (var p of geometry.positions || []) {
            var middle = Math.round(Math.hypot(p.center_x - geometry.center_x, p.center_y - geometry.center_y))
            if (!seen.some(function(r) { return Math.abs(r - middle) < 3 })) seen.push(middle)
        }
        return seen
    }

    function rememberSelection() {
        if (apps.length && selected >= 0 && selected < apps.length)
            selectedId = apps[selected].id
    }
    function reload() {
        var next = JSON.parse(CenterApi.radialJson || "{}")
        if (next.visible && next.session !== session) {
            rememberSelection()
            state = next
            session = next.session
            apps = next.apps || []
            geometry = next.layout
            var found = apps.findIndex(function(app) { return app.id === selectedId })
            selected = found >= 0 ? found : Math.min(selected, Math.max(0, apps.length - 1))
            beam.aim(true)
            dispatched = false
            CenterApi.prepareRadialWindow(win)
            boardRocket()
            visible = true
            interaction.forceActiveFocus()
        } else {
            state = next
        }
        opening = !!next.visible
        if (opening && pad && !next.immediate) { boarding = true; lateBoarding.restart(); update(); ignite(false); return }
        boarding = false
        animateTo(opening ? 1 : 0, !!next.immediate)
        if (!opening) flyRocket(0, animation.duration)
    }
    function animateTo(target, immediate) {
        animation.stop()
        animation.easing.type = opening && pad ? Easing.OutCubic : Easing.InOutSine
        var duration = immediate ? 0 : Math.round((state.duration || 0) * Math.abs(target - progress)
            // The time the rocket took to leave, so that the menu is not later for it.
            * (opening && pad ? 0.75 : 1))
        if (duration <= 0 || progress === target) {
            progress = target
            finish()
        } else {
            animation.from = progress
            animation.to = target
            animation.duration = duration
            animation.start()
        }
    }
    function finish() {
        if (!opening) {
            rememberSelection()
            visible = false
            landRocket()
        }
        if (session >= 0)
            CenterApi.radialEvent("finished", "", opening)
    }
    function closeRadial() {
        if (visible && opening) CenterApi.radialEvent("close", "", false)
    }
    function hitTest(x, y) {
        var dx = x - animatedX, dy = y - animatedY
        var radius = Math.sqrt(dx * dx + dy * dy)
        if (radius <= 36 * progress) return -1
        var angle = Math.atan2(dy, dx) - swirl
        var positions = geometry.positions || []
        for (var i = 0; i < positions.length; ++i) {
            var p = positions[i]
            var middle = (p.start_angle + p.end_angle) / 2
            var delta = Math.atan2(Math.sin(angle - middle), Math.cos(angle - middle))
            if (radius <= p.outer_radius * sectorScale && Math.abs(delta) <= (p.end_angle - p.start_angle) / 2)
                return i
        }
        return -1
    }
    function choose(newInstance) {
        if (dispatched || !opening || !apps.length) return
        dispatched = true
        rememberSelection()
        CenterApi.radialEvent(newInstance ? "new_instance" : "activate", apps[selected].id, false)
    }
    function light(name, ink) {
        return "image://themeIcon/jugoo-" + name + "-symbolic?tint=" + encodeURIComponent(ink)
    }
    function iconSource(icon) {
        if (!icon) return "image://themeIcon/application-x-executable"
        if (icon.indexOf("file:") === 0) return icon
        if (icon.indexOf("/") === 0) return "file://" + icon
        return "image://themeIcon/" + icon
    }
    // ---- The rocket: the bar's own icon flies to where the menu opens and
    // goes back when it closes. The disc opens while it is still on its way and
    // answers from the first moment: nobody waits for the rocket.
    property var pad: null              // its place in the bar; null: no flight
    property string rocketPicture: ""
    property bool framed: false
    property real flown: 0              // 0 in the bar, 1 at the center of the menu
    property real tail: 0               // the end of its trail, always behind
    function boardRocket() {
        if (Stage.out.radial) return    // opened again while it was coming back
        rocketFlight.stop()
        flown = tail = 0
        rocketPicture = ""
        framed = false
        pad = CenterApi.radialScreen === CenterApi.barScreen
            ? Stage.borrow("radial", function(url) { win.rocketPicture = url; win.ignite(false) }) : null
    }
    // On the first frame with the rocket ready, or without it if it is late.
    property bool boarding: false
    function ignite(late) {
        if (!boarding || !late && (!framed || !rocketPicture)) return
        boarding = false
        if (rocketPicture) { Stage.leave("radial"); flyRocket(1, Math.round((state.duration || 0) * 0.75)) }
        headStart.restart()
    }
    onFrameSwapped: if (!framed && visible) { framed = true; ignite(false) }
    Timer { id: lateBoarding; interval: 90; onTriggered: win.ignite(true) }
    Timer {
        id: headStart
        interval: Math.round((win.state.duration || 0) * 0.1)
        onTriggered: if (win.opening) win.animateTo(1, false)
    }
    function flyRocket(target, ms) {
        rocketFlight.stop()
        headStart.stop()
        if (!pad || !rocketPicture || ms <= 0) return
        rocketFlight.goal = target
        rocketFlight.ms = ms
        rocketFlight.start()
    }
    function landRocket() {
        boarding = false
        headStart.stop(); rocketFlight.stop()
        Stage.giveBack("radial")
        pad = null
        rocketPicture = ""
    }
    // It leaves along the bar and then dives to the center.
    function route(t) {
        var a = pad || {x: 0, y: 0}, c = {x: geometry.center_x, y: geometry.center_y}
        var bend = {x: a.x + (c.x - a.x) * 0.7, y: a.y + (c.y - a.y) * 0.12}
        var u = 1 - t
        return {x: u * u * a.x + 2 * u * t * bend.x + t * t * c.x, y: u * u * a.y + 2 * u * t * bend.y + t * t * c.y,
                dx: u * (bend.x - a.x) + t * (c.x - bend.x), dy: u * (bend.y - a.y) + t * (c.y - bend.y)}
    }
    ParallelAnimation {
        id: rocketFlight
        property real goal: 1
        property int ms: 0
        NumberAnimation { target: win; property: "flown"; to: rocketFlight.goal; duration: rocketFlight.ms; easing.type: rocketFlight.goal ? Easing.InOutSine : Easing.OutCubic }
        NumberAnimation { target: win; property: "tail"; to: rocketFlight.goal; duration: rocketFlight.ms * (rocketFlight.goal ? 2 : 1); easing.type: Easing.InOutSine }
    }
    onVisibleChanged: if (!visible) landRocket()
    Component.onDestruction: Stage.giveBack("radial")
    NumberAnimation {
        id: animation
        target: win; property: "progress"
        easing.type: Easing.InOutSine
        onFinished: win.finish()
    }
    Connections {
        target: CenterApi
        function onRadialJsonChanged() { win.reload() }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
    }
    Component.onCompleted: { Theme.applyJson(CenterApi.themeJson); reload() }
    onClosing: function(close) { close.accepted = false; closeRadial() }

    Rectangle {
        anchors.fill: parent
        color: Theme.c("backdrop", "#000000")
        opacity: 0.22 * win.progress
    }
    onSelectedChanged: beam.aim(false)
    // The disc: a round window into space, with its atmosphere outside.
    Item {
        x: win.animatedX; y: win.animatedY
        scale: win.sectorScale
        opacity: win.progress
        Image {
            readonly property real r: win.discRadius / 0.8
            x: -r; y: -r; width: 2 * r; height: 2 * r
            sourceSize.width: 256; sourceSize.height: 256
            source: win.light("atmosphere", Theme.c("primary"))
            opacity: 0.6
        }
        ThemeSurface {
            objectName: "radial-disc"
            x: -win.discRadius; y: -win.discRadius
            width: 2 * win.discRadius; height: width
            radius: width / 2
        }
        Rectangle {
            x: -win.discRadius; y: -win.discRadius
            width: 2 * win.discRadius; height: width; radius: width / 2
            color: "transparent"
            border.width: 1.5; border.color: Qt.alpha(Theme.c("primary"), 0.55)
        }
        Repeater {
            model: win.orbits
            delegate: Rectangle {
                required property var modelData
                x: -modelData; y: -modelData
                width: 2 * modelData; height: width; radius: modelData
                color: "transparent"
                border.width: 1; border.color: Qt.alpha(Theme.c("primary"), 0.28)
            }
        }
        // Light over the whole wedge of the chosen app. It sweeps to the next one.
        Shape {
            id: beam
            objectName: "radial-beam"
            property real middle: 0
            property real sweep: 0
            property real inner: 0
            property real outer: 1
            property bool still: true
            function aim(jump) {
                var p = (win.geometry.positions || [])[win.selected]
                if (!p) return
                still = jump
                var next = (p.start_angle + p.end_angle) / 2
                // The short way round, also across the top.
                middle += Math.atan2(Math.sin(next - middle), Math.cos(next - middle))
                sweep = p.end_angle - p.start_angle
                inner = p.inner_radius
                outer = p.outer_radius
                still = false
            }
            readonly property bool glides: !still && Theme.animations
            Behavior on middle { enabled: beam.glides; NumberAnimation { duration: Theme.duration(170); easing.type: Easing.OutCubic } }
            Behavior on sweep { enabled: beam.glides; NumberAnimation { duration: Theme.duration(170); easing.type: Easing.OutCubic } }
            Behavior on inner { enabled: beam.glides; NumberAnimation { duration: Theme.duration(170); easing.type: Easing.OutCubic } }
            Behavior on outer { enabled: beam.glides; NumberAnimation { duration: Theme.duration(170); easing.type: Easing.OutCubic } }
            readonly property real r: win.discRadius
            readonly property real from: middle + win.swirl - sweep / 2
            readonly property real to: from + sweep
            readonly property color ink: Theme.c("accent")
            visible: win.apps.length > 0
            preferredRendererType: Shape.CurveRenderer
            x: -r; y: -r; width: 2 * r; height: 2 * r
            ShapePath {
                strokeWidth: -1
                fillGradient: RadialGradient {
                    centerX: beam.r; centerY: beam.r; focalX: beam.r; focalY: beam.r
                    centerRadius: Math.max(1, beam.outer); focalRadius: 0
                    GradientStop { position: 0; color: Qt.alpha(beam.ink, 0.05) }
                    GradientStop { position: Math.min(0.9, beam.inner / Math.max(1, beam.outer)); color: Qt.alpha(beam.ink, 0.08) }
                    GradientStop { position: 1; color: Qt.alpha(beam.ink, 0.5) }
                }
                PathAngleArc {
                    centerX: beam.r; centerY: beam.r
                    radiusX: beam.outer; radiusY: beam.outer
                    startAngle: beam.from * 180 / Math.PI
                    sweepAngle: beam.sweep * 180 / Math.PI
                }
                PathLine {
                    x: beam.r + beam.inner * Math.cos(beam.to)
                    y: beam.r + beam.inner * Math.sin(beam.to)
                }
                PathAngleArc {
                    moveToStart: false
                    centerX: beam.r; centerY: beam.r
                    radiusX: beam.inner; radiusY: beam.inner
                    startAngle: beam.to * 180 / Math.PI
                    sweepAngle: -beam.sweep * 180 / Math.PI
                }
                PathLine {
                    x: beam.r + beam.outer * Math.cos(beam.from)
                    y: beam.r + beam.outer * Math.sin(beam.from)
                }
            }
            // The horizon: the bright edge the light comes from.
            ShapePath {
                strokeWidth: 2.5; strokeColor: beam.ink; fillColor: "transparent"
                capStyle: ShapePath.RoundCap
                PathAngleArc {
                    centerX: beam.r; centerY: beam.r
                    radiusX: beam.outer - 1; radiusY: beam.outer - 1
                    startAngle: beam.from * 180 / Math.PI
                    sweepAngle: beam.sweep * 180 / Math.PI
                }
            }
        }
    }
    Repeater {
        model: win.geometry.positions || []
        delegate: Item {
            id: planet
            required property var modelData
            required property int index
            readonly property bool chosen: index === win.selected
            readonly property real dx: modelData.center_x - win.geometry.center_x
            readonly property real dy: modelData.center_y - win.geometry.center_y
            width: modelData.size * win.sectorScale
            height: width
            x: win.animatedX + (dx * Math.cos(win.swirl) - dy * Math.sin(win.swirl)) * win.progress - width / 2
            y: win.animatedY + (dx * Math.sin(win.swirl) + dy * Math.cos(win.swirl)) * win.progress - height / 2
            opacity: win.progress
            // Hides the orbit and the stars behind the icon.
            Image {
                anchors.centerIn: parent
                width: parent.width * 1.9; height: width
                sourceSize.width: 96; sourceSize.height: 96
                source: win.light("glow", Theme.c("background"))
                opacity: 0.9
            }
            Image {
                anchors.centerIn: parent
                width: parent.width * 2; height: width
                sourceSize.width: 96; sourceSize.height: 96
                source: win.light("glow", Theme.c("accent"))
                opacity: planet.chosen ? 0.55 : 0
                visible: opacity > 0
                Behavior on opacity { enabled: Theme.animations; NumberAnimation { duration: Theme.duration(150) } }
            }
            Image {
                anchors.fill: parent
                scale: planet.chosen ? 1.16 : 1
                Behavior on scale { enabled: Theme.animations; NumberAnimation { duration: Theme.duration(150); easing.type: Easing.OutBack } }
                source: win.iconSource(win.apps[planet.index] ? win.apps[planet.index].icon : "")
                fillMode: Image.PreserveAspectFit
                sourceSize: Qt.size(Math.ceil(planet.modelData.size * 1.16 * win.screen.devicePixelRatio),
                                    Math.ceil(planet.modelData.size * 1.16 * win.screen.devicePixelRatio))
            }
        }
    }
    // The planet they all go round, with the name of the chosen app.
    Item {
        x: win.animatedX - 36; y: win.animatedY - 36
        width: 72; height: 72
        visible: win.apps.length > 0
        scale: win.progress
        opacity: win.progress
        Image {
            anchors.centerIn: parent
            width: 116; height: 116
            sourceSize.width: 128; sourceSize.height: 128
            source: win.light("glow", Theme.c("accent"))
            opacity: 0.5
        }
        Rectangle {
            anchors.fill: parent
            radius: 36
            color: Theme.c("background")
            border.width: 1; border.color: Qt.alpha(Theme.c("accent"), 0.45)
        }
        Image {
            anchors.fill: parent
            sourceSize.width: 144; sourceSize.height: 144
            source: win.light("planet", Theme.c("accent"))
        }
        Text {
            anchors.centerIn: parent
            width: 60
            text: win.apps[win.selected] ? win.apps[win.selected].name : ""
            color: Theme.c("text")
            font.pixelSize: 10; font.weight: Font.DemiBold
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
            horizontalAlignment: Text.AlignHCenter
        }
    }
    Text {
        visible: !win.apps.length
        x: win.animatedX - width / 2; y: win.animatedY - height / 2
        width: 150
        scale: win.progress; opacity: win.progress
        text: "Sin aplicaciones fijadas"
        color: Theme.c("text_muted"); font.pixelSize: 12
        wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter
    }
    Repeater {
        objectName: "radial-trail"
        model: win.pad ? 24 : 0
        Image {
            required property int index
            readonly property real share: (index + 1) / 24      // 1 next to the rocket
            readonly property var place: win.route(win.tail + (win.flown - win.tail) * share)
            visible: Math.abs(win.flown - win.tail) > 0.01
            width: 10 + 26 * share; height: width
            x: place.x - width / 2; y: place.y - height / 2
            sourceSize.width: 96; sourceSize.height: 96
            source: win.light("glow", Theme.c(index % 4 ? "accent" : "warning"))
            opacity: 0.7 * share
        }
    }
    Image {
        id: rocket
        objectName: "radial-rocket"
        readonly property var place: win.route(win.flown)
        // The icon is drawn with its nose at 42 degrees; on the pad it stays so.
        readonly property real course: {
            var turn = Math.atan2(place.dx, -place.dy) * 180 / Math.PI - 42 + (rocketFlight.goal ? 0 : 180)
            turn = turn - 360 * Math.round(turn / 360)
            return turn * Math.min(1, win.flown / 0.16)
        }
        visible: !!win.pad && !!win.rocketPicture && opacity > 0
        width: win.pad ? win.pad.width : 0; height: win.pad ? win.pad.height : 0
        x: place.x - width / 2; y: place.y - height / 2
        rotation: course
        // Nearer in the middle of its way; at the end it goes into the planet.
        scale: 1 + 0.9 * Math.sin(Math.PI * Math.min(1, win.flown)) - 0.4 * win.flown
        opacity: win.flown > 0.88 ? (1 - win.flown) / 0.12 : 1
        source: win.rocketPicture
        smooth: true
    }
    MouseArea {
        id: interaction
        anchors.fill: parent
        focus: true
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        enabled: win.opening
        onPositionChanged: function(mouse) {
            var index = win.hitTest(mouse.x, mouse.y)
            if (index >= 0) win.selected = index
        }
        onClicked: function(mouse) {
            var index = win.hitTest(mouse.x, mouse.y)
            if (index < 0) {
                if (mouse.button === Qt.LeftButton) win.closeRadial()
            } else {
                win.selected = index
                win.choose(mouse.button === Qt.RightButton)
            }
        }
        Keys.onPressed: function(event) {
            if (event.key === Qt.Key_Escape) win.closeRadial()
            else if ([Qt.Key_Right, Qt.Key_Down, Qt.Key_Left, Qt.Key_Up].indexOf(event.key) >= 0) {
                if (win.apps.length) {
                    var step = event.key === Qt.Key_Right || event.key === Qt.Key_Down ? 1 : -1
                    win.selected = (win.selected + step + win.apps.length) % win.apps.length
                }
            } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) win.choose(false)
            else return
            event.accepted = true
        }
    }
}
