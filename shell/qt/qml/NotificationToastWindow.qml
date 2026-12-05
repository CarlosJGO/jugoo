import QtQuick
import Jugoo.Center 1.0
import theme 1.0

// Unmapped manager. Each toast is its own non-focusable toplevel, so the
// compositor can animate every arrival, including cards added to a busy queue.
Window {
    id: manager
    objectName: "jugoo-qt-notification-toast"
    title: "Jugoo Qt Notification Toast"
    visible: false
    property var cards: []
    property var cardWindows: ({})

    Component { id: cardFactory; NotificationToastCard {} }
    property var whisperFactory: null

    function factoryFor(whisper) {
        if (!whisper) return cardFactory
        if (!whisperFactory)
            whisperFactory = Qt.createComponent("NotificationWhisperCard.qml")
        if (whisperFactory.status !== Component.Ready) {
            console.error(whisperFactory.errorString())
            return null
        }
        return whisperFactory
    }

    function reload() {
        var data = JSON.parse(CenterApi.toastsJson || "{}")
        var next = data.items || []
        var immediate = data.immediate_close_ids || []
        var keep = ({})
        for (var i = 0; i < next.length; ++i) {
            var note = next[i]
            var key = String(note.id)
            keep[key] = true
            var card = cardWindows[key]
            if (card && card.whisper !== !!data.whisper) {
                card.retire(true)
                delete cardWindows[key]
                card = null
            }
            if (!card) {
                var factory = factoryFor(!!data.whisper)
                if (!factory) continue
                card = factory.createObject(manager, {
                    note: note,
                    whisper: !!data.whisper,
                    cardHeight: data.card_height || 96,
                    width: data.width || 340,
                    motionEnabled: data.animations !== false
                })
                cardWindows[key] = card
            } else {
                card.note = note
                card.whisper = !!data.whisper
                card.cardHeight = data.card_height || 96
                card.width = data.width || 340
                card.motionEnabled = data.animations !== false
            }
            card.visible = true
        }
        for (var oldKey in cardWindows) {
            if (!keep[oldKey]) {
                var old = cardWindows[oldKey]
                delete cardWindows[oldKey]
                old.retire(immediate.indexOf(Number(oldKey)) !== -1)
            }
        }
        cards = next
    }
    Connections {
        target: CenterApi
        function onToastsJsonChanged() { manager.reload() }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
    }
    Component.onCompleted: {
        Theme.applyJson(CenterApi.themeJson)
        reload()
    }
}
