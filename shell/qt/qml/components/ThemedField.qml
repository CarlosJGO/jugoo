import QtQuick
import QtQuick.Controls
import theme 1.0

// Explicit surface + text colors — default Qt entries are often white-on-white
// under Jugoo's light-on-dark theme (same bug as GTK without settings-entry CSS).
TextField {
    id: root
    color: Theme.c("text", "#f2f0ff")
    placeholderTextColor: Theme.c("text_muted", "#a9a4d6")
    selectedTextColor: Theme.c("text", "#f2f0ff")
    selectionColor: Theme.c("accent", "#8b5cf6")
    font.pixelSize: 13
    background: Rectangle {
        radius: Theme.r(10)
        color: Theme.surface("surface")
        border.width: 1
        border.color: root.activeFocus
                     ? Theme.c("accent", "#8b5cf6")
                     : Theme.c("border", "#3a3358")
    }
}
