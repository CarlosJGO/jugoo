import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

// Configuración → Pantalla y bloqueo → Monitores.
// Resolución y escala por monitor. "Automático" no escribe regla: manda
// config/monitors.lua de hyprConfig (highres = la resolución más alta).
Rectangle {
    id: root
    property var monitors: []
    property var scales: ["auto"]
    property string statusText: ""
    property bool statusError: false

    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: content.implicitHeight + 20
    Layout.fillWidth: true

    function reload() {
        try {
            var data = JSON.parse(CenterApi.monitorsJson() || "{}")
            monitors = data.monitors || []
            scales = (data.scales && data.scales.length) ? data.scales : ["auto"]
        } catch (e) {
            monitors = []
        }
    }

    // [{value, label}] for one monitor: automatic options first, then real modes.
    function modeChoices(mon) {
        var list = [
            { value: "auto", label: "Automático — la más alta" + (mon.highest ? " (" + prettyMode(mon.highest) + ")" : "") },
            { value: "highrr", label: "Mayor frecuencia de refresco" }
        ]
        var modes = mon.modes || []
        for (var i = 0; i < modes.length; ++i)
            list.push({ value: modes[i], label: prettyMode(modes[i]) })
        // A saved mode the monitor no longer offers stays visible so it can be changed.
        if (mon.mode && mon.mode !== "auto" && mon.mode !== "highrr" && modes.indexOf(mon.mode) < 0)
            list.push({ value: mon.mode, label: prettyMode(mon.mode) + " (no disponible)" })
        return list
    }

    function prettyMode(mode) {
        var parts = String(mode).split("@")
        if (parts.length < 2)
            return parts[0].replace("x", " × ")
        return parts[0].replace("x", " × ") + " · " + Math.round(parseFloat(parts[1])) + " Hz"
    }

    function scaleLabel(value) {
        return value === "auto" ? "Escala automática" : "Escala " + value + "×"
    }

    function apply(name, mode, scale) {
        var error = CenterApi.setMonitorMode(name, mode, scale)
        statusError = !!error
        statusText = error ? error : "Aplicado. Si la pantalla no se ve bien, vuelve a Automático."
        reload()
    }

    function setEnabled(name, enabled) {
        var error = enabled ? CenterApi.enableMonitor(name) : CenterApi.disableMonitor(name)
        statusError = !!error
        statusText = error ? error : enabled ? name + " activado."
                                             : "Confirma en la ventana que acaba de salir o " + name + " se volverá a activar."
        reload()
    }

    Component.onCompleted: reload()
    Connections {
        target: CenterApi
        // Cambio confirmado, revertido o monitor recién (des)activado.
        function onMonitorsChanged() { settle.restart() }
        function onMonitorTrialJsonChanged() {
            if (CenterApi.monitorTrialJson === "{}" && !root.statusError)
                root.statusText = ""
        }
    }
    // Hyprland tarda un instante en aplicar la recarga.
    Timer { id: settle; interval: 600; onTriggered: root.reload() }

    ColumnLayout {
        id: content
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        spacing: 8

        RowLayout {
            Layout.fillWidth: true
            Text {
                Layout.fillWidth: true
                text: "Monitores"
                color: Theme.c("text", "#f2f0ff")
                font.pixelSize: 13
                font.bold: true
            }
            ThemedButton {
                text: "Detectar"
                iconName: "view-refresh-symbolic"
                onClicked: {
                    root.statusText = ""
                    root.reload()
                }
            }
        }
        Text {
            text: "Automático usa siempre la resolución más alta que ofrece cada monitor, también al conectar uno nuevo. Elige un modo solo si quieres fijarlo en este equipo."
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }

        Text {
            visible: root.monitors.length === 0
            text: "No se detectaron monitores (¿Hyprland en marcha?)."
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
        }

        Repeater {
            model: root.monitors
            delegate: Rectangle {
                id: card
                required property var modelData
                readonly property var choices: root.modeChoices(modelData)
                Layout.fillWidth: true
                objectName: "monitor-" + modelData.name
                radius: Theme.r(10)
                color: Theme.surface("surface")
                border.width: 1
                border.color: Theme.c("border", "#3a3358")
                implicitHeight: cardContent.implicitHeight + 16

                ColumnLayout {
                    id: cardContent
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: 8
                    spacing: 6

                    RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    Text {
                        Layout.fillWidth: true
                        text: card.modelData.name + (card.modelData.description ? " — " + card.modelData.description : "")
                        color: Theme.c("text", "#f2f0ff")
                        font.pixelSize: 12
                        font.bold: true
                        elide: Text.ElideRight
                    }
                    ThemedButton {
                        objectName: "toggle-" + card.modelData.name
                        text: card.modelData.disabled ? "Activar" : "Desactivar"
                        primary: !!card.modelData.disabled
                        enabled: !!card.modelData.disabled || !!card.modelData.can_disable
                        onClicked: root.setEnabled(card.modelData.name, !!card.modelData.disabled)
                    }
                    }
                    Text {
                        Layout.fillWidth: true
                        text: card.modelData.disabled
                              ? "Desactivado"
                              : "Ahora: " + root.prettyMode(card.modelData.current) + " · escala " + card.modelData.current_scale + "×"
                                + (card.modelData.can_disable ? "" : " · es el único encendido, no se puede desactivar")
                        color: Theme.c("text_muted", "#a9a4d6")
                        font.pixelSize: 11
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        ThemedCombo {
                            objectName: "mode-" + card.modelData.name
                            Layout.fillWidth: true
                            model: card.choices.map(function (c) { return c.label })
                            currentIndex: {
                                for (var i = 0; i < card.choices.length; ++i)
                                    if (card.choices[i].value === card.modelData.mode)
                                        return i
                                return 0
                            }
                            onActivated: function (index) {
                                root.apply(card.modelData.name, card.choices[index].value, card.modelData.scale)
                            }
                        }
                        ThemedCombo {
                            objectName: "scale-" + card.modelData.name
                            implicitWidth: 170
                            model: root.scales.map(root.scaleLabel)
                            currentIndex: Math.max(0, root.scales.indexOf(card.modelData.scale))
                            onActivated: function (index) {
                                root.apply(card.modelData.name, card.modelData.mode, root.scales[index])
                            }
                        }
                    }
                }
            }
        }

        Text {
            Layout.fillWidth: true
            visible: root.statusText.length > 0
            text: root.statusText
            wrapMode: Text.WordWrap
            font.pixelSize: 11
            color: root.statusError ? Theme.c("error", "#f87171") : Theme.c("success", "#34d399")
        }
    }

    component ThemedCombo: ComboBox {
        id: box
        implicitWidth: 220
        contentItem: Text {
            leftPadding: 10
            rightPadding: box.indicator.width + 8
            text: box.displayText
            color: Theme.c("text", "#f2f0ff")
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
        background: Rectangle {
            radius: Theme.r(10)
            color: Theme.surface("surface_alt")
            border.width: 1
            border.color: box.activeFocus ? Theme.c("accent", "#8b5cf6") : Theme.c("border", "#3a3358")
        }
        popup: Popup {
            y: box.height
            width: box.width
            implicitHeight: Math.min(260, contentItem.implicitHeight + 2)
            padding: 1
            contentItem: ListView {
                clip: true
                implicitHeight: contentHeight
                model: box.popup.visible ? box.delegateModel : null
                currentIndex: box.highlightedIndex
                ScrollBar.vertical: ScrollBar {}
            }
            background: Rectangle {
                radius: Theme.r(10)
                color: Theme.surface("surface")
                border.color: Theme.c("border", "#3a3358")
                border.width: 1
            }
        }
        delegate: ItemDelegate {
            required property var modelData
            required property int index
            width: box.width
            contentItem: Text {
                text: modelData
                color: Theme.c("text", "#f2f0ff")
                elide: Text.ElideRight
                verticalAlignment: Text.AlignVCenter
            }
            highlighted: box.highlightedIndex === index
            background: Rectangle {
                color: highlighted ? Qt.alpha(Theme.c("accent"), 0.28) : "transparent"
            }
        }
    }
}
