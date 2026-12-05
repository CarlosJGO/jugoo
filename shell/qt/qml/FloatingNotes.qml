import QtQuick
import Jugoo.Center 1.0

Window {
    id: manager
    objectName: "jugoo-qt-floating-notes"
    title: "Jugoo Qt Floating Notes"
    visible: false
    property var windows: ({})
    Component { id: factory; FloatingNote {} }
    function reload() {
        var state = JSON.parse(CenterApi.notesJson || "{}")
        var keep = ({})
        ;(state.detached || []).forEach(function(item) {
            var id = item.note.id
            keep[id] = true
            var card = windows[id]
            if (card && card.token !== item.token) { card.destroy(); delete windows[id]; card = null }
            if (!card) {
                card = factory.createObject(manager, {note: item.note, token: item.token, x: item.x, y: item.y, error: state.error || ""})
                windows[id] = card
                card.visible = true
            } else { card.error = state.error || ""; card.applyNote(item.note) }
        })
        Object.keys(windows).forEach(function(id) {
            if (!keep[id]) { windows[id].destroy(); delete windows[id] }
        })
    }
    Connections { target: CenterApi; function onNotesJsonChanged() { manager.reload() } }
    Component.onCompleted: reload()
}
