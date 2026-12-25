import QtQuick
import QtQuick.Layouts
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0
import "components"

// «¿Mantener el cambio?» tras desactivar un monitor. Sale en un monitor que
// siga encendido y revierte solo al acabar la cuenta. Si esta ventana (o Jugoo)
// desaparece, revierte el vigilante de servicios/pantalla/monitores.py.
Window {
    id: win
    objectName: "jugoo-qt-monitor-confirm"
    title: "Jugoo Qt Monitor Confirm"
    width: 420
    height: 190
    color: "transparent"
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
    transientParent: null
    visible: false
    LayerShell.Window.scope: "shell-monitor-confirm"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.anchors: LayerShell.Window.AnchorNone
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive

    property var trial: ({})
    property real deadline: 0
    property int remaining: 0
    property real fraction: 1

    function sync() {
        var next = JSON.parse(CenterApi.monitorTrialJson || "{}")
        // Answered, it still says which one it was while it goes.
        trial = next.token ? next : Object.assign({}, trial, {token: ""})
        if (trial.token) {
            deadline = Date.now() + trial.seconds * 1000
            remaining = Math.ceil(trial.seconds)
            fraction = 1
            cable.dropped = false
            showDelay.restart()
        } else {
            showDelay.stop()
            if (visible) cable.leave()
        }
    }
    function resolve(keep) {
        if (!trial.token) return
        cable.dropped = keep
        CenterApi.resolveMonitorTrial(keep)
    }

    // Deja que el monitor desaparezca antes de elegir dónde mostrarse.
    Timer { id: showDelay; interval: 350; onTriggered: { if (!win.visible || cable.leaving) cable.arrive(); win.visible = true; revertButton.forceActiveFocus() } }
    Timer {
        running: !!win.trial.token
        interval: 100
        repeat: true
        onTriggered: {
            var left = Math.max(0, (win.deadline - Date.now()) / 1000)
            win.remaining = Math.ceil(left)
            win.fraction = left / win.trial.seconds
            if (win.remaining === 0)
                win.resolve(false)
        }
    }
    Connections {
        target: CenterApi
        function onMonitorTrialJsonChanged() { win.sync() }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
    }
    Component.onCompleted: { Theme.applyJson(CenterApi.themeJson); sync() }

    Unplug {
        id: cable
        objectName: "cable"
        z: 1
        anchors.fill: parent
        card: panel
        onGone: win.visible = false
    }
    Rectangle {
        id: panel
        anchors.fill: parent
        radius: Theme.r(16)
        color: Theme.c("background", "#12101f")
        border.width: 1
        border.color: Theme.c("accent", "#8b5cf6")
        focus: true
        Keys.onEscapePressed: win.resolve(false)

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 18
            spacing: 10
            Text {
                Layout.fillWidth: true
                text: "¿Mantener " + (win.trial.name || "el monitor") + " desactivado?"
                color: Theme.c("text", "#f2f0ff")
                font.pixelSize: 16
                font.bold: true
                elide: Text.ElideRight
            }
            Text {
                objectName: "monitor-countdown"
                Layout.fillWidth: true
                text: "Si no confirmas, se volverá a activar en " + win.remaining + " s."
                color: Theme.c("text_muted", "#a9a4d6")
                font.pixelSize: 12
                wrapMode: Text.WordWrap
            }
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 4
                radius: 2
                color: Theme.surface("surface_alt")
                Rectangle {
                    height: parent.height
                    radius: 2
                    width: parent.width * win.fraction
                    color: Theme.c("accent", "#8b5cf6")
                }
            }
            Item { Layout.fillHeight: true }
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Item { Layout.fillWidth: true }
                ThemedButton {
                    id: revertButton
                    objectName: "monitor-revert"
                    text: "Volver a activar"
                    onClicked: win.resolve(false)
                }
                ThemedButton {
                    objectName: "monitor-keep"
                    text: "Mantener desactivado"
                    primary: true
                    onClicked: win.resolve(true)
                }
            }
        }
    }
}
