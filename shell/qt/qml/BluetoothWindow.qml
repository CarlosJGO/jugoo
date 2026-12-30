import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Jugoo.Center 1.0
import theme 1.0
import "components"
import "network"

AnchoredPanelWindow {
    id: win
    panelView: "bluetooth"
    panelPlacement: placement
    panelItem: panel
    objectName: "jugoo-qt-bluetooth"
    title: "Jugoo Qt Bluetooth Panel"
    color: "transparent"
    visible: false
    width: placement.popup_width || 460
    height: sizing.height
    minimumWidth: width
    maximumWidth: width
    minimumHeight: 100
    maximumHeight: sizing.maximumHeight
    PanelSizing {
        id: sizing
        objectName: "panel-sizing"
        window: win
        view: "bluetooth"
        naturalHeight: outer.implicitHeight + 36
        maximumHeight: placement.popup_max_height || placement.popup_height || 620
    }
    readonly property int cardHeight: Math.ceil(sizing.visualHeight)
    property var placement: ({})
    property var state: ({})
    readonly property var pairing: state.pairing || ({})
    readonly property var incoming: state.incoming_file || ({})
    readonly property var transfer: state.transfer || ({})
    readonly property var tokens: state.tokens || ({})
    readonly property bool ready: !!state.available && !!state.powered
    readonly property bool interactivePairing: ["pin", "passkey", "confirmation"].indexOf(pairing.kind) >= 0
    property string pairingToken: ""
    property string incomingToken: ""
    property string feedback: ""
    property int matchCount: 0
    ListModel { id: devices }

    function formatBytes(value) {
        if (value === null || value === undefined) return ""
        var units = ["B", "KB", "MB", "GB"]
        var i = 0
        while (value >= 1024 && i < units.length - 1) { value /= 1024; i++ }
        return (i ? value.toFixed(1) : Math.round(value)) + " " + units[i]
    }
    function matches(name, address) {
        var query = search.text.toLocaleLowerCase().trim()
        return !query || (name + " " + address).toLocaleLowerCase().indexOf(query) >= 0
    }
    function countMatches() {
        var n = 0
        for (var i = 0; i < devices.count; i++) {
            var device = devices.get(i)
            if (matches(device.name, device.address)) n++
        }
        matchCount = n
    }
    function syncDevices(rows) {
        // Keep delegates (focus/hover) stable while battery or OBEX progress changes.
        for (var i = 0; i < rows.length; i++) {
            var row = Object.assign({}, rows[i])
            row.battery_percent = row.battery_percent === null ? -1 : row.battery_percent
            var found = -1
            for (var j = i; j < devices.count; j++) if (devices.get(j).address === row.address) { found = j; break }
            if (found < 0) devices.insert(i, row)
            else { if (found !== i) devices.move(found, i, 1); devices.set(i, row) }
        }
        if (devices.count > rows.length) devices.remove(rows.length, devices.count - rows.length)
        countMatches()
    }
    function reload() {
        state = JSON.parse(CenterApi.bluetoothJson || "{}")
        syncDevices(ready ? state.devices || [] : [])
        if (pairingToken !== (tokens.pairing || "")) {
            pairingToken = tokens.pairing || ""
            pairingCode.clear()
            if (pairingToken && visible) {
                scroll.contentItem.contentY = 0
                if (pairing.kind === "pin" || pairing.kind === "passkey") Qt.callLater(function() { pairingCode.forceActiveFocus() })
            }
        }
        if (incomingToken !== (tokens.incoming || "")) {
            incomingToken = tokens.incoming || ""
            if (incomingToken && visible) scroll.contentItem.contentY = 0
        }
    }
    function action(kind, data) {
        feedback = CenterApi.bluetoothAction(kind, JSON.stringify(data || {}))
        return !feedback
    }
    // Not in the device's card: the list may be another one when the file is chosen.
    function sendFile(address) { CenterApi.chooseFile("Enviar por Bluetooth", "", function(path) { win.action("send", {address: address, path: path}) }) }
    function answerPairing() {
        var data = {token: pairingToken}
        if (pairing.kind === "pin") {
            data.pin = pairingCode.text.trim()
            if (!data.pin || data.pin.length > 16) { feedback = "Introduce un PIN de 1 a 16 caracteres"; return }
        } else if (pairing.kind === "passkey") {
            if (!/^\d{1,6}$/.test(pairingCode.text.trim())) { feedback = "Introduce un código numérico de hasta 6 cifras"; return }
            data.passkey = Number(pairingCode.text.trim())
        }
        if (action("accept_pairing", data)) pairingCode.clear()
    }
    function present() {
        fade.stop()
        panel.opacity = 1
        feedback = ""
        pairingCode.clear()
        placement = JSON.parse(CenterApi.bluetoothAnchorJson || "{}")
        reload()
        emerge()
        visible = true
        raise()
        requestActivate()
        Qt.callLater(function() { panel.forceActiveFocus(); scroll.contentItem.contentY = 0 })
    }
    function dismiss() {
        pairingCode.clear()
        if (CenterApi.animateClose && CenterApi.view === "bluetooth" && visible && submerge()) return
        if (CenterApi.animateClose && CenterApi.view === "bluetooth") { panel.opacity = 0; fade.restart() }
        else { fade.stop(); visible = false }
    }
    onClosing: function(close) { close.accepted = false; CenterApi.requestHide() }
    Timer { id: fade; interval: Theme.animMs; onTriggered: win.visible = false }
    Connections {
        target: CenterApi
        function onBluetoothJsonChanged() { win.reload() }
        function onBluetoothAnchorJsonChanged() { win.placement = JSON.parse(CenterApi.bluetoothAnchorJson || "{}") }
        function onVisibleChanged() {
            if (CenterApi.visible && CenterApi.view === "bluetooth") win.present()
            else win.dismiss()
        }
        function onViewChanged() {
            if (CenterApi.visible && CenterApi.view === "bluetooth") win.present()
            else win.dismiss()
        }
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
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 18 }
            height: sizing.targetHeight - 36
            spacing: 12
            Item {
                Layout.fillWidth: true
                Layout.preferredHeight: 58
                Column {
                    anchors { left: parent.left; right: closeButton.left; top: parent.top }
                    spacing: 4
                    Label { text: "Bluetooth"; font.pixelSize: 24; font.bold: true; color: Theme.c("text") }
                    Label { width: parent.width - 12; text: win.state.adapter_name || "Dispositivos y archivos"; textFormat: Text.PlainText; elide: Text.ElideRight; color: Theme.c("text_muted"); font.pixelSize: 12 }
                }
                NetworkButton { id: closeButton; anchors { right: parent.right; top: parent.top } text: "✕"; width: 34; Accessible.name: "Cerrar Bluetooth"; onClicked: CenterApi.requestHide() }
            }
            NetworkCard {
                Layout.fillWidth: true
                RowLayout {
                    Layout.fillWidth: true
                    Image { source: "image://themeIcon/" + (win.state.icon || "bluetooth-symbolic") + "?tint=" + encodeURIComponent(Theme.c("info")); sourceSize.width: 24; sourceSize.height: 24; Layout.preferredWidth: 24; Layout.preferredHeight: 24 }
                    Label { Layout.fillWidth: true; text: !win.state.available ? "No disponible" : !win.state.powered ? "Apagado" : win.state.discovering ? "Buscando dispositivos…" : win.state.receiving ? "Visible para recibir" : "Encendido"; font.pixelSize: 14; color: Theme.c(win.ready ? "success" : "text_muted") }
                    BusyIndicator { running: win.ready && !!win.state.discovering; visible: running; Layout.preferredWidth: 24; Layout.preferredHeight: 24 }
                    NetworkSwitch { objectName: "bluetooth-power"; Accessible.name: "Activar Bluetooth"; checked: !!win.state.powered; enabled: !!win.state.available; onClicked: win.action("power", {enabled: checked}) }
                }
                RowLayout {
                    Layout.fillWidth: true
                    NetworkButton { objectName: "bluetooth-receiving"; Layout.fillWidth: true; text: win.state.receiving ? "Dejar de recibir" : "Recibir archivos"; enabled: win.ready; onClicked: win.action("receiving", {enabled: !win.state.receiving}) }
                    NetworkButton { objectName: "bluetooth-discovery"; Layout.fillWidth: true; text: win.state.discovering ? "Detener búsqueda" : "Buscar dispositivos"; primary: true; enabled: win.ready; onClicked: win.action("discovery", {enabled: !win.state.discovering}) }
                }
            }
            Label { Layout.fillWidth: true; visible: !!win.feedback || !!win.state.error_message || !!win.state.feedback; text: win.feedback || win.state.feedback || win.state.error_message || ""; textFormat: Text.PlainText; wrapMode: Text.Wrap; color: Theme.c("error"); font.pixelSize: 12; Accessible.role: Accessible.AlertMessage }
            ScrollView {
                id: scroll
                Layout.preferredHeight: body.implicitHeight
                Layout.minimumHeight: 0
                contentHeight: body.implicitHeight
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentWidth: availableWidth
                clip: true
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                ColumnLayout {
                    id: body
                    height: implicitHeight
                    width: scroll.availableWidth
                    spacing: 12
                    NetworkCard {
                        objectName: "bluetooth-pairing"
                        Layout.fillWidth: true
                        visible: win.ready && !!win.state.pairing
                        Label { text: "Emparejamiento"; font.bold: true; color: Theme.c("primary"); font.pixelSize: 14 }
                        Label { Layout.fillWidth: true; text: win.pairing.device_name || win.pairing.device_address || "Dispositivo"; textFormat: Text.PlainText; wrapMode: Text.Wrap; color: Theme.c("text"); font.bold: true }
                        Label { Layout.fillWidth: true; text: win.pairing.hint || "Confirma el código en ambos dispositivos"; textFormat: Text.PlainText; wrapMode: Text.Wrap; color: Theme.c("text_muted"); font.pixelSize: 12 }
                        Label { visible: win.pairing.passkey !== undefined && win.pairing.passkey !== null; text: String(win.pairing.passkey || 0).padStart(6, "0"); font.pixelSize: 28; font.letterSpacing: 4; font.bold: true; color: Theme.c("text") }
                        ThemedField { id: pairingCode; objectName: "bluetooth-pairing-code"; Layout.fillWidth: true; visible: win.pairing.kind === "pin" || win.pairing.kind === "passkey"; placeholderText: win.pairing.kind === "pin" ? "PIN del dispositivo" : "Código de hasta 6 cifras"; Accessible.name: placeholderText; maximumLength: win.pairing.kind === "pin" ? 16 : 6; onAccepted: win.answerPairing() }
                        RowLayout {
                            Layout.fillWidth: true
                            visible: win.interactivePairing
                            NetworkButton { text: "Rechazar"; enabled: !!win.pairingToken; onClicked: win.action("reject_pairing", {token: win.pairingToken}) }
                            Item { Layout.fillWidth: true }
                            NetworkButton { objectName: "bluetooth-pairing-accept"; text: "Aceptar"; primary: true; enabled: !!win.pairingToken; onClicked: win.answerPairing() }
                        }
                    }
                    NetworkCard {
                        Layout.fillWidth: true
                        visible: win.ready && !!win.state.incoming_file
                        Label { text: "Archivo entrante"; font.bold: true; color: Theme.c("primary"); font.pixelSize: 14 }
                        Label { Layout.fillWidth: true; text: win.incoming.name || "Archivo"; textFormat: Text.PlainText; wrapMode: Text.WrapAnywhere; color: Theme.c("text"); font.bold: true }
                        Label { Layout.fillWidth: true; text: win.formatBytes(win.incoming.size) + (win.incoming.suggested_path ? " · Se guardará en Descargas" : ""); wrapMode: Text.Wrap; color: Theme.c("text_muted"); font.pixelSize: 12 }
                        RowLayout {
                            Layout.fillWidth: true
                            NetworkButton { text: "Rechazar"; enabled: !!win.incomingToken; onClicked: win.action("reject_incoming", {token: win.incomingToken}) }
                            Item { Layout.fillWidth: true }
                            NetworkButton { objectName: "bluetooth-incoming-accept"; text: "Recibir archivo"; primary: true; enabled: !!win.incomingToken; onClicked: win.action("accept_incoming", {token: win.incomingToken}) }
                        }
                    }
                    NetworkCard {
                        Layout.fillWidth: true
                        visible: win.ready && !!win.transfer.status
                        Label { text: win.transfer.status === "complete" ? "Transferencia completada" : win.transfer.status === "error" ? "Error de transferencia" : win.transfer.direction === "send" ? "Enviando archivo" : "Recibiendo archivo"; color: Theme.c(win.transfer.status === "error" ? "error" : "primary"); font.bold: true; font.pixelSize: 14 }
                        Label { Layout.fillWidth: true; text: win.transfer.name || "Archivo"; textFormat: Text.PlainText; wrapMode: Text.WrapAnywhere; color: Theme.c("text") }
                        Rectangle {
                            Layout.fillWidth: true; height: 5; radius: 3; color: Theme.c("surface_alt")
                            Rectangle { width: parent.width * Math.max(0, Math.min(1, win.transfer.progress || 0)); height: 5; radius: 3; color: Theme.c("primary"); Behavior on width { NumberAnimation { duration: Theme.animMs } } }
                        }
                        Label { text: win.formatBytes(win.transfer.transferred) + (win.transfer.size ? " / " + win.formatBytes(win.transfer.size) : ""); color: Theme.c("text_muted"); font.pixelSize: 12 }
                        Label { Layout.fillWidth: true; visible: !!win.transfer.error_message; text: win.transfer.error_message || ""; textFormat: Text.PlainText; wrapMode: Text.Wrap; color: Theme.c("error"); font.pixelSize: 12 }
                        NetworkButton { text: "Cancelar transferencia"; visible: !!win.transfer.active; enabled: !!win.tokens.transfer; onClicked: win.action("cancel_transfer", {token: win.tokens.transfer}) }
                    }
                    ThemedField { id: search; objectName: "bluetooth-search"; Layout.fillWidth: true; visible: win.ready && devices.count > 0; placeholderText: "Buscar por nombre o dirección"; Accessible.name: "Buscar dispositivo Bluetooth"; onTextChanged: win.countMatches() }
                    Label { visible: win.ready; text: "DISPOSITIVOS · " + win.matchCount; font.pixelSize: 10; font.letterSpacing: 1.3; color: Theme.c("text_muted") }
                    Repeater {
                        model: devices
                        delegate: NetworkCard {
                            id: deviceCard
                            required property string name
                            required property string address
                            required property string icon
                            required property string device_type
                            required property bool connected
                            required property bool paired
                            required property int battery_percent
                            Layout.fillWidth: true
                            visible: win.matches(name, address)
                            RowLayout {
                                Layout.fillWidth: true
                                Image { source: "image://themeIcon/" + (deviceCard.icon || "bluetooth-symbolic") + "?tint=" + encodeURIComponent(Theme.c(deviceCard.connected ? "success" : "info")); sourceSize.width: 26; sourceSize.height: 26; Layout.preferredWidth: 26; Layout.preferredHeight: 26 }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 4
                                    Label { Layout.fillWidth: true; text: deviceCard.name; textFormat: Text.PlainText; elide: Text.ElideRight; color: Theme.c("text"); font.bold: true; font.pixelSize: 14 }
                                    Label { Layout.fillWidth: true; text: (deviceCard.connected ? "● Conectado" : deviceCard.paired ? "○ Emparejado" : "Disponible") + (deviceCard.device_type ? " · " + deviceCard.device_type : "") + (deviceCard.battery_percent >= 0 ? " · " + deviceCard.battery_percent + "%" : ""); elide: Text.ElideRight; color: Theme.c(deviceCard.connected ? "success" : "text_muted"); font.pixelSize: 11 }
                                    Label { text: deviceCard.address; font.pixelSize: 10; color: Theme.c("text_muted") }
                                }
                            }
                            Flow {
                                Layout.fillWidth: true
                                spacing: 6
                                NetworkButton { text: deviceCard.connected ? "Desconectar" : deviceCard.paired ? "Conectar" : "Emparejar y conectar"; primary: true; onClicked: win.action(deviceCard.connected ? "disconnect" : deviceCard.paired ? "connect" : "pair", {address: deviceCard.address}) }
                                NetworkButton { text: "Enviar archivo"; visible: deviceCard.paired; enabled: !!win.state.obex_available; onClicked: win.sendFile(deviceCard.address) }
                                NetworkButton { text: "Olvidar"; visible: deviceCard.paired || deviceCard.connected; onClicked: win.action("remove", {address: deviceCard.address}) }
                            }
                        }
                    }
                    Label { Layout.fillWidth: true; visible: win.ready && win.matchCount === 0; text: search.text ? "Sin coincidencias para la búsqueda" : win.state.discovering ? "Buscando mandos, auriculares y otros dispositivos…" : "Sin dispositivos. Pulsa «Buscar dispositivos»."; color: Theme.c("text_muted"); wrapMode: Text.Wrap; font.pixelSize: 12 }
                    Label { Layout.fillWidth: true; visible: win.ready && !win.state.obex_available; text: "El envío de archivos requiere el servicio OBEX (bluez-obex)."; wrapMode: Text.Wrap; color: Theme.c("text_muted"); font.pixelSize: 11 }
                    Label { Layout.fillWidth: true; visible: !win.ready; text: !win.state.available ? win.state.error_message || "BlueZ no está instalado o el servicio no está disponible." : "Activa Bluetooth para buscar y conectar tus dispositivos."; wrapMode: Text.Wrap; color: Theme.c("text_muted"); font.pixelSize: 13 }
                }
            }
        }
    }
}
