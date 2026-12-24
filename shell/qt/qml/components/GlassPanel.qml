import QtQuick
import theme 1.0

Rectangle {
    id: root
    radius: Theme.radius
    color: "transparent"
    // Scenery without movement, for a window that stays open.
    property bool still: false
    ThemeSurface { parent: root; anchors.fill: parent; radius: root.radius; still: root.still; z: -1 }
    border.width: 1
    border.color: Theme.c("border", "#3a3358")
    clip: true

    default property alias content: body.data

    Item {
        id: body
        anchors.fill: parent
        anchors.margins: 10
    }
}
