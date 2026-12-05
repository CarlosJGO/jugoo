import QtQuick
import QtQuick.Controls
import QtQuick.Shapes
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0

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
            dispatched = false
            CenterApi.prepareRadialWindow(win)
            visible = true
            interaction.forceActiveFocus()
        } else {
            state = next
        }
        opening = !!next.visible
        animateTo(opening ? 1 : 0, !!next.immediate)
    }
    function animateTo(target, immediate) {
        animation.stop()
        var duration = immediate ? 0 : Math.round((state.duration || 0) * Math.abs(target - progress))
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
        var angle = Math.atan2(dy, dx)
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
    function iconSource(icon) {
        if (!icon) return "image://themeIcon/application-x-executable"
        if (icon.indexOf("file:") === 0) return icon
        if (icon.indexOf("/") === 0) return "file://" + icon
        return "image://themeIcon/" + icon
    }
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
    Item {
        x: win.animatedX; y: win.animatedY
        scale: win.sectorScale
        opacity: win.progress
        Repeater {
            model: win.geometry.positions || []
            delegate: Shape {
                required property var modelData
                required property int index
                readonly property real r: modelData.outer_radius
                readonly property bool chosen: index === win.selected
                preferredRendererType: Shape.CurveRenderer
                x: -r; y: -r; width: 2 * r; height: 2 * r
                ShapePath {
                    strokeWidth: chosen ? 1.5 : 1
                    strokeColor: chosen ? Qt.alpha(Theme.c("accent"), 0.9) : Qt.alpha(Theme.c("border"), 0.72)
                    fillColor: chosen ? Qt.alpha(Theme.c("accent"), 0.25) : Theme.surface("surface")
                    PathAngleArc {
                        centerX: r; centerY: r
                        radiusX: r; radiusY: r
                        startAngle: modelData.start_angle * 180 / Math.PI
                        sweepAngle: (modelData.end_angle - modelData.start_angle) * 180 / Math.PI
                    }
                    PathLine {
                        x: r + modelData.inner_radius * Math.cos(modelData.end_angle)
                        y: r + modelData.inner_radius * Math.sin(modelData.end_angle)
                    }
                    PathAngleArc {
                        moveToStart: false
                        centerX: r; centerY: r
                        radiusX: modelData.inner_radius; radiusY: modelData.inner_radius
                        startAngle: modelData.end_angle * 180 / Math.PI
                        sweepAngle: -(modelData.end_angle - modelData.start_angle) * 180 / Math.PI
                    }
                    PathLine {
                        x: r + r * Math.cos(modelData.start_angle)
                        y: r + r * Math.sin(modelData.start_angle)
                    }
                }
            }
        }
    }
    Repeater {
        model: win.geometry.positions || []
        delegate: Image {
            required property var modelData
            required property int index
            width: modelData.size * win.sectorScale
            height: width
            x: win.geometry.origin_x + (modelData.center_x - win.geometry.origin_x) * win.progress - width / 2
            y: win.geometry.origin_y + (modelData.center_y - win.geometry.origin_y) * win.progress - height / 2
            opacity: win.progress
            source: win.iconSource(win.apps[index] ? win.apps[index].icon : "")
            fillMode: Image.PreserveAspectFit
            sourceSize: Qt.size(Math.ceil(modelData.size * win.screen.devicePixelRatio),
                                Math.ceil(modelData.size * win.screen.devicePixelRatio))
        }
    }
    Rectangle {
        x: win.animatedX - 36; y: win.animatedY - 36
        width: 72; height: 72; radius: Theme.r(36)
        scale: win.progress
        opacity: win.progress
        color: Theme.surface("surface")
        border.width: 1.5
        border.color: Qt.alpha(Theme.c("accent"), 0.72)
        Text {
            anchors.centerIn: parent
            width: 60
            text: win.apps[win.selected] ? win.apps[win.selected].name : ""
            color: Theme.c("text")
            font.pointSize: 6.375
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
            horizontalAlignment: Text.AlignHCenter
        }
    }
    Rectangle {
        visible: !win.apps.length
        width: 180; height: 30; radius: Theme.r(14)
        x: win.animatedX - width / 2; y: win.animatedY - height / 2
        scale: win.progress; opacity: win.progress
        color: Theme.surface("surface")
        border.width: 1; border.color: Theme.c("border")
        Text { anchors.centerIn: parent; text: "Sin aplicaciones fijadas"; color: Theme.c("text_muted"); font.pixelSize: 11 }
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
