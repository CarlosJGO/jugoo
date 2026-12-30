import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import stage 1.0
import "components"

// What sounds or listens in a workspace (QtWorkspacePopup): volume, mute and
// device of each one. The devices unfold in this same window.
BarPopup {
    id: win
    panelView: "workspace"
    title: "Jugoo Qt Workspace Audio"
    property string choosing: ""    // the stream whose devices are unfolded
    property var apps: []
    // The list waits while a volume is dragged: a new one would take the slider from the hand.
    property bool dragging: false
    function follow() { if (!dragging && !settle.running) apps = state.apps || [] }
    onStateChanged: follow()
    onDraggingChanged: if (!dragging) settle.restart()
    Timer { id: settle; interval: 200; onTriggered: win.follow() }     // what the hand left has arrived by then
    // Its icon in the bar is the workspace it was asked for.
    onOpened: { choosing = ""; dragging = false; if (Stage.actors.workspace) Stage.actors.workspace.called = state.workspace }
    unfolded: apps.some(app => app.streams.some(stream => stream.id === choosing))
    onFold: choosing = ""
    // Not in the row that asks for it: folding the list destroys it.
    function route(id, device) { choosing = ""; act("device", {id: id, other: device}) }

    component Line: Label {
        Layout.fillWidth: true
        textFormat: Text.PlainText; elide: Text.ElideRight; maximumLineCount: 1
        color: Theme.c("text_muted"); font.pixelSize: 11
    }

    Line { objectName: "workspace-heading"; text: "Audio · workspace " + (win.state.workspace || ""); font.weight: Font.DemiBold }
    Line { objectName: "workspace-empty"; visible: !win.apps.length; text: "Sin audio activo en este workspace"; font.pixelSize: 12; topPadding: 6; bottomPadding: 6 }
    Flickable {
        id: scroll
        visible: win.apps.length > 0
        Layout.fillWidth: true
        Layout.preferredHeight: Math.min(500, rows.implicitHeight)
        contentHeight: rows.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { policy: scroll.contentHeight > scroll.height ? ScrollBar.AsNeeded : ScrollBar.AlwaysOff }
        ColumnLayout {
            id: rows
            width: scroll.width
            spacing: 8
            Repeater {
                // How many, not which: they stay, with their focus, when only a volume changes.
                model: win.apps.length
                delegate: Rectangle {
                    id: card
                    required property int index
                    readonly property var app: win.apps[index] || ({name: "", icon: "", streams: []})
                    Layout.fillWidth: true
                    implicitHeight: body.implicitHeight + 20
                    radius: Theme.r(12)
                    color: Theme.surface("surface_alt")
                    ColumnLayout {
                        id: body
                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 10 }
                        spacing: 6
                        RowLayout {
                            spacing: 8
                            Image { Layout.preferredWidth: 20; Layout.preferredHeight: 20; sourceSize: Qt.size(40, 40); source: !card.app.icon ? "" : card.app.icon.indexOf("/") === 0 ? "file://" + card.app.icon : "image://themeIcon/" + encodeURIComponent(card.app.icon) }
                            Line { text: card.app.name; color: Theme.c("text"); font.pixelSize: 13; font.bold: true }
                        }
                        Repeater {
                            model: card.app.streams.length
                            delegate: ColumnLayout {
                                id: role
                                required property int index
                                readonly property var stream: card.app.streams[index] || ({id: "", volume: 0})
                                readonly property bool open: !!stream.id && win.choosing === stream.id
                                readonly property var devices: (stream.capture ? win.state.inputs : win.state.outputs) || []
                                spacing: 2
                                RowLayout {
                                    spacing: 8
                                    Line { text: (role.stream.capture ? "Entrada" : "Salida") + (role.stream.title ? " · " + role.stream.title : "") }
                                    Line { objectName: "workspace-percent-" + role.stream.id; Layout.fillWidth: false; text: Math.round(slider.value * 100) + "%"; font.pixelSize: 10 }
                                }
                                RowLayout {
                                    spacing: 6
                                    IconKey {
                                        objectName: "workspace-mute-" + role.stream.id
                                        implicitWidth: 28
                                        lit: !!role.stream.muted
                                        glyph: role.stream.capture ? (role.stream.muted ? "microphone-sensitivity-muted-symbolic" : "microphone-sensitivity-high-symbolic")
                                                                   : (role.stream.muted ? "audio-volume-muted-symbolic" : "audio-volume-high-symbolic")
                                        text: role.stream.muted ? "Quitar el silencio" : "Silenciar"
                                        onClicked: win.act("mute", {id: role.stream.id})
                                    }
                                    ThemedSlider {
                                        id: slider
                                        objectName: "workspace-volume-" + role.stream.id
                                        source: win.apps
                                        told: Math.min(1, role.stream.volume)
                                        Accessible.name: "Volumen de " + card.app.name
                                        onPressedChanged: win.dragging = pressed
                                        onMoved: win.act("volume", {id: role.stream.id, value: value})
                                    }
                                }
                                AbstractButton {
                                    id: device
                                    objectName: "workspace-device-" + role.stream.id
                                    Layout.fillWidth: true
                                    implicitHeight: 26
                                    enabled: role.devices.length > 0
                                    hoverEnabled: true
                                    Accessible.name: "Dispositivo: " + (role.stream.device_name || "")
                                    onClicked: win.choosing = role.open ? "" : role.stream.id
                                    background: Rectangle { radius: Theme.r(8); color: device.hovered || device.visualFocus ? Theme.surface("surface_hover") : "transparent" }
                                    contentItem: RowLayout {
                                        Line { Layout.leftMargin: 8; text: role.stream.device_name || "" }
                                        Label { Layout.rightMargin: 8; text: "▾"; rotation: role.open ? 180 : 0; color: Theme.c("text_muted") }
                                    }
                                }
                                Repeater {
                                    model: role.open ? role.devices : []
                                    delegate: AbstractButton {
                                        id: choice
                                        required property var modelData
                                        readonly property bool current: modelData.id === role.stream.device
                                        objectName: "workspace-choice-" + modelData.id
                                        Layout.fillWidth: true
                                        implicitHeight: 28
                                        hoverEnabled: true
                                        Accessible.name: modelData.name
                                        onClicked: win.route(role.stream.id, modelData.id)
                                        background: Rectangle { radius: Theme.r(8); color: choice.hovered || choice.visualFocus ? Theme.surface("surface_hover") : choice.current ? Qt.alpha(Theme.c("accent"), 0.16) : "transparent" }
                                        contentItem: Line { leftPadding: 16; verticalAlignment: Text.AlignVCenter; text: choice.modelData.name; color: Theme.c(choice.current ? "accent" : "text") }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
