import QtQuick
import QtQuick.Window
import QtQuick.Controls
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import "bar"
import "components"

Window {
    id: win
    objectName: "jugoo-qt-bar"
    title: "Jugoo Qt Bar"
    color: Theme.c("background")
    transientParent: null
    flags: Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus
    visible: !!state.enabled && CenterApi.connected
    LayerShell.Window.screen: CenterApi.barScreen
    width: screen ? screen.width : 1920
    height: state.height || 55
    LayerShell.Window.scope: "shell"
    LayerShell.Window.layer: LayerShell.Window.LayerTop
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
    LayerShell.Window.exclusionZone: Math.max(0, height - (state.retract || 0))
    LayerShell.Window.margins: CenterApi.barMargins(topOffset)
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.activateOnShow: false
    property var state: ({enabled: false, media: {}, cat: {}, workspaces: [], tray: [], network: {}, bluetooth: {}, battery: {}, sound: {}, clock: {}, tasks: {}, stats: {}})
    property var spectrum: ({visible: false, bars: []})
    readonly property int topOffset: (state.top_margin || 0) - (state.retract || 0)
    property var buttons: [radial, sound, network, bluetooth, tasks, clock, settings, power]

    function itemRect(item) {
        var p = item.mapToItem(win.contentItem, 0, 0)
        return [Math.round(win.screen.virtualX + p.x), Math.round(win.screen.virtualY + topOffset + p.y), Math.max(1, Math.round(item.width)), Math.max(1, Math.round(item.height))]
    }
    function send(kind, target, button, rect, extra) {
        var payload = Object.assign({kind: kind, target: target, button: button}, extra || {})
        if (rect) { payload.rect = rect; payload.x = rect[0] + Math.round(rect[2]/2); payload.y = rect[1] + rect[3] }
        CenterApi.barEvent(JSON.stringify(payload))
    }
    function scheduleLayout() { layoutTimer.restart() }
    function reportLayout() {
        if (!visible || !screen) return
        var anchors = {media: itemRect(media)}
        for (var i = 0; i < buttons.length; ++i) {
            var b = buttons[i]
            if (b.visible) anchors[b.target] = itemRect(b)
        }
        workspaces.report(anchors)
        stats.report(anchors)
        tray.report(anchors)
        CenterApi.barEvent(JSON.stringify({kind: "layout", monitor: screen.name,
            monitor_rect: [Math.round(screen.virtualX), Math.round(screen.virtualY), Math.round(screen.width), Math.round(screen.height)],
            geometry: [Math.round(screen.virtualX), Math.round(screen.virtualY + topOffset), Math.round(width), Math.round(height)], anchors: anchors}))
    }
    function reload() {
        state = JSON.parse(CenterApi.barJson || "{}")
        Theme.applyJson(JSON.stringify(state.theme || {}))
        scheduleLayout()
    }
    Timer { id: layoutTimer; interval: 20; onTriggered: win.reportLayout() }
    onWidthChanged: scheduleLayout()
    onHeightChanged: scheduleLayout()
    onScreenChanged: scheduleLayout()
    onVisibleChanged: scheduleLayout()
    Component.onCompleted: reload()
    Connections {
        target: CenterApi
        function onBarJsonChanged() { win.reload() }
        function onBarSpectrumJsonChanged() { win.spectrum = JSON.parse(CenterApi.barSpectrumJson || "{}") }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
    }
    ThemeSurface {
        objectName: "bar-theme-surface"
        anchors.fill: parent
        drawRim: true
    }
    Row {
        id: left
        x: 2; height: parent.height; spacing: 8
        onWidthChanged: win.scheduleLayout()
        MediaBlock { id: media; anchors.verticalCenter: parent.verticalCenter; bar: win; payload: win.state.media || ({}) }
        BarButton { id: radial; anchors.verticalCenter: parent.verticalCenter; bar: win; target: "radial"; icon: "view-app-grid-symbolic"; tooltip: "Aplicaciones fijadas · clic derecho para administrar"; chrome: true }
        KeyboardCat {
            objectName: "bar-keyboard-cat"
            visible: !!win.state.cat && !!win.state.cat.enabled
            width: visible ? 51 : 0; height: parent.height
            typing: !!win.state.cat && !!win.state.cat.typing
            source: win.state.cat ? win.state.cat.source || "" : ""
        }
    }
    Row {
        id: right
        anchors.right: parent.right; anchors.rightMargin: 4
        anchors.verticalCenter: parent.verticalCenter
        spacing: 8
        onWidthChanged: win.scheduleLayout()
        TrayIcons {
            id: tray
            bar: win
            items: win.state.tray || []
            stacked: !!win.state.tray_stacked
            anchors.verticalCenter: parent.verticalCenter
        }
        Rectangle {
            width: status.width + 4; height: 51; radius: 0
            anchors.verticalCenter: parent.verticalCenter
            color: Theme.surface("surface"); border.width: 0; border.color: Theme.c("border")
            Row {
                id: status
                anchors.centerIn: parent; spacing: 2
                BarButton { id: sound; radius: 0; width: 26; height: 49; iconSize: 17; bar: win; target: "sound"; icon: win.state.sound ? win.state.sound.icon || "" : ""; badge: win.state.sound ? win.state.sound.unread || 0 : 0; tooltip: "Sonido y notificaciones"; ink: win.state.sound && win.state.sound.paused ? Theme.c("warning") : win.state.sound && win.state.sound.muted ? Theme.c("error") : Theme.c("primary") }
                BarButton { id: network; radius: 0; bar: win; target: "network"; visible: !!icon; width: visible ? 26 : 0; height: 49; iconSize: 17; icon: win.state.network ? win.state.network.icon || "" : ""; tooltip: win.state.network ? win.state.network.tooltip || "" : ""
                    ink: Theme.networkInk(win.state.network ? win.state.network.state : "")
                    pulse: !!win.state.network && win.state.network.state === "connecting"
                }
                BarButton { id: bluetooth; radius: 0; width: 26; height: 49; iconSize: 17; bar: win; target: "bluetooth"; icon: win.state.bluetooth ? win.state.bluetooth.icon || "" : ""; tooltip: win.state.bluetooth ? win.state.bluetooth.tooltip || "" : ""; ink: Theme.bluetoothInk(win.state.bluetooth ? win.state.bluetooth.state : ""); pulse: !!win.state.bluetooth && win.state.bluetooth.state === "discovering" }
                Row {
                    id: battery
                    readonly property var info: win.state.battery || ({})
                    readonly property color ink: Theme.batteryInk(info.state || "")
                    visible: !!info.visible
                    height: 49; spacing: 1; leftPadding: 2; rightPadding: 4
                    Accessible.name: info.tooltip || ""
                    Image {
                        anchors.verticalCenter: parent.verticalCenter
                        width: 17; height: 17
                        sourceSize.width: width; sourceSize.height: height
                        source: battery.info.icon ? "image://themeIcon/" + encodeURIComponent(battery.info.icon) + "?tint=" + encodeURIComponent(battery.ink) : ""
                        fillMode: Image.PreserveAspectFit
                    }
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        text: (battery.info.percent !== undefined ? battery.info.percent : "") + "%"
                        color: battery.ink; font.pixelSize: 11; font.weight: Font.DemiBold
                    }
                }
            }
        }
        StatsBlock { id: stats; anchors.verticalCenter: parent.verticalCenter; bar: win; payload: win.state.stats || ({}) }
        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: dateRow.width + 8; height: 40; radius: Theme.r(11)
            color: Theme.surface("surface"); border.width: 1; border.color: Theme.c("border")
            Row {
                id: dateRow
                anchors.centerIn: parent; spacing: 5
                BarButton {
                    id: tasks; bar: win; target: "tasks"; icon: "view-list-symbolic"; tooltip: "Tareas · " + (win.state.tasks ? win.state.tasks.status || "" : "")
                    badge: win.state.tasks ? win.state.tasks.count || 0 : 0
                    ink: win.state.tasks && win.state.tasks.status === "alive" ? Theme.c("success") : Theme.c("info")
                }
                BarButton {
                    id: clock; bar: win; target: "clock"; tooltip: "Calendario y tareas"; width: Math.max(95, clockTime.implicitWidth + 6, clockDate.implicitWidth + 6)
                    Column {
                        anchors.centerIn: parent
                        Text { id: clockTime; anchors.horizontalCenter: parent.horizontalCenter; text: win.state.clock ? win.state.clock.time || "" : ""; color: Theme.c("text"); font.pixelSize: 12; font.weight: Font.DemiBold }
                        Text { id: clockDate; anchors.horizontalCenter: parent.horizontalCenter; text: win.state.clock ? win.state.clock.date || "" : ""; color: Theme.c("text_muted"); font.pixelSize: 10 }
                    }
                }
            }
        }
        BarButton {
            id: settings; bar: win; target: "settings"; tooltip: "Configuraciones"; chrome: true
            Canvas {
                anchors.centerIn: parent; width: 25; height: 25
                property color ink: Theme.c("accent")
                onInkChanged: requestPaint()
                onPaint: {
                    var c = getContext("2d"); c.reset(); c.strokeStyle = ink; c.lineWidth = 1.5
                    c.beginPath(); c.ellipse(1, 8, 23, 9); c.stroke()
                    c.beginPath(); c.arc(12.5, 12.5, 7, 0, Math.PI * 2); c.stroke()
                    c.fillStyle = Theme.c("background"); c.beginPath(); c.arc(12.5, 12.5, 4, 0, Math.PI*2); c.fill()
                }
            }
        }
        BarButton { id: power; bar: win; target: "power"; icon: "system-shutdown-symbolic"; tooltip: "Sesión · clic derecho: centro de control"; chrome: true; ink: Theme.c("error") }
    }
    Flickable {
        id: workspaceViewport
        x: left.x + left.width + 8
        width: Math.max(0, right.x - x - 8)
        height: 44; anchors.verticalCenter: parent.verticalCenter
        contentWidth: workspaces.width; contentHeight: height
        clip: true; boundsBehavior: Flickable.StopAtBounds
        interactive: contentWidth > width
        WorkspaceStrip {
            id: workspaces
            bar: win; workspaces: win.state.workspaces || []
            x: Math.max(0, (workspaceViewport.width - width) / 2)
            anchors.verticalCenter: parent.verticalCenter
        }
        onContentXChanged: win.scheduleLayout()
    }
}
