import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0
import "components"

Window {
    id: win
    objectName: "jugoo-qt-volume-osd"
    title: "Jugoo Qt Volume OSD"
    width: 340
    height: 88
    minimumWidth: width
    maximumWidth: width
    minimumHeight: height
    maximumHeight: height
    color: "transparent"
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
           | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput
    transientParent: null
    visible: false
    LayerShell.Window.scope: "shell-volume-osd"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.anchors: LayerShell.Window.AnchorBottom
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.margins: CenterApi.volumeOsdMargins()
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.activateOnShow: false
    property var state: ({visible: false, percent: 0, muted: false, device: ""})
    readonly property bool showing: visible && !meter.leaving
    // The same window tells volume and screen brightness, whichever changed last.
    readonly property bool brightness: state.kind === "brightness"
    readonly property bool motion: state.animations !== false
    readonly property color levelColor: state.muted ? Theme.c("text_muted")
                                        : state.percent > 100 ? Theme.c("warning") : Theme.c("accent")

    signal pulse()

    function reload() {
        var before = state
        state = JSON.parse(CenterApi.volumeOsdJson || "{}")
        if (state.visible && (state.percent !== before.percent || state.muted !== before.muted)) pulse()
        if (state.visible) {
            if (!showing) meter.arrive()
            visible = true
        } else if (showing) meter.leave()
    }
    Meter {
        id: meter
        objectName: "meter"
        z: 1
        anchors.fill: parent
        card: card
        still: !win.motion
        sun: win.brightness
        level: win.state.muted ? 0 : (win.state.percent || 0) / 100
        ink: win.levelColor
        onGone: win.visible = false
    }
    Connections {
        target: CenterApi
        function onVolumeOsdJsonChanged() { win.reload() }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
    }
    Component.onCompleted: { Theme.applyJson(CenterApi.themeJson); reload() }

    Rectangle {
        id: card
        anchors.fill: parent
        radius: Theme.r(22)
        color: "transparent"
        border.width: 1
        ThemeSurface {
            anchors.fill: parent
            z: -1
            radius: card.radius
            drawRim: false
        }

        border.color: Theme.c("border")
        RowLayout {
            anchors.fill: parent
            anchors.margins: 18
            spacing: 14
            Rectangle {
                Layout.preferredWidth: 44
                Layout.preferredHeight: 44
                radius: Theme.r(15)
                color: Theme.surface("surface_alt")
                // Each change is a beat of the cone; muted, it shakes its head.
                Connections {
                    target: win
                    function onPulse() { if (win.motion && Theme.animations && !win.brightness) (win.state.muted ? shake : beat).restart() }
                }
                SequentialAnimation {
                    id: beat
                    NumberAnimation { target: speaker; property: "scale"; to: 1.28; duration: Theme.duration(45); easing.type: Easing.OutQuad }
                    NumberAnimation { target: speaker; property: "scale"; to: 1; duration: Theme.duration(150); easing.type: Easing.OutBack }
                }
                SequentialAnimation {
                    id: shake
                    loops: 2
                    NumberAnimation { target: speaker; property: "rotation"; to: 16; duration: Theme.duration(45) }
                    NumberAnimation { target: speaker; property: "rotation"; to: -16; duration: Theme.duration(80) }
                    NumberAnimation { target: speaker; property: "rotation"; to: 0; duration: Theme.duration(45) }
                }
                // Vector speaker: crisp and monochrome at any output scale.
                Canvas {
                    id: speaker
                    visible: !win.brightness
                    anchors.centerIn: parent
                    width: 26; height: 26
                    property color ink: win.levelColor
                    property bool muted: win.state.muted || win.state.percent === 0
                    property int percent: win.state.percent || 0
                    onInkChanged: requestPaint()
                    onMutedChanged: requestPaint()
                    onPercentChanged: requestPaint()
                    onPaint: {
                        var c = getContext("2d")
                        c.reset()
                        c.strokeStyle = ink
                        c.lineWidth = 1.8
                        c.lineJoin = "round"; c.lineCap = "round"
                        c.beginPath()
                        c.moveTo(4, 10); c.lineTo(8, 10); c.lineTo(13, 6)
                        c.lineTo(13, 20); c.lineTo(8, 16); c.lineTo(4, 16)
                        c.closePath(); c.stroke()
                        c.beginPath()
                        if (muted) {
                            c.moveTo(18, 10); c.lineTo(23, 16)
                            c.moveTo(23, 10); c.lineTo(18, 16)
                        } else {
                            c.arc(12, 13, 7, -0.65, 0.65)
                            if (percent >= 67) {
                                c.moveTo(12 + 11 * Math.cos(-0.65), 13 + 11 * Math.sin(-0.65))
                                c.arc(12, 13, 11, -0.65, 0.65)
                            }
                        }
                        c.stroke()
                    }
                }
                // Sun: its rays grow with the level.
                Canvas {
                    objectName: "brightness-sun"
                    anchors.centerIn: parent
                    width: 26; height: 26
                    visible: win.brightness
                    rotation: 1.8 * percent     // turned like a knob
                    Behavior on rotation { NumberAnimation { duration: win.motion ? Theme.duration(160) : 0; easing.type: Easing.OutCubic } }
                    property color ink: win.levelColor
                    property int percent: win.state.percent || 0
                    onInkChanged: requestPaint()
                    onPercentChanged: requestPaint()
                    onPaint: {
                        var c = getContext("2d")
                        c.reset()
                        c.strokeStyle = ink
                        c.lineWidth = 1.8
                        c.lineCap = "round"
                        c.beginPath()
                        c.arc(13, 13, 4.5, 0, 2 * Math.PI)
                        var reach = 8.8 + 2.7 * Math.min(1, percent / 100)
                        for (var i = 0; i < 8; ++i) {
                            var a = i * Math.PI / 4
                            c.moveTo(13 + 8 * Math.cos(a), 13 + 8 * Math.sin(a))
                            c.lineTo(13 + reach * Math.cos(a), 13 + reach * Math.sin(a))
                        }
                        c.stroke()
                    }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 10
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Label {
                        objectName: "volume-device"
                        Layout.fillWidth: true
                        text: win.state.muted ? "Silenciado" : (win.state.device || "Volumen")
                        textFormat: Text.PlainText
                        color: Theme.c("text_muted")
                        font.pixelSize: 12
                        elide: Text.ElideRight
                    }
                    Label {
                        objectName: "volume-percent"
                        text: (win.state.percent || 0) + "%"
                        color: win.state.percent > 100 && !win.state.muted ? Theme.c("warning") : Theme.c("text")
                        font.pixelSize: 23
                        font.weight: Font.DemiBold
                    }
                }
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 5
                    radius: 2.5
                    color: Theme.surface("surface_alt")
                    Rectangle {
                        objectName: "volume-fill"
                        width: parent.width * (win.state.muted ? 0 : Math.max(0, Math.min(1, win.state.percent / 100)))
                        height: parent.height
                        radius: parent.radius
                        color: win.levelColor
                        Behavior on width { NumberAnimation { duration: win.motion ? Theme.duration(100) : 0; easing.type: Easing.OutCubic } }
                    }
                }
            }
        }
    }
}
