import QtQuick
import QtQuick.Controls
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0
import "components"

Window {
    id: win
    objectName: "jugoo-qt-tray-menu"
    title: "Jugoo Qt Tray Menu"
    color: "transparent"
    transientParent: null
    flags: Qt.FramelessWindowHint
    visible: false
    readonly property bool wanted: !!state.visible && CenterApi.connected
    onWantedChanged: {
        if (!wanted) { if (!visible || !emergence.leave()) visible = false; return }
        if (!visible || emergence.leaving) emergence.appear(anchor[0] + anchor[2] / 2 - (screen ? screen.virtualX : 0) - left)
        visible = true
    }
    Emerge {
        id: emergence
        objectName: "emerge"
        panel: win.sheet
        target: "tray"
        onGone: win.visible = false
    }
    readonly property Item sheet: panel
    width: 270
    height: Math.min((screen ? screen.height : 1080) - top - 8, Math.max(50, body.height + 16))
    LayerShell.Window.scope: "shell-tray-menu"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.screen: CenterApi.barScreen
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: wanted ? LayerShell.Window.KeyboardInteractivityExclusive : LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.margins: CenterApi.trayMenuMargins(left, top)
    property var state: ({visible: false, items: [], anchor: [0,0,1,1]})
    property var path: []
    readonly property var anchor: state.anchor || [0,0,1,1]
    readonly property int left: Math.max(0, Math.min((screen ? screen.width : 1920) - width, anchor[0] - (screen ? screen.virtualX : 0)))
    readonly property int top: Math.max(0, Math.max(anchor[1] + anchor[3], state.bar_bottom || 0) + 2 - (screen ? screen.virtualY : 0))
    property var items: []
    function event(kind, extra) {
        CenterApi.barEvent(JSON.stringify(Object.assign({kind: kind, generation: state.generation}, extra || {})))
    }
    function reloadItems() {
        var current = state.items || []
        for (var i = 0; i < path.length; i++) {
            var found = current.find(function(item) { return item.id === path[i] })
            if (!found) { path = path.slice(0, i); break }
            current = found.children || []
        }
        items = current
    }
    function reload() {
        var next = JSON.parse(CenterApi.barMenuJson || "{}")
        if (next.generation !== state.generation || next.address !== state.address) path = []
        // Closed, it keeps its rows while it rolls up.
        if (!next.visible) { state = Object.assign({}, state, {visible: false}); return }
        state = next
        reloadItems()
        if (wanted) { requestActivate(); Qt.callLater(function() { content.forceActiveFocus(); win.report() }) }
    }
    function report() {
        if (wanted && screen) event("menu_geometry", {rect: [Math.round(screen.virtualX + left), Math.round(screen.virtualY + top), width, height]})
    }
    onHeightChanged: Qt.callLater(report)
    onVisibleChanged: if (visible) Qt.callLater(report)
    Connections { target: CenterApi; function onBarMenuJsonChanged() { win.reload() } }
    Component.onCompleted: reload()
    Rectangle {
        id: panel
        anchors.fill: parent
        radius: Theme.r(12); color: "transparent"
        border.width: 1
        ThemeSurface {
            anchors.fill: parent
            z: -1
            radius: Theme.r(12)
            drawRim: false
        }
        border.color: Theme.c("border")
        ScrollView {
            id: content
            anchors.fill: parent; anchors.margins: 8
            clip: true
            Keys.onEscapePressed: win.event("menu_close", {})
            Column {
                id: body
                width: win.width - 16; spacing: 2
                Button {
                    visible: win.path.length > 0
                    width: parent.width; height: visible ? 30 : 0
                    text: "‹ Volver"
                    onClicked: { win.path = win.path.slice(0, -1); win.reloadItems() }
                }
                Text {
                    visible: win.items.length === 0
                    text: "Cargando…"; color: Theme.c("text_muted"); padding: 10
                }
                Repeater {
                    id: menuRows
                    model: win.items.length
                    delegate: Button {
                        id: row
                        required property int index
                        property var entry: win.items[index]
                        width: body.width; height: entry.separator ? 8 : 31
                        enabled: !entry.separator && entry.enabled
                        opacity: enabled || entry.separator ? 1 : 0.5
                        text: entry.label.replace(/_([^_])/g, "$1").replace(/__/g, "_")
                        background: Rectangle {
                            radius: Theme.r(6)
                            color: row.hovered ? Theme.c("surface_hover", Theme.surface("surface")) : "transparent"
                            Rectangle { visible: row.entry.separator; anchors.centerIn: parent; width: parent.width - 8; height: 1; color: Theme.c("border") }
                        }
                        contentItem: Row {
                            spacing: 7
                            Text { width: 16; text: row.entry.toggle ? (row.entry.checked ? "✓" : "○") : ""; color: Theme.c("accent"); font.pixelSize: 13 }
                            Image { width: row.entry.icon ? 16 : 0; height: 16; sourceSize.width: 16; sourceSize.height: 16; source: row.entry.icon ? "image://themeIcon/" + encodeURIComponent(row.entry.icon) : ""; anchors.verticalCenter: parent.verticalCenter }
                            Text { width: body.width - 78; text: row.text; color: Theme.c("text"); textFormat: Text.PlainText; elide: Text.ElideRight; font.pixelSize: 12; anchors.verticalCenter: parent.verticalCenter }
                            Text { text: row.entry.submenu ? "›" : ""; color: Theme.c("text_muted"); anchors.verticalCenter: parent.verticalCenter }
                        }
                        Keys.onDownPressed: {
                            var next = menuRows.itemAt((index + 1) % menuRows.count)
                            if (next) next.forceActiveFocus()
                        }
                        Keys.onUpPressed: {
                            var prev = menuRows.itemAt((index + menuRows.count - 1) % menuRows.count)
                            if (prev) prev.forceActiveFocus()
                        }
                        onClicked: {
                            if (entry.submenu) {
                                win.event("menu_open", {id: entry.id})
                                win.path = win.path.concat([entry.id]); win.reloadItems()
                            } else win.event("menu_activate", {id: entry.id})
                        }
                    }
                }
            }
        }
    }
}
