import QtQuick
import QtQuick.Controls
import theme 1.0

MenuItem {
    id: item
    property string iconName: ""
    property bool destructive: false
    readonly property color ink: Theme.c(destructive ? "error" : "text", "#f2f0ff")
    implicitHeight: 32
    leftPadding: 10
    rightPadding: 10
    contentItem: Row {
        spacing: 9
        Image {
            visible: !!item.iconName
            anchors.verticalCenter: parent.verticalCenter
            width: 16; height: 16
            sourceSize.width: 16; sourceSize.height: 16
            source: item.iconName ? "image://themeIcon/" + item.iconName + "?tint=" + encodeURIComponent(item.ink) : ""
        }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: item.text
            color: item.ink
            opacity: item.enabled ? 1 : 0.45
            font.pixelSize: 13
        }
    }
    background: Rectangle {
        radius: Theme.r(7)
        color: item.down ? Qt.alpha(Theme.c("primary", "#8b5cf6"), 0.28)
             : item.highlighted || item.hovered ? Qt.alpha(Theme.c("primary", "#8b5cf6"), 0.16)
             : "transparent"
    }
}
