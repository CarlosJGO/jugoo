import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Jugoo.Center 1.0
import theme 1.0
import "components"
import "network"

AnchoredPanelWindow {
    id: win
    panelView: "power"
    panelPlacement: placement
    panelItem: panel
    objectName: "jugoo-qt-power"
    title: "Jugoo Qt Power Menu"
    color: "transparent"
    visible: false
    width: placement.popup_width || 320
    height: sizing.height
    minimumWidth: width
    maximumWidth: width
    minimumHeight: 100
    maximumHeight: sizing.maximumHeight
    PanelSizing {
        id: sizing
        objectName: "panel-sizing"
        window: win
        view: "power"
        naturalHeight: outer.implicitHeight + 32
        maximumHeight: placement.popup_max_height || placement.popup_height || 600
    }
    readonly property int cardHeight: Math.ceil(sizing.visualHeight)
    property var placement: ({})
    property var state: ({entries: [], pending: "", token: ""})
    property string feedback: ""
    property string previousToken: ""
    readonly property bool confirming: !!state.pending

    function reload() {
        state = JSON.parse(CenterApi.powerJson || "{}")
        if ((state.token || "") !== previousToken) {
            previousToken = state.token || ""
            if (confirming && visible) Qt.callLater(function() { cancelButton.forceActiveFocus() })
            else if (visible) Qt.callLater(function() { list.forceActiveFocus() })
        }
    }
    function send(kind, action, token) {
        feedback = CenterApi.powerEvent(kind, action || "", token || "")
    }
    function present() {
        fade.stop()
        panel.opacity = 1
        feedback = ""
        placement = JSON.parse(CenterApi.powerAnchorJson || "{}")
        reload()
        list.currentIndex = -1
        emerge()
        visible = true
        raise()
        requestActivate()
        Qt.callLater(function() { if (confirming) cancelButton.forceActiveFocus(); else list.forceActiveFocus() })
    }
    function dismiss() {
        if (CenterApi.animateClose && CenterApi.view === "power" && visible && submerge()) return
        if (CenterApi.animateClose && CenterApi.view === "power") { panel.opacity = 0; fade.restart() }
        else { fade.stop(); visible = false }
    }
    onClosing: function(close) { close.accepted = false; CenterApi.requestHide() }
    Timer { id: fade; interval: Theme.animMs; onTriggered: win.visible = false }
    Connections {
        target: CenterApi
        function onPowerJsonChanged() { win.reload() }
        function onPowerAnchorJsonChanged() { win.placement = JSON.parse(CenterApi.powerAnchorJson || "{}") }
        function onVisibleChanged() { if (CenterApi.visible && CenterApi.view === "power") win.present(); else win.dismiss() }
        function onViewChanged() { if (CenterApi.visible && CenterApi.view === "power") win.present(); else win.dismiss() }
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
                Label { Layout.fillWidth: true; text: "Energía"; font.pixelSize: 22; font.bold: true; color: Theme.c("text") }
                NetworkButton { text: "✕"; implicitWidth: 32; Accessible.name: "Cerrar energía"; onClicked: CenterApi.requestHide() }
            }
            Label { Layout.fillWidth: true; visible: !!win.feedback; text: win.feedback; textFormat: Text.PlainText; wrapMode: Text.Wrap; color: Theme.c("error"); font.pixelSize: 12; Accessible.role: Accessible.AlertMessage }
            ColumnLayout {
                id: energy
                objectName: "power-energy"
                readonly property var info: win.state.energy || ({})
                readonly property var profiles: info.profiles || []
                visible: !win.confirming && !!info.title
                Layout.fillWidth: true
                spacing: 10
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    Image {
                        readonly property color ink: Theme.batteryInk(energy.info.state || "")
                        source: energy.info.icon ? "image://themeIcon/" + energy.info.icon + "?tint=" + encodeURIComponent(ink) : ""
                        sourceSize.width: 28; sourceSize.height: 28
                        Layout.preferredWidth: 28; Layout.preferredHeight: 28
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1
                        Label { Layout.fillWidth: true; text: energy.info.title || ""; textFormat: Text.PlainText; elide: Text.ElideRight; color: Theme.c("text"); font.pixelSize: 13; font.bold: true }
                        Label { Layout.fillWidth: true; visible: !!text; text: energy.info.detail || ""; textFormat: Text.PlainText; elide: Text.ElideRight; color: Theme.c("text_muted"); font.pixelSize: 11 }
                    }
                    ColumnLayout {
                        visible: !!energy.info.health
                        spacing: 1
                        Label { Layout.alignment: Qt.AlignRight; text: energy.info.health || ""; textFormat: Text.PlainText; color: Theme.c("text"); font.pixelSize: 13; font.bold: true; Accessible.name: "Salud: " + (text === "∞" ? "sin datos" : text) }
                        Label { Layout.alignment: Qt.AlignRight; text: "Salud"; color: Theme.c("text_muted"); font.pixelSize: 11 }
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    visible: energy.profiles.length > 0
                    enabled: !energy.info.busy
                    opacity: enabled ? 1 : 0.5
                    spacing: 6
                    Repeater {
                        model: energy.profiles
                        delegate: Button {
                            id: profile
                            required property var modelData
                            objectName: "power-profile-" + modelData.id
                            readonly property color ink: Theme.c(modelData.active ? "primary" : "text")
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            implicitHeight: 54
                            padding: 4
                            Accessible.name: "Perfil " + modelData.label + (modelData.active ? ", activo" : "")
                            onClicked: if (!modelData.active || (energy.info.auto && energy.info.auto.enabled)) win.send("profile", modelData.id)
                            contentItem: ColumnLayout {
                                spacing: 2
                                Image { Layout.alignment: Qt.AlignHCenter; source: "image://themeIcon/" + profile.modelData.icon + "?tint=" + encodeURIComponent(profile.ink); sourceSize.width: 18; sourceSize.height: 18; Layout.preferredWidth: 18; Layout.preferredHeight: 18 }
                                Label { Layout.alignment: Qt.AlignHCenter; text: profile.modelData.label; color: profile.ink; font.pixelSize: 11; font.bold: profile.modelData.active }
                            }
                            background: Rectangle {
                                radius: Theme.r(9)
                                color: profile.modelData.active ? Qt.alpha(Theme.c("primary"), .18) : profile.hovered || profile.visualFocus ? Qt.alpha(Theme.c("primary"), .1) : Theme.surface("surface")
                                border.width: profile.modelData.active || profile.visualFocus ? 1 : 0
                                border.color: Theme.c("primary")
                                Behavior on color { ColorAnimation { duration: Theme.animMs } }
                            }
                        }
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    visible: !!energy.info.auto
                    spacing: 8
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1
                        Label { Layout.fillWidth: true; text: "Automático"; color: Theme.c("text"); font.pixelSize: 13 }
                        Label { Layout.fillWidth: true; text: energy.info.auto ? energy.info.auto.reason : ""; textFormat: Text.PlainText; elide: Text.ElideRight; color: Theme.c("text_muted"); font.pixelSize: 11 }
                    }
                    NetworkSwitch {
                        id: autoSwitch
                        objectName: "power-auto"
                        Accessible.name: "Perfil automático"
                        onToggled: win.send("auto", checked ? "on" : "off")
                        Binding { target: autoSwitch; property: "checked"; value: !!energy.info.auto && energy.info.auto.enabled }
                    }
                }
                Label { Layout.fillWidth: true; visible: !!energy.info.needs_password; text: "El primer cambio de perfil pide tu contraseña; después ya no."; wrapMode: Text.Wrap; color: Theme.c("text_muted"); font.pixelSize: 11 }
            }
            ListView {
                id: list
                objectName: "power-actions"
                Layout.preferredHeight: count * 48 + Math.max(0, count - 1) * spacing
                Layout.minimumHeight: 0
                Layout.fillWidth: true
                Layout.fillHeight: true
                visible: !win.confirming
                clip: true
                spacing: 4
                currentIndex: -1
                model: win.state.entries || []
                keyNavigationWraps: true
                ScrollBar.vertical: ScrollBar {}
                Keys.onReturnPressed: { if (currentIndex >= 0) win.send("select", model[currentIndex].action) }
                Keys.onEnterPressed: { if (currentIndex >= 0) win.send("select", model[currentIndex].action) }
                delegate: Button {
                    id: row
                    required property var modelData
                    required property int index
                    objectName: "power-action-" + modelData.action
                    width: list.width
                    height: 48
                    Accessible.name: modelData.label
                    readonly property color ink: Theme.c(modelData.destructive ? "error" : "text")
                    onClicked: win.send("select", modelData.action)
                    contentItem: RowLayout {
                        spacing: 12
                        Image { source: "image://themeIcon/" + row.modelData.icon + "?tint=" + encodeURIComponent(row.ink); sourceSize.width: 21; sourceSize.height: 21; Layout.preferredWidth: 21; Layout.preferredHeight: 21 }
                        Label { Layout.fillWidth: true; text: row.modelData.label; color: row.ink; font.pixelSize: 13 }
                        Label { visible: row.modelData.destructive; text: "›"; color: Theme.c("text_muted"); font.pixelSize: 18 }
                    }
                    background: Rectangle {
                        radius: Theme.r(9)
                        color: row.down ? Qt.alpha(row.ink, .18) : row.hovered || row.visualFocus || (list.activeFocus && list.currentIndex === row.index) ? Qt.alpha(row.ink, .1) : Theme.surface("surface")
                        border.width: row.visualFocus || (list.activeFocus && list.currentIndex === row.index) ? 1 : 0
                        border.color: Theme.c("primary")
                        Behavior on color { ColorAnimation { duration: Theme.animMs } }
                    }
                }
            }
            ScrollView {
                id: confirmationScroll
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredHeight: confirmation.implicitHeight
                Layout.minimumHeight: 0
                contentWidth: availableWidth
                contentHeight: confirmation.implicitHeight
                visible: win.confirming
                clip: true
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                ColumnLayout {
                id: confirmation
                width: confirmationScroll.availableWidth
                height: implicitHeight
                spacing: 16
                Image {
                    Layout.alignment: Qt.AlignHCenter
                    source: "image://themeIcon/" + (win.state.pending === "logout" ? "system-log-out-symbolic" : win.state.pending === "reboot" ? "system-reboot-symbolic" : "system-shutdown-symbolic") + "?tint=" + encodeURIComponent(Theme.c("error"))
                    sourceSize.width: 42; sourceSize.height: 42
                    Layout.preferredWidth: 42; Layout.preferredHeight: 42
                }
                Label { Layout.fillWidth: true; text: (win.state.confirmation || [])[0] || "Confirmar acción"; font.pixelSize: 21; font.bold: true; color: Theme.c("text"); wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter }
                Label { Layout.fillWidth: true; text: "Guarda tu trabajo antes de continuar."; font.pixelSize: 12; color: Theme.c("text_muted"); wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter }
                NetworkButton { id: cancelButton; objectName: "power-cancel"; Layout.fillWidth: true; text: "Cancelar"; onClicked: win.send("cancel"); Keys.onReturnPressed: win.send("cancel"); Keys.onEnterPressed: win.send("cancel") }
                NetworkButton {
                    objectName: "power-confirm"
                    Layout.fillWidth: true
                    text: (win.state.confirmation || [])[1] || "Confirmar"
                    enabled: !!win.state.token
                    onClicked: win.send("confirm", win.state.pending, win.state.token)
                    Keys.onReturnPressed: win.send("confirm", win.state.pending, win.state.token)
                    Keys.onEnterPressed: win.send("confirm", win.state.pending, win.state.token)
                    contentItem: Text { text: parent.text; color: Theme.c("error"); font.bold: true; font.pixelSize: 13; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                    background: Rectangle { radius: Theme.r(9); color: Qt.alpha(Theme.c("error"), parent.down ? .28 : parent.hovered || parent.visualFocus ? .2 : .1); border.width: parent.visualFocus ? 1 : 0; border.color: Theme.c("error") }
                }
                }
            }
        }
    }
}
