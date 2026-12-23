import QtQuick
import QtQuick.Controls
import theme 1.0

Rectangle {
    id: root
    objectName: "bar-button:" + target
    property var bar
    property string target: ""
    property string icon: ""
    property string glyph: ""
    property string tooltip: ""
    property int badge: 0
    property color ink: Theme.c("primary")
    property color haloInk: chrome ? ink : Theme.c("primary")
    property bool pulse: false
    property bool attention: false
    property bool chrome: false
    property bool hoverEvents: false
    property bool hovered: mouse.containsMouse
    property bool interactive: true
    property int iconSize: 20
    // Size the widget is drawn at (ScaledWidget), so the icon loads at its real size.
    property real factor: 1
    // When true, right click stays in QML (rightClicked) instead of going to the host.
    property bool localRightClick: false
    signal rightClicked()
    width: 30; height: 40
    radius: Theme.r(10)
    color: "transparent"
    border.width: attention ? 1 : 0
    border.color: Theme.c("warning")
    Accessible.role: Accessible.Button
    Accessible.name: tooltip
    Accessible.onPressAction: fire("click", 1)

    function rect() {
        return bar.itemRect(root)
    }
    function fire(kind, button, extra) {
        if (bar && target) bar.send(kind, target, button || 1, rect(), extra || {})
    }
    onXChanged: if (bar) bar.scheduleLayout()
    onYChanged: if (bar) bar.scheduleLayout()
    onWidthChanged: if (bar) bar.scheduleLayout()
    onVisibleChanged: if (bar) bar.scheduleLayout()
    Component.onCompleted: if (bar) bar.scheduleLayout()

    Halo {
        readonly property bool lit: root.hovered && root.interactive
        anchors.fill: parent
        shade: root.chrome ? 0.85 : 0
        glow: lit ? 0.5 : root.chrome ? 0.2 : 0
        tint: root.haloInk
        bleed: 6
        Behavior on glow { enabled: Theme.animations; NumberAnimation { duration: Theme.duration(140) } }
    }
    SequentialAnimation on opacity {
        running: root.pulse && Theme.animations && root.visible
        loops: Animation.Infinite
        NumberAnimation { from: 1; to: 0.45; duration: 600 }
        NumberAnimation { from: 0.45; to: 1; duration: 600 }
        onRunningChanged: if (!running) root.opacity = 1
    }
    Image {
        anchors.centerIn: parent
        width: root.iconSize; height: root.iconSize
        sourceSize.width: Math.round(width * root.factor); sourceSize.height: Math.round(height * root.factor)
        source: !root.icon ? "" : root.icon.indexOf(":") >= 0 ? root.icon
                         : "image://themeIcon/" + encodeURIComponent(root.icon) + "?tint=" + encodeURIComponent(root.ink)
        visible: !!root.icon
        fillMode: Image.PreserveAspectFit
    }
    Text {
        anchors.centerIn: parent
        text: root.glyph; color: root.ink
        font.pixelSize: root.iconSize
        visible: !root.icon
    }
    Rectangle {
        visible: root.badge > 0
        anchors.right: parent.right; anchors.top: parent.top
        width: count.implicitWidth + 7; height: 14; radius: Theme.r(7)
        color: Theme.c("accent")
        Text { id: count; anchors.centerIn: parent; text: Math.min(99, root.badge); color: Theme.c("background"); font.pixelSize: 9 }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        enabled: root.interactive
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
        onClicked: event => {
            if (event.button === Qt.RightButton && root.localRightClick) root.rightClicked()
            else root.fire("click", event.button === Qt.RightButton ? 3 : event.button === Qt.MiddleButton ? 2 : 1)
        }
        onEntered: if (root.hoverEvents) root.fire("enter", 1)
        onExited: if (root.hoverEvents) root.fire("leave", 1)
        onWheel: wheel => {
            if (root.target.indexOf("tray:") === 0) {
                var vertical = wheel.angleDelta.y !== 0
                root.fire("scroll", 1, {delta: -(vertical ? wheel.angleDelta.y : wheel.angleDelta.x) / 120,
                                      orientation: vertical ? 1 : 0})
            } else wheel.accepted = false
        }
    }
}
