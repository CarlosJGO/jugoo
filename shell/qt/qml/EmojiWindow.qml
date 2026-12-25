import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Jugoo.Center 1.0
import "components"
import theme 1.0
import stage 1.0

// Floating emoji card — same process as Qt Center; no QML window radius (Hyprland).
Window {
    id: win
    objectName: "jugoo-qt-emoji"
    title: "Jugoo Qt Emoji"
    color: "transparent"
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
    visible: false
    width: shellWidth
    height: shellHeight
    minimumWidth: shellWidth
    maximumWidth: shellWidth
    minimumHeight: shellHeight
    maximumHeight: shellHeight

    readonly property int shellWidth: 440
    readonly property int shellHeight: 520
    readonly property int columns: Math.max(1, CenterApi.emojiColumns || 9)
    readonly property int cellSize: 40

    property var catalogModel: []
    property var recentModel: []
    property var visibleModel: []
    property int selectedIndex: 0
    property string queryText: ""

    readonly property Item sheet: panel

    function present() {
        var scr = win.screen
        if (scr) {
            x = Math.round(scr.virtualX + (scr.width - shellWidth) / 2)
            y = Math.round(scr.virtualY + (scr.height - shellHeight) / 2)
        }
        if (!visible || emergence.leaving)
            emergence.appear()
        visible = true
        raise()
        requestActivate()
        Qt.callLater(function () {
            raise()
            requestActivate()
            panel.forceActiveFocus()
            focusSearch()
        })
    }

    function dismiss() {
        if (visible && CenterApi.animateClose && emergence.leave()) return
        visible = false
    }
    Emerge {
        id: emergence
        objectName: "emerge"
        panel: win.sheet
        target: "emoji"
        blurred: win.title
        onGone: win.visible = false
    }

    function reload() {
        try {
            var parsed = JSON.parse(CenterApi.emojiJson || "{}")
            catalogModel = parsed.catalog || []
            recentModel = parsed.recent || []
        } catch (e) {
            catalogModel = []
            recentModel = []
        }
        applyFilter()
    }

    function applyFilter() {
        try {
            visibleModel = JSON.parse(CenterApi.filteredEmojiJson(queryText) || "[]")
        } catch (e) {
            visibleModel = []
        }
        if (selectedIndex >= visibleModel.length)
            selectedIndex = Math.max(0, visibleModel.length - 1)
        if (visibleModel.length === 0)
            selectedIndex = 0
    }

    function showRecent() {
        return !(queryText || "").trim() && recentModel.length > 0
    }

    function ensureSelectedVisible() {
        // GridView is non-interactive inside a Flickable — scroll the Flickable.
        if (visibleModel.length === 0 || scroller.height <= 0)
            return
        var row = Math.floor(selectedIndex / columns)
        var cellTop = field.y + row * grid.cellHeight
        var cellBottom = cellTop + grid.cellHeight
        var margin = 6
        var viewTop = scroller.contentY
        var viewBottom = viewTop + scroller.height
        var nextY = viewTop
        if (cellBottom + margin > viewBottom)
            nextY = cellBottom + margin - scroller.height
        if (cellTop - margin < nextY)
            nextY = cellTop - margin
        if (nextY < 0)
            nextY = 0
        var maxY = Math.max(0, scroller.contentHeight - scroller.height)
        if (nextY > maxY)
            nextY = maxY
        scroller.contentY = nextY
    }

    function moveSelection(delta) {
        if (visibleModel.length === 0)
            return
        var next = selectedIndex + delta
        if (next < 0)
            next = 0
        if (next >= visibleModel.length)
            next = visibleModel.length - 1
        selectedIndex = next
        Qt.callLater(ensureSelectedVisible)
    }

    function moveGrid(dx, dy) {
        if (visibleModel.length === 0)
            return
        var cols = win.columns
        var row = Math.floor(selectedIndex / cols)
        var col = selectedIndex % cols
        var nextRow = row + dy
        if (dy !== 0) {
            if (nextRow < 0) {
                focusSearch()
                return
            }
            var candidate = nextRow * cols + col
            if (candidate >= visibleModel.length)
                candidate = visibleModel.length - 1
            selectedIndex = Math.max(0, candidate)
        } else {
            var idx = selectedIndex + dx
            if (idx < 0 || idx >= visibleModel.length)
                return
            selectedIndex = idx
        }
        Qt.callLater(ensureSelectedVisible)
    }

    function activateSelected() {
        if (visibleModel.length === 0)
            return
        var idx = Math.max(0, Math.min(selectedIndex, visibleModel.length - 1))
        var emoji = visibleModel[idx]
        if (emoji && emoji.glyph)
            CenterApi.selectEmoji(emoji.glyph)
    }

    function focusSearch() {
        search.forceActiveFocus()
        search.selectAll()
    }

    Connections {
        target: CenterApi
        function onEmojiJsonChanged() { win.reload() }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
        function onFocusEmojiSearchRequested() {
            if (CenterApi.view === "emoji")
                win.focusSearch()
        }
        function onVisibleChanged() {
            if (CenterApi.visible && CenterApi.view === "emoji")
                win.present()
            else if (!CenterApi.visible || CenterApi.view !== "emoji")
                win.dismiss()
        }
        function onViewChanged() {
            if (CenterApi.visible && CenterApi.view === "emoji")
                win.present()
            else
                win.dismiss()
        }
    }

    Component.onCompleted: {
        Theme.applyJson(CenterApi.themeJson)
        reload()
        if (CenterApi.visible && CenterApi.view === "emoji")
            win.present()
    }

    Item {
        id: panel
        anchors.fill: parent
        focus: true

        Keys.onPressed: function (event) {
            if (event.key === Qt.Key_Escape) {
                CenterApi.requestHide()
                event.accepted = true
            }
        }

        Rectangle {
            id: card
            anchors.fill: parent
            radius: 0
            color: "transparent"
            border.width: 1
        ThemeSurface {
            anchors.fill: parent
            z: -1
            radius: 0
            drawRim: true
        }

            border.color: Theme.c("border", "#3a3358")
            clip: true

            Item {
                id: body
                anchors.fill: parent
                anchors.margins: 12

                ThemedField {
                    id: search
                    anchors.top: parent.top
                    anchors.left: parent.left
                    anchors.right: parent.right
                    height: 36
                    placeholderText: "Buscar emoji..."
                    text: win.queryText
                    onTextChanged: {
                        if (text !== win.queryText) {
                            win.queryText = text
                            win.selectedIndex = 0
                            win.applyFilter()
                        }
                    }
                    Keys.onPressed: function (event) {
                        // Enter the grid and move in the same press (the grid needs
                        // focus for Left/Right); keep the remembered selection.
                        if (event.key === Qt.Key_Down) {
                            if (win.visibleModel.length > 0) {
                                grid.forceActiveFocus()
                                win.moveGrid(0, 1)
                                event.accepted = true
                            }
                        } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                            win.activateSelected()
                            event.accepted = true
                        } else if (event.key === Qt.Key_Escape) {
                            CenterApi.requestHide()
                            event.accepted = true
                        }
                    }
                }

                Flickable {
                    id: scroller
                    anchors.top: search.bottom
                    anchors.topMargin: 10
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.bottom: parent.bottom
                    clip: true
                    contentWidth: width
                    contentHeight: contentColumn.height
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                    Column {
                        id: contentColumn
                        width: scroller.width
                        spacing: 8

                        Label {
                            visible: win.showRecent()
                            text: "Recientes"
                            color: Theme.c("text_muted", "#a9a4d6")
                            font.pixelSize: 12
                        }

                        Flow {
                            id: recentFlow
                            width: parent.width
                            spacing: 4
                            visible: win.showRecent()

                            Repeater {
                                model: win.recentModel
                                delegate: Rectangle {
                                    width: win.cellSize
                                    height: win.cellSize
                                    radius: Theme.r(8)
                                    color: recentMa.containsMouse
                                           ? Theme.surface("surface_alt")
                                           : "transparent"
                                    required property var modelData

                                    Text {
                                        anchors.centerIn: parent
                                        text: modelData.glyph || ""
                                        font.pixelSize: 22
                                    }
                                    MouseArea {
                                        id: recentMa
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: CenterApi.selectEmoji(modelData.glyph || "")
                                    }
                                }
                            }
                        }

                        Label {
                            text: win.showRecent() ? "Todos" : (win.visibleModel.length ? "" : "Sin resultados")
                            color: Theme.c("text_muted", "#a9a4d6")
                            font.pixelSize: 12
                            visible: win.showRecent() || win.visibleModel.length === 0
                        }

                        // As tall as all of them, but only those in sight exist: the
                        // grid travels with the scroll. Making the two thousand at
                        // once took more than a second the first time.
                        Item {
                            id: field
                            width: parent.width
                            height: Math.ceil(Math.max(win.visibleModel.length, 1) / win.columns) * grid.cellHeight

                            GridView {
                                id: grid
                                objectName: "emojiGrid"
                                width: parent.width
                                height: Math.min(field.height, scroller.height + cellHeight)
                                y: Math.max(0, Math.min(field.height - height, scroller.contentY - field.y))
                                onYChanged: contentY = y
                                onContentYChanged: if (contentY !== y) contentY = y
                                highlightFollowsCurrentItem: false
                                cellWidth: Math.floor(width / win.columns)
                                cellHeight: win.cellSize + 4
                                interactive: false
                                model: win.visibleModel
                                currentIndex: win.selectedIndex
                                clip: true
                                focus: true

                                delegate: Item {
                                    width: grid.cellWidth
                                    height: grid.cellHeight
                                    required property var modelData
                                    required property int index
                                    readonly property bool selected: index === win.selectedIndex

                                    Rectangle {
                                        anchors.centerIn: parent
                                        width: win.cellSize
                                        height: win.cellSize
                                        radius: Theme.r(8)
                                        color: selected
                                               ? Theme.c("accent", "#8b5cf6")
                                               : (cellMa.containsMouse
                                                  ? Theme.surface("surface_alt")
                                                  : "transparent")
                                        opacity: selected ? 0.35 : 1.0
                                    }
                                    Text {
                                        anchors.centerIn: parent
                                        text: modelData.glyph || ""
                                        font.pixelSize: 22
                                    }
                                    MouseArea {
                                        id: cellMa
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onClicked: win.selectedIndex = index
                                        onDoubleClicked: {
                                            win.selectedIndex = index
                                            win.activateSelected()
                                        }
                                    }
                                }

                                Keys.onPressed: function (event) {
                                    if (event.key === Qt.Key_Up) {
                                        win.moveGrid(0, -1)
                                        event.accepted = true
                                    } else if (event.key === Qt.Key_Down) {
                                        win.moveGrid(0, 1)
                                        event.accepted = true
                                    } else if (event.key === Qt.Key_Left) {
                                        win.moveGrid(-1, 0)
                                        event.accepted = true
                                    } else if (event.key === Qt.Key_Right) {
                                        win.moveGrid(1, 0)
                                        event.accepted = true
                                    } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                                        win.activateSelected()
                                        event.accepted = true
                                    } else if (event.key === Qt.Key_Escape) {
                                        CenterApi.requestHide()
                                        event.accepted = true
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
