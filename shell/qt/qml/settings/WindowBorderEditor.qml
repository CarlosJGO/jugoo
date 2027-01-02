import QtQuick
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"
import "../notes"

// Colors of the window borders, focused and not. An empty value follows the theme.
Rectangle {
    id: root
    property var definition: ({})
    property var values: ({})
    readonly property string focusKey: "apariencia.window_border_focus"
    readonly property string baseKey: "apariencia.window_border_base"

    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: column.implicitHeight + 20
    Layout.fillWidth: true

    function save(key, value) { CenterApi.setSettingJson(key, JSON.stringify(value)) }

    component BorderColor: NoteColors {
        required property string key
        required property string themeRole
        objectName: key + "-color"
        Layout.fillWidth: true
        value: root.values[key] || String(Theme.c(themeRole))
        // Leaving the field untouched must not pin the theme's color.
        onEdited: function(next) { if (next !== value) root.save(key, next) }
    }

    ColumnLayout {
        id: column
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        spacing: 8

        Text {
            text: root.definition.label || ""
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: 13
            font.bold: true
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }
        Text {
            text: root.definition.description || ""
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: 16
            BorderColor { label: "Foco"; key: root.focusKey; themeRole: "primary" }
            BorderColor { label: "Base"; key: root.baseKey; themeRole: "border" }
        }
        ThemedButton {
            objectName: "window-border-theme"
            text: "Usar los del tema"
            visible: !!(root.values[root.focusKey] || root.values[root.baseKey])
            onClicked: {
                root.save(root.focusKey, "")
                root.save(root.baseKey, "")
            }
        }
    }
}
