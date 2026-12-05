import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

// Human editor for JSON list settings (task categories / priorities).
Rectangle {
    id: root
    property string settingKey: ""
    property string title: ""
    property string description: ""
    property var value: "[]"
    property string mode: "category" // category | priority
    property int maxItems: 24

    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: column.implicitHeight + 20
    Layout.fillWidth: true

    property var items: []
    property bool _suppressReload: false

    function parseItems() {
        if (_suppressReload)
            return
        try {
            var raw = (typeof root.value === "string") ? root.value : JSON.stringify(root.value || [])
            var parsed = JSON.parse(raw || "[]")
            if (!Array.isArray(parsed)) {
                items = []
                return
            }
            items = parsed.map(function (entry, i) {
                if (root.mode === "priority")
                    return {
                        id: (entry && entry.id) || ("p" + i),
                        label: (entry && entry.label) || "Prioridad",
                        weight: (entry && entry.weight != null) ? Number(entry.weight) : 0
                    }
                return {
                    id: (entry && entry.id) || ("c" + i),
                    label: (entry && entry.label) || "Categoría",
                    color: (entry && entry.color) || ""
                }
            })
        } catch (e) {
            items = []
        }
    }

    function persist() {
        _suppressReload = true
        var payload = JSON.stringify(items)
        CenterApi.setSettingJson(root.settingKey, payload)
        root.value = payload
        _suppressReload = false
    }

    function moveItem(index, delta) {
        var next = items.slice()
        var j = index + delta
        if (j < 0 || j >= next.length)
            return
        var tmp = next[index]
        next[index] = next[j]
        next[j] = tmp
        items = next
        persist()
    }

    onValueChanged: parseItems()
    Component.onCompleted: parseItems()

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
            wrapMode: Text.WordWrap
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            text: root.description
        }

        Repeater {
            model: root.items
            delegate: RowLayout {
                required property var modelData
                required property int index
                Layout.fillWidth: true
                spacing: 6

                ThemedField {
                    Layout.fillWidth: true
                    placeholderText: "Nombre"
                    text: modelData.label || ""
                    onEditingFinished: {
                        var next = root.items.slice()
                        var cur = Object.assign({}, next[index])
                        cur.label = text.trim() || (root.mode === "priority" ? "Prioridad" : "Categoría")
                        next[index] = cur
                        root.items = next
                        root.persist()
                    }
                }

                ThemedField {
                    visible: root.mode === "category"
                    Layout.preferredWidth: 96
                    placeholderText: "#RRGGBB"
                    text: modelData.color || ""
                    onEditingFinished: {
                        var next = root.items.slice()
                        var cur = Object.assign({}, next[index])
                        cur.color = text.trim()
                        next[index] = cur
                        root.items = next
                        root.persist()
                    }
                }

                ThemedField {
                    visible: root.mode === "priority"
                    Layout.preferredWidth: 64
                    placeholderText: "Peso"
                    text: String(modelData.weight != null ? modelData.weight : 0)
                    onEditingFinished: {
                        var next = root.items.slice()
                        var cur = Object.assign({}, next[index])
                        var n = parseInt(text, 10)
                        cur.weight = isNaN(n) ? 0 : Math.max(0, Math.min(99, n))
                        next[index] = cur
                        root.items = next
                        root.persist()
                    }
                }

                Button {
                    text: "↑"
                    enabled: index > 0
                    onClicked: root.moveItem(index, -1)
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
                    }
                }
                Button {
                    text: "↓"
                    enabled: index < root.items.length - 1
                    onClicked: root.moveItem(index, 1)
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
                    }
                }
                Button {
                    text: "Eliminar"
                    onClicked: {
                        var next = root.items.slice()
                        next.splice(index, 1)
                        root.items = next
                        root.persist()
                    }
                    contentItem: Text {
                        text: parent.text
                        color: Theme.c("text", "#f2f0ff")
                        font.pixelSize: 11
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                    background: Rectangle {
                        radius: Theme.r(8)
                        color: Theme.surface("surface")
                        border.color: Theme.c("border", "#3a3358")
                        border.width: 1
                    }
                }
            }
        }

        Button {
            text: root.mode === "priority" ? "Agregar prioridad" : "Agregar categoría"
            enabled: root.items.length < root.maxItems
            onClicked: {
                var next = root.items.slice()
                var id = "item_" + Date.now().toString(36)
                if (root.mode === "priority")
                    next.push({ id: id, label: "Nueva", weight: 0 })
                else
                    next.push({ id: id, label: "Nueva", color: "#7C8CFF" })
                root.items = next
                root.persist()
            }
            contentItem: Text {
                text: parent.text
                color: parent.enabled ? Theme.c("text", "#f2f0ff") : Theme.c("text_muted", "#a9a4d6")
                font.pixelSize: 12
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
