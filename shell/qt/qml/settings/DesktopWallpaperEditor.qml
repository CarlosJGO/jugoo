import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

Rectangle {
    id: root
    property string value: ""
    readonly property string path: String(value || "")
    readonly property string fieldPath: pathField.text.trim()
    readonly property string previewUrl: {
        if (!fieldPath)
            return ""
        if (fieldPath.indexOf("file:") === 0)
            return fieldPath
        return "file://" + fieldPath
    }
    // "", "ok", "error", "busy"
    property string applyState: ""
    property string statusText: ""

    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: content.implicitHeight + 20
    Layout.fillWidth: true

    function savePath() {
        if (fieldPath !== path)
            CenterApi.setSettingJson("pantalla.desktop_wallpaper_path", JSON.stringify(fieldPath))
    }

    function apply() {
        savePath()
        applyState = "busy"
        statusText = "Aplicando…"
        // Defer so the busy state paints before the (blocking) bridge call.
        applyTimer.start()
    }

    Timer {
        id: applyTimer
        interval: 16
        onTriggered: {
            var error = CenterApi.applyDesktopWallpaper(root.fieldPath)
            root.applyState = error ? "error" : "ok"
            root.statusText = error ? error : "Fondo aplicado."
        }
    }

    onPathChanged: if (!pathField.activeFocus) pathField.text = path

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
            text: "Selecciona una imagen de este equipo y pulsa Aplicar. Se usa hyprpaper (se inicia solo si hace falta) y se restaura al arrancar Jugoo."
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            Rectangle {
                Layout.preferredWidth: 128
                Layout.preferredHeight: 72
                radius: Theme.r(10)
                color: Theme.surface("surface")
                border.width: 1
                border.color: Theme.c("border", "#3a3358")
                clip: true

                Image {
                    id: preview
                    anchors.fill: parent
                    anchors.margins: 1
                    source: root.previewUrl
                    sourceSize.width: 320
                    sourceSize.height: 180
                    fillMode: Image.PreserveAspectCrop
                    smooth: true
                    asynchronous: true
                    visible: status === Image.Ready
                }
                Image {
                    anchors.centerIn: parent
                    visible: !preview.visible
                    width: 28
                    height: 28
                    sourceSize.width: 28
                    sourceSize.height: 28
                    source: "image://themeIcon/image-x-generic-symbolic?tint=" + encodeURIComponent(Theme.c("text_muted", "#a9a4d6"))
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 8

                ThemedField {
                    id: pathField
                    Layout.fillWidth: true
                    text: root.path
                    placeholderText: "Ruta de la imagen…"
                    onEditingFinished: root.savePath()
                    onAccepted: root.apply()
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    ThemedButton {
                        text: "Elegir imagen"
                        iconName: "image-x-generic-symbolic"
                        onClicked: {
                            CenterApi.chooseFile("Elegir fondo de escritorio", "image", function(path) {
                                var selected = CenterApi.pickImage("pantalla.desktop_wallpaper_path", path)
                                if (!selected) return
                                pathField.text = selected
                                root.applyState = ""
                                root.statusText = ""
                            })
                        }
                    }
                    ThemedButton {
                        text: "Aplicar"
                        primary: true
                        enabled: root.fieldPath.length > 0 && root.applyState !== "busy"
                        onClicked: root.apply()
                    }
                    Text {
                        Layout.fillWidth: true
                        visible: root.statusText.length > 0
                        text: root.statusText
                        elide: Text.ElideRight
                        font.pixelSize: 11
                        color: root.applyState === "error" ? Theme.c("error", "#f87171")
                             : root.applyState === "ok" ? Theme.c("success", "#34d399")
                             : Theme.c("text_muted", "#a9a4d6")
                    }
                }
            }
        }
    }
}
