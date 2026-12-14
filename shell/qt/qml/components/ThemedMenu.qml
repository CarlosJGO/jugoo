import QtQuick
import QtQuick.Controls
import theme 1.0

// Context menu with Jugoo's theme (the default Qt style is light).
// Use ThemedMenuItem / ThemedMenuSeparator as its children.
Menu {
    id: menu
    padding: 5
    implicitWidth: 210
    background: Rectangle {
        implicitWidth: menu.implicitWidth
        radius: Theme.r(10)
        color: Theme.surface("surface_alt")
        border.width: 1
        border.color: Theme.c("border", "#3a3358")
    }
    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.animMs } }
    exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: Theme.animMs } }
}
