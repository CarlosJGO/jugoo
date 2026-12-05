import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

Rectangle {
    id: root
    property var value: "[]"
    readonly property int maxFields: 24
    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: column.implicitHeight + 20
    Layout.fillWidth: true

    property var fields: []
    property bool _suppressReload: false

    function parseFields() {
        if (_suppressReload)
            return
        try {
            var raw = (typeof root.value === "string") ? root.value : JSON.stringify(root.value || [])
            var parsed = JSON.parse(raw || "[]")
            if (Array.isArray(parsed))
                fields = parsed.map(function (f) {
                    return { title: (f && f.title) || "Dato", value: (f && f.value) || "" }
                })
            else if (parsed && typeof parsed === "object") {
                var list = []
                for (var k in parsed)
                    list.push({ title: k, value: String(parsed[k]) })
                fields = list
            } else {
                fields = []
            }
        } catch (e) {
            fields = []
        }
    }

    function persist() {
        _suppressReload = true
        var payload = JSON.stringify(fields)
        CenterApi.setSettingJson("general.profile_fields_json", payload)
        // Keep local value in sync so a round-trip does not wipe rows.
        root.value = payload
        _suppressReload = false
    }

    onValueChanged: parseFields()
    Component.onCompleted: parseFields()

    ColumnLayout {
        id: column
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        spacing: 8

        Text {
            text: "Datos personalizados"
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: 13
            font.bold: true
        }
        Text {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            text: "Agrega datos propios (universidad, redes, etc.). Se muestran en el panel izquierdo."
        }

        Repeater {
            model: root.fields
            delegate: RowLayout {
                required property var modelData
                required property int index
                Layout.fillWidth: true
                spacing: 6

                ThemedField {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    placeholderText: "Título"
                    text: modelData.title || ""
                    onEditingFinished: {
                        var next = root.fields.slice()
                        var cur = next[index] || { title: "Dato", value: "" }
                        next[index] = { title: text.trim() || "Dato", value: cur.value || "" }
                        root.fields = next
                        root.persist()
                    }
                }
                ThemedField {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    placeholderText: "Valor"
                    text: modelData.value || ""
                    onEditingFinished: {
                        var next = root.fields.slice()
                        var cur = next[index] || { title: "Dato", value: "" }
                        next[index] = { title: cur.title || "Dato", value: text.trim() }
                        root.fields = next
                        root.persist()
                    }
                }
                Button {
                    text: "Eliminar"
                    onClicked: {
                        var next = root.fields.slice()
                        next.splice(index, 1)
                        root.fields = next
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
            text: "Agregar dato"
            enabled: root.fields.length < root.maxFields
            onClicked: {
                var next = root.fields.slice()
                next.push({ title: "Nuevo", value: "" })
                root.fields = next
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
                opacity: parent.enabled ? 1 : 0.5
            }
        }
    }
}
