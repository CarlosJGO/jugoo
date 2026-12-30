import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import "components"

// What the RAM is spent on (StatsController).
BarPopup {
    id: win
    panelView: "memory"
    title: "Jugoo Qt Memory"

    Label { text: "RAM"; color: Theme.c("text"); font.pixelSize: 13; font.bold: true }
    Repeater {
        model: win.state.rows || []
        delegate: RowLayout {
            required property var modelData
            Layout.fillWidth: true
            Label { text: modelData.label; color: Theme.c("text_muted"); font.pixelSize: 12 }
            Label { objectName: "memory-" + modelData.label; Layout.fillWidth: true; horizontalAlignment: Text.AlignRight; text: modelData.value; color: Theme.c("text"); font.pixelSize: 12 }
        }
    }
}
