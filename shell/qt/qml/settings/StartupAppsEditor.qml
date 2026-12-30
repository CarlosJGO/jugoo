import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

// Configuraciones → General → Aplicaciones de inicio.
// Each entry is an installed app ({type:"app", id}) or a command/file
// ({type:"command", command}); Jugoo launches the enabled ones once per session.
Rectangle {
    id: root
    property var value: "[]"
    readonly property string settingKey: "general.aplicaciones_inicio_json"
    readonly property int maxEntries: 32
    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: column.implicitHeight + 20
    Layout.fillWidth: true

    property var entries: []
    property var apps: []
    property string adding: ""  // "" | "app" | "command"
    property bool _suppressReload: false

    function parseEntries() {
        if (_suppressReload)
            return
        try {
            var raw = (typeof root.value === "string") ? root.value : JSON.stringify(root.value || [])
            var parsed = JSON.parse(raw || "[]")
            entries = Array.isArray(parsed) ? parsed.filter(function (e) { return e && typeof e === "object" }) : []
        } catch (e) {
            entries = []
        }
    }
    function persist(next) {
        _suppressReload = true
        entries = next
        var payload = JSON.stringify(next)
        CenterApi.setSettingJson(root.settingKey, payload)
        root.value = payload
        _suppressReload = false
    }
    function add(entry) {
        if (entries.length >= maxEntries)
            return
        var next = entries.slice()
        next.push(entry)
        persist(next)
        adding = ""
    }
    function hasApp(id) {
        return entries.some(function (e) { return e.type === "app" && e.id === id })
    }
    function filteredApps() {
        var q = appSearch.text.trim().toLowerCase()
        return apps.filter(function (a) {
            return !root.hasApp(a.id) && (!q || (a.name || "").toLowerCase().indexOf(q) >= 0
                                          || (a.id || "").toLowerCase().indexOf(q) >= 0)
        }).slice(0, 60)
    }

    onValueChanged: parseEntries()
    Component.onCompleted: parseEntries()

    ColumnLayout {
        id: column
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        spacing: 8

        Text {
            text: "Aplicaciones de inicio"
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: 13
            font.bold: true
        }
        Text {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            text: "Se abren una vez al iniciar sesión (reiniciar Jugoo no las repite). Puedes añadir apps instaladas, archivos (.py, .sh, ejecutables…) o comandos."
        }
        Text {
            visible: root.entries.length === 0
            text: "No hay aplicaciones de inicio."
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 12
        }

        Repeater {
            model: root.entries
            delegate: RowLayout {
                required property var modelData
                required property int index
                objectName: "startup-entry-" + index
                Layout.fillWidth: true
                spacing: 8

                Image {
                    Layout.preferredWidth: 22
                    Layout.preferredHeight: 22
                    sourceSize.width: 22
                    sourceSize.height: 22
                    source: "image://themeIcon/" + encodeURIComponent(
                                modelData.type === "app" ? (modelData.icon || "application-x-executable")
                                                         : "utilities-terminal-symbolic")
                            + "?tint=" + encodeURIComponent(Theme.c("text", "#f2f0ff"))
                    fillMode: Image.PreserveAspectFit
                    opacity: modelData.enabled === false ? 0.45 : 1
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 0
                    Text {
                        Layout.fillWidth: true
                        text: modelData.name || modelData.id || modelData.command || ""
                        color: Theme.c("text", "#f2f0ff")
                        font.pixelSize: 12
                        elide: Text.ElideRight
                        opacity: modelData.enabled === false ? 0.55 : 1
                    }
                    Text {
                        Layout.fillWidth: true
                        text: modelData.type === "app" ? (modelData.id || "") : (modelData.command || "")
                        color: Theme.c("text_muted", "#a9a4d6")
                        font.pixelSize: 10
                        elide: Text.ElideMiddle
                    }
                }
                Switch {
                    checked: modelData.enabled !== false
                    Accessible.name: "Activar " + (modelData.name || "")
                    onToggled: {
                        var next = root.entries.slice()
                        next[index] = Object.assign({}, next[index], { enabled: checked })
                        root.persist(next)
                    }
                }
                ThemedButton {
                    text: "Quitar"
                    onClicked: {
                        var next = root.entries.slice()
                        next.splice(index, 1)
                        root.persist(next)
                    }
                }
            }
        }

        RowLayout {
            spacing: 6
            ThemedButton {
                text: "Añadir aplicación"
                iconName: "list-add-symbolic"
                enabled: root.entries.length < root.maxEntries
                onClicked: {
                    try { root.apps = JSON.parse(CenterApi.allAppsJson() || "[]") } catch (e) { root.apps = [] }
                    appSearch.text = ""
                    root.adding = root.adding === "app" ? "" : "app"
                }
            }
            ThemedButton {
                text: "Añadir archivo"
                enabled: root.entries.length < root.maxEntries
                onClicked: {
                    CenterApi.chooseFile("Archivo para abrir al iniciar sesión", "", function(path) {
                        var picked = JSON.parse(CenterApi.pickFile(path) || "{}")
                        if (picked.command)
                            root.add({ type: "command", command: picked.command, name: picked.name || picked.path, enabled: true })
                    })
                }
            }
            ThemedButton {
                text: "Añadir comando"
                enabled: root.entries.length < root.maxEntries
                onClicked: {
                    commandField.text = ""
                    root.adding = root.adding === "command" ? "" : "command"
                    if (root.adding)
                        commandField.forceActiveFocus()
                }
            }
        }

        // —— Picker: installed apps ——
        ColumnLayout {
            visible: root.adding === "app"
            Layout.fillWidth: true
            spacing: 4
            ThemedField {
                id: appSearch
                Layout.fillWidth: true
                placeholderText: "Buscar aplicación…"
            }
            ListView {
                Layout.fillWidth: true
                Layout.preferredHeight: Math.min(220, contentHeight)
                clip: true
                model: root.adding === "app" ? root.filteredApps() : []
                delegate: ItemDelegate {
                    required property var modelData
                    width: ListView.view.width
                    height: 34
                    onClicked: root.add({ type: "app", id: modelData.id, name: modelData.name, icon: modelData.icon, enabled: true })
                    background: Rectangle {
                        radius: Theme.r(8)
                        color: parent.hovered ? Theme.c("surface_hover", Theme.surface("surface")) : "transparent"
                    }
                    contentItem: Row {
                        spacing: 8
                        Image {
                            anchors.verticalCenter: parent.verticalCenter
                            width: 20; height: 20
                            sourceSize.width: 20; sourceSize.height: 20
                            source: "image://themeIcon/" + encodeURIComponent(modelData.icon || "application-x-executable")
                            fillMode: Image.PreserveAspectFit
                        }
                        Text {
                            anchors.verticalCenter: parent.verticalCenter
                            text: modelData.name || modelData.id
                            color: Theme.c("text", "#f2f0ff")
                            font.pixelSize: 12
                        }
                    }
                }
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            }
        }

        // —— Picker: free command ——
        RowLayout {
            visible: root.adding === "command"
            Layout.fillWidth: true
            spacing: 6
            ThemedField {
                id: commandField
                Layout.fillWidth: true
                placeholderText: "Comando (p. ej. kitty -e btop)"
                onAccepted: addCommand.clicked()
            }
            ThemedButton {
                id: addCommand
                text: "Añadir"
                primary: true
                enabled: commandField.text.trim().length > 0
                onClicked: {
                    var command = commandField.text.trim()
                    if (command)
                        root.add({ type: "command", command: command, name: command.split(" ")[0], enabled: true })
                }
            }
        }
    }
}
