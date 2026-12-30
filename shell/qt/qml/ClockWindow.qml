import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import "components"
import "network"

// Calendar of the clock, with the tasks of the chosen day (QtClockPopup).
BarPopup {
    id: win
    panelView: "clock"
    title: "Jugoo Qt Calendar"
    property var expanded: ({})
    onOpened: expanded = ({})

    RowLayout {
        Layout.fillWidth: true
        NetworkButton { objectName: "clock-previous"; text: "‹"; implicitWidth: 32; implicitHeight: 28; Accessible.name: "Mes anterior"; onClicked: win.act("month", {forward: false}) }
        Label { objectName: "clock-heading"; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: win.state.heading || ""; color: Theme.c("text"); font.pixelSize: 13; font.bold: true }
        NetworkButton { objectName: "clock-next"; text: "›"; implicitWidth: 32; implicitHeight: 28; Accessible.name: "Mes siguiente"; onClicked: win.act("month", {forward: true}) }
    }
    GridLayout {
        id: month
        Layout.fillWidth: true
        columns: 7
        rowSpacing: 2; columnSpacing: 2
        Repeater {
            model: ["Lu", "Ma", "Mi", "Ju", "Vi", "Sa", "Do"]
            Label { required property string modelData; Layout.fillWidth: true; Layout.preferredWidth: 1; horizontalAlignment: Text.AlignHCenter; text: modelData; color: Theme.c("text_muted"); font.pixelSize: 10; font.bold: true }
        }
        Repeater {
            model: win.state.days || []
            delegate: AbstractButton {
                id: day
                required property var modelData
                objectName: "clock-day-" + modelData.date
                Layout.fillWidth: true; Layout.preferredWidth: 1
                implicitHeight: 32
                hoverEnabled: true
                Accessible.name: modelData.date + (modelData.mark ? ", con tareas" : "")
                onClicked: win.act("day", {date: modelData.date})
                background: Rectangle {
                    radius: Theme.r(8)
                    color: day.modelData.selected ? Qt.alpha(Theme.c("accent"), 0.3) : day.hovered || day.visualFocus ? Theme.surface("surface_hover") : "transparent"
                }
                contentItem: Item {
                    Label { anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 6 } text: day.modelData.day; opacity: day.modelData.in_month ? 1 : 0.45; color: Theme.c(day.modelData.in_month ? "text" : "text_muted"); font.pixelSize: 11; font.weight: Font.DemiBold }
                    Rectangle { anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 4 } width: 4; height: 4; radius: 2; visible: !!day.modelData.mark; color: Theme.c(day.modelData.mark === "overdue" ? "error" : "accent") }
                }
            }
        }
    }
    RowLayout {
        Layout.fillWidth: true
        Label { objectName: "clock-tasks-heading"; Layout.fillWidth: true; text: win.state.tasks_heading || ""; elide: Text.ElideRight; color: Theme.c("text"); font.pixelSize: 13; font.bold: true }
        NetworkButton { objectName: "clock-all"; text: "Ver todas"; implicitHeight: 28; onClicked: win.act("all") }
    }
    Label { objectName: "clock-empty"; visible: !(win.state.tasks || []).length; text: win.state.empty || ""; color: Theme.c("text_muted"); font.pixelSize: 12 }
    Flickable {
        id: list
        Layout.fillWidth: true
        Layout.preferredHeight: Math.min(220, rows.implicitHeight)
        visible: (win.state.tasks || []).length > 0
        contentHeight: rows.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { policy: list.contentHeight > list.height ? ScrollBar.AsNeeded : ScrollBar.AlwaysOff }
        ColumnLayout {
            id: rows
            width: list.width
            spacing: 4
            Repeater {
                model: win.state.tasks || []
                delegate: Rectangle {
                    id: row
                    required property var modelData
                    readonly property bool open: !!win.expanded[modelData.id]
                    objectName: "clock-task-" + modelData.id
                    Layout.fillWidth: true
                    implicitHeight: body.implicitHeight + 10
                    radius: Theme.r(9)
                    color: Theme.surface("surface")
                    ColumnLayout {
                        id: body
                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 5 }
                        spacing: 2
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 4
                            ThemedCheckBox { objectName: "clock-check"; checked: row.modelData.done; enabled: row.modelData.can_toggle; focusPolicy: Qt.NoFocus; Accessible.name: row.modelData.title; onClicked: win.act("toggle", {id: row.modelData.id}) }
                            Label {
                                Layout.fillWidth: true
                                text: row.modelData.title; textFormat: Text.PlainText; elide: Text.ElideRight
                                font.pixelSize: 13; font.strikeout: row.modelData.done
                                color: Theme.c(row.modelData.done ? "text_muted" : row.modelData.status === "overdue" ? "error" : row.modelData.status === "missed" ? "warning" : "text")
                            }
                            Image { visible: !!row.modelData.notes; source: "image://themeIcon/" + (row.open ? "pan-down-symbolic" : "pan-end-symbolic") + "?tint=" + encodeURIComponent(Theme.c("text_muted")); sourceSize.width: 16; sourceSize.height: 16 }
                            TapHandler {
                                enabled: !!row.modelData.notes
                                onTapped: win.expanded = Object.assign({}, win.expanded, {[row.modelData.id]: !row.open})
                            }
                        }
                        Label { objectName: "clock-notes"; Layout.fillWidth: true; visible: row.open; text: row.modelData.notes; textFormat: Text.PlainText; wrapMode: Text.Wrap; color: Theme.c("text_muted"); font.pixelSize: 11 }
                    }
                }
            }
        }
    }
}
