import QtQuick
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0

// Night mode switch plus what it is doing (or why it cannot).
ColumnLayout {
    id: root
    property alias definition: row.definition
    property alias value: row.value
    property var info: ({})
    spacing: 4

    function refresh() { info = JSON.parse(CenterApi.nightModeStatus() || "{}") }
    Component.onCompleted: refresh()
    Connections {
        target: CenterApi
        // Later: the host applies the change right after announcing it.
        function onSettingsJsonChanged() { Qt.callLater(root.refresh) }
    }

    SettingRow { id: row }
    Text {
        objectName: "night-mode-status"
        Layout.fillWidth: true
        visible: text.length > 0
        text: root.info.message || ""
        color: root.info.ok === false ? Theme.c("warning", "#fbbf24") : Theme.c("text_muted", "#a9a4d6")
        font.pixelSize: 12
        wrapMode: Text.WordWrap
    }
}
