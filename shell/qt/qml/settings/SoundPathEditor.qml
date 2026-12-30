import QtQuick
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

// Picks the audio file for one Jugoo sound; "" means Jugoo's own.
Rectangle {
    id: root
    property var definition: ({})
    property var value: ""
    readonly property string path: String(value || "")

    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: column.implicitHeight + 20
    Layout.fillWidth: true

    ColumnLayout {
        id: column
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        spacing: 8

        Text {
            text: definition.label || definition.key || ""
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: 13
            font.bold: true
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }
        Text {
            visible: text.length > 0
            text: definition.description || ""
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }
        Text {
            objectName: definition.key + "-name"
            text: root.path ? root.path.split("/").pop() : "Sonido de Jugoo"
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: 12
            elide: Text.ElideMiddle
            Layout.fillWidth: true
        }
        Flow {
            Layout.fillWidth: true
            spacing: 8
            ThemedButton {
                objectName: definition.key + "-pick"
                text: "Elegir sonido…"
                onClicked: CenterApi.chooseFile(definition.label || "Elegir sonido", "audio", function(path) { CenterApi.setSettingJson(definition.key, JSON.stringify(path)) })
            }
            ThemedButton {
                objectName: definition.key + "-preview"
                text: "Probar"
                iconName: "media-playback-start-symbolic"
                onClicked: CenterApi.previewSound(definition.key)
            }
            ThemedButton {
                objectName: definition.key + "-reset"
                text: "Usar el de Jugoo"
                visible: root.path.length > 0
                onClicked: CenterApi.setSettingJson(definition.key, JSON.stringify(""))
            }
        }
    }
}
