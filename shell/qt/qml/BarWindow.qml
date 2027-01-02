import QtQuick
import QtQuick.Window
import QtQuick.Controls
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0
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
    // Reserved strip follows the retract target once (not every frame); the
    // fullscreen slide keeps it whole so tiled windows stay put.
    // The compositor adds the margin to it: the entrance is
    // discounted, or every window would bounce with the bar.
    LayerShell.Window.exclusionZone: (state.retract_keep_zone ? height : Math.max(0, height - (state.retract || 0))) + entranceLift
    LayerShell.Window.margins: CenterApi.barMargins(topOffset)
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.activateOnShow: false
    property var state: ({enabled: false, media: {}, cat: {}, downloads: {}, workspaces: [], tray: [], network: {}, bluetooth: {}, battery: {}, sound: {}, clock: {}, tasks: {}, stats: {}})
    // Sections that change on their own (bar.live); the rest of the bar stays put.
    property var live: ({cat: {}, downloads: {}, stats: {}})
    property var spectrum: ({visible: false, bars: []})
    // The host sends retract targets; the slide runs here on Qt's render loop
    // so it stays smooth even while the shell's main thread is busy.
    property real retractShown: 0
    property real retractTarget: 0
    NumberAnimation {
        id: retractSlide
        target: win; property: "retractShown"
        easing.type: Easing.OutCubic
    }
    function syncRetract() {
        var next = state.retract || 0
        if (next === retractTarget)
            return
        retractTarget = next
        retractSlide.stop()
        var ms = state.retract_ms || 0
        if (!visible || ms <= 0) {
            retractShown = next
            return
        }
        retractSlide.from = retractShown
        retractSlide.to = next
        retractSlide.duration = ms
        retractSlide.start()
    }
    readonly property int entranceLift: entrance.item ? Math.round(entrance.item.lift) : 0
    readonly property int topOffset: (state.top_margin || 0) - Math.round(retractShown) - entranceLift
    // The compositor only sees a new margin with the next frame, and moving the
    // surface does not dirty the scene: ask for that frame.
    onTopOffsetChanged: update()
    // Each time the bar appears (login, restart) it puts itself together; then
    // the loader is empty and nothing of it remains.
    Loader {
        id: entrance
        objectName: "bar-entrance"
        anchors.fill: parent
        active: false
        sourceComponent: BarEntrance {
            barHeight: win.state.height || 55
            pieces: [
                {item: radialBox, style: "hit"}, {item: cronoBox, style: "fade"}, {item: mediaBox, style: "fromRight"},
                {item: workspacesBox, style: "fade"}, {item: dateBox, style: "flip"},
                {item: catHolder, style: win.catArrival}, {item: statusBox, style: "rise"},
                {item: trayBox, style: "fromLeft"}, {item: statsBox, style: "stretch"},
                {item: settingsBox, style: "roll"},
                // Waits for the gear to stop, to be the last blow.
                {item: powerBox, style: "stamp", wait: 420}
            ]
            onArriving: item => { if (item === catHolder) CenterApi.barCue("cat_arrives") }
            onFinished: { entrance.active = false; win.scheduleLayout() }
        }
    }
    // Whole and in its place: its icons can go out to open windows.
    readonly property bool onDuty: !entrance.active && retractTarget === 0 && retractShown < 1
    // Out of sight (fullscreen, a workspace without bar) and done sliding: nothing
    // in it moves. The order to come back wakes it up before its first pixel shows.
    property bool covered: false
    readonly property bool away: covered && !retractSlide.running
    // Hidden behind a fullscreen window there is nobody to see it.
    function enter() {
        var enters = visible && state.animations === true && !(state.retract > 0)
        if (enters) {
            catArrival = state.cat && state.cat.falls === false ? "appear" : "drop"
            CenterApi.barCue("entrance")
        }
        entrance.active = enters
    }
    // Fixed when the entrance starts: a cat whose greeting is an entrance does not fall.
    property string catArrival: "drop"
    property var buttons: [radial, sound, network, bluetooth, tasks, clock, settings, power]

    function itemRect(item) {
        var r = item.mapToItem(win.contentItem, 0, 0, item.width, item.height)
        // Popups open under this rect: a smaller widget keeps its usual height
        // so they do not climb over the bar.
        var h = Math.max(r.height, item.height)
        return [Math.round(win.screen.virtualX + r.x), Math.round(win.screen.virtualY + topOffset + r.y + (r.height - h) / 2),
                Math.max(1, Math.round(r.width)), Math.max(1, Math.round(h))]
    }
    function send(kind, target, button, rect, extra) {
        var payload = Object.assign({kind: kind, target: target, button: button}, extra || {})
        if (rect) { payload.rect = rect; payload.x = rect[0] + Math.round(rect[2]/2); payload.y = rect[1] + rect[3] }
        CenterApi.barEvent(JSON.stringify(payload))
    }
    function factor(widget) { return (state.widget_scales || {})[widget] || 1 }
    // Height of a widget that gives up its spare room in a short bar, in its own px.
    function fitted(natural, widget) { return Math.min(natural, height / factor(widget)) }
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
        CenterApi.barEvent(JSON.stringify({kind: "layout", monitor: screen.name, entering: entrance.active,
            monitor_rect: [Math.round(screen.virtualX), Math.round(screen.virtualY), Math.round(screen.width), Math.round(screen.height)],
            geometry: [Math.round(screen.virtualX), Math.round(screen.virtualY + topOffset), Math.round(width), Math.round(height)], anchors: anchors}))
    }
    function reload() {
        state = JSON.parse(CenterApi.barJson || "{}")
        live = {cat: state.cat, downloads: state.downloads, stats: state.stats}
        syncRetract()
        covered = !!state.hidden    // after it: the slide is already running
        Theme.applyJson(JSON.stringify(state.theme || {}))
        scheduleLayout()
        settledLayoutTimer.restart()
    }
    Timer { id: layoutTimer; interval: 20; onTriggered: win.reportLayout() }
    // Popups open under the reported rects: once more when animations are over.
    Timer { id: settledLayoutTimer; interval: 1000; onTriggered: win.reportLayout() }
    onWidthChanged: scheduleLayout()
    onHeightChanged: scheduleLayout()
    onScreenChanged: scheduleLayout()
    onVisibleChanged: { enter(); scheduleLayout() }
    Component.onCompleted: { Stage.bar = win; reload() }
    Component.onDestruction: if (Stage.bar === win) Stage.bar = null
    Connections {
        target: CenterApi
        function onBarJsonChanged() { win.reload() }
        function onBarLiveJsonChanged() { win.live = Object.assign({}, win.live, JSON.parse(CenterApi.barLiveJson || "{}")) }
        function onBarPaws(left, right, hit) { keyboardCat.hear(left, right, hit) }
        function onBarSpectrumJsonChanged() { win.spectrum = JSON.parse(CenterApi.barSpectrumJson || "{}") }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
    }
    ThemeSurface {
        objectName: "bar-theme-surface"
        anchors.fill: parent
        drawRim: true
        still: win.away
    }
    Row {
        id: left
        x: 2; height: parent.height; spacing: 8
        onWidthChanged: win.scheduleLayout()
        ScaledWidget {
            id: mediaBox
            bar: win; factor: win.factor("media"); anchors.verticalCenter: parent.verticalCenter
            MediaBlock { id: media; factor: mediaBox.factor; height: win.fitted(51, "media"); bar: win; payload: win.state.media || ({}) }
        }
        ScaledWidget {
            id: radialBox
            bar: win; factor: win.factor("radial"); anchors.verticalCenter: parent.verticalCenter
            BarButton { id: radial; factor: radialBox.factor; bar: win; target: "radial"; icon: "jugoo-launcher-symbolic"; iconSize: 22; tooltip: "Aplicaciones fijadas · clic derecho para administrar"; chrome: true }
        }
        // A timer or stopwatch that counts with its window closed; the cat's
        // home is right after this row, so at home it sits beside it.
        ScaledWidget {
            id: cronoBox
            // Its width, not its visibility: a child is never visible inside a hidden parent.
            visible: cronoChip.width > 0
            bar: win; factor: win.factor("cat"); anchors.verticalCenter: parent.verticalCenter
            CronoChip { id: cronoChip; factor: cronoBox.factor; height: win.fitted(40, "cat"); bar: win; crono: CenterApi.crono }
        }
    }
    Row {
        id: right
        anchors.right: parent.right; anchors.rightMargin: 4
        anchors.verticalCenter: parent.verticalCenter
        spacing: 8
        onWidthChanged: win.scheduleLayout()
        Item {
            // The tray, and after it room for the cat when it comes to sit there.
            id: trayArea
            // What it takes from the bar because of the cat; an empty tray has no spacing.
            readonly property real lent: width - trayBox.width + (width > 0 && trayBox.width === 0 ? right.spacing : 0)
            width: trayBox.width + stroll.statusRoom; height: Math.max(1, trayBox.height)
            anchors.verticalCenter: parent.verticalCenter
            ScaledWidget {
                id: trayBox
                bar: win; factor: win.factor("tray"); anchors.verticalCenter: parent.verticalCenter
                TrayIcons {
                    id: tray
                    factor: trayBox.factor
                    bar: win
                    items: win.state.tray || []
                    stacked: !!win.state.tray_stacked
                }
            }
        }
        ScaledWidget {
            id: statusBox
            bar: win; factor: win.factor("status"); anchors.verticalCenter: parent.verticalCenter
            Item {
                id: statusPanel
                width: status.width + 4; height: win.fitted(51, "status")
                Halo { anchors.fill: parent }
                Row {
                    id: status
                    anchors.centerIn: parent; spacing: 2
                    // Sound: left click = notifications, right click = volume slider.
                    Item {
                        id: soundControl
                        property bool volumeOpen: false
                        readonly property int volume: win.state.sound ? win.state.sound.volume || 0 : 0
                        width: volumeOpen ? 150 : 26; height: statusPanel.height - 2
                        clip: true
                        Behavior on width { enabled: Theme.animations; NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }
                        function close() { volumeOpen = false; volumeCloseTimer.stop() }
                        HoverHandler {
                            id: volumeHover
                            onHoveredChanged: if (hovered) volumeCloseTimer.stop()
                                              else if (soundControl.volumeOpen && !volumeSlider.pressed) volumeCloseTimer.restart()
                        }
                        Timer { id: volumeCloseTimer; interval: 1800; onTriggered: soundControl.close() }
                        WheelHandler {
                            enabled: soundControl.volumeOpen
                            onWheel: event => {
                                var step = event.angleDelta.y > 0 ? 5 : event.angleDelta.y < 0 ? -5 : 0
                                if (step) win.send("volume", "sound", 1, sound.rect(), {value: Math.max(0, Math.min(100, soundControl.volume + step))})
                            }
                        }
                        BarButton {
                            // Anchored right: the slider unfolds to the left and the icon stays under the cursor.
                            id: sound; factor: statusBox.factor; anchors.right: parent.right; radius: 0; width: 26; height: statusPanel.height - 2; iconSize: 17; bar: win; target: "sound"
                            icon: win.state.sound ? win.state.sound.icon || "" : ""
                            badge: win.state.sound ? win.state.sound.unread || 0 : 0
                            tooltip: soundControl.volumeOpen ? "" : "Sonido y notificaciones · clic derecho: volumen"
                            ink: win.state.sound && win.state.sound.paused ? Theme.c("warning") : win.state.sound && win.state.sound.muted ? Theme.c("error") : Theme.c("primary")
                            localRightClick: true
                            onRightClicked: {
                                soundControl.volumeOpen = !soundControl.volumeOpen
                                if (soundControl.volumeOpen && !volumeHover.hovered) volumeCloseTimer.restart()
                            }
                        }
                        Slider {
                            id: volumeSlider
                            objectName: "bar-volume-slider"
                            anchors.left: volumePercent.right; anchors.leftMargin: 2
                            anchors.right: sound.left; anchors.rightMargin: 2
                            anchors.verticalCenter: parent.verticalCenter
                            // Custom background/handle have no implicit size: without this the slider is 0px tall and unclickable.
                            height: 24
                            from: 0; to: 100; stepSize: 1
                            enabled: soundControl.volumeOpen
                            opacity: soundControl.volumeOpen ? 1 : 0
                            Behavior on opacity { enabled: Theme.animations; NumberAnimation { duration: 120 } }
                            onMoved: win.send("volume", "sound", 1, sound.rect(), {value: Math.round(value)})
                            onPressedChanged: if (!pressed && !volumeHover.hovered) volumeCloseTimer.restart()
                            background: Rectangle {
                                x: volumeSlider.leftPadding; y: volumeSlider.topPadding + volumeSlider.availableHeight / 2 - height / 2
                                width: volumeSlider.availableWidth; height: 4; radius: 2
                                color: Theme.surface("surface_alt")
                                Rectangle { width: volumeSlider.visualPosition * parent.width; height: parent.height; radius: 2; color: Theme.c("accent") }
                            }
                            handle: Rectangle {
                                x: volumeSlider.leftPadding + volumeSlider.visualPosition * (volumeSlider.availableWidth - width)
                                y: volumeSlider.topPadding + volumeSlider.availableHeight / 2 - height / 2
                                width: 12; height: 12; radius: 6
                                color: Theme.c("text"); border.color: Theme.c("accent")
                            }
                        }
                        Text {
                            id: volumePercent
                            anchors.left: parent.left; anchors.leftMargin: 4
                            anchors.verticalCenter: parent.verticalCenter
                            width: 30; horizontalAlignment: Text.AlignRight
                            opacity: volumeSlider.opacity
                            text: Math.round(volumeSlider.value) + "%"
                            color: Theme.c("text_muted"); font.pixelSize: 10
                        }
                        Binding { target: volumeSlider; property: "value"; value: soundControl.volume; when: !volumeSlider.pressed }
                    }
                    BarButton { id: network; factor: statusBox.factor; radius: 0; bar: win; target: "network"; visible: !!icon; width: visible ? 26 : 0; height: statusPanel.height - 2; iconSize: 17; icon: win.state.network ? win.state.network.icon || "" : ""; tooltip: win.state.network ? win.state.network.tooltip || "" : ""
                        ink: Theme.networkInk(win.state.network ? win.state.network.state : "")
                        pulse: !!win.state.network && win.state.network.state === "connecting"
                    }
                    BarButton { id: bluetooth; factor: statusBox.factor; radius: 0; width: 26; height: statusPanel.height - 2; iconSize: 17; bar: win; target: "bluetooth"; icon: win.state.bluetooth ? win.state.bluetooth.icon || "" : ""; tooltip: win.state.bluetooth ? win.state.bluetooth.tooltip || "" : ""; ink: Theme.bluetoothInk(win.state.bluetooth ? win.state.bluetooth.state : ""); pulse: !!win.state.bluetooth && win.state.bluetooth.state === "discovering" }
                }
            }
        }
        ScaledWidget {
            id: statsBox
            bar: win; factor: win.factor("stats"); anchors.verticalCenter: parent.verticalCenter
            StatsBlock { id: stats; factor: statsBox.factor; bar: win; payload: win.live.stats || ({}) }
        }
        ScaledWidget {
            id: dateBox
            bar: win; factor: win.factor("date"); anchors.verticalCenter: parent.verticalCenter
            Item {
                width: dateRow.width + 8; height: 40
                Halo { anchors.fill: parent }
                Row {
                    id: dateRow
                    anchors.centerIn: parent; spacing: 5
                    BarButton {
                        id: tasks; factor: dateBox.factor; bar: win; target: "tasks"; icon: "view-list-symbolic"; tooltip: "Tareas"
                        badge: win.state.tasks ? win.state.tasks.count || 0 : 0
                        ink: Theme.c("info")
                    }
                    BarButton {
                        id: weather; bar: win; target: "weather"; actor: weatherIcon; mood: info.icon || ""
                        readonly property var info: win.state.weather || ({})
                        visible: !!info.visible
                        width: visible ? weatherRow.implicitWidth + 10 : 0
                        tooltip: info.tooltip || "Clima"
                        Row {
                            id: weatherRow
                            anchors.centerIn: parent; spacing: 4
                            // An old reading (no network for hours) stays, but dimmed.
                            opacity: weather.info.stale ? 0.55 : 1
                            Image {
                                id: weatherIcon
                                anchors.verticalCenter: parent.verticalCenter
                                width: 18; height: 18
                                sourceSize.width: Math.round(width * dateBox.factor); sourceSize.height: Math.round(height * dateBox.factor)
                                source: "image://themeIcon/" + encodeURIComponent(weather.info.icon || "weather-few-clouds-symbolic")
                                        + "?tint=" + encodeURIComponent(Theme.c("primary"))
                            }
                            Text {
                                objectName: "bar-weather-temp"
                                anchors.verticalCenter: parent.verticalCenter
                                text: weather.info.temp || "--"; color: Theme.c("text"); font.pixelSize: 12; font.weight: Font.DemiBold
                            }
                        }
                    }
                    BarButton {
                        id: clock; bar: win; target: "clock"; actor: clockText; tooltip: "Calendario y tareas · clic derecho: cronómetro y temporizador"; width: Math.max(95, clockTime.implicitWidth + 6, clockDate.implicitWidth + 6)
                        Column {
                            id: clockText
                            anchors.centerIn: parent
                            Text { id: clockTime; anchors.horizontalCenter: parent.horizontalCenter; text: win.state.clock ? win.state.clock.time || "" : ""; color: Theme.c("text"); font.pixelSize: 12; font.weight: Font.DemiBold }
                            Text { id: clockDate; anchors.horizontalCenter: parent.horizontalCenter; text: win.state.clock ? win.state.clock.date || "" : ""; color: Theme.c("text_muted"); font.pixelSize: 10 }
                        }
                    }
                }
            }
        }
        ScaledWidget {
            id: settingsBox
            bar: win; factor: win.factor("settings"); anchors.verticalCenter: parent.verticalCenter
            BarButton {
                id: settings; factor: settingsBox.factor; bar: win; target: "settings"; tooltip: "Configuraciones"; chrome: true
                icon: "jugoo-settings-symbolic"; iconSize: 25; ink: Theme.c("accent")
            }
        }
        ScaledWidget {
            id: powerBox
            bar: win; factor: win.factor("power"); anchors.verticalCenter: parent.verticalCenter
            // One button for the session and the battery: both open the same menu.
            // Without a battery it is the plain power symbol.
            BarButton {
                id: power
                readonly property var info: win.state.battery || ({})
                readonly property bool gauged: !!info.visible
                readonly property color charge: Theme.batteryInk(info.state || "")
                factor: powerBox.factor; bar: win; target: "power"; chrome: true; ink: Theme.c("error")
                haloInk: gauged ? Theme.c("primary") : ink
                icon: gauged ? "" : "system-shutdown-symbolic"
                width: gauged ? powerRow.width + 8 : 30
                actor: gauged ? powerRow : defaultActor
                tooltip: (gauged && info.tooltip ? info.tooltip + " · " : "") + "Sesión"
                Row {
                    id: powerRow
                    anchors.centerIn: parent; spacing: 2
                    visible: power.gauged
                    Item {
                        width: 28; height: 28
                        PowerGauge {
                            objectName: "bar-power-gauge"
                            anchors.centerIn: parent
                            factor: powerBox.factor
                            level: (power.info.percent || 0) / 100
                            ink: power.charge; stem: power.ink
                        }
                    }
                    Image {
                        anchors.verticalCenter: parent.verticalCenter
                        visible: power.info.state === "charging"
                        width: visible ? 11 : 0; height: 11
                        sourceSize.width: Math.round(11 * powerBox.factor); sourceSize.height: Math.round(11 * powerBox.factor)
                        source: "image://themeIcon/power-profile-performance-symbolic?tint=" + encodeURIComponent(power.charge)
                    }
                    Text {
                        objectName: "bar-battery-percent"
                        anchors.verticalCenter: parent.verticalCenter
                        text: (power.info.percent !== undefined ? power.info.percent : "") + "%"
                        color: power.charge; font.pixelSize: 11; font.weight: Font.DemiBold
                    }
                }
            }
        }
    }
    Flickable {
        id: workspaceViewport
        x: left.x + left.width + 8 + stroll.homeRoom + stroll.beforeRoom
        width: Math.max(0, right.x - stroll.afterRoom - x - 8)
        height: win.fitted(44, "workspaces") * workspacesBox.factor; anchors.verticalCenter: parent.verticalCenter
        contentWidth: workspacesBox.width; contentHeight: height
        clip: true; boundsBehavior: Flickable.StopAtBounds
        interactive: contentWidth > width
        ScaledWidget {
            id: workspacesBox
            bar: win; factor: win.factor("workspaces"); anchors.verticalCenter: parent.verticalCenter
            // Centered as if the cat were always at home, so that the strip only
            // moves when the cat would not fit otherwise.
            readonly property real centered: (left.x + left.width + stroll.berth + right.x + trayArea.lent - width) / 2
            x: Math.max(0, Math.min(workspaceViewport.width - width, centered - workspaceViewport.x))
            WorkspaceStrip {
                id: workspaces
                factor: workspacesBox.factor
                viewHeight: win.fitted(44, "workspaces")
                bar: win; workspaces: win.state.workspaces || []
            }
        }
        onContentXChanged: win.scheduleLayout()
        onXChanged: win.scheduleLayout()
    }
    CatStroll {
        id: stroll
        objectName: "bar-cat-stroll"
        cat: catBox
        walk: win.live.cat ? win.live.cat.walk || 0 : 0
        pose: () => win.live.cat.walk_pose || 0
        minutes: catSlot.catEnabled ? win.live.cat.walk_minutes || 0 : 0
        minutesMax: catSlot.catEnabled ? win.live.cat.walk_minutes_max || 0 : 0
        free: win.visible && win.onDuty && !catMenu.opened
        spots: ({
            home: left.x + left.width + 8,
            before: workspaceViewport.x + workspacesBox.x - 8 - catBox.width,
            after: workspaceViewport.x + Math.min(workspaceViewport.width, workspacesBox.x + workspacesBox.width) + 8,
            status: right.x + statusBox.x - 8 - catBox.width
        })
        onAsked: distance => win.send("walk", "cat", 1, null, {distance: distance})
    }
    // The cat's place. While something downloads or updates it is wider: the
    // download ring sits at the cat's right and goes with it everywhere.
    ScaledWidget {
        id: catBox
        bar: win; factor: win.factor("cat"); anchors.verticalCenter: parent.verticalCenter
        x: stroll.x
        width: (catSlot.width + catSlot.ringRoom) * factor
        Item {
            id: catSlot
            objectName: "bar-cat-slot"
            readonly property bool catEnabled: !!win.live.cat && !!win.live.cat.enabled
            readonly property bool ringOn: !!win.live.downloads && !!win.live.downloads.active
            // The neighbours step aside for the ring, and come back after it.
            readonly property real ringX: catEnabled ? width + 6 : 0
            property real ringRoom: ringOn ? ringX - width + ringSpot.width : 0
            Behavior on ringRoom { enabled: Theme.animations; NumberAnimation { duration: Theme.duration(320); easing.type: Easing.OutCubic } }
            visible: catEnabled || ringOn
            width: catEnabled ? 51 : 0
            // The whole bar, whatever its size: the cat stands on the lower edge.
            height: win.height / catBox.factor
            // Left: a caress. Right: what else it can do.
            TapHandler {
                id: catTap
                enabled: !stroll.walking
                onTapped: { catMenu.close(); win.send("click", "cat_pet", 1, null, {}) }
            }
            TapHandler {
                acceptedButtons: Qt.RightButton
                enabled: !stroll.walking
                onTapped: catMenu.toggle()
            }
            HoverHandler { id: catHover }
            // The ring is drawn with the cat, on a surface the mouse goes
            // through: this is where it is pointed at.
            Item {
                id: ringSpot
                objectName: "bar-download-spot"
                x: catSlot.ringX
                width: height; height: Math.min(42, catSlot.height - 2)
                anchors.verticalCenter: parent.verticalCenter
                HoverHandler { id: ringHover; enabled: catSlot.ringOn && !stroll.walking }
                ToolTip {
                    // Beside it: the cat's surface would cover it here.
                    x: ringSpot.width + 6; y: (ringSpot.height - height) / 2
                    visible: ringHover.hovered && text !== ""
                    text: win.live.downloads ? win.live.downloads.tooltip || "" : ""
                }
            }
        }
    }
    CatMenu {
        id: catMenu
        center: stroll.at + catSlot.width * catBox.factor / 2
        below: win.topOffset + win.height
        held: catHover.hovered
        allowed: win.visible && win.onDuty && catSlot.catEnabled && !stroll.walking && !stroll.moving
        // Apart from the options: the cat's news come with every frame, and would build the lines again.
        readonly property bool twoSouls: !!win.live.cat && !!win.live.cat.two_souls
        options: [
            {key: "walk", icon: "jugoo-paw-symbolic", label: "Pasear"},
            ...(twoSouls ? [{key: "change", icon: "jugoo-souls-symbolic", label: "Cambiar de alma"}] : []),
            {key: "reroll", icon: "jugoo-dice-symbolic", label: "ReRoll"},
            {key: "update", icon: "view-refresh-symbolic", label: "Actualizar"}
        ]
        onChosen: key => {
            if (key === "walk") stroll.call()
            else if (key === "change") win.send("click", "cat_change", 1, null, {})
            else if (key === "reroll") win.send("click", "cat_reroll", 1, null, {})
            else if (key === "update") win.send("click", "cat", 1, null, {})
        }
    }
    // What it says takes the same place as the menu: opening the menu cuts it short.
    CatSpeech {
        id: speech
        center: catSlot.catEnabled ? catMenu.center : win.width / 2
        below: catMenu.below
        tailed: catSlot.catEnabled
    }
    Connections { target: catMenu; function onOpenedChanged() { if (catMenu.opened) speech.tell("close", false) } }
    // The cat lives on its own small surface over the bar: whatever it does, the
    // bar is not painted again; the same goes for the download ring at its side.
    // Their place in the bar, the clicks and the hover stay in `catBox`. A child surface would make Hyprland repaint the
    // whole screen, so it is a layer; the name is one that Hyprland does not animate.
    Window {
        id: catLayer
        objectName: "jugoo-qt-bar-cat"
        title: "Jugoo Qt Bar Cat"
        color: "transparent"
        transientParent: null
        flags: Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput
        // After the bar, or it would be under it.
        property bool ready: false
        visible: win.visible && ready && (catSlot.catEnabled || ringShown)
        readonly property bool ringShown: downloadRing.opacity > 0
        // Room at both sides: dancing, the cat leans out of its place.
        readonly property int spare: Math.ceil((keyboardCat.swing + 2) * catBox.factor)
        width: Math.ceil((ringShown ? catSlot.ringX + downloadRing.width : catHolder.width) * catBox.factor) + 2 * spare; height: win.height
        readonly property int across: Math.round(stroll.at) - spare
        LayerShell.Window.screen: CenterApi.barScreen
        LayerShell.Window.scope: "shell-qt-stage"
        LayerShell.Window.layer: LayerShell.Window.LayerTop
        LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.margins: CenterApi.trayMenuMargins(across, win.topOffset)
        LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
        LayerShell.Window.activateOnShow: false
        // As in the bar: the new margin travels with the next frame.
        onAcrossChanged: update()
        Connections {
            target: win
            function onTopOffsetChanged() { catLayer.update() }
            function onVisibleChanged() { catLayer.ready = false; if (win.visible) afterBar.restart(); else afterBar.stop() }
        }
        Timer { id: afterBar; interval: 100; onTriggered: catLayer.ready = true }
        Item {
            id: catHolder
            objectName: "bar-cat-holder"
            x: catLayer.spare
            width: 51; height: catSlot.height
            transformOrigin: Item.TopLeft
            scale: catBox.factor
            KeyboardCat {
                id: keyboardCat
                objectName: "bar-keyboard-cat"
                anchors.fill: parent
                visible: catSlot.catEnabled
                alive: win.visible && !win.away
                typing: !!win.live.cat && !!win.live.cat.typing
                mirrored: stroll.walking && stroll.leftward && !!win.live.cat.walk_turned
                floor: win.live.cat && win.live.cat.floor > 0 ? win.live.cat.floor : 207 / 299
                tall: win.live.cat && win.live.cat.tall > 0 ? win.live.cat.tall : 1
                source: win.live.cat ? win.live.cat.source || "" : ""
                rig: win.live.cat ? win.live.cat.rig || "" : ""
                rigMs: win.live.cat ? win.live.cat.rig_ms || 0 : 0
                rigSmooth: stroll.walking
                sceneOf: folder => CenterApi.catScene(String(folder))
                trickOf: folder => CenterApi.catTrick(folder)
                layers: win.live.cat ? win.live.cat.layers || "" : ""
                clap: win.live.cat ? win.live.cat.clap || [] : []
                talk: win.live.cat ? win.live.cat.talk || "" : ""
                mouths: win.live.cat ? win.live.cat.mouths || 0 : 0
                talkUntil: win.live.cat ? win.live.cat.talk_until || 0 : 0
                utter: (mouth, ms, strong, last) => CenterApi.catVoice(String(talk), mouth, ms, strong, last)
                lean: win.live.cat && win.live.cat.lean !== undefined ? win.live.cat.lean : 3.5
                reach: win.live.cat && win.live.cat.reach !== undefined ? win.live.cat.reach : 1
                poses: win.live.cat && win.live.cat.poses || 1
                whole: !!win.live.cat && !!win.live.cat.whole
                // The host decides when it is music. "levels" comes instead of
                // "bars" when only the cat needs the sound. Has its own
                // setting, so it does not follow the interface animations.
                levels: win.spectrum ? (win.spectrum.visible ? win.spectrum.bars : win.spectrum.levels) || [] : []
                beat: win.spectrum && win.spectrum.beat || []
                dance: catSlot.catEnabled && !stroll.walking && !!win.live.cat.dance
                scale: catTap.pressed ? 0.88 : 1
                Behavior on scale { enabled: Theme.animations; NumberAnimation { duration: Theme.duration(320); easing.type: Easing.InOutBack } }
            }
        }
        Item {
            objectName: "bar-download-holder"
            x: catLayer.spare + catSlot.ringX * catBox.factor
            height: catSlot.height
            transformOrigin: Item.TopLeft
            scale: catBox.factor
            visible: !entrance.active
            DownloadRing {
                id: downloadRing
                objectName: "bar-download-ring"
                width: ringSpot.width; height: ringSpot.height
                anchors.verticalCenter: parent.verticalCenter
                visible: opacity > 0
                active: catSlot.ringOn
                still: win.away
                progress: win.live.downloads ? win.live.downloads.progress || 0 : 0
                cuts: win.live.downloads ? win.live.downloads.cuts || [] : []
                waiting: !!win.live.downloads && !!win.live.downloads.waiting
                percent: win.live.downloads ? win.live.downloads.percent : null
                opacity: catSlot.ringOn ? 1 : 0
                scale: catSlot.ringOn ? 1 : 0.35
                rotation: catSlot.ringOn ? 0 : -120
                Behavior on opacity { enabled: Theme.animations; NumberAnimation { duration: Theme.duration(260); easing.type: Easing.InOutCubic } }
                Behavior on scale { enabled: Theme.animations; NumberAnimation { duration: Theme.duration(320); easing.type: Easing.OutBack } }
                Behavior on rotation { enabled: Theme.animations; NumberAnimation { duration: Theme.duration(360); easing.type: Easing.OutCubic } }
            }
        }
    }
}
