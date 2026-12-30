import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0
import "components"

// Jugoo speaking (QtAssistant): it never takes the keyboard, waits while the
// pointer is over it and a click sends it away.
Window {
    id: win
    objectName: "jugoo-qt-assistant"
    title: "Jugoo Qt Assistant"
    property var state: ({})
    readonly property int margin: 14
    readonly property int wide: state.width || 420
    readonly property int tall: Math.max(80, Math.min(state.max_height || 420, Math.ceil(column.implicitHeight) + 2 * margin))
    width: wide; minimumWidth: wide; maximumWidth: wide
    height: tall; minimumHeight: tall; maximumHeight: tall
    color: "transparent"
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus
    transientParent: null
    visible: false
    LayerShell.Window.scope: "shell-assistant"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.screen: CenterApi.barScreen
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop
    LayerShell.Window.margins: CenterApi.barMargins(state.top || 56)
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.activateOnShow: false

    function reload() {
        var next = JSON.parse(CenterApi.assistantJson || "{}")
        if (!next.visible) {    // it keeps what it said while it goes
            if (visible && !say.leaving) say.leave()
            return
        }
        var other = !visible || say.leaving || next.id !== state.id
        state = next
        if (!other) return
        scroll.contentY = 0
        say.arrive()
        visible = true
        if (hover.hovered) tell("hover", true)     // the pointer was already there
    }
    function tell(kind, inside) { if (!say.leaving) CenterApi.toastEvent(state.id, kind, inside, "") }
    Connections {
        target: CenterApi
        function onAssistantJsonChanged() { win.reload() }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
    }
    Component.onCompleted: { Theme.applyJson(CenterApi.themeJson); reload() }

    Say {
        id: say
        objectName: "say"
        z: 1
        anchors.fill: parent
        card: card
        corner: card.radius
        onGone: win.visible = false
    }
    ThemeSurface {
        id: card
        anchors.fill: parent
        radius: Theme.r(16)
        clip: true
        HoverHandler { id: hover; onHoveredChanged: win.tell("hover", hovered) }
        TapHandler { onTapped: win.tell("close", false) }
        ColumnLayout {
            id: column
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: win.margin }
            height: win.tall - 2 * win.margin
            spacing: 10
            RowLayout {
                spacing: 10
                Image {
                    Layout.preferredWidth: 32; Layout.preferredHeight: 32
                    sourceSize: Qt.size(64, 64)
                    fillMode: Image.PreserveAspectFit
                    source: {
                        var icon = win.state.icon_name || win.state.app_icon || "dialog-information-symbolic"
                        return win.state.image_url || (icon.indexOf("/") === 0 ? "file://" + icon : "image://themeIcon/" + encodeURIComponent(icon)
                                                       + (/-symbolic$/.test(icon) ? "?tint=" + encodeURIComponent(Theme.c("accent")) : ""))
                    }
                }
                ColumnLayout {
                    spacing: 1
                    Label { Layout.fillWidth: true; text: win.state.app_name || "Jugoo"; textFormat: Text.PlainText; elide: Text.ElideRight; color: Theme.c("text"); font.pixelSize: 14; font.bold: true }
                    Label { objectName: "assistant-subtitle"; Layout.fillWidth: true; text: win.state.subtitle || ""; textFormat: Text.PlainText; elide: Text.ElideRight; color: Theme.c("text_muted"); font.pixelSize: 11 }
                }
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                implicitHeight: Math.min(win.state.message_max || 300, message.implicitHeight) + 20
                radius: Theme.r(12)
                color: Theme.surface("surface_alt")
                Flickable {
                    id: scroll
                    objectName: "assistant-scroll"
                    anchors { fill: parent; margins: 10 }
                    contentHeight: message.implicitHeight
                    clip: true
                    interactive: contentHeight > height
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar { policy: scroll.interactive ? ScrollBar.AsNeeded : ScrollBar.AlwaysOff }
                    Label { id: message; objectName: "assistant-message"; width: scroll.width - 8; text: win.state.text || ""; textFormat: Text.PlainText; wrapMode: Text.Wrap; color: Theme.c("text"); font.pixelSize: 13; lineHeight: 1.15 }
                }
            }
            Label { Layout.fillWidth: true; text: win.state.origin || ""; textFormat: Text.PlainText; horizontalAlignment: Text.AlignRight; elide: Text.ElideRight; color: Theme.c("text_muted"); font.pixelSize: 10 }
        }
    }
}
