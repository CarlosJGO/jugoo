import QtQuick
import QtQuick.Controls
import theme 1.0

Switch {
    id: control
    implicitWidth: 44
    implicitHeight: 28
    padding: 0
    opacity: enabled ? 1 : 0.4
    indicator: Rectangle {
        implicitWidth: 40
        implicitHeight: 23
        x: 2
        y: (control.height - height) / 2
        radius: 12
        color: control.checked ? Theme.c("primary") : Theme.c("surface_alt")
        border.width: 1
        border.color: control.visualFocus ? Theme.c("primary") : Theme.c("border")
        Rectangle {
            x: control.checked ? parent.width - width - 3 : 3
            y: 3
            width: 17
            height: 17
            radius: 9
            color: Theme.c("text")
            Behavior on x { NumberAnimation { duration: Theme.animMs; easing.type: Easing.InOutSine } }
        }
    }
}
