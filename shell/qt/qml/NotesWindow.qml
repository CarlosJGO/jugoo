import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import "components"
import "network"
import "notes"

Window {
    id: win
    objectName: "jugoo-qt-notes"
    title: "Jugoo Qt Notes"
    color: "transparent"; visible: false
    flags: Qt.FramelessWindowHint
    transientParent: null
    width: screen ? screen.width : 1280; height: screen ? screen.height : 800
    LayerShell.Window.scope: "shell-notes"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
    LayerShell.Window.screen: CenterApi.notesScreen
    LayerShell.Window.keyboardInteractivity: opening ? LayerShell.Window.KeyboardInteractivityExclusive : LayerShell.Window.KeyboardInteractivityNone

    property var state: ({notes: []})
    property var notes: []
    property var groups: ["Todos"]
    property var knownGroups: []
    property var colorKeys: []
    property var dragNote: null
    property point dragPoint: Qt.point(0, 0)
    property string group: ""
    property string selectedId: ""
    property var draft: ({style: {}})
    property bool loading: false
    property bool dirty: false
    property bool creating: false
    property bool deleteMode: false
    property bool visuals: false
    property bool opening: false
    property real progress: 0
    property real expansion: 0
    property point origin: Qt.point(0, 0)
    property string error: ""
    property string saveStatus: ""
    readonly property bool editing: selectedId !== ""
    readonly property int duration: Theme.animations ? Math.max(300, Math.min(420, Theme.animMs * 2)) : 0
    readonly property int columns: Math.max(1, Math.min(notes.length, Math.floor((width - 112) / 250)))

    function followCursor(flick, area) {
        if (!area.activeFocus) return
        var r = area.cursorRectangle, pad = 12
        var top = area.y + r.y - pad, bottom = area.y + r.y + r.height + pad
        if (top < flick.contentY) flick.contentY = Math.max(0, top)
        else if (bottom > flick.contentY + flick.height) flick.contentY = Math.min(Math.max(0, flick.contentHeight - flick.height), bottom - flick.height)
    }
    function copy(value) { return JSON.parse(JSON.stringify(value)) }
    function reload() {
        state = JSON.parse(CenterApi.notesJson || "{}")
        var available = state.notes || []
        if (selectedId && state.loaded && !available.some(function(n) { return n.id === selectedId })) {
            dirty = false; saveTimer.stop(); selectedId = ""; visuals = false
        }
        knownGroups = available.map(function(n) { return n.group }).filter(function(g, i, a) { return g && a.indexOf(g) === i }).sort()
        groups = ["Todos"].concat(knownGroups)
        notes = available.filter(function(n) { return !group || n.group === group })
        if (state.error) { creating = false; error = state.error; saveStatus = "Error al guardar" }
        else if (!dirty) {
            error = ""; saveStatus = "Guardado"; colorKeys = []
            var persisted = available.find(function(n) { return n.id === selectedId })
            if (persisted) {
                var updated = copy(draft)
                ;["paper", "ink", "lines", "pin"].forEach(function(key) { updated.style[key] = persisted.style[key] })
                draft = updated
            }
        }
        if (creating && state.created_id) {
            creating = false
            var note = available.find(function(n) { return n.id === state.created_id })
            if (note) openNote(note, Qt.point(32, 80))
        }
    }
    function action(kind, data) {
        var message = CenterApi.notesAction(kind, JSON.stringify(data))
        if (message) { error = message; return false }
        return true
    }
    function flush() {
        saveTimer.stop()
        if (dirty && selectedId) {
            if (!action("save", Object.assign({}, draft, {color_keys: colorKeys}))) return false
            dirty = false
            saveStatus = "Guardando…"
        }
        return true
    }
    function change(key, value) {
        if (loading || !editing) return
        var next = copy(draft); next[key] = value; draft = next
        dirty = true; saveStatus = "Sin guardar"; saveTimer.restart()
    }
    function styleChange(key, value) {
        if (["paper", "ink", "lines", "pin"].indexOf(key) >= 0 && colorKeys.indexOf(key) < 0) colorKeys = colorKeys.concat([key])
        var next = copy(draft.style); next[key] = value
        if (key === "font_size") next.spacing = Math.max(next.spacing, value + 6)
        change("style", next)
        Qt.callLater(function() { CenterApi.noteLineSpacing(editor.textDocument, next.spacing) })
    }
    function openNote(note, point) {
        if (deleteMode) { action("delete", {id: note.id}); return }
        loading = true
        colorKeys = []
        draft = copy(note); origin = point; selectedId = note.id
        titleField.text = draft.title; groupField.text = draft.group; editor.text = draft.text
        dirty = false; saveStatus = "Guardado"; loading = false
        CenterApi.noteLineSpacing(editor.textDocument, draft.style.spacing)
        editor.forceActiveFocus()
    }
    function closeNote() {
        if (!flush()) return
        groupOptions.close(); selectedId = ""; visuals = false; board.forceActiveFocus()
    }
    function handleEscape() {
        if (editing) closeNote()
        else if (deleteMode) deleteMode = false
        else { flush(); CenterApi.requestHide() }
    }
    function sync() {
        var show = CenterApi.visible && CenterApi.view === "notes"
        if (show) {
            reload()
            if (!opening) { CenterApi.prepareSteamWindow(win); visible = true; deleteMode = false }
            opening = true; slide.to = 1; slide.restart(); if (editing) editor.forceActiveFocus(); else board.forceActiveFocus()
        } else if (visible) {
            // Flush the last draft using the retained notes editing session.
            flush()
            opening = false
            if (CenterApi.animateClose) { slide.to = 0; slide.restart() }
            else { slide.stop(); progress = 0; visible = false }
        }
    }
    Timer { id: saveTimer; interval: 400; onTriggered: win.flush() }
    NumberAnimation { id: slide; target: win; property: "progress"; duration: win.duration; easing.type: Easing.InOutSine; onFinished: { if (!win.opening) win.visible = false } }
    Behavior on expansion { NumberAnimation { duration: Theme.duration(280); easing.type: Easing.InOutCubic } }
    onEditingChanged: expansion = editing ? 1 : 0
    Connections {
        target: CenterApi
        function onNotesJsonChanged() { win.reload() }
        function onVisibleChanged() { win.sync() }
        function onViewChanged() { win.sync() }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
    }
    Component.onCompleted: { Theme.applyJson(CenterApi.themeJson); reload(); sync() }
    onClosing: function(event) { event.accepted = false; handleEscape() }
    Rectangle { anchors.fill: parent; color: Theme.c("backdrop", "#000000"); opacity: 0.25 * win.progress }
    MouseArea { anchors.fill: parent; enabled: win.opening; onClicked: win.handleEscape() }
    Rectangle {
        id: panel
        objectName: "notes-panel"
        width: Math.min(win.width - 64, win.editing ? (win.visuals ? 1000 : 680) : Math.max(550, win.columns * 250 + 48))
        height: win.editing ? Math.min(win.height - 80, 760) : Math.min(win.height * 0.58, Math.max(400, board.layout.height + 150))
        x: (win.width - width) / 2; y: win.height - (height + 18) * win.progress
        radius: Theme.r(18); color: Theme.surface("background")
        border.width: 1; border.color: Theme.c("border"); clip: true
        Behavior on width { NumberAnimation { duration: Theme.duration(280); easing.type: Easing.InOutCubic } }
        Behavior on height { NumberAnimation { duration: Theme.duration(280); easing.type: Easing.InOutCubic } }
        ThemeSurface { anchors.fill: parent }
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }
        ColumnLayout {
            anchors.fill: parent; anchors.margins: 24; spacing: 12
            Keys.onEscapePressed: function(event) { win.handleEscape(); event.accepted = true }
            RowLayout {
                Layout.fillWidth: true
                NetworkButton {
                    objectName: "notes-create"; text: "+"; Accessible.name: "Crear nota"; enabled: !win.creating
                    onClicked: { if (!win.flush()) return; win.deleteMode = false; win.creating = true; if (!win.action("create", {group: win.group})) win.creating = false }
                }
                Label { text: win.editing ? "Tu nota" : "Notas"; font.pixelSize: 23; font.bold: true; color: Theme.c("text") }
                Item { Layout.fillWidth: true }
                ComboBox {
                    id: groupSelect; visible: !win.editing
                    Layout.preferredWidth: Math.min(200, panel.width / 3)
                    model: win.groups
                    currentIndex: Math.max(0, win.groups.indexOf(win.group || "Todos"))
                    onActivated: { win.group = currentIndex === 0 ? "" : currentText; win.reload() }
                    Accessible.name: "Tablero por grupo"
                    contentItem: Text { text: groupSelect.displayText; color: Theme.c("text"); verticalAlignment: Text.AlignVCenter; leftPadding: 10; rightPadding: 24; elide: Text.ElideRight }
                    background: Rectangle { color: Theme.surface("surface_alt"); radius: Theme.r(8); border.width: groupSelect.visualFocus ? 1 : 0; border.color: Theme.c("accent") }
                    delegate: ItemDelegate { required property string modelData; width: groupSelect.width; text: modelData; contentItem: Text { text: parent.text; color: Theme.c("text"); font.pixelSize: 13 } background: Rectangle { color: parent.hovered ? Theme.surface("surface_hover") : Theme.c("surface") } }
                    popup.background: Rectangle { color: Theme.c("surface"); radius: Theme.r(8); border.width: 1; border.color: Theme.c("border") }
                }
                NetworkButton { text: win.visuals ? "Ocultar estilo" : "Personalizar"; visible: win.editing; onClicked: win.visuals = !win.visuals }
                NetworkButton { text: win.editing ? "Volver" : "Cerrar"; onClicked: win.handleEscape() }
            }
            Label { Layout.fillWidth: true; visible: !!win.error; text: win.error; textFormat: Text.PlainText; wrapMode: Text.Wrap; color: Theme.c("error") }
            Item {
                id: content
                Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                Flickable {
                    id: board
                    objectName: "notes-board"
                    property int currentIndex: 0
                    readonly property int count: win.notes.length
                    readonly property var layout: JSON.parse(CenterApi.notesLayoutJson(JSON.stringify(win.notes), Math.round(width)))
                    width: parent.width; height: parent.height
                    y: win.expansion * (height + 80)
                    opacity: 1 - win.expansion
                    visible: win.expansion < 1
                    clip: true
                    contentWidth: width; contentHeight: layout.height
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar { }
                    function move(step) {
                        currentIndex = Math.max(0, Math.min(count - 1, currentIndex + step))
                        var item = layout.items[currentIndex]
                        if (item) contentY = Math.max(0, Math.min(Math.max(0, contentHeight - height), item.y < contentY ? item.y : item.y + item.height > contentY + height ? item.y + item.height - height : contentY))
                    }
                    Keys.onEscapePressed: win.handleEscape()
                    Keys.onLeftPressed: move(-1)
                    Keys.onRightPressed: move(1)
                    Keys.onUpPressed: move(-win.columns)
                    Keys.onDownPressed: move(win.columns)
                    Keys.onReturnPressed: { var item = layout.items[currentIndex]; if (item) win.openNote(item.note, Qt.point(item.x, item.y - contentY)) }
                    Repeater {
                        model: board.layout.bands
                        Rectangle {
                            required property var modelData
                            x: modelData.x; y: modelData.y; width: modelData.width; height: modelData.height
                            radius: Theme.r(12); color: Qt.alpha(Theme.c("accent"), 0.06)
                            border.width: 1; border.color: Qt.alpha(Theme.c("border"), 0.45)
                            Text { x: 12; y: 6; width: parent.width - 24; text: modelData.name; textFormat: Text.PlainText; color: Theme.c("text_muted"); font.pixelSize: 12; elide: Text.ElideRight }
                        }
                    }
                    Repeater {
                        model: board.layout.items
                        delegate: Item {
                            id: tile
                            required property var modelData
                            required property int index
                            property var note: modelData.note
                            property bool compact: modelData.compact
                            x: modelData.x; y: modelData.y
                            width: modelData.width; height: modelData.height
                            visible: !(win.editing && win.selectedId === note.id)
                            Rectangle { x: paper.x + 4; y: paper.y + 5; width: paper.width; height: paper.height; rotation: tile.note.style.tilt; radius: tile.note.style.radius; color: "#000000"; opacity: 0.2 }
                            NotePaper {
                                id: paper
                                x: (tile.width - width) / 2; y: (tile.height - height) / 2
                                width: tile.compact ? 164 : 188; height: tile.compact ? 196 : 214
                                style: tile.note.style; rotation: tile.note.style.tilt
                                border.width: win.deleteMode || board.currentIndex === tile.index ? 2 : 0
                                border.color: win.deleteMode ? Theme.c("error") : Theme.c("accent")
                                Column {
                                    anchors.fill: parent; anchors.leftMargin: 36; anchors.rightMargin: 12; anchors.topMargin: 34; anchors.bottomMargin: 12; spacing: 6
                                    Text { width: parent.width; text: tile.note.title || "Sin título"; textFormat: Text.PlainText; font.family: tile.note.style.font; font.pixelSize: tile.compact ? Math.min(14, tile.note.style.font_size) : tile.note.style.font_size; font.bold: true; color: tile.note.style.ink; elide: Text.ElideRight }
                                    Text { width: parent.width; height: tile.compact ? 80 : 122; text: tile.note.text || "Haz clic para escribir…"; textFormat: Text.PlainText; font.family: tile.note.style.font; font.pixelSize: tile.compact ? Math.min(14, tile.note.style.font_size) : tile.note.style.font_size; color: tile.note.style.ink; wrapMode: Text.Wrap; lineHeightMode: Text.FixedHeight; lineHeight: tile.note.style.spacing; maximumLineCount: Math.max(2, Math.floor(height / tile.note.style.spacing)); elide: Text.ElideRight }
                                    Text { width: parent.width; text: tile.note.group; textFormat: Text.PlainText; color: tile.note.style.ink; opacity: 0.6; font.pixelSize: 10; elide: Text.ElideRight }
                                }
                                MouseArea {
                                    id: noteMouse
                                    objectName: "note-drag-" + tile.note.id
                                    anchors.fill: parent; preventStealing: true
                                    property point pressPoint: Qt.point(0, 0)
                                    property bool dragged: false
                                    cursorShape: dragged ? Qt.ClosedHandCursor : Qt.PointingHandCursor
                                    onPressed: function(mouse) { pressPoint = mapToItem(win.contentItem, mouse.x, mouse.y); dragged = false }
                                    onPositionChanged: function(mouse) {
                                        if (!pressed || win.deleteMode) return
                                        var point = mapToItem(win.contentItem, mouse.x, mouse.y)
                                        if (!dragged && Math.hypot(point.x - pressPoint.x, point.y - pressPoint.y) > 12) dragged = true
                                        if (dragged) { win.dragNote = tile.note; win.dragPoint = point }
                                    }
                                    onReleased: function(mouse) {
                                        if (dragged) {
                                            var point = mapToItem(win.contentItem, mouse.x, mouse.y)
                                            if (point.x < panel.x || point.x > panel.x + panel.width || point.y < panel.y || point.y > panel.y + panel.height) {
                                                var global = mapToGlobal(mouse.x, mouse.y)
                                                win.action("detach", {id: tile.note.id, x: Math.round(global.x - 170), y: Math.round(global.y - 30)})
                                            }
                                        }
                                        win.dragNote = null
                                    }
                                    onCanceled: { win.dragNote = null; dragged = false }
                                    onClicked: { if (!dragged) { board.currentIndex = tile.index; win.openNote(tile.note, paper.mapToItem(content, 0, 0)) } }
                                }
                                Accessible.role: Accessible.Button; Accessible.name: tile.note.title
                                Accessible.onPressAction: win.openNote(tile.note, paper.mapToItem(content, 0, 0))
                            }
                        }
                    }
                }
                Label { anchors.centerIn: parent; width: parent.width - 40; horizontalAlignment: Text.AlignHCenter; visible: !win.editing && !win.notes.length; text: win.state.loaded ? "Tu tablero está vacío. Pulsa + para crear una nota." : "Leyendo notas…"; wrapMode: Text.Wrap; color: Theme.c("text_muted") }
                RowLayout {
                    id: expanded
                    visible: win.expansion > 0
                    x: win.origin.x * (1 - win.expansion)
                    y: win.origin.y * (1 - win.expansion)
                    width: content.width; height: content.height
                    opacity: win.expansion; scale: 0.45 + win.expansion * 0.55
                    transformOrigin: Item.TopLeft; spacing: 18
                    ColumnLayout {
                        Layout.fillWidth: true; Layout.fillHeight: true; spacing: 8
                        RowLayout {
                            Layout.fillWidth: true
                            ThemedField { id: titleField; objectName: "note-title"; Layout.fillWidth: true; placeholderText: "Título"; maximumLength: 200; onTextEdited: win.change("title", text) }
                            ThemedField {
                                id: groupField; objectName: "note-group"
                                Layout.preferredWidth: Math.min(180, expanded.width / 3)
                                placeholderText: "Grupo (escribir o elegir)"; maximumLength: 80
                                property bool filtering: false
                                readonly property var suggestions: win.knownGroups.filter(function(g) { return !groupField.filtering || g.toLocaleLowerCase().indexOf(groupField.text.trim().toLocaleLowerCase()) >= 0 })
                                function chooseGroup(value) { text = value; win.change("group", value); groupOptions.close(); editor.forceActiveFocus() }
                                onTextEdited: { filtering = true; win.change("group", text); if (suggestions.length) groupOptions.open(); else groupOptions.close() }
                                onActiveFocusChanged: { if (activeFocus) { filtering = false; if (suggestions.length) groupOptions.open() } }
                                Keys.onDownPressed: { groupOptions.open(); groupList.currentIndex = Math.min(groupList.count - 1, groupList.currentIndex + 1) }
                                Keys.onUpPressed: groupList.currentIndex = Math.max(0, groupList.currentIndex - 1)
                                Keys.onReturnPressed: { if (groupOptions.visible && suggestions[groupList.currentIndex]) chooseGroup(suggestions[groupList.currentIndex]); else groupOptions.close() }
                                Keys.onEscapePressed: function(event) { groupOptions.close(); editor.forceActiveFocus(); event.accepted = true }
                                Popup {
                                    id: groupOptions; objectName: "note-group-options"
                                    parent: groupField; x: 0; y: groupField.height + 4
                                    width: groupField.width; height: Math.min(200, groupList.count * 36 + 8)
                                    padding: 4; focus: false; closePolicy: Popup.CloseOnPressOutside
                                    background: Rectangle { color: Theme.c("surface"); border.width: 1; border.color: Theme.c("border"); radius: Theme.r(8) }
                                    contentItem: ListView {
                                        id: groupList; clip: true; model: groupField.suggestions
                                        delegate: ItemDelegate {
                                            required property string modelData
                                            required property int index
                                            width: groupList.width; height: 36; focusPolicy: Qt.NoFocus
                                            contentItem: Text { text: modelData; textFormat: Text.PlainText; color: Theme.c("text"); elide: Text.ElideRight }
                                            background: Rectangle { color: parent.hovered || groupList.currentIndex === index ? Theme.surface("surface_hover") : "transparent" }
                                            onClicked: groupField.chooseGroup(modelData)
                                        }
                                    }
                                }
                            }
                        }
                        Flickable {
                            id: textScroll
                            Layout.fillWidth: true; Layout.fillHeight: true
                            contentWidth: width - 12; contentHeight: textPage.height; clip: true
                            boundsBehavior: Flickable.StopAtBounds
                            Item {
                                id: textPage
                                width: textScroll.width - 12
                                height: Math.max(textScroll.height, editor.contentHeight + 72)
                                NotePaper { objectName: "note-open-paper"; anchors.fill: parent; style: win.draft.style || ({}); ruleTop: 56 + Math.round((win.draft.style.font_size || 16) * 0.45) }
                                TextArea {
                                    id: editor; objectName: "note-editor"
                                    width: parent.width
                                    textFormat: TextEdit.PlainText; wrapMode: TextEdit.Wrap
                                    leftPadding: 42; rightPadding: 22; topPadding: 36; bottomPadding: 36
                                    color: win.draft.style.ink || "#273044"
                                    selectionColor: Qt.alpha(Theme.c("accent"), 0.3)
                                    selectedTextColor: color
                                    font.family: win.draft.style.font || "Sans Serif"
                                    font.pixelSize: win.draft.style.font_size || 16
                                    background: null
                                    onTextChanged: { if (!win.loading && win.editing && text !== win.draft.text) win.change("text", text) }
                                    onCursorRectangleChanged: win.followCursor(textScroll, editor)
                                    Keys.onPressed: function(event) { if (event.key === Qt.Key_Backtab || (event.key === Qt.Key_Tab && (event.modifiers & Qt.ShiftModifier))) { groupField.forceActiveFocus(); event.accepted = true } }
                                    Keys.onEscapePressed: function(event) { win.closeNote(); event.accepted = true }
                                }
                            }
                        }
                        Label { text: win.saveStatus; color: Theme.c("text_muted"); font.pixelSize: 11 }
                    }
                    ScrollView {
                        visible: win.visuals
                        Layout.preferredWidth: 260; Layout.fillHeight: true
                        contentWidth: availableWidth; clip: true
                        ColumnLayout {
                            width: 244; spacing: 12
                            NotePaper {
                                Layout.alignment: Qt.AlignHCenter
                                Layout.preferredWidth: 150; Layout.preferredHeight: 106
                                style: win.draft.style || ({})
                                rotation: win.draft.style.tilt || 0
                                Text { anchors.fill: parent; anchors.margins: 20; anchors.topMargin: 32; text: win.draft.title || "Tu post-it"; textFormat: Text.PlainText; color: win.draft.style.ink || "#273044"; font.family: win.draft.style.font || "Sans Serif"; font.pixelSize: 14; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight }
                            }
                            Label { text: "PAPEL Y DETALLES"; color: Theme.c("text_muted"); font.pixelSize: 11; font.letterSpacing: 1 }
                            NoteColors { objectName: "note-paper-color"; Layout.fillWidth: true; label: "Papel"; value: win.draft.style.paper || "#fffdf7"; onEdited: function(value) { win.styleChange("paper", value) } }
                            NoteColors { Layout.fillWidth: true; label: "Tinta"; value: win.draft.style.ink || "#273044"; onEdited: function(value) { win.styleChange("ink", value) } }
                            NoteColors { Layout.fillWidth: true; label: "Líneas"; value: win.draft.style.lines || "#cbd8e5"; onEdited: function(value) { win.styleChange("lines", value) } }
                            NoteColors { Layout.fillWidth: true; label: "Pin"; value: win.draft.style.pin || "#df6969"; onEdited: function(value) { win.styleChange("pin", value) } }
                            RowLayout {
                                NetworkButton { text: "Blanco"; onClicked: win.styleChange("paper", "#fffdf7") }
                                NetworkButton { text: "Crema"; onClicked: win.styleChange("paper", "#fff0b5") }
                                NetworkButton { text: "Rosa"; onClicked: win.styleChange("paper", "#fbd6e1") }
                            }
                            ThemedField { Layout.fillWidth: true; text: win.draft.style.font || "Sans Serif"; placeholderText: "Tipografía"; maximumLength: 100; onEditingFinished: { if (text.trim()) win.styleChange("font", text) } Accessible.name: "Tipografía de la nota" }
                            Repeater {
                                model: [{key:"font_size",label:"Tamaño de letra",min:10,max:36}, {key:"spacing",label:"Separación de líneas",min:20,max:60}, {key:"tilt",label:"Inclinación",min:-20,max:20}, {key:"radius",label:"Esquinas",min:0,max:24}]
                                ColumnLayout {
                                    required property var modelData
                                    Layout.fillWidth: true; spacing: 2
                                    Label { text: modelData.label + " · " + Math.round(win.draft.style[modelData.key] || 0); color: Theme.c("text_muted"); font.pixelSize: 12 }
                                    Slider { Layout.fillWidth: true; palette.highlight: Theme.c("accent"); from: modelData.min; to: modelData.max; stepSize: 1; value: win.draft.style[modelData.key] || 0; onMoved: win.styleChange(modelData.key, value); Accessible.name: modelData.label }
                                }
                            }
                            ThemedCheckBox { text: "Papel rayado"; checked: win.draft.style.ruled !== false; onClicked: win.styleChange("ruled", checked) }
                            ThemedCheckBox { text: "Mostrar pin"; checked: win.draft.style.pinned !== false; onClicked: win.styleChange("pinned", checked) }
                            NetworkButton { text: "Reintentar guardado"; visible: !!win.error; onClicked: { win.dirty = true; win.flush() } }
                        }
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                NetworkButton { objectName: "notes-delete-mode"; visible: !win.editing; text: win.deleteMode ? "✓ Terminar borrado" : "🗑 Borrar"; primary: win.deleteMode; onClicked: win.deleteMode = !win.deleteMode; Accessible.name: "Alternar modo de borrar notas" }
                Label { Layout.fillWidth: true; text: win.deleteMode ? "Haz clic en una nota para borrar su archivo." : (!win.editing ? win.notes.length + " notas · " + (win.group || "Todos los grupos") : "Escape para volver al tablero"); color: win.deleteMode ? Theme.c("error") : Theme.c("text_muted"); font.pixelSize: 11; wrapMode: Text.Wrap }
            }
        }
    }
    NotePaper {
        visible: win.dragNote !== null
        z: 100
        x: win.dragPoint.x - width / 2; y: win.dragPoint.y - 35
        width: 188; height: 214; opacity: 0.85
        style: win.dragNote ? win.dragNote.style : ({})
        rotation: win.dragNote ? win.dragNote.style.tilt : 0
        Text { anchors.fill: parent; anchors.margins: 32; anchors.topMargin: 40; text: win.dragNote ? win.dragNote.title : ""; textFormat: Text.PlainText; color: parent.style.ink || "#273044"; wrapMode: Text.Wrap }
    }

}
