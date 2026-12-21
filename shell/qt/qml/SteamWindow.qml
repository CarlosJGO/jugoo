import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import "components"
import "network"
import "steam"

Window {
    id: win
    objectName: "jugoo-qt-steam"
    title: "Jugoo Qt Steam"
    color: "transparent"
    visible: false
    flags: Qt.FramelessWindowHint
    transientParent: null
    width: screen ? screen.width : 1280
    height: screen ? screen.height : 720
    LayerShell.Window.scope: "shell-steam-games"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
    LayerShell.Window.screen: CenterApi.steamScreen
    LayerShell.Window.keyboardInteractivity: opening ? LayerShell.Window.KeyboardInteractivityExclusive : LayerShell.Window.KeyboardInteractivityNone

    property var state: ({games: [], insights: {}})
    property var games: []
    property var insights: state.insights || ({})
    property int tab: 0
    property bool opening: false
    property bool dispatched: false
    property real progress: 0
    readonly property real panelWidth: Math.min(width, state.width || 460)

    function reload() {
        state = JSON.parse(CenterApi.steamJson || "{}")
        filter(true)
    }
    function filter(keep) {
        var previous = keep && games[grid.currentIndex] ? games[grid.currentIndex].appid : ""
        games = JSON.parse(CenterApi.filteredSteamJson(JSON.stringify(state.games || []), search.text))
        var index = games.findIndex(function(game) { return game.appid === previous })
        grid.currentIndex = games.length ? Math.max(0, index) : -1
        if (!keep) grid.positionViewAtBeginning()
    }
    function sync() {
        var show = CenterApi.visible && CenterApi.view === "steam"
        if (show) {
            reload()
            if (!opening) {
                CenterApi.prepareSteamWindow(win)
                search.text = ""
                dispatched = false
                visible = true
            }
            opening = true
            animate(1, false)
            if (tab === 0) search.forceActiveFocus()
            else { insightsView.forceActiveFocus(); CenterApi.steamAction("insights", "", false) }
        } else if (visible) {
            opening = false
            animate(0, !CenterApi.animateClose)
        }
    }
    function animate(target, immediate) {
        slide.stop()
        var duration = immediate || !Theme.animations ? 0 : Math.round((state.duration || 360) * Math.abs(progress - target))
        if (duration === 0) { progress = target; if (!opening) visible = false }
        else { slide.from = progress; slide.to = target; slide.duration = duration; slide.start() }
    }
    function choose(appid) {
        if (!opening || dispatched || !appid) return
        dispatched = true
        CenterApi.steamAction("activate", appid, false)
    }
    function selectTab(index) {
        tab = index
        if (tab === 0) search.forceActiveFocus()
        else { insightsView.forceActiveFocus(); CenterApi.steamAction("insights", "", false) }
    }
    function move(dx, dy) {
        var current = grid.currentIndex, count = games.length
        if (!count) return
        var columns = Math.max(1, Math.floor(grid.width / grid.cellWidth))
        var target = current + dx + dy * columns
        if (dy > 0 && target >= count && Math.floor(current / columns) < Math.floor((count - 1) / columns)) target = count - 1
        if (target >= 0 && target < count) {
            grid.currentIndex = target
            grid.positionViewAtIndex(target, GridView.Contain)
        }
    }
    NumberAnimation { id: slide; target: win; property: "progress"; easing.type: Easing.InOutSine; onFinished: { if (!win.opening) win.visible = false } }
    Connections {
        target: CenterApi
        function onSteamJsonChanged() { win.reload() }
        function onVisibleChanged() { win.sync() }
        function onViewChanged() { win.sync() }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
    }
    Component.onCompleted: { Theme.applyJson(CenterApi.themeJson); reload(); sync() }
    onClosing: function(event) { event.accepted = false; CenterApi.requestHide() }

    Rectangle { anchors.fill: parent; color: Theme.c("backdrop", "#000000"); opacity: 0.22 * win.progress }
    MouseArea { anchors.fill: parent; enabled: win.opening; onClicked: CenterApi.requestHide() }
    Rectangle {
        id: panel
        x: win.width - win.panelWidth * win.progress
        width: win.panelWidth; height: win.height
        color: Theme.surface("background")
        border.width: 1; border.color: Theme.c("border")
        clip: true
        ThemeSurface { anchors.fill: parent }
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onPressed: function(event) { event.accepted = true } }
        ColumnLayout {
            anchors.fill: parent; anchors.margins: 20; spacing: 10
            Keys.onEscapePressed: function(event) { CenterApi.requestHide(); event.accepted = true }
            Label { text: "Steam"; font.pixelSize: 24; font.bold: true; color: Theme.c("text") }
            Label { Layout.fillWidth: true; text: win.state.summary || ""; wrapMode: Text.Wrap; color: Theme.c("text_muted"); font.pixelSize: 12; textFormat: Text.PlainText }
            RowLayout {
                Layout.fillWidth: true
                NetworkButton { Layout.fillWidth: true; text: "Instalados"; primary: win.tab === 0; onClicked: win.selectTab(0); Keys.onReturnPressed: win.selectTab(0) }
                NetworkButton { Layout.fillWidth: true; text: "Para ti"; primary: win.tab === 1; onClicked: win.selectTab(1); Keys.onReturnPressed: win.selectTab(1) }
            }
            Item {
                visible: win.tab === 0
                Layout.fillWidth: true; Layout.fillHeight: true
                ColumnLayout {
                    anchors.fill: parent; spacing: 10
                    ThemedField {
                        id: search
                        objectName: "steam-search"
                        Layout.fillWidth: true
                        visible: (win.state.games || []).length > 0
                        placeholderText: "Buscar juegos…"
                        onTextChanged: win.filter(false)
                        Keys.onPressed: function(event) {
                            if (event.key === Qt.Key_Down) win.move(0, 1)
                            else if (event.key === Qt.Key_Up) win.move(0, -1)
                            else if (event.key === Qt.Key_Left) win.move(-1, 0)
                            else if (event.key === Qt.Key_Right) win.move(1, 0)
                            else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) { if (win.games[grid.currentIndex]) win.choose(win.games[grid.currentIndex].appid) }
                            else if (event.key === Qt.Key_Escape) CenterApi.requestHide()
                            else return
                            event.accepted = true
                        }
                    }
                    Label {
                        Layout.fillWidth: true
                        visible: !!text
                        text: win.state.status || (search.text.trim() && !win.games.length ? "Sin resultados para «" + search.text.trim() + "»." : "")
                        textFormat: Text.PlainText; wrapMode: Text.Wrap
                        color: Theme.c("text_muted")
                    }
                    GridView {
                        id: grid
                        objectName: "steam-grid"
                        Layout.fillWidth: true; Layout.fillHeight: true
                        clip: true; boundsBehavior: Flickable.StopAtBounds
                        model: win.games
                        readonly property int columns: Math.max(1, Math.floor(width / ((win.state.card_width || 112) + 24)))
                        cellWidth: width / columns
                        cellHeight: (cellWidth - 24) * 1.5 + 58
                        ScrollBar.vertical: ScrollBar { }
                        delegate: Item {
                            required property var modelData
                            required property int index
                            width: grid.cellWidth; height: grid.cellHeight
                            Rectangle {
                                anchors.fill: parent; anchors.rightMargin: 12; anchors.bottomMargin: 12
                                radius: Theme.r(9)
                                color: grid.currentIndex === index ? Qt.alpha(Theme.c("accent"), 0.2) : Theme.surface("surface_alt")
                                border.width: grid.currentIndex === index ? 1 : 0
                                border.color: Theme.c("accent")
                                Column {
                                    anchors.fill: parent; anchors.margins: 6; spacing: 6
                                    Item {
                                        width: parent.width; height: width * 1.5
                                        Text { anchors.centerIn: parent; text: modelData.name.split(/\s+/).slice(0, 2).map(function(word) { return word.charAt(0) }).join("").toUpperCase(); font.pixelSize: 25; color: Theme.c("text_muted") }
                                        Image {
                                            anchors.centerIn: parent; width: parent.width
                                            height: modelData.image_kind === "header" ? width * 215 / 460 : parent.height
                                            source: modelData.image_url
                                            asynchronous: true; fillMode: Image.PreserveAspectFit
                                            sourceSize: Qt.size(Math.ceil(width * win.screen.devicePixelRatio), Math.ceil(height * win.screen.devicePixelRatio))
                                        }
                                        BusyIndicator { anchors.centerIn: parent; width: 24; height: 24; running: !!modelData.image_pending; visible: running }
                                    }
                                    Text { width: parent.width; height: 32; text: modelData.name; textFormat: Text.PlainText; font.pixelSize: 11; color: Theme.c("text"); wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight; horizontalAlignment: Text.AlignHCenter }
                                }
                                MouseArea {
                                    anchors.fill: parent; hoverEnabled: true
                                    onPositionChanged: grid.currentIndex = index
                                    onClicked: { grid.currentIndex = index; win.choose(modelData.appid) }
                                }
                                Accessible.role: Accessible.Button
                                Accessible.name: modelData.name
                                Accessible.onPressAction: win.choose(modelData.appid)
                            }
                        }
                    }
                }
            }
            SteamInsights {
                id: insightsView
                Layout.fillWidth: true; Layout.fillHeight: true
                visible: win.tab === 1
                snapshot: win.insights
                onActivate: function(appid) { win.choose(appid) }
                onAlternative: CenterApi.steamAction("insights", "", true)
                onRefresh: CenterApi.steamAction("insights_refresh", "", false)
            }
        }
    }
    Shortcut { sequence: "Escape"; enabled: win.opening; onActivated: CenterApi.requestHide() }
}
