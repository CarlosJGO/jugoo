import QtQuick
import QtQuick.Controls
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0
import "notes"

Window {
    id: card
    objectName: "jugoo-qt-quick-note-" + (note.id || "")
    title: "Jugoo Qt Quick Note " + (note.id || "")
    transientParent: null
    flags: Qt.Window | Qt.FramelessWindowHint
    color: "transparent"
    width: 340; height: 380
    minimumWidth: 240; minimumHeight: 220
    property var note: ({style: {}})
    property string token: ""
    property bool dirty: false
    property bool loading: true
    property bool awaitingSave: false
    property bool closingRequested: false
    property string pendingTitle: ""
    property string pendingText: ""
    property string error: ""
    function applyNote(next) {
        note = next
        if (awaitingSave) {
            if (next.title === pendingTitle && next.text === pendingText) awaitingSave = false
            else if (error) { awaitingSave = false; dirty = true }
        }
        if (!dirty && !awaitingSave) {
            loading = true; titleField.text = next.title; editor.text = next.text; loading = false
            if (closingRequested) Qt.callLater(function() { card.closeCard() })
        }
        CenterApi.noteLineSpacing(editor.textDocument, note.style.spacing || 28)
    }
    function save() {
        timer.stop()
        if (!dirty) return true
        pendingTitle = titleField.text; pendingText = editor.text
        awaitingSave = true; dirty = false
        error = CenterApi.notesAction("float_save", JSON.stringify({id: note.id, token: token, title: pendingTitle, text: pendingText}))
        if (error) { awaitingSave = false; dirty = true }
        return !error
    }
    function followCursor(flick, area) {
        if (!area.activeFocus) return
        var r = area.cursorRectangle, pad = 12
        var top = area.y + r.y - pad, bottom = area.y + r.y + r.height + pad
        if (top < flick.contentY) flick.contentY = Math.max(0, top)
        else if (bottom > flick.contentY + flick.height) flick.contentY = Math.min(Math.max(0, flick.contentHeight - flick.height), bottom - flick.height)
    }
    function edited() { if (!loading) { dirty = true; timer.restart() } }
    function closeCard() {
        closingRequested = true
        if (dirty) { save(); return }
        if (!awaitingSave) CenterApi.notesAction("float_close", JSON.stringify({id: note.id, token: token}))
    }
    // It is closed for the host: only its way out is left.
    function retire() {
        timer.stop()
        nail.blank = !!note.ephemeral && !titleField.text.trim() && !editor.text.trim()
        if (nail.moves) CenterApi.shade(title, false)
        nail.leave()
    }
    Pinned {
        id: nail
        objectName: "nail"
        z: 1
        anchors.fill: parent
        card: sheet
        paper: card.note.style.paper || "#fffdf7"
        pin: card.note.style.pin || "#df6969"
        // Its rule maps it without shadow: it would be that of the whole window.
        onArrived: shade.restart()
        onGone: { card.visible = false; card.destroy() }
    }
    Timer { id: shade; interval: 60; onTriggered: if (!nail.busy) CenterApi.shade(card.title, true) }
    onClosing: function(event) { event.accepted = false; closeCard() }
    Component.onCompleted: { Theme.applyJson(CenterApi.themeJson); applyNote(note); editor.forceActiveFocus(); nail.arrive() }
    Connections { target: CenterApi; function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) } }
    Timer { id: timer; interval: 350; onTriggered: card.save() }
    Item {
        id: sheet
        anchors.fill: parent
        enabled: !nail.leaving
        layer.enabled: nail.busy; layer.smooth: true
        NotePaper { anchors.fill: parent; style: Object.assign({}, card.note.style, {ruled: false}); border.width: 1; border.color: Qt.alpha(card.note.style.ink || "#273044", 0.18) }
        MouseArea {
            objectName: "floating-note-drag"
            x: 0; y: 0; width: parent.width - 36; height: 36
            cursorShape: Qt.SizeAllCursor
            onPressed: CenterApi.moveNoteWindow(card)
            Text { x: 14; anchors.verticalCenter: parent.verticalCenter; text: "Nota rápida"; color: card.note.style.ink || "#273044"; opacity: 0.65; font.pixelSize: 11 }
        }
        ToolButton {
            anchors.right: parent.right; width: 36; height: 36
            text: "×"; palette.buttonText: card.note.style.ink || "#273044"
            Accessible.name: "Cerrar nota flotante"; onClicked: card.closeCard()
        }
        TextField {
            id: titleField
            objectName: "floating-note-title"
            x: 18; y: 36; width: parent.width - 36; height: 34
            maximumLength: 200; placeholderText: "Título (opcional)"
            font.bold: true; font.pixelSize: 16; font.family: card.note.style.font || "Sans Serif"
            color: card.note.style.ink || "#273044"; background: null
            onTextEdited: card.edited()
            Keys.onEscapePressed: card.closeCard()
        }
        Flickable {
            id: scroll
            x: 8; y: 76; width: parent.width - 16; height: parent.height - y - 26
            contentWidth: width - 12; contentHeight: scrollPage.height; clip: true
            boundsBehavior: Flickable.StopAtBounds
            Item {
                id: scrollPage
                width: scroll.width - 12
                height: Math.max(scroll.height, editor.contentHeight + 40)
                NotePaper { anchors.fill: parent; style: Object.assign({}, card.note.style, {pinned: false, radius: 0}); ruleTop: 36 + Math.round((card.note.style.font_size || 16) * 0.45) }
                TextArea {
                    id: editor
                    objectName: "floating-note-editor"
                    width: parent.width; leftPadding: 38; rightPadding: 14; topPadding: 16; bottomPadding: 24
                    placeholderText: "Escribe una nota…"
                    placeholderTextColor: Qt.alpha(card.note.style.ink || "#273044", 0.5)
                    textFormat: TextEdit.PlainText; wrapMode: TextEdit.Wrap
                    font.family: card.note.style.font || "Sans Serif"; font.pixelSize: card.note.style.font_size || 16
                    color: card.note.style.ink || "#273044"; background: null
                    selectionColor: Qt.alpha(Theme.c("accent"), 0.3); selectedTextColor: color
                    onTextChanged: { if (!card.loading && text !== card.note.text) card.edited() }
                    onCursorRectangleChanged: card.followCursor(scroll, editor)
                    Keys.onEscapePressed: card.closeCard()
                }
            }
        }
        Text { x: 12; anchors.bottom: parent.bottom; anchors.bottomMargin: 6; width: parent.width - 36; text: card.error || ((card.dirty || card.awaitingSave) ? "Guardando…" : (card.note.ephemeral ? "Borrador · se descarta si está vacío" : "Guardado · también en el panel")); textFormat: Text.PlainText; elide: Text.ElideRight; font.pixelSize: 10; color: card.error ? Theme.c("error") : (card.note.style.ink || "#273044"); opacity: 0.65 }
        MouseArea { anchors.right: parent.right; anchors.bottom: parent.bottom; width: 22; height: 22; cursorShape: Qt.SizeFDiagCursor; onPressed: CenterApi.resizeNoteWindow(card); Text { anchors.centerIn: parent; text: "◢"; color: card.note.style.ink || "#273044"; opacity: 0.5 } }
    }
}
