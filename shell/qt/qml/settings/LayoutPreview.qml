import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0

Rectangle {
    id: root
    property var value: "[]"
    property var slots: []

    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: column.implicitHeight + 20
    Layout.fillWidth: true

    readonly property var regions: [
        { id: "left", label: "Izquierda" },
        { id: "center", label: "Centro" },
        { id: "right", label: "Derecha" }
    ]

    function parseSlots() {
        try {
            var raw = (typeof root.value === "string") ? root.value : JSON.stringify(root.value || [])
            var parsed = JSON.parse(raw || "[]")
            if (!Array.isArray(parsed) || parsed.length === 0) {
                slots = defaultSlots()
                return
            }
            slots = parsed
        } catch (e) {
            slots = defaultSlots()
        }
    }

    function defaultSlots() {
        return [
            { id: "active_window", region: "left", order: 0, visible: true },
            { id: "pinned_apps", region: "left", order: 1, visible: true },
            { id: "keyboard_cat", region: "left", order: 2, visible: true },
            { id: "workspaces", region: "center", order: 0, visible: true },
            { id: "tray", region: "right", order: 0, visible: true },
            { id: "notifications", region: "right", order: 1, visible: true },
            { id: "ethernet", region: "right", order: 2, visible: true },
            { id: "stats", region: "right", order: 3, visible: true },
            { id: "tasks", region: "right", order: 4, visible: true },
            { id: "clock", region: "right", order: 5, visible: true },
            { id: "settings", region: "right", order: 6, visible: true },
            { id: "power", region: "right", order: 7, visible: true }
        ]
    }

    function slotsFor(region) {
        return slots.filter(function (s) { return s.region === region && s.visible !== false })
            .sort(function (a, b) { return (a.order || 0) - (b.order || 0) })
    }

    function toggleVisible(slotId) {
        var next = slots.map(function (s) {
            if (s.id !== slotId)
                return s
            var copy = Object.assign({}, s)
            copy.visible = !(s.visible !== false)
            return copy
        })
        slots = next
        CenterApi.setSettingJson("layout.modules_json", JSON.stringify(next))
    }

    onValueChanged: parseSlots()
    Component.onCompleted: parseSlots()

    ColumnLayout {
        id: column
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        spacing: 8

        Text {
            text: "Layout de la barra"
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: 13
            font.bold: true
        }
        Text {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            text: "Pulsa un módulo para mostrarlo u ocultarlo. El cambio se guarda en vivo (puede requerir recargar Jugoo)."
        }

        Repeater {
            model: root.regions
            delegate: ColumnLayout {
                required property var modelData
                Layout.fillWidth: true
                spacing: 4

                Text {
                    text: modelData.label
                    color: Theme.c("text_muted", "#a9a4d6")
                    font.pixelSize: 11
                    font.bold: true
                }

                Flow {
                    Layout.fillWidth: true
                    spacing: 6

                    Repeater {
                        model: root.slots.filter(function (s) { return s.region === modelData.id })
                            .sort(function (a, b) { return (a.order || 0) - (b.order || 0) })
                        delegate: Rectangle {
                            required property var modelData
                            property bool on: modelData.visible !== false
                            width: chipLabel.implicitWidth + 16
                            height: 28
                            radius: Theme.r(8)
                            color: on ? Qt.alpha(Theme.c("accent"), 0.28) : Theme.surface("surface")
                            border.width: 1
                            border.color: on ? Theme.c("accent", "#8b5cf6") : Theme.c("border", "#3a3358")
                            opacity: on ? 1 : 0.55

                            Text {
                                id: chipLabel
                                anchors.centerIn: parent
                                text: modelData.id
                                color: Theme.c("text", "#f2f0ff")
                                font.pixelSize: 11
                            }
                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.toggleVisible(modelData.id)
                            }
                        }
                    }
                }
            }
        }
    }
}
