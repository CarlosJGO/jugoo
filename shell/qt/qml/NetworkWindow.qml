import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Jugoo.Center 1.0
import theme 1.0
import "components"
import "network"

AnchoredPanelWindow {
    id: win
    panelView: "network"
    panelPlacement: placement
    panelItem: panel
    objectName: "jugoo-qt-network"
    title: "Jugoo Qt Network Panel"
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
        view: "network"
        naturalHeight: outer.implicitHeight + 36
        maximumHeight: placement.popup_max_height || placement.popup_height || 620
    }
    readonly property int cardHeight: Math.ceil(sizing.visualHeight)
    property var placement: ({})
    property var state: ({})
    readonly property var ethernet: state.ethernet || ({})
    readonly property var wifi: state.wifi || ({})
    readonly property var hotspot: state.hotspot || ({})
    property int tab: 0
    property var selectedAp: null
    property string feedback: ""
    property bool hotspotDirty: false
    readonly property bool hotspotAvailable: !!hotspot.available && !!hotspot.supports_ap
    readonly property bool connecting: !!state.wifi_connection_target && !state.wifi_connection_error
    property var attemptedAp: null
    readonly property bool canReveal: wifi.state === "connected" && !hotspot.active
        && (state.wifi_access_points || []).some(function(ap) { return ap.active && ap.secured })
    property bool revealing: false
    property string revealed: ""
    onCanRevealChanged: if (!canReveal) clearReveal()
    onTabChanged: clearReveal()

    function statusLabel(value) {
        return ({connected: "Conectado", disconnected: "Desconectado", connecting: "Conectando…",
            disconnecting: "Desconectando…", unavailable: "No disponible", unmanaged: "Sin gestionar",
            failed: "Error de conexión", unknown: "Sin información"})[value] || "No disponible"
    }
    function reload() {
        var previousError = state.wifi_connection_error || ""
        var previousNetwork = wifi.connection_name
        state = JSON.parse(CenterApi.networkJson || "{}")
        if (wifi.connection_name !== previousNetwork) clearReveal()
        if (!hotspotDirty) {
            ssid.text = hotspot.ssid || ""
            band.currentIndex = hotspot.band === "2.4" ? 1 : hotspot.band === "5" ? 2 : 0
        }
        if (selectedAp) {
            // Una búsqueda puede quitar o cambiar el punto de acceso mientras se
            // escribe: se sigue la red por su nombre y no se pierde lo escrito.
            var aps = state.wifi_access_points || []
            var found = aps.find(function(ap) { return ap.path === selectedAp.path })
                || aps.find(function(ap) { return ap.ssid === selectedAp.ssid && ap.secured })
            if ((found && found.active) || !state.scan_allowed) clearWifi()
            else if (found) selectedAp = found
        }
        var error = state.wifi_connection_error || ""
        if (error && error !== previousError && attemptedAp && !selectedAp
                && attemptedAp.ssid === state.wifi_connection_target && state.scan_allowed) {
            var retry = attemptedAp
            attemptedAp = null
            askPassword(retry)
        }
    }
    function action(kind, data) {
        feedback = CenterApi.networkAction(kind, JSON.stringify(data || {}))
        return !feedback
    }
    function clearWifi() { selectedAp = null; wifiPassword.clear(); wifiPassword.echoMode = TextInput.Password }
    function clearReveal() { revealing = false; revealed = ""; pcPassword.clear() }
    function submitReveal() {
        if (!pcPassword.text) return
        var reply = JSON.parse(CenterApi.revealWifiPassword(pcPassword.text))
        pcPassword.clear()
        feedback = reply.error || ""
        revealed = reply.password || ""
        if (!revealed) pcPassword.forceActiveFocus()
    }
    function askPassword(ap) {
        selectedAp = ap
        wifiPassword.clear()
        wifiPassword.forceActiveFocus()
    }
    function connect(ap) {
        feedback = ""
        attemptedAp = null
        if (ap.secured) {
            askPassword(ap)
        } else {
            clearWifi()
            action("connect", {path: ap.path, password: ""})
        }
    }
    function submitWifi() {
        if (!selectedAp || connecting) return
        var ap = selectedAp
        if (action("connect", {path: ap.path, password: wifiPassword.text})) {
            attemptedAp = ap
            clearWifi()
        }
    }
    function hotspotAction(kind, enabled) {
        if (action(kind, {enabled: enabled, ssid: ssid.text, password: hotspotPassword.text,
                         band: ["auto", "2.4", "5"][band.currentIndex]})) {
            hotspotPassword.clear()
            hotspotPassword.echoMode = TextInput.Password
            hotspotDirty = false
        }
    }
    function present() {
        fade.stop()
        panel.opacity = 1
        hotspotDirty = false
        feedback = ""
        attemptedAp = null
        clearWifi()
        clearReveal()
        hotspotPassword.clear()
        hotspotPassword.echoMode = TextInput.Password
        placement = JSON.parse(CenterApi.networkAnchorJson || "{}")
        tab = placement.tab ?? tab
        reload()
        emerge()
        visible = true
        raise()
        requestActivate()
        Qt.callLater(function() { panel.forceActiveFocus() })
    }
    function dismiss() {
        clearWifi()
        clearReveal()
        hotspotPassword.clear()
        if (CenterApi.animateClose && CenterApi.view === "network" && visible && submerge()) return
        if (CenterApi.animateClose && CenterApi.view === "network") {
            panel.opacity = 0
            fade.restart()
        } else { fade.stop(); visible = false }
    }
    onClosing: function(close) { close.accepted = false; CenterApi.requestHide() }
    Timer { id: fade; interval: Theme.animMs; onTriggered: win.visible = false }
    Timer { id: scanCooldown; interval: 2000 }
    Connections {
        target: CenterApi
        function onNetworkJsonChanged() { win.reload() }
        function onNetworkAnchorJsonChanged() { win.placement = JSON.parse(CenterApi.networkAnchorJson || "{}") }
        function onVisibleChanged() {
            if (CenterApi.visible && CenterApi.view === "network") win.present()
            else win.dismiss()
        }
        function onViewChanged() {
            if (CenterApi.visible && CenterApi.view === "network") win.present()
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
        focus: true
        radius: Theme.r(16)
        Keys.onEscapePressed: CenterApi.requestHide()
        Behavior on opacity { NumberAnimation { duration: Theme.animMs } }
        ColumnLayout {
            id: outer
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 18 }
            height: sizing.targetHeight - 36
            spacing: 14
            Item {
                Layout.fillWidth: true
                Layout.preferredHeight: 52
                Column {
                    anchors { left: parent.left; right: closeButton.left; top: parent.top }
                    spacing: 3
                    Label { text: "Redes"; font.pixelSize: 24; font.bold: true; color: Theme.c("text") }
                    Label { text: win.state.connectivity_label || "Estado de la conexión"; color: Theme.c("text_muted"); font.pixelSize: 12 }
                }
                Rectangle { anchors { right: closeButton.left; rightMargin: 12; verticalCenter: closeButton.verticalCenter } width: 7; height: 7; radius: 4; color: Theme.c(win.state.connectivity && win.state.connectivity.level === "full" ? "success" : "warning") }
                NetworkButton { id: closeButton; anchors { right: parent.right; top: parent.top } text: "✕"; width: 34; Accessible.name: "Cerrar redes"; onClicked: CenterApi.requestHide() }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 4
                Repeater {
                    model: ["Ethernet", "Wi-Fi", "Punto de acceso"]
                    delegate: NetworkButton {
                        required property string modelData
                        required property int index
                        objectName: "network-tab-" + index
                        Layout.fillWidth: true
                        text: modelData
                        primary: win.tab === index
                        onClicked: { win.tab = index; win.feedback = "" }
                    }
                }
            }
            Label {
                Layout.fillWidth: true
                visible: !!win.feedback
                text: win.feedback
                textFormat: Text.PlainText
                color: Theme.c("error")
                wrapMode: Text.Wrap
                font.pixelSize: 12
                Accessible.role: Accessible.AlertMessage
            }
            ScrollView {
                id: scroll
                Layout.preferredHeight: body.implicitHeight
                Layout.minimumHeight: 0
                contentHeight: body.implicitHeight
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                contentWidth: availableWidth
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                ColumnLayout {
                    id: body
                    height: implicitHeight
                    width: scroll.availableWidth
                    spacing: 12
                    // Ethernet
                    NetworkCard {
                        visible: win.tab === 0
                        Layout.fillWidth: true
                        RowLayout {
                            Layout.fillWidth: true
                            Image { source: "image://themeIcon/" + (win.state.ethernet_icon || "network-wired-disconnected-symbolic") + "?tint=" + encodeURIComponent(Theme.c("primary")); sourceSize.width: 30; sourceSize.height: 30; Layout.preferredWidth: 30; Layout.preferredHeight: 30 }
                            ColumnLayout {
                                Layout.fillWidth: true
                                Label { text: "Ethernet"; font.pixelSize: 17; font.bold: true; color: Theme.c("text") }
                                Label { text: win.state.ethernet ? win.statusLabel(win.ethernet.state) : "Sin interfaz Ethernet"; color: Theme.c(win.ethernet.state === "connected" ? "success" : "text_muted"); font.pixelSize: 12 }
                            }
                            BusyIndicator { running: win.ethernet.state === "connecting"; visible: running; Layout.preferredWidth: 24; Layout.preferredHeight: 24 }
                        }
                        Repeater {
                            model: [{label: "Interfaz", value: win.ethernet.interface}, {label: "Dirección IP", value: win.ethernet.ip_address},
                                {label: "Velocidad", value: win.state.ethernet_speed}, {label: "Perfil", value: win.ethernet.connection_name},
                                {label: "MAC", value: win.ethernet.mac_address}]
                            delegate: ColumnLayout {
                                required property var modelData
                                Layout.fillWidth: true
                                spacing: 3
                                Label { text: modelData.label; font.pixelSize: 11; color: Theme.c("text_muted") }
                                Label { Layout.fillWidth: true; text: modelData.value || "—"; textFormat: Text.PlainText; font.pixelSize: 13; color: Theme.c("text"); wrapMode: Text.WrapAnywhere }
                            }
                        }
                        NetworkButton { Layout.fillWidth: true; text: win.ethernet.state === "connected" ? "Desconectar Ethernet" : "Conectar Ethernet"; primary: true; enabled: !!win.state.ethernet; onClicked: win.action("ethernet") }
                    }
                    // Wi-Fi radio and connection state
                    NetworkCard {
                        visible: win.tab === 1
                        Layout.fillWidth: true
                        RowLayout {
                            Label { Layout.fillWidth: true; text: "Wi-Fi"; font.pixelSize: 17; font.bold: true; color: Theme.c("text") }
                            NetworkSwitch {
                                objectName: "network-wireless"
                                Accessible.name: "Activar Wi-Fi"
                                checked: !!win.state.wireless_enabled
                                enabled: !!win.state.wireless_hardware_enabled
                                onClicked: win.action("wireless", {enabled: checked})
                            }
                        }
                        Label {
                            Layout.fillWidth: true
                            text: !win.state.wireless_hardware_enabled ? "Wi-Fi no disponible en este equipo"
                                : !win.state.wireless_enabled ? "Wi-Fi desactivado"
                                : win.state.wifi_connection_error || (win.connecting ? "Conectando a " + win.state.wifi_connection_target + "…"
                                : win.hotspot.active ? "El adaptador está compartiendo una red"
                                : win.wifi.state === "connected" ? "Conectado a " + (win.wifi.connection_name || win.wifi.interface) : win.statusLabel(win.wifi.state))
                            textFormat: Text.PlainText
                            wrapMode: Text.Wrap
                            color: Theme.c(win.state.wifi_connection_error ? "error" : win.wifi.state === "connected" ? "success" : "text_muted")
                            font.pixelSize: 12
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            BusyIndicator { running: win.connecting; visible: running; Layout.preferredWidth: 24; Layout.preferredHeight: 24 }
                            NetworkButton {
                                objectName: "network-reveal"
                                visible: win.canReveal
                                text: win.revealing ? "Ocultar contraseña" : "Ver contraseña"
                                onClicked: {
                                    var open = !win.revealing
                                    win.clearReveal()
                                    win.feedback = ""
                                    win.revealing = open
                                    if (open) pcPassword.forceActiveFocus()
                                }
                            }
                            Item { Layout.fillWidth: true }
                            NetworkButton { text: "Desconectar"; enabled: win.wifi.state === "connected" && !win.hotspot.active; onClicked: win.action("disconnect") }
                            NetworkButton { objectName: "network-scan"; text: scanCooldown.running ? "Búsqueda solicitada" : "Buscar redes"; primary: true; enabled: !!win.state.scan_allowed && !scanCooldown.running; onClicked: { if (win.action("scan")) scanCooldown.start() } }
                        }
                    }
                    NetworkCard {
                        Layout.fillWidth: true
                        visible: win.tab === 1 && win.revealing
                        Label { Layout.fillWidth: true; text: win.revealed ? "Contraseña de " + win.wifi.connection_name : "Escribe la contraseña del PC para verla"; textFormat: Text.PlainText; wrapMode: Text.Wrap; font.bold: true; color: Theme.c("text") }
                        ThemedField { objectName: "network-revealed"; Layout.fillWidth: true; visible: !!win.revealed; text: win.revealed; readOnly: true; selectByMouse: true; Accessible.name: "Contraseña de la red" }
                        RowLayout {
                            visible: !win.revealed
                            ThemedField { id: pcPassword; objectName: "network-pc-password"; Layout.fillWidth: true; maximumLength: 256; placeholderText: "Contraseña del PC"; echoMode: TextInput.Password; Accessible.name: "Contraseña del PC"; onAccepted: win.submitReveal() }
                            NetworkButton { text: "Ver"; primary: true; enabled: !!pcPassword.text; onClicked: win.submitReveal() }
                        }
                    }
                    NetworkCard {
                        Layout.fillWidth: true
                        visible: win.tab === 1 && !!win.selectedAp
                        Label { Layout.fillWidth: true; text: win.selectedAp ? "Conectar a " + win.selectedAp.ssid : ""; textFormat: Text.PlainText; wrapMode: Text.Wrap; font.bold: true; color: Theme.c("text") }
                        ThemedField { id: wifiPassword; objectName: "network-wifi-password"; Layout.fillWidth: true; placeholderText: "Contraseña Wi-Fi"; echoMode: TextInput.Password; Accessible.name: "Contraseña Wi-Fi"; onAccepted: win.submitWifi() }
                        RowLayout {
                            NetworkButton { text: wifiPassword.echoMode === TextInput.Password ? "Mostrar" : "Ocultar"; onClicked: wifiPassword.echoMode = wifiPassword.echoMode === TextInput.Password ? TextInput.Normal : TextInput.Password }
                            Item { Layout.fillWidth: true }
                            NetworkButton { text: "Cancelar"; onClicked: win.clearWifi() }
                            NetworkButton { objectName: "network-connect"; text: "Conectar"; primary: true; enabled: !win.connecting; onClicked: win.submitWifi() }
                        }
                    }
                    Label { visible: win.tab === 1 && !!win.state.scan_allowed; text: "REDES DISPONIBLES"; font.pixelSize: 10; font.letterSpacing: 1.3; color: Theme.c("text_muted") }
                    Repeater {
                        model: win.tab === 1 && win.state.scan_allowed ? win.state.wifi_access_points || [] : []
                        delegate: NetworkCard {
                            required property var modelData
                            Layout.fillWidth: true
                            RowLayout {
                                Layout.fillWidth: true
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    Label { Layout.fillWidth: true; text: modelData.ssid; textFormat: Text.PlainText; elide: Text.ElideRight; color: Theme.c("text"); font.bold: true; font.pixelSize: 13 }
                                    Label { text: modelData.strength + "% · " + (modelData.secured ? "Protegida" : "Abierta") + (modelData.frequency_mhz ? " · " + modelData.frequency_mhz + " MHz" : ""); font.pixelSize: 11; color: Theme.c("text_muted") }
                                }
                                NetworkButton { text: modelData.active ? "Conectada" : "Conectar"; primary: true; enabled: !modelData.active && !win.connecting; onClicked: win.connect(modelData) }
                            }
                            Rectangle {
                                Layout.fillWidth: true; height: 3; radius: 2; color: Theme.c("surface_alt")
                                Rectangle { width: parent.width * Math.max(0, Math.min(100, modelData.strength)) / 100; height: 3; radius: 2; color: Theme.c(modelData.active ? "success" : "primary") }
                            }
                        }
                    }
                    Label { Layout.fillWidth: true; visible: win.tab === 1 && !!win.state.scan_allowed && !(win.state.wifi_access_points || []).length; text: "No se encontraron redes. Prueba a buscar de nuevo."; wrapMode: Text.Wrap; color: Theme.c("text_muted"); font.pixelSize: 12 }
                    // Hotspot editor, drafts remain intact across service pushes.
                    NetworkCard {
                        Layout.fillWidth: true
                        visible: win.tab === 2
                        RowLayout {
                            Label { Layout.fillWidth: true; text: "Punto de acceso"; font.pixelSize: 17; font.bold: true; color: Theme.c("text") }
                            NetworkSwitch { Accessible.name: "Activar punto de acceso"; checked: !!win.hotspot.active || win.hotspot.status === "starting"; enabled: win.hotspotAvailable; onClicked: win.hotspotAction("hotspot", checked) }
                        }
                        Label { Layout.fillWidth: true; text: (win.hotspot.status_label || "No disponible") + (win.hotspot.error_message ? ": " + win.hotspot.error_message : ""); textFormat: Text.PlainText; wrapMode: Text.Wrap; color: Theme.c(win.hotspot.error_message ? "error" : "text_muted"); font.pixelSize: 12 }
                        Label { text: "Nombre de la red"; color: Theme.c("text_muted"); font.pixelSize: 11 }
                        ThemedField { id: ssid; objectName: "network-hotspot-ssid"; Layout.fillWidth: true; enabled: win.hotspotAvailable; Accessible.name: "Nombre del punto de acceso"; placeholderText: "Nombre de la red"; onTextEdited: win.hotspotDirty = true }
                        Label { text: "Contraseña"; color: Theme.c("text_muted"); font.pixelSize: 11 }
                        RowLayout {
                            ThemedField { id: hotspotPassword; Layout.fillWidth: true; enabled: win.hotspotAvailable; Accessible.name: "Contraseña del punto de acceso"; placeholderText: win.hotspot.password_configured ? "Vacío conserva la contraseña" : "Mínimo 8 caracteres"; echoMode: TextInput.Password }
                            NetworkButton { text: hotspotPassword.echoMode === TextInput.Password ? "Mostrar" : "Ocultar"; enabled: win.hotspotAvailable; onClicked: hotspotPassword.echoMode = hotspotPassword.echoMode === TextInput.Password ? TextInput.Normal : TextInput.Password }
                        }
                        Label { text: "Banda"; color: Theme.c("text_muted"); font.pixelSize: 11 }
                        ComboBox {
                            id: band
                            Layout.fillWidth: true
                            enabled: win.hotspotAvailable
                            Accessible.name: "Banda del punto de acceso"
                            model: ["Automática", "2.4 GHz", "5 GHz"]
                            contentItem: Text { text: band.displayText; color: Theme.c("text"); font.pixelSize: 13; verticalAlignment: Text.AlignVCenter; leftPadding: 10 }
                            background: Rectangle { implicitHeight: 36; radius: Theme.r(9); color: Theme.surface("surface_alt"); border.width: 1; border.color: band.visualFocus ? Theme.c("primary") : Theme.c("border") }
                            indicator: Text { x: band.width - width - 12; anchors.verticalCenter: parent.verticalCenter; text: "⌄"; color: Theme.c("text") }
                            popup: Popup {
                                y: band.height + 4
                                width: band.width
                                implicitHeight: contentItem.implicitHeight + 8
                                padding: 4
                                background: Rectangle { radius: Theme.r(9); color: Theme.c("surface_alt"); border.width: 1; border.color: Theme.c("border") }
                                contentItem: ListView { implicitHeight: contentHeight; model: band.popup.visible ? band.delegateModel : null; currentIndex: band.highlightedIndex; clip: true }
                            }
                            onActivated: win.hotspotDirty = true
                            delegate: ItemDelegate {
                                required property int index
                                required property string modelData
                                width: band.width
                                text: modelData
                                highlighted: band.highlightedIndex === index
                                opacity: enabled ? 1 : 0.4
                                contentItem: Text { text: modelData; color: Theme.c("text"); font.pixelSize: 13; verticalAlignment: Text.AlignVCenter }
                                background: Rectangle { radius: Theme.r(6); color: band.highlightedIndex === index ? Qt.alpha(Theme.c("primary"), 0.2) : "transparent" }
                                enabled: index === 0 || (index === 1 ? !!win.hotspot.supports_2_4ghz : !!win.hotspot.supports_5ghz)
                            }
                        }
                        Label { Layout.fillWidth: true; visible: !win.hotspot.supports_5ghz; text: "5 GHz no está disponible en este adaptador."; wrapMode: Text.Wrap; color: Theme.c("text_muted"); font.pixelSize: 11 }
                        NetworkButton { Layout.fillWidth: true; text: "Guardar configuración"; primary: true; enabled: win.hotspotAvailable; onClicked: win.hotspotAction("hotspot_apply", !!win.hotspot.active) }
                    }
                    NetworkCard {
                        Layout.fillWidth: true
                        visible: win.tab === 2
                        Label { text: "Ethernet → Wi-Fi"; font.bold: true; color: Theme.c("text"); font.pixelSize: 13 }
                        Label {
                            Layout.fillWidth: true
                            text: win.hotspot.shared_connection ? "● Compartiendo Internet"
                                : win.hotspot.active && !win.hotspot.ethernet_upstream ? "○ Sin Ethernet de origen"
                                : win.hotspot.active && !win.hotspot.forwarding_enabled ? "○ El sistema no permite reenviar tráfico"
                                : win.hotspot.active ? "○ Punto de acceso activo" : "○ No se está compartiendo Internet"
                            wrapMode: Text.Wrap
                            color: Theme.c(win.hotspot.shared_connection ? "success" : "text_muted")
                            font.pixelSize: 12
                        }
                        Label { Layout.fillWidth: true; visible: !!win.hotspot.active; text: win.hotspot.clients_available ? (win.hotspot.connected_clients || []).length + " dispositivos conectados" : "No se pudieron consultar los dispositivos conectados"; wrapMode: Text.Wrap; color: Theme.c("text_muted"); font.pixelSize: 12 }
                        Repeater {
                            model: win.hotspot.active && win.hotspot.clients_available ? win.hotspot.connected_clients || [] : []
                            delegate: Label { required property var modelData; Layout.fillWidth: true; text: modelData.mac_address + " · " + (modelData.ip_address || "IP aún no detectada"); textFormat: Text.PlainText; wrapMode: Text.WrapAnywhere; color: Theme.c("text"); font.pixelSize: 12 }
                        }
                    }
                }
            }
        }
    }
}
