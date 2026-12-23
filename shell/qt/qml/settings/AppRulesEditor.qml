import QtQuick
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

// Configuración → Notificaciones → Bloqueos.
// Apps silenciadas o bloqueadas desde el panel de notificaciones. Una app
// bloqueada ya no sale en el panel: solo se puede volver a permitir aquí.
ColumnLayout {
    id: root
    readonly property var rules: JSON.parse(CenterApi.appRulesJson || "{}")
    spacing: 4

    Component.onCompleted: CenterApi.refreshAppRules()

    Text {
        objectName: "app-rules-title"
        text: "Bloqueos"
        color: Theme.c("text")
        font.pixelSize: 13
        font.bold: true
        Layout.topMargin: 6
    }

    Rectangle {
        Layout.fillWidth: true
        radius: Theme.r(12)
        color: Theme.surface("surface_alt")
        border.color: Theme.c("border")
        border.width: 1
        implicitHeight: content.implicitHeight + 20

        ColumnLayout {
            id: content
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: 10
            spacing: 14

            Repeater {
                model: [
                    { rule: "muted", title: "Sin sonido", action: "Activar sonido",
                      help: "Sus notificaciones salen, pero calladas.",
                      empty: "Ninguna. Para silenciar una app, pulsa ♪ en el panel de notificaciones." },
                    { rule: "blocked", title: "Bloqueadas", action: "Permitir",
                      help: "Sus notificaciones no salen ni quedan en el historial.",
                      empty: "Ninguna. Para bloquear una app, pulsa ◉ en el panel de notificaciones." }
                ]
                delegate: ColumnLayout {
                    id: group
                    required property var modelData
                    readonly property var apps: root.rules[modelData.rule] || []
                    Layout.fillWidth: true
                    spacing: 6

                    Text {
                        text: group.modelData.title
                        color: Theme.c("text")
                        font.pixelSize: 13
                        font.bold: true
                    }
                    Text {
                        objectName: "app-rules-help-" + group.modelData.rule
                        text: group.apps.length ? group.modelData.help : group.modelData.empty
                        color: Theme.c("text_muted")
                        font.pixelSize: 11
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }
                    Repeater {
                        model: group.apps
                        delegate: RowLayout {
                            id: entry
                            required property var modelData
                            objectName: "app-rule-" + group.modelData.rule + "-" + modelData.key
                            Layout.fillWidth: true
                            spacing: 8

                            Image {
                                Layout.preferredWidth: 22
                                Layout.preferredHeight: 22
                                sourceSize.width: 22
                                sourceSize.height: 22
                                source: entry.modelData.icon.indexOf("/") === 0
                                        ? "file://" + entry.modelData.icon
                                        : "image://themeIcon/" + encodeURIComponent(entry.modelData.icon)
                                fillMode: Image.PreserveAspectFit
                            }
                            Text {
                                Layout.fillWidth: true
                                text: entry.modelData.name
                                color: Theme.c("text")
                                font.pixelSize: 12
                                elide: Text.ElideRight
                            }
                            ThemedButton {
                                objectName: "app-rule-remove"
                                text: group.modelData.action
                                Accessible.name: text + ": " + entry.modelData.name
                                // The request is a toggle: a second click would set the rule again.
                                onClicked: {
                                    enabled = false
                                    if (group.modelData.rule === "muted")
                                        CenterApi.notificationsToggleAppMute(entry.modelData.key)
                                    else
                                        CenterApi.notificationsToggleAppBlocked(entry.modelData.key)
                                    CenterApi.refreshAppRules()
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
