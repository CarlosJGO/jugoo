import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

// Configuraciones → Atajos.
// User shortcuts open an installed app, a file (.py, .sh, binaries…) or a
// command. Jugoo stores them in $XDG_DATA_HOME and writes them to
// ~/.config/hypr/config/jugoo_atajos.lua (outside git), then reloads Hyprland.
Rectangle {
    id: root
    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: column.implicitHeight + 20
    Layout.fillWidth: true

    property var shortcuts: []
    property var activeBinds: []
    property var apps: []
    property bool showActive: false
    property string message: ""
    property bool messageOk: false

    // Editor state. editing: "" closed · "new" · <id>
    property string editing: ""
    property string kind: "app"
    property string appId: ""
    property string appName: ""
    property string command: ""

    function reload() {
        try {
            var data = JSON.parse(CenterApi.shortcutsJson() || "{}")
            shortcuts = data.shortcuts || []
            activeBinds = data.active_binds || []
        } catch (e) {
            shortcuts = []
            activeBinds = []
        }
    }
    function loadApps() {
        if (apps.length === 0) {
            try { apps = JSON.parse(CenterApi.allAppsJson() || "[]") } catch (e) { apps = [] }
        }
    }
    function filteredApps() {
        var q = appSearch.text.trim().toLowerCase()
        return apps.filter(function (a) {
            return !q || (a.name || "").toLowerCase().indexOf(q) >= 0
                      || (a.id || "").toLowerCase().indexOf(q) >= 0
        }).slice(0, 60)
    }
    function beginEdit(item) {
        message = ""
        editing = item ? item.id : "new"
        kind = item ? (item.kind || "app") : "app"
        appId = item ? (item.app_id || "") : ""
        appName = item ? (item.app_name || "") : ""
        command = item ? (item.command || "") : ""
        commandField.text = kind === "command" ? command : ""
        var mods = item ? (item.mods || []) : []
        ctrlMod.checked = mods.indexOf("CTRL") >= 0
        altMod.checked = mods.indexOf("ALT") >= 0
        shiftMod.checked = mods.indexOf("SHIFT") >= 0
        keyField.text = item ? (item.key || "") : ""
        appSearch.text = ""
        if (kind === "app")
            loadApps()
    }
    function targetSummary() {
        if (kind === "app")
            return appName || appId
        return kind === "file" ? (appName || command) : command
    }
    function save() {
        if (kind === "command") {
            command = commandField.text.trim()
            appName = command.split(" ")[0]
        }
        var mods = ["SUPER"]
        if (ctrlMod.checked) mods.push("CTRL")
        if (altMod.checked) mods.push("ALT")
        if (shiftMod.checked) mods.push("SHIFT")
        var entry = { kind: kind, app_id: appId, app_name: appName, command: command,
                      mods: mods.join(" "), key: keyField.text.trim() }
        var result = CenterApi.saveShortcut(editing === "new" ? "" : editing, JSON.stringify(entry))
        messageOk = result === "ok"
        message = messageOk ? "Atajo guardado y aplicado." : result
        if (messageOk) {
            editing = ""
            reload()
        }
    }
    function remove(item) {
        var result = CenterApi.deleteShortcut(item.id)
        messageOk = result === "ok"
        message = messageOk ? "Atajo borrado." : result
        if (editing === item.id)
            editing = ""
        reload()
    }

    Component.onCompleted: reload()

    ColumnLayout {
        id: column
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        spacing: 8

        Text {
            text: "Atajos personalizados"
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: 13
            font.bold: true
        }
        Text {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            text: "Super + tecla para abrir una app, un archivo (.py, .sh, ejecutables…) o un comando. Se aplican al instante en Hyprland."
        }
        Text {
            visible: root.shortcuts.length === 0
            text: "Todavía no has creado atajos."
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 12
        }

        Repeater {
            model: root.shortcuts
            delegate: RowLayout {
                required property var modelData
                required property int index
                objectName: "shortcut-entry-" + index
                Layout.fillWidth: true
                spacing: 8

                Rectangle {
                    Layout.preferredWidth: keysLabel.implicitWidth + 14
                    Layout.preferredHeight: 22
                    radius: Theme.r(6)
                    color: Theme.surface("surface")
                    border.color: Theme.c("border", "#3a3358")
                    Text {
                        id: keysLabel
                        anchors.centerIn: parent
                        text: modelData.keys_display || ""
                        color: Theme.c("text", "#f2f0ff")
                        font.pixelSize: 11
                        font.bold: true
                    }
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 0
                    Text {
                        Layout.fillWidth: true
                        text: modelData.app_name || modelData.target || ""
                        color: Theme.c("text", "#f2f0ff")
                        font.pixelSize: 12
                        elide: Text.ElideRight
                    }
                    Text {
                        Layout.fillWidth: true
                        text: modelData.target || ""
                        color: Theme.c("text_muted", "#a9a4d6")
                        font.pixelSize: 10
                        elide: Text.ElideMiddle
                    }
                }
                ThemedButton {
                    text: "Editar"
                    onClicked: root.beginEdit(modelData)
                }
                ThemedButton {
                    text: "Quitar"
                    onClicked: root.remove(modelData)
                }
            }
        }

        RowLayout {
            visible: root.editing === ""
            spacing: 6
            ThemedButton {
                objectName: "shortcut-add"
                text: "Añadir atajo"
                iconName: "list-add-symbolic"
                onClicked: root.beginEdit(null)
            }
        }

        // —— Editor ——
        ColumnLayout {
            visible: root.editing !== ""
            Layout.fillWidth: true
            spacing: 6

            Text {
                text: root.editing === "new" ? "Nuevo atajo" : "Editar atajo"
                color: Theme.c("text", "#f2f0ff")
                font.pixelSize: 12
                font.bold: true
            }
            RowLayout {
                spacing: 6
                Text {
                    text: "Abre:"
                    color: Theme.c("text_muted", "#a9a4d6")
                    font.pixelSize: 11
                }
                ThemedButton {
                    text: "Aplicación"
                    primary: root.kind === "app"
                    onClicked: { root.kind = "app"; root.loadApps() }
                }
                ThemedButton {
                    text: "Archivo"
                    primary: root.kind === "file"
                    onClicked: {
                        var raw = CenterApi.pickFile("Archivo para el atajo")
                        if (!raw)
                            return
                        var picked = JSON.parse(raw)
                        if (!picked.command)
                            return
                        root.kind = "file"
                        root.command = picked.command
                        root.appName = picked.name || picked.path
                        root.appId = ""
                    }
                }
                ThemedButton {
                    text: "Comando"
                    primary: root.kind === "command"
                    onClicked: { root.kind = "command"; commandField.forceActiveFocus() }
                }
            }
            Text {
                visible: root.kind !== "command" && root.targetSummary() !== ""
                Layout.fillWidth: true
                text: "→ " + root.targetSummary()
                color: Theme.c("text", "#f2f0ff")
                font.pixelSize: 11
                elide: Text.ElideMiddle
            }

            // App picker
            ColumnLayout {
                visible: root.kind === "app"
                Layout.fillWidth: true
                spacing: 4
                ThemedField {
                    id: appSearch
                    Layout.fillWidth: true
                    placeholderText: "Buscar aplicación…"
                }
                ListView {
                    Layout.fillWidth: true
                    Layout.preferredHeight: Math.min(180, contentHeight)
                    clip: true
                    model: root.editing !== "" && root.kind === "app" ? root.filteredApps() : []
                    delegate: ItemDelegate {
                        required property var modelData
                        width: ListView.view.width
                        height: 32
                        highlighted: modelData.id === root.appId
                        onClicked: { root.appId = modelData.id; root.appName = modelData.name || modelData.id }
                        background: Rectangle {
                            radius: Theme.r(8)
                            color: parent.highlighted ? Theme.c("primary", "#7c6cff")
                                 : parent.hovered ? Theme.c("surface_hover", Theme.surface("surface")) : "transparent"
                            opacity: parent.highlighted ? 0.35 : 1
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

            ThemedField {
                id: commandField
                visible: root.kind === "command"
                Layout.fillWidth: true
                placeholderText: "Comando (p. ej. kitty -e btop)"
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                Text {
                    text: "Super +"
                    color: Theme.c("text", "#f2f0ff")
                    font.pixelSize: 12
                    font.bold: true
                }
                ThemedCheckBox { id: ctrlMod; text: "Ctrl" }
                ThemedCheckBox { id: altMod; text: "Alt" }
                ThemedCheckBox { id: shiftMod; text: "Shift" }
                ThemedField {
                    id: keyField
                    objectName: "shortcut-key"
                    Layout.fillWidth: true
                    placeholderText: "Tecla (B, F5, Return…)"
                    onAccepted: root.save()
                }
            }
            RowLayout {
                spacing: 6
                ThemedButton {
                    text: "Guardar"
                    primary: true
                    onClicked: root.save()
                }
                ThemedButton {
                    text: "Cancelar"
                    onClicked: { root.editing = ""; root.message = "" }
                }
            }
        }

        Text {
            visible: root.message !== ""
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: root.message
            color: root.messageOk ? Theme.c("success", "#7ddc9b") : Theme.c("warning", "#f2c26b")
            font.pixelSize: 11
        }

        // —— Read-only: what Hyprland has bound right now ——
        ThemedButton {
            text: (root.showActive ? "Ocultar" : "Ver") + " atajos activos de Hyprland (" + root.activeBinds.length + ")"
            onClicked: root.showActive = !root.showActive
        }
        Repeater {
            model: root.showActive ? root.activeBinds : []
            delegate: RowLayout {
                required property var modelData
                Layout.fillWidth: true
                spacing: 8
                Text {
                    Layout.preferredWidth: 150
                    text: modelData.keys || ""
                    color: Theme.c("text", "#f2f0ff")
                    font.pixelSize: 11
                    elide: Text.ElideRight
                }
                Text {
                    Layout.fillWidth: true
                    text: (modelData.description || "") + (modelData.category ? "  ·  " + modelData.category : "")
                    color: Theme.c("text_muted", "#a9a4d6")
                    font.pixelSize: 11
                    elide: Text.ElideRight
                }
            }
        }
    }
}
