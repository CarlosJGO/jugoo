import QtQuick
import QtQuick.Controls
import theme 1.0

Button {
    id: control
    property bool primary: false
    implicitHeight: 36
    leftPadding: 12
    rightPadding: 12
    Accessible.name: text
    opacity: enabled ? 1 : 0.45
    contentItem: Text {
        text: control.text
        color: Theme.c(control.primary ? "primary" : "text")
        font.pixelSize: 12
        font.bold: control.primary
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    background: Rectangle {
        radius: Theme.r(9)
        color: control.down ? Qt.alpha(Theme.c("primary"), 0.28)
            : control.hovered || control.visualFocus ? Qt.alpha(Theme.c("primary"), 0.18)
            : control.primary ? Qt.alpha(Theme.c("primary"), 0.1) : Theme.surface("surface_alt")
        border.width: control.visualFocus ? 1 : 0
        border.color: Theme.c("primary")
        Behavior on color { ColorAnimation { duration: Theme.animMs } }
    }
}
