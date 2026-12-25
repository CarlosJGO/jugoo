import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Jugoo.Center 1.0
import theme 1.0
import "components"
import "network"

// Weather dropdown: now, the next hours and the next days (ServicioClima).
AnchoredPanelWindow {
    id: win
    panelView: "weather"
    panelPlacement: placement
    panelItem: panel
    objectName: "jugoo-qt-weather"
    title: "Jugoo Qt Weather Panel"
    color: "transparent"
    visible: false
    width: placement.popup_width || 380
    height: sizing.height
    minimumWidth: width
    maximumWidth: width
    minimumHeight: 100
    maximumHeight: sizing.maximumHeight
    PanelSizing {
        id: sizing
        objectName: "panel-sizing"
        window: win
        view: "weather"
        naturalHeight: outer.implicitHeight + 32
        maximumHeight: placement.popup_max_height || placement.popup_height || 600
    }
    property var placement: ({})
    property var state: ({})
    readonly property var now: state.actual || ({})
    property string feedback: ""

    function icon(name, ink) {
        return name ? "image://themeIcon/" + name + "?tint=" + encodeURIComponent(ink || Theme.c("primary")) : ""
    }
    function reload() { state = JSON.parse(CenterApi.weatherJson || "{}") }
    function present() {
        fade.stop()
        panel.opacity = 1
        feedback = ""
        placement = JSON.parse(CenterApi.weatherAnchorJson || "{}")
        reload()
        emerge()
        visible = true
        raise()
        requestActivate()
        Qt.callLater(function() { panel.forceActiveFocus() })
    }
    function dismiss() {
        if (CenterApi.animateClose && CenterApi.view === "weather" && visible && submerge()) return
        if (CenterApi.animateClose && CenterApi.view === "weather") { panel.opacity = 0; fade.restart() }
        else { fade.stop(); visible = false }
    }
    onClosing: function(close) { close.accepted = false; CenterApi.requestHide() }
    Timer { id: fade; interval: Theme.animMs; onTriggered: win.visible = false }
    Connections {
        target: CenterApi
        function onWeatherJsonChanged() { win.reload() }
        function onWeatherAnchorJsonChanged() { win.placement = JSON.parse(CenterApi.weatherAnchorJson || "{}") }
        function onVisibleChanged() { if (CenterApi.visible && CenterApi.view === "weather") win.present(); else win.dismiss() }
        function onViewChanged() { if (CenterApi.visible && CenterApi.view === "weather") win.present(); else win.dismiss() }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
    }
    Component.onCompleted: { Theme.applyJson(CenterApi.themeJson); reload() }

    ThemeSurface {
        id: panel
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: win.height
        sceneHeight: sizing.maximumHeight
        clip: true
        radius: Theme.r(16)
        focus: true
        Keys.onEscapePressed: CenterApi.requestHide()
        Behavior on opacity { NumberAnimation { duration: Theme.animMs } }
        ColumnLayout {
            id: outer
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 16 }
            height: sizing.targetHeight - 32
            spacing: 12
            RowLayout {
                Layout.fillWidth: true
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 0
                    Label { objectName: "weather-place"; Layout.fillWidth: true; text: win.state.lugar || "Clima"; textFormat: Text.PlainText; elide: Text.ElideRight; font.pixelSize: 22; font.bold: true; color: Theme.c("text") }
                    Label {
                        Layout.fillWidth: true
                        visible: !!text
                        text: [win.state.origen === "auto" ? "Ubicación automática" : (win.state.detalle || ""),
                               win.state.actualizado ? "actualizado " + win.state.actualizado : ""].filter(function(p) { return !!p }).join(" · ")
                        textFormat: Text.PlainText; elide: Text.ElideRight; color: Theme.c("text_muted"); font.pixelSize: 11
                    }
                }
                NetworkButton { text: "✕"; implicitWidth: 32; Accessible.name: "Cerrar clima"; onClicked: CenterApi.requestHide() }
            }
            Label {
                objectName: "weather-warning"
                Layout.fillWidth: true
                visible: !!text
                text: win.state.hay_datos ? (win.state.viejo && win.state.error ? win.state.error : "") : (win.state.mensaje || "")
                textFormat: Text.PlainText; wrapMode: Text.Wrap
                color: win.state.hay_datos ? Theme.c("warning") : Theme.c("text_muted"); font.pixelSize: 12
                Accessible.role: Accessible.AlertMessage
            }
            // Now.
            RowLayout {
                objectName: "weather-now"
                Layout.fillWidth: true
                visible: !!win.state.hay_datos
                spacing: 14
                Image {
                    source: win.icon(win.now.icon)
                    sourceSize.width: 56; sourceSize.height: 56
                    Layout.preferredWidth: 56; Layout.preferredHeight: 56
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 1
                    RowLayout {
                        spacing: 8
                        Label { objectName: "weather-temp"; text: win.now.temp || ""; textFormat: Text.PlainText; color: Theme.c("text"); font.pixelSize: 34; font.bold: true }
                        Label { visible: !!win.now.max; text: "↑ " + (win.now.max || "") + "  ↓ " + (win.now.min || ""); textFormat: Text.PlainText; color: Theme.c("text_muted"); font.pixelSize: 12 }
                    }
                    Label { Layout.fillWidth: true; text: win.now.texto || ""; textFormat: Text.PlainText; elide: Text.ElideRight; color: Theme.c("text"); font.pixelSize: 13 }
                    Label { Layout.fillWidth: true; visible: !!text; text: win.now.detalles || ""; textFormat: Text.PlainText; elide: Text.ElideRight; color: Theme.c("text_muted"); font.pixelSize: 11 }
                }
            }
            // Next hours.
            Row {
                id: hours
                objectName: "weather-hours"
                readonly property var items: win.state.horas || []
                Layout.fillWidth: true
                visible: items.length > 0
                Repeater {
                    model: hours.items
                    delegate: ColumnLayout {
                        required property var modelData
                        // Equal columns: a Layout would size them by their text.
                        width: hours.width / Math.max(1, hours.items.length)
                        spacing: 2
                        Label { Layout.alignment: Qt.AlignHCenter; text: modelData.hora; textFormat: Text.PlainText; color: Theme.c("text_muted"); font.pixelSize: 11 }
                        Image {
                            Layout.alignment: Qt.AlignHCenter
                            source: win.icon(modelData.icon)
                            sourceSize.width: 22; sourceSize.height: 22
                            Layout.preferredWidth: 22; Layout.preferredHeight: 22
                        }
                        Label { Layout.alignment: Qt.AlignHCenter; text: modelData.temp; textFormat: Text.PlainText; color: Theme.c("text"); font.pixelSize: 12; font.bold: true }
                    }
                }
            }
            Rectangle { Layout.fillWidth: true; visible: (win.state.dias || []).length > 0; height: 1; color: Theme.c("border") }
            // Next days.
            ColumnLayout {
                objectName: "weather-days"
                Layout.fillWidth: true
                visible: (win.state.dias || []).length > 0
                spacing: 6
                Repeater {
                    model: win.state.dias || []
                    delegate: RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        spacing: 10
                        Accessible.role: Accessible.StaticText
                        Accessible.name: modelData.nombre + ": " + modelData.texto + ", máxima " + modelData.max + ", mínima " + modelData.min
                        ColumnLayout {
                            Layout.preferredWidth: 92
                            spacing: 0
                            Label { text: modelData.nombre; textFormat: Text.PlainText; color: Theme.c("text"); font.pixelSize: 13; font.bold: modelData.nombre === "Hoy" }
                            Label { text: modelData.fecha; textFormat: Text.PlainText; color: Theme.c("text_muted"); font.pixelSize: 10 }
                        }
                        Image {
                            source: win.icon(modelData.icon)
                            sourceSize.width: 22; sourceSize.height: 22
                            Layout.preferredWidth: 22; Layout.preferredHeight: 22
                        }
                        Label { Layout.fillWidth: true; text: modelData.lluvia ? "Lluvia " + modelData.lluvia : modelData.texto; textFormat: Text.PlainText; elide: Text.ElideRight; color: Theme.c("text_muted"); font.pixelSize: 11 }
                        Label { text: modelData.max; textFormat: Text.PlainText; color: Theme.c("text"); font.pixelSize: 13; font.bold: true }
                        Label { Layout.preferredWidth: 30; horizontalAlignment: Text.AlignRight; text: modelData.min; textFormat: Text.PlainText; color: Theme.c("text_muted"); font.pixelSize: 13 }
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Label { Layout.fillWidth: true; text: win.state.fuente || ""; textFormat: Text.PlainText; elide: Text.ElideRight; color: Theme.c("text_muted"); font.pixelSize: 10 }
                NetworkButton {
                    objectName: "weather-settings"
                    text: "Cambiar ciudad"
                    onClicked: win.feedback = CenterApi.weatherAction("settings")
                }
            }
            Label { Layout.fillWidth: true; visible: !!win.feedback; text: win.feedback; textFormat: Text.PlainText; wrapMode: Text.Wrap; color: Theme.c("error"); font.pixelSize: 12 }
        }
    }
}
