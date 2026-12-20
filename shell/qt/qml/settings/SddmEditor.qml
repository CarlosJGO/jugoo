import QtQuick
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

// SDDM switch, its state, and the explicit Apply / Restore buttons.
ColumnLayout {
    id: root
    property alias definition: row.definition
    property alias value: row.value
    property var info: ({})
    spacing: 6

    function run(kind) { info = JSON.parse(CenterApi.sddmAction(kind) || "{}") }
    Component.onCompleted: run("status")
    Connections {
        target: CenterApi
        function onSddmChanged(json) { root.info = JSON.parse(json || "{}") }
    }

    SettingRow { id: row }
    Text {
        objectName: "sddm-status"
        Layout.fillWidth: true
        visible: text.length > 0
        text: root.info.message || ""
        color: root.info.ok === false ? Theme.c("warning", "#fbbf24") : Theme.c("text_muted", "#a9a4d6")
        font.pixelSize: 12
        wrapMode: Text.WordWrap
    }
    RowLayout {
        spacing: 8
        ThemedButton {
            objectName: "sddm-apply"
            text: "Aplicar"
            primary: true
            enabled: !!root.info.available && !root.info.busy && !!root.value
            onClicked: root.run("apply")
        }
        ThemedButton {
            objectName: "sddm-restore"
            text: "Restaurar"
            enabled: !!root.info.managed && !root.info.busy
            onClicked: root.run("restore")
        }
    }
}
