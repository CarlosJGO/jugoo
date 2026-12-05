import QtQuick
import QtQuick.Controls
import theme 1.0

Button {
    id: root
    property bool active: false
    flat: true
    padding: 10
    leftPadding: 12
    rightPadding: 12

    background: Rectangle {
        radius: Theme.r(10)
        color: root.active || root.hovered
               ? Qt.alpha(Theme.c("accent"), root.active ? 0.28 : 0.14)
               : "transparent"
        border.width: root.active ? 1 : 0
        border.color: Theme.c("accent", "#8b5cf6")
        Behavior on color { ColorAnimation { duration: Theme.animMs } }
    }

    contentItem: Text {
        text: root.text
        color: Theme.c("text", "#f2f0ff")
        font.pixelSize: 13
        font.bold: root.active
        horizontalAlignment: Text.AlignLeft
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
}
