import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0
import "components"

// Chooses files, a folder or where to save, over whatever window asked for it:
// one of Jugoo (CenterApi.chooseFile) or any app (CenterApi.chooserJson). It is a folder: it comes closed, its flap falls towards you and inside is what it
// holds; its tab says which folder it is. To leave, the flap closes again.
Window {
    id: win
    objectName: "jugoo-qt-file-picker"
    title: "Jugoo Qt Files"
    color: "transparent"
    flags: Qt.FramelessWindowHint
    transientParent: null
    visible: false
    width: 1280; height: 720
    LayerShell.Window.scope: "shell-qt-stage"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom
                               | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive

    property string asked: ""       // what it is for
    property string kind: ""        // of an app, its mode
    property var request: null      // what an app asks; null when it is Jugoo
    readonly property string mode: request ? request.mode : "open"      // open, save, folder
    readonly property bool saving: mode === "save"
    readonly property bool multiple: !!request && request.multiple
    property int filter: 0          // which of request.filters
    property var marked: []         // paths, when several can be chosen
    property string named: ""       // the name to save with, while a path is typed over it
    property string replacing: ""   // the file that is there already: saving over it is asked first
    property bool open: false       // false while it leaves
    property var places: []
    property var here: ({path: "", entries: []})
    property var last: ({})         // kind -> the folder where the last one was chosen
    property string wrong: ""       // a typed path that cannot be opened
    readonly property bool typing: /^[~\/]/.test(entry.text)
    readonly property var shown: {
        if (saving) return here.entries
        var wanted = typing ? "" : entry.text.trim().toLowerCase()
        return here.entries.filter(function(file) { return file.name.toLowerCase().indexOf(wanted) >= 0 })
    }
    readonly property bool pictures: request ? !!here.pictures : kind === "image" && !every.checked

    function start(title, what, from) {
        finish([])
        request = from || null
        asked = title || {open: "Abrir", save: "Guardar", folder: "Elegir una carpeta"}[mode]
        kind = what
        filter = from ? from.filter : 0
        every.checked = false
        naming.visible = false
        here = {path: "", entries: []}
        entry.text = named = from ? from.name : ""
        places = JSON.parse(CenterApi.filePlaces())
        if (from && from.folder) go(from.folder)
        if (!here.path || here.error) {
            here = {path: "", entries: []}
            go(last[what] || CenterApi.fileStart(what))
        }
        open = true
        visible = true
        raise()
        requestActivate()
        entry.forceActiveFocus()
        // The extension stays when another name is typed.
        if (saving) entry.select(0, named.lastIndexOf(".") > 0 ? named.lastIndexOf(".") : named.length)
        moving.play(1)
    }
    function read(path) {
        var patterns = mode === "folder" ? "[]" : request && request.filters.length ? JSON.stringify(request.filters[filter][1]) : ""
        return JSON.parse(CenterApi.listFolder(path, every.checked ? "" : kind, hiddenToo.checked, patterns))
    }
    function go(path) {
        var found = read(path)
        if (found.file && mode === "folder") { wrong = "Eso no es una carpeta"; return }
        if (found.file) { finish([found.path]); return }
        if (found.error && here.path) { wrong = found.error; return }
        wrong = found.error || ""
        replacing = ""
        marked = []
        here = found
        if (!saving) entry.clear(); else if (typing) entry.text = named
    }
    function up() {
        var from = here.path
        go(from.replace(/\/[^\/]*$/, "") || "/")
        if (mode === "open") for (var i = 0; i < shown.length; i++) if (shown[i].path === from) grid.currentIndex = i
    }
    function use(file) {
        if (!file) return
        if (file.dir) go(file.path); else if (saving) save(file.name); else finish([file.path])
    }
    function save(name) {
        var target = JSON.parse(CenterApi.saveTarget(here.path, name))
        if (target.folder) go(target.folder)
        else if (target.error) wrong = target.error
        else if (!target.exists || replacing === target.path) finish([target.path])
        else { replacing = target.path; wrong = "Ya existe «" + target.path.split("/").pop() + "». ¿Reemplazarlo?" }
    }
    function accept() {     // the main button
        if (saving) save(entry.text)
        else if (typing) go(entry.text)
        else if (mode === "folder") finish([here.path])
        else if (marked.length) finish(marked)
        else use(shown[grid.currentIndex])
    }
    function enter() {
        var file = shown[grid.currentIndex]
        if (mode !== "open" && !typing && file && file.dir) go(file.path); else accept()
    }
    function toggle(file) {
        if (file && !file.dir) marked = marked.indexOf(file.path) < 0 ? marked.concat(file.path) : marked.filter(function(path) { return path !== file.path })
    }
    function mark(from, to) {
        marked = shown.slice(Math.max(0, Math.min(from, to)), Math.max(from, to) + 1)
                      .filter(function(file) { return !file.dir }).map(function(file) { return file.path })
    }
    // A file is pointed at: with the mouse, or going through them with the arrows.
    function point(index) {
        var file = shown[index]
        grid.currentIndex = index
        if (!saving || !file || file.dir) return
        entry.text = named = file.name
        wrong = replacing = ""
    }
    function finish(paths) {
        if (!open) return
        open = false
        if (paths.length) last[kind] = here.path
        if (request) CenterApi.chooserDone(request.id, JSON.stringify(paths), filter)
        else CenterApi.fileChosen(paths.length ? paths[0] : "")
        moving.play(0)
    }
    function attend() {     // to the apps
        var from = JSON.parse(CenterApi.chooserJson)
        if (from.id) { if (!open || !request || request.id !== from.id) start(from.title, from.mode, from) }
        else if (request) finish([])    // it no longer wants it
    }
    onClosing: function(close) { close.accepted = false; finish([]) }
    Connections {
        target: CenterApi
        function onFileChooserAsked(title, what) { win.start(title, what) }
        function onChooserJsonChanged() { win.attend() }
        // Whoever asked is gone.
        function onVisibleChanged() { if (!win.request && !CenterApi.visible) win.finish([]) }
        function onViewChanged() { if (!win.request) win.finish([]) }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
    }
    Component.onCompleted: { Theme.applyJson(CenterApi.themeJson); attend() }

    property real t: 0
    NumberAnimation {
        id: moving
        target: win; property: "t"
        function play(end) { stop(); to = end; duration = Theme.duration(end ? 360 : 220); start() }
        onFinished: if (!win.open) { win.visible = false; win.here = {path: "", entries: []} }
    }

    component Line: Label { textFormat: Text.PlainText; elide: Text.ElideMiddle; maximumLineCount: 1; color: Theme.c("text"); font.pixelSize: 12 }

    Rectangle {
        anchors.fill: parent
        color: Theme.c("background"); opacity: 0.55 * win.t
        MouseArea { anchors.fill: parent; onClicked: win.finish([]) }
    }
    Item {
        id: folder
        width: Math.min(780, win.width - 60); height: Math.min(540, win.height - 90)
        x: (win.width - width) / 2; y: (win.height - height) / 2 + 14
        scale: 0.6 + 0.4 * Stage.spring(Stage.part(win.t, 0, 0.5))
        opacity: Stage.part(win.t, 0, 0.1)
        Rectangle {     // its tab
            objectName: "files-tab"
            x: Theme.r(18); y: -26
            width: Math.min(folder.width / 2, name.implicitWidth + 32); height: 50; radius: Theme.r(12)
            color: Theme.c("primary")
            Line { id: name; x: 16; y: 6; width: parent.width - 32; text: win.here.path === "/" ? "/" : win.here.path.split("/").pop(); color: Theme.c("background"); font.bold: true }
        }
        ThemeSurface {
            id: card
            anchors.fill: parent
            sceneHeight: height
            radius: Theme.r(16)
            clip: true
            opacity: win.t > 0.2 ? 1 : 0    // still closed
            MouseArea { anchors.fill: parent }
            RowLayout {
                anchors { fill: parent; margins: 14 }
                spacing: 14
                ListView {      // the usual places
                    objectName: "files-places"
                    Layout.preferredWidth: 150; Layout.fillHeight: true
                    clip: true; spacing: 2
                    model: win.places
                    delegate: AbstractButton {
                        id: place
                        required property var modelData
                        readonly property bool current: win.here.path === modelData.path
                        width: ListView.view.width; height: 34
                        hoverEnabled: true
                        focusPolicy: Qt.NoFocus
                        Accessible.name: modelData.name
                        onClicked: win.go(modelData.path)
                        background: Rectangle { radius: Theme.r(8); color: place.current ? Qt.alpha(Theme.c("accent"), 0.18) : place.hovered ? Theme.surface("surface_hover") : "transparent" }
                        contentItem: RowLayout {
                            spacing: 8
                            Image { Layout.leftMargin: 8; Layout.preferredWidth: 18; Layout.preferredHeight: 18; sourceSize: Qt.size(36, 36); source: "image://themeIcon/" + place.modelData.icon + "?tint=" + encodeURIComponent(Theme.c(place.current ? "accent" : "text_muted")) }
                            Line { Layout.fillWidth: true; text: place.modelData.name; color: Theme.c(place.current ? "accent" : "text") }
                        }
                    }
                }
                ColumnLayout {
                    spacing: 8
                    Line { objectName: "files-asked"; Layout.fillWidth: true; text: win.asked; font.pixelSize: 15; font.bold: true }
                    RowLayout {
                        spacing: 6
                        IconKey { objectName: "files-up"; glyph: "go-up-symbolic"; text: "Carpeta de arriba"; focusPolicy: Qt.NoFocus; enabled: win.here.path !== "/"; onClicked: win.up() }
                        ThemedField {
                            id: entry
                            objectName: "files-entry"
                            Layout.fillWidth: true
                            implicitHeight: 34
                            placeholderText: win.saving ? "Nombre del archivo" : win.here.path
                            Accessible.name: win.saving ? "Nombre del archivo, o una ruta" : "Buscar en esta carpeta, o escribir una ruta"
                            onTextEdited: {
                                win.wrong = win.replacing = ""
                                if (!win.saving) return
                                grid.currentIndex = -1
                                if (!win.typing) win.named = text
                            }
                            Keys.onPressed: function(event) {
                                var step = {[Qt.Key_Down]: grid.columns, [Qt.Key_Up]: -grid.columns}[event.key]
                                // Sideways is for the cursor when there is something written.
                                if (!text && grid.columns > 1) step = step || {[Qt.Key_Right]: 1, [Qt.Key_Left]: -1}[event.key]
                                if (step) {
                                    if (win.marked.length < 2) win.marked = []
                                    win.point(grid.currentIndex < 0 ? Math.min(0, grid.count - 1) : Math.max(0, Math.min(grid.count - 1, grid.currentIndex + step)))
                                }
                                // Held down, it would answer that yes, replace it.
                                else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) { if (!event.isAutoRepeat) win.enter() }
                                else if (event.key === Qt.Key_Backspace && !text && !win.saving) win.up()
                                else if (win.multiple && event.key === Qt.Key_Space && event.modifiers & Qt.ControlModifier) win.toggle(win.shown[grid.currentIndex])
                                else if (win.multiple && !text && event.key === Qt.Key_A && event.modifiers & Qt.ControlModifier) win.mark(0, grid.count - 1)
                                else if (event.key === Qt.Key_H && event.modifiers & Qt.ControlModifier) hiddenToo.toggle()
                                else if (event.key === Qt.Key_Escape) win.finish([])
                                else return
                                event.accepted = true
                            }
                        }
                        IconKey { objectName: "files-new-folder"; visible: win.mode !== "open"; glyph: "folder-new-symbolic"; text: "Carpeta nueva"; focusPolicy: Qt.NoFocus; onClicked: { naming.clear(); naming.visible = true; naming.forceActiveFocus() } }
                    }
                    ThemedField {
                        id: naming
                        objectName: "files-folder-name"
                        Layout.fillWidth: true
                        implicitHeight: 34
                        visible: false
                        placeholderText: "Nombre de la carpeta nueva: Enter la crea"
                        Accessible.name: "Nombre de la carpeta nueva"
                        onVisibleChanged: if (!visible) entry.forceActiveFocus()
                        Keys.onEscapePressed: visible = false
                        onAccepted: {
                            var made = JSON.parse(CenterApi.makeFolder(win.here.path, text))
                            if (made.error) { win.wrong = made.error; return }
                            visible = false
                            win.go(made.path)
                        }
                    }
                    GridView {
                        id: grid
                        objectName: "files-grid"
                        readonly property int columns: win.pictures ? Math.max(1, Math.floor(width / 140)) : 1
                        Layout.fillWidth: true; Layout.fillHeight: true
                        clip: true
                        boundsBehavior: Flickable.StopAtBounds
                        cellWidth: Math.floor(width / columns); cellHeight: win.pictures ? 122 : 34
                        model: win.shown
                        // Saving, or choosing this very folder, Enter does it: nothing is pointed at.
                        onModelChanged: currentIndex = count && (win.mode === "open" || (win.mode === "folder" && entry.text)) ? 0 : -1
                        keyNavigationEnabled: false
                        ScrollBar.vertical: ScrollBar { policy: grid.contentHeight > grid.height ? ScrollBar.AsNeeded : ScrollBar.AlwaysOff }
                        delegate: Item {
                            id: file
                            required property var modelData
                            required property int index
                            objectName: "files-" + modelData.name
                            width: grid.cellWidth; height: grid.cellHeight
                            Accessible.role: Accessible.ListItem
                            Accessible.name: modelData.name
                            Accessible.onPressAction: win.use(modelData)
                            Rectangle {
                                anchors { fill: parent; margins: 2 }
                                radius: Theme.r(8)
                                readonly property bool current: grid.currentIndex === file.index
                                border.width: current && win.marked.length ? 1 : 0
                                border.color: Theme.c("accent")
                                color: (win.marked.length ? win.marked.indexOf(file.modelData.path) >= 0 : current) ? Qt.alpha(Theme.c("accent"), 0.22) : pointer.containsMouse ? Theme.surface("surface_hover") : "transparent"
                            }
                            Image {
                                id: picture
                                readonly property bool small: !win.pictures
                                x: small ? 10 : 8; y: 8
                                width: small ? 18 : parent.width - 16; height: small ? 18 : 86
                                asynchronous: true
                                fillMode: Image.PreserveAspectFit
                                sourceSize: small ? Qt.size(36, 36) : file.modelData.url ? Qt.size(256, 172) : Qt.size(64, 64)
                                source: !small && file.modelData.url ? file.modelData.url
                                      : "image://themeIcon/" + (file.modelData.dir ? "folder" : file.modelData.url ? "image-x-generic" : win.kind === "audio" ? "audio-x-generic" : "text-x-generic")
                                        + (small ? "?tint=" + encodeURIComponent(Theme.c(file.modelData.dir ? "accent" : "text_muted")) : "")
                            }
                            Image { visible: picture.status === Image.Error; anchors.centerIn: picture; width: 40; height: 40; sourceSize: Qt.size(80, 80); source: visible ? "image://themeIcon/image-x-generic" : "" }
                            Line {
                                x: picture.small ? 38 : 8; y: picture.small ? 0 : 98
                                width: parent.width - x - 8; height: picture.small ? parent.height : 18
                                horizontalAlignment: picture.small ? Text.AlignLeft : Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                                text: file.modelData.name
                            }
                            MouseArea {
                                id: pointer
                                anchors.fill: parent
                                hoverEnabled: true
                                onClicked: function(mouse) {
                                    if (file.modelData.dir) { win.go(file.modelData.path); return }
                                    if (win.multiple && mouse.modifiers & Qt.ControlModifier) win.toggle(file.modelData)
                                    else if (win.multiple && mouse.modifiers & Qt.ShiftModifier) { win.mark(grid.currentIndex, file.index); return }
                                    else win.marked = win.multiple ? [file.modelData.path] : []
                                    win.point(file.index)
                                }
                                onDoubleClicked: win.use(file.modelData)
                            }
                        }
                        Line {
                            objectName: "files-nothing"
                            anchors.centerIn: parent
                            visible: !grid.count
                            text: win.here.error || (entry.text && !win.typing && !win.saving ? "Nada se llama así aquí" : win.mode === "folder" ? "No hay carpetas dentro" : win.request && win.request.filters.length ? "Aquí no hay archivos de ese tipo" : win.kind === "image" ? "Aquí no hay imágenes" : win.kind === "audio" ? "Aquí no hay sonidos" : "Está vacía")
                            color: Theme.c("text_muted")
                        }
                    }
                    RowLayout {
                        spacing: 12
                        ThemedCheckBox { id: every; objectName: "files-every"; visible: !win.request && !!win.kind; text: "Todos los archivos"; focusPolicy: Qt.NoFocus; onToggled: win.go(win.here.path) }
                        ThemedCheckBox { id: hiddenToo; objectName: "files-hidden"; text: "Ocultos"; focusPolicy: Qt.NoFocus; onCheckedChanged: if (win.here.path) win.go(win.here.path) }
                        ThemedButton {
                            objectName: "files-filter"
                            visible: !!win.request && win.request.filters.length > 1
                            Layout.maximumWidth: 170
                            clip: true
                            text: visible ? win.request.filters[win.filter][0] : ""
                            focusPolicy: Qt.NoFocus
                            onClicked: filters.popup(this, 0, -Math.min(filters.count * 32 + 14, 300))
                            ThemedMenu {
                                id: filters
                                height: Math.min(implicitHeight, 300)
                                onClosed: entry.forceActiveFocus()
                                Repeater {
                                    model: win.request ? win.request.filters : []
                                    ThemedMenuItem {
                                        required property var modelData
                                        required property int index
                                        text: modelData[0]
                                        onTriggered: { win.filter = index; win.go(win.here.path) }
                                    }
                                }
                            }
                        }
                        Line { objectName: "files-wrong"; Layout.fillWidth: true; text: win.wrong || (win.saving ? win.here.path : win.multiple ? "Ctrl o Mayús: varios" : ""); color: Theme.c(win.wrong ? "warning" : "text_muted") }
                        ThemedButton { objectName: "files-cancel"; text: "Cancelar"; onClicked: win.finish([]) }
                        ThemedButton {
                            objectName: "files-open"
                            text: win.replacing ? "Reemplazar"
                                : (win.request && win.request.accept || {open: "Abrir", save: "Guardar", folder: "Elegir esta"}[win.mode]) + (win.marked.length > 1 ? " " + win.marked.length : "")
                            primary: true
                            enabled: win.saving ? !!entry.text.trim() : win.mode === "folder" ? !win.here.error : win.typing || win.marked.length > 0 || grid.currentIndex >= 0
                            onClicked: win.accept()
                        }
                    }
                }
            }
        }
        Rectangle {     // its flap
            anchors.fill: parent
            radius: Theme.r(16)
            visible: win.t < 1
            opacity: 1 - Stage.part(win.t, 0.55, 0.95)
            color: Qt.tint(Theme.c("surface_alt"), Qt.alpha(Theme.c("primary"), 0.55))
            Rectangle { anchors { fill: parent; margins: 10 } radius: Theme.r(10); color: "transparent"; border.width: 1; border.color: Qt.alpha(Theme.c("background"), 0.3) }
            transform: Rotation { origin.x: folder.width / 2; origin.y: folder.height; axis { x: 1; y: 0; z: 0 } angle: -68 * Stage.wave(Stage.part(win.t, 0.25, 1)) }
        }
    }
}
