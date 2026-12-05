import QtQuick
import QtQuick.Layouts
import theme 1.0

Rectangle {
    default property alias content: body.data
    implicitHeight: body.implicitHeight + 28
    radius: Theme.r(12)
    color: Theme.surface("surface")
    border.width: 1
    border.color: Qt.alpha(Theme.c("border"), 0.55)
    ColumnLayout {
        id: body
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
        spacing: 10
    }
}
