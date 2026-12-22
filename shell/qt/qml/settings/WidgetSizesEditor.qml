import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

// Size of the bar widgets: one general slider and one per widget. A widget
// moved by hand is stored in barra.widget_scales_json and stops following the
// general one until "Nivelar todos" empties that list.
Rectangle {
    id: root
    property var definition: ({})
    property var catalog: ({ categories: [], values: {} })
    readonly property string manualKey: "barra.widget_scales_json"
    readonly property var values: catalog.values || {}
    readonly property int general: Number(values[definition.key] || definition.default || 100)
    readonly property string stored: String(values[manualKey] || "{}")
    property var manual: ({})
    readonly property int manualCount: Object.keys(manual).length
    // Set once: a new list would rebuild the sliders under the mouse.
    property var widgets: []

    function syncWidgets() {
        if (widgets.length) return
        var cats = catalog.categories || []
        for (var i = 0; i < cats.length; ++i) {
            var found = (cats[i].settings || []).filter(function (s) { return s.key === root.manualKey })
            if (found.length) widgets = found[0].choices || []
        }
    }
    function syncManual() {
        try { manual = JSON.parse(stored) || ({}) } catch (e) { manual = ({}) }
    }
    function saveManual(next) {
        manual = next
        CenterApi.setSettingJson(manualKey, JSON.stringify(next))
    }
    function setWidget(id, size) {
        if (size === (manual[id] || general)) return
        var next = Object.assign({}, manual)
        next[id] = size
        saveManual(next)
    }
    onCatalogChanged: syncWidgets()
    onStoredChanged: syncManual()
    Component.onCompleted: { syncWidgets(); syncManual() }

    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: column.implicitHeight + 20
    Layout.fillWidth: true

    component SizeRow: RowLayout {
        id: row
        property string name: ""
        property string label: ""
        property int size: 100
        property bool byHand: false
        property bool strong: false
        signal chosen(int size)
        Layout.fillWidth: true
        spacing: 8
        Text {
            Layout.fillWidth: true
            text: row.label
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: row.strong ? 13 : 12
            font.bold: row.strong
            elide: Text.ElideRight
        }
        Text {
            objectName: "widget-size-manual-" + row.name
            visible: row.byHand
            text: "a mano"
            color: Theme.c("accent", "#8b5cf6")
            font.pixelSize: 11
        }
        Slider {
            id: slider
            objectName: "widget-size-" + row.name
            Layout.preferredWidth: 180
            from: Number(root.definition.minimum)
            to: Number(root.definition.maximum)
            stepSize: Number(root.definition.step)
            snapMode: Slider.SnapAlways
            value: row.size
            palette.highlight: Theme.c("accent", "#8b5cf6")
            Accessible.name: row.label
            // Saved on release (or per key press), not on every pixel.
            onPressedChanged: if (!pressed) row.chosen(Math.round(value))
            onMoved: if (!pressed) row.chosen(Math.round(value))
        }
        Text {
            Layout.preferredWidth: 44
            horizontalAlignment: Text.AlignRight
            text: Math.round(slider.value) + " %"
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: 12
        }
    }

    ColumnLayout {
        id: column
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        spacing: 6

        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Text {
                    text: root.definition.label || ""
                    color: Theme.c("text", "#f2f0ff")
                    font.pixelSize: 13
                    font.bold: true
                    Layout.fillWidth: true
                }
                Text {
                    text: root.definition.description || ""
                    color: Theme.c("text_muted", "#a9a4d6")
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }
            ThemedButton {
                objectName: "widget-size-level"
                text: "Nivelar todos"
                enabled: root.manualCount > 0
                onClicked: root.saveManual({})
            }
        }
        SizeRow {
            name: "general"
            label: "General"
            strong: true
            size: root.general
            onChosen: size => {
                if (size !== root.general) CenterApi.setSettingJson(root.definition.key, JSON.stringify(size))
            }
        }
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 1
            color: Theme.c("border", "#3a3358")
        }
        Repeater {
            model: root.widgets
            delegate: SizeRow {
                required property var modelData
                name: modelData.value
                label: modelData.label
                byHand: root.manual[name] !== undefined
                size: byHand ? root.manual[name] : root.general
                onChosen: size => root.setWidget(name, size)
            }
        }
    }
}
