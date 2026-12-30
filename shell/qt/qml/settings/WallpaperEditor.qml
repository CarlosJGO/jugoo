import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

Rectangle {
    id: root
    property string title: ""
    property string description: ""
    property string modeKey: ""
    property string pathKey: ""
    property var values: ({})

    readonly property string mode: String(values[modeKey] || "random")
    readonly property string path: String(values[pathKey] || "")
    property string previewUrl: ""
    property string previewName: ""

    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: column.implicitHeight + 20
    Layout.fillWidth: true

    function refreshPreview() {
        previewUrl = CenterApi.wallpaperPreviewUrl(mode, path)
        previewName = CenterApi.wallpaperPreviewName(mode, path)
    }

    onModeChanged: refreshPreview()
    onPathChanged: refreshPreview()
    Component.onCompleted: refreshPreview()

    ColumnLayout {
        id: column
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        spacing: 8

        Text {
            text: root.title
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: 13
            font.bold: true
        }
        Text {
            Layout.fillWidth: true
            visible: root.description.length > 0
            text: root.description
            wrapMode: Text.WordWrap
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            ComboBox {
                id: modeBox
                model: ["Aleatorio", "Imagen específica"]
                currentIndex: root.mode === "fixed" ? 1 : 0
                onActivated: function (index) {
                    CenterApi.setSettingJson(root.modeKey, JSON.stringify(index === 1 ? "fixed" : "random"))
                }
                implicitWidth: 160
                contentItem: Text {
                    leftPadding: 10
                    rightPadding: modeBox.indicator.width + 8
                    text: modeBox.displayText
                    color: Theme.c("text", "#f2f0ff")
                    verticalAlignment: Text.AlignVCenter
                }
                background: Rectangle {
                    radius: Theme.r(10)
                    color: Theme.surface("surface")
                    border.width: 1
                    border.color: Theme.c("border", "#3a3358")
                }
            }

            ThemedField {
                id: pathField
                Layout.fillWidth: true
                enabled: root.mode === "fixed"
                opacity: enabled ? 1 : 0.45
                text: root.path
                placeholderText: "Ruta de la imagen…"
                onEditingFinished: CenterApi.setSettingJson(root.pathKey, JSON.stringify(text.trim()))
            }

            Button {
                text: "…"
                enabled: root.mode === "fixed"
                onClicked: {
                    CenterApi.chooseFile("Seleccionar — " + root.title, "image", function(path) {
                        var picked = CenterApi.pickImage(root.pathKey, path)
                        if (picked) pathField.text = picked
                    })
                }
                contentItem: Text {
                    text: parent.text
                    color: Theme.c("text", "#f2f0ff")
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
                background: Rectangle {
                    radius: Theme.r(8)
                    color: Theme.surface("surface")
                    border.color: Theme.c("border", "#3a3358")
                    border.width: 1
                    opacity: parent.enabled ? 1 : 0.45
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 168
            radius: Theme.r(10)
            color: Theme.surface("surface")
            border.width: 1
            border.color: Theme.c("border", "#3a3358")
            clip: true

            Image {
                id: previewImage
                anchors.fill: parent
                anchors.margins: 4
                source: root.previewUrl
                // Show the full frame (letterbox), not a cropped center — GTK used contain-ish scaling.
                fillMode: Image.PreserveAspectFit
                sourceSize.width: 560
                sourceSize.height: 316
                smooth: true
                asynchronous: true
                visible: status === Image.Ready
            }

            Column {
                anchors.centerIn: parent
                spacing: 6
                visible: !previewImage.visible
                Image {
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: 40
                    height: 40
                    source: "image://themeIcon/image-x-generic-symbolic?tint=" + encodeURIComponent(Theme.c("text_muted"))
                    sourceSize.width: 40
                    sourceSize.height: 40
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: "Sin vista previa"
                    color: Theme.c("text_muted", "#a9a4d6")
                    font.pixelSize: 11
                }
            }
        }

        Text {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            text: {
                if (!root.previewName)
                    return "Sin vista previa: elige una imagen o genera el pool de fondos."
                return (root.mode === "fixed" ? "" : "Ejemplo (aleatorio): ") + root.previewName
            }
        }
    }
}
