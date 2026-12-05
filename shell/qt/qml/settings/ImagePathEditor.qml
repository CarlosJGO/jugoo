import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0

Rectangle {
    id: root
    property var definition: ({})
    property var value: ""

    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: column.implicitHeight + 20
    Layout.fillWidth: true

    readonly property string path: String(value || "")
    readonly property string previewUrl: {
        if (!path)
            return ""
        if (path.indexOf("file:") === 0)
            return path
        return "file://" + path
    }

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
            visible: !!(definition.description)
            text: definition.description || ""
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            Rectangle {
                width: definition.key === "general.avatar_path" ? 72 : 72
                height: 72
                radius: definition.key === "general.avatar_path" ? 36 : 14
                color: Theme.surface("surface")
                border.width: 1
                border.color: Theme.c("border", "#3a3358")
                clip: true

                Image {
                    id: preview
                    anchors.fill: parent
                    source: root.previewUrl
                    sourceSize.width: 256
                    sourceSize.height: 256
                    fillMode: Image.PreserveAspectCrop
                    smooth: true
                    mipmap: true
                    asynchronous: true
                    visible: status === Image.Ready
                }
                Image {
                    anchors.centerIn: parent
                    width: 32
                    height: 32
                    visible: !preview.visible
                    source: definition.key === "general.machine_image_path"
                            ? "image://themeIcon/computer-symbolic?tint=" + encodeURIComponent(Theme.c("text_muted"))
                            : "image://themeIcon/avatar-default-symbolic?tint=" + encodeURIComponent(Theme.c("text_muted"))
                    sourceSize.width: 32
                    sourceSize.height: 32
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                Text {
                    Layout.fillWidth: true
                    text: root.path || "Sin imagen instalada"
                    color: Theme.c("text_muted", "#a9a4d6")
                    font.pixelSize: 11
                    elide: Text.ElideMiddle
                }
                Button {
                    text: "Elegir imagen…"
                    onClicked: CenterApi.pickImage(definition.key, definition.label || "Seleccionar imagen")
                    contentItem: Text {
                        text: parent.text
                        color: Theme.c("text", "#f2f0ff")
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                    background: Rectangle {
                        radius: Theme.r(8)
                        color: Theme.surface("surface")
                        border.color: Theme.c("accent", "#8b5cf6")
                        border.width: 1
                    }
                }
            }
        }
    }
}
