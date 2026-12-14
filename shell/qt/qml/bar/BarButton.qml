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
    property bool pulse: false
    property bool attention: false
    property bool chrome: false
    property bool hoverEvents: false
    property bool hovered: mouse.containsMouse
    property bool interactive: true
    property int iconSize: 20
    // When true, right click stays in QML (rightClicked) instead of going to the host.
    property bool localRightClick: false
    signal rightClicked()
    width: 30; height: 40
    radius: Theme.r(10)
    color: hovered && interactive ? Theme.c("surface_hover", Theme.surface("surface_alt"))
                               : chrome ? Theme.surface("surface") : "transparent"
    border.width: attention ? 1 : 0
    border.color: Theme.c("warning")
    Accessible.role: Accessible.Button
    Accessible.name: tooltip
    Accessible.onPressAction: fire("click", 1)

    function rect() {
        var p = mapToItem(bar.contentItem, 0, 0)
        return [Math.round(bar.screen.virtualX + p.x),
                Math.round(bar.screen.virtualY + bar.topOffset + p.y),
                Math.max(1, Math.round(width)), Math.max(1, Math.round(height))]
    }
    function fire(kind, button, extra) {
        if (bar && target) bar.send(kind, target, button || 1, rect(), extra || {})
    }
    onXChanged: if (bar) bar.scheduleLayout()
    onYChanged: if (bar) bar.scheduleLayout()
    onWidthChanged: if (bar) bar.scheduleLayout()
    onVisibleChanged: if (bar) bar.scheduleLayout()
    Component.onCompleted: if (bar) bar.scheduleLayout()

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
        sourceSize.width: width; sourceSize.height: height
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
