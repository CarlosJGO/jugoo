import QtQuick
import QtQuick.Controls
import theme 1.0

// A round button that is only its icon; `text` is its name and its tooltip.
AbstractButton {
    id: key
    property string glyph
    property bool primary: false
    property bool lit: primary
    implicitWidth: primary ? 44 : 34; implicitHeight: implicitWidth
    hoverEnabled: true
    opacity: enabled ? 1 : 0.4
    Accessible.name: text
    ToolTip.visible: hovered; ToolTip.delay: 500; ToolTip.text: text
    background: Rectangle {
        radius: width / 2
        color: key.primary ? (key.hovered || key.visualFocus ? Qt.lighter(Theme.c("accent"), 1.15) : Theme.c("accent"))
             : key.hovered || key.visualFocus ? Theme.surface("surface_hover") : key.lit ? Qt.alpha(Theme.c("accent"), 0.16) : "transparent"
    }
    contentItem: Item {
        Image {
            anchors.centerIn: parent
            width: 18; height: 18; sourceSize: Qt.size(36, 36)
            source: "image://themeIcon/" + key.glyph + "?tint=" + encodeURIComponent(Theme.c(key.primary ? "background" : key.lit ? "accent" : "text"))
        }
    }
}
