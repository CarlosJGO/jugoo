import QtQuick
import Jugoo.Center 1.0
import theme 1.0

// Animate the actual layer-shell surface height; keep only the content layout
// and scenery reference fixed so neither is stretched or regenerated.
QtObject {
    id: root
    required property var window
    required property string view
    required property real naturalHeight
    property int maximumHeight: 620
    readonly property int targetHeight: Math.max(100, Math.min(maximumHeight, Math.ceil(naturalHeight)))
    property real visualHeight: 100
    readonly property int height: Math.ceil(visualHeight)
    readonly property bool active: window.visible && CenterApi.visible && CenterApi.view === view
    readonly property bool animating: motion.running

    function snap() {
        motion.stop()
        visualHeight = targetHeight
    }
    function update() {
        if (!active || !Theme.animations || Theme.animMs <= 0 || Math.abs(visualHeight - targetHeight) < 0.5) {
            snap()
            return
        }
        motion.stop()
        motion.from = visualHeight
        motion.to = targetHeight
        motion.restart()
    }
    onTargetHeightChanged: settle.restart()
    onHeightChanged: report.restart()
    onActiveChanged: {
        settle.stop()
        snap()
        if (active) report.restart()
        else report.stop()
    }
    property Timer settle: Timer { interval: 0; onTriggered: root.update() }
    property NumberAnimation motion: NumberAnimation {
        target: root
        property: "visualHeight"
        duration: Theme.duration(240)
        easing.type: Easing.InOutSine
        onFinished: {
            root.visualHeight = root.targetHeight
        }
    }
    property Connections preferences: Connections {
        target: Theme
        function onAnimationsChanged() { if (!Theme.animations) root.snap() }
    }
    property Timer report: Timer {
        interval: 0
        onTriggered: { if (root.active) CenterApi.panelResize(root.view, Math.ceil(root.visualHeight)) }
    }
}
