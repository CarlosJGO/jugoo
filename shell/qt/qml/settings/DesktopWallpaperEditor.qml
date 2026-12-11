import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0

Rectangle {
    id: root
    property string value: ""
    readonly property string path: String(value || "")
    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: content.implicitHeight + 20
    Layout.fillWidth: true

    ColumnLayout {
        id: content
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        spacing: 8
        Text {
            text: "Fondo fijo del escritorio"
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: 13
            font.bold: true
        }
        Text {
            text: "Selecciona una imagen de este equipo. Aplicar cambia el fondo de Hyprland al instante; Waywall puede cubrirlo mientras esté activo."
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }
        RowLayout {
            Layout.fillWidth: true
            TextField {
                id: pathField
                Layout.fillWidth: true
                text: root.path
                placeholderText: "Ruta de la imagen…"
                onEditingFinished: CenterApi.setSettingJson("pantalla.desktop_wallpaper_path", JSON.stringify(text.trim()))
            }
            Button {
                text: "Elegir imagen"
                onClicked: {
                    var selected = CenterApi.pickImage("pantalla.desktop_wallpaper_path", "Elegir fondo de escritorio")
                    if (selected) pathField.text = selected
                }
            }
            Button {
                text: "Aplicar"
                enabled: root.path.length > 0
                onClicked: CenterApi.applyDesktopWallpaper(root.path)
            }
        }
    }
}
