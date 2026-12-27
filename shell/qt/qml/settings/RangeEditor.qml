import QtQuick
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

// A range: from … to …. Each end is its own setting (<key> and <key>_max) and
// pushes the other one, so it is never upside down.
Rectangle {
    id: root
    property var definition: ({})
    property var values: ({})
    property string name: "range"
    readonly property string lowKey: definition.key || ""
    readonly property string highKey: lowKey + "_max"
    readonly property int low: Number(values[lowKey] || 1)
    readonly property int high: Math.max(low, Number(values[highKey] || 1))

    function save(from, to) {
        var changes = [[lowKey, from], [highKey, to]]
        if (to > high) changes.reverse()    // the end in front moves first
        var stored = values
        changes.forEach(function (change) {
            if (stored[change[0]] !== change[1])
                CenterApi.setSettingJson(change[0], JSON.stringify(change[1]))
        })
    }

    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: row.implicitHeight + 20
    Layout.fillWidth: true

    component Word: Text {
        color: Theme.c("text_muted", "#a9a4d6")
        font.pixelSize: 12
    }
    component End: ThemedSpinBox {
        from: Number(root.definition.minimum || 1)
        to: Number(root.definition.maximum || 240)
        Layout.preferredWidth: 96
    }

    RowLayout {
        id: row
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        spacing: 8

        ColumnLayout {
            Layout.fillWidth: true
            Layout.rightMargin: 4
            spacing: 2
            Text {
                text: root.definition.label || ""
                color: Theme.c("text", "#f2f0ff")
                font.pixelSize: 13
                font.bold: true
                wrapMode: Text.WordWrap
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
        Word { text: "De" }
        End {
            objectName: root.name + "-from"
            value: root.low
            Accessible.name: (root.definition.label || "") + ", mínimo"
            onValueModified: root.save(value, Math.max(value, root.high))
        }
        Word { text: "a" }
        End {
            objectName: root.name + "-to"
            value: root.high
            Accessible.name: (root.definition.label || "") + ", máximo"
            onValueModified: root.save(Math.min(value, root.low), value)
        }
        Word { text: root.definition.unit || "" }
    }
}
