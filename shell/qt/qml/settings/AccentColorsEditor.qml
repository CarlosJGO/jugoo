import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

Rectangle {
    id: root
    property var value: "{}"
    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: column.implicitHeight + 20
    Layout.fillWidth: true

    readonly property var defaults: ({
        "special": "#D946EF",
        "minimizados": "#F5C76B",
        "gaming": "#5CE6A8"
    })

    property var rows: []
    property bool _suppressReload: false

    function parseRows() {
        if (_suppressReload)
            return
        var overrides = {}
        try {
            var raw = (typeof root.value === "string") ? root.value : JSON.stringify(root.value || {})
            var parsed = JSON.parse(raw || "{}")
            if (parsed && typeof parsed === "object" && !Array.isArray(parsed))
                overrides = parsed
        } catch (e) {
            overrides = {}
        }
        var keys = {}
        var k
        for (k in root.defaults)
            keys[k] = true
        for (k in overrides)
            keys[k] = true
        var list = []
        for (k in keys) {
            var hex = overrides[k] || root.defaults[k] || "#7C8CFF"
            list.push({ key: k, color: String(hex) })
        }
        list.sort(function (a, b) { return a.key.localeCompare(b.key) })
        rows = list
    }

    function persistFromRows() {
        var obj = {}
        for (var i = 0; i < rows.length; ++i)
            obj[rows[i].key] = rows[i].color
        _suppressReload = true
        var payload = JSON.stringify(obj)
        CenterApi.setSettingJson("widgets.workspace_accent_colors_json", payload)
        root.value = payload
        _suppressReload = false
    }

    onValueChanged: parseRows()
    Component.onCompleted: parseRows()

    ColumnLayout {
        id: column
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        spacing: 8

        Text {
            text: "Colores de workspaces"
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: 13
            font.bold: true
        }
        Text {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            text: "Workspaces especiales o con nombre (special, gaming…). Edita el hex y se aplica al momento."
        }

        Repeater {
            model: root.rows
            delegate: RowLayout {
                required property var modelData
                required property int index
                Layout.fillWidth: true
                spacing: 8

                Rectangle {
                    width: 18
                    height: 18
                    radius: Theme.r(4)
                    color: modelData.color || "#888888"
                    border.width: 1
                    border.color: Theme.c("border", "#3a3358")
                }
                Text {
                    Layout.fillWidth: true
                    text: modelData.key
                    color: Theme.c("text", "#f2f0ff")
                    font.pixelSize: 12
                    elide: Text.ElideRight
                }
                ThemedField {
                    Layout.preferredWidth: 100
                    placeholderText: "#RRGGBB"
                    text: modelData.color || ""
                    onEditingFinished: {
                        var next = root.rows.slice()
                        var cur = Object.assign({}, next[index])
                        var t = text.trim()
                        if (t && t.charAt(0) !== "#")
                            t = "#" + t
                        cur.color = t || cur.color
                        next[index] = cur
                        root.rows = next
                        root.persistFromRows()
                    }
                }
            }
        }
    }
}
