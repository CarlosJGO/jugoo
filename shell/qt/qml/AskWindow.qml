import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Jugoo.Center 1.0
import theme 1.0
import "components"

// What is written to the cat (QtAskPopup): a reminder, a question, or the answer to
// what it asked, with its options to complete. It answers in bar/CatSpeech.qml; when
// something is missing, the text stays here to complete it.
BarPopup {
    id: win
    panelView: "ask"
    title: "Jugoo Qt Ask"
    focusItem: entry
    property string problem: ""
    property int pick: 0
    readonly property var question: state.question || null
    // The options that start like what is written; one of them is suggested.
    readonly property var fitting: question ? question.options.filter(function(o) { return o.toLowerCase().indexOf(entry.text.toLowerCase()) === 0 }) : []
    readonly property string suggestion: fitting.length ? fitting[pick % fitting.length] : ""
    onOpened: { entry.text = ""; problem = ""; pick = 0 }
    function send(text) { problem = act("send", {text: text, id: question ? question.id : ""}) }

    Label {
        objectName: "ask-question"
        Layout.fillWidth: true
        visible: !!win.question
        text: win.question ? win.question.text : ""
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        maximumLineCount: 4
        elide: Text.ElideRight
        color: Theme.c("text")
        font.pixelSize: 14
    }
    RowLayout {
        spacing: 10
        Image { source: "image://themeIcon/system-search-symbolic?tint=" + encodeURIComponent(Theme.c("accent")); sourceSize: Qt.size(36, 36); Layout.preferredWidth: 18; Layout.preferredHeight: 18 }
        ThemedField {
            id: entry
            objectName: "ask-entry"
            Layout.fillWidth: true
            implicitHeight: 46
            font.pixelSize: 15
            maximumLength: 4000
            placeholderText: win.suggestion ? "" : "Háblale a tu mascota…"
            Accessible.name: win.question ? "Respuesta para tu mascota" : "Mensaje para tu mascota"
            Accessible.description: win.question ? win.question.text : ""
            onTextEdited: { win.problem = ""; win.pick = 0 }
            onAccepted: {
                if (text.trim()) win.send(text)
                else CenterApi.requestHide()
            }
            Keys.onPressed: function(event) {
                var n = win.fitting.length
                if (event.key === Qt.Key_Right && event.modifiers === Qt.NoModifier && ghost.text) text = win.suggestion
                else if (event.key === Qt.Key_Down && n) win.pick = (win.pick + 1) % n
                else if (event.key === Qt.Key_Up && n) win.pick = (win.pick + n - 1) % n
                else return
                event.accepted = true
            }
            Label {
                id: ghost
                objectName: "ask-suggestion"
                x: entry.cursorRectangle.x
                width: Math.max(0, entry.width - x - entry.rightPadding)
                height: entry.height
                verticalAlignment: Text.AlignVCenter
                text: entry.cursorPosition === entry.length && !entry.selectedText ? win.suggestion.slice(entry.length) : ""
                textFormat: Text.PlainText
                elide: Text.ElideRight
                font: entry.font
                color: Theme.c("text_muted")
                opacity: 0.7
            }
        }
    }
    Flow {
        Layout.fillWidth: true
        visible: !!win.question
        spacing: 6
        Repeater {
            model: win.question ? win.question.options : []
            ThemedButton {
                required property string modelData
                objectName: "ask-option"
                text: modelData
                implicitHeight: 30
                primary: modelData === win.suggestion
                focusPolicy: Qt.NoFocus
                onClicked: win.send(modelData)
            }
        }
    }
    Label {
        objectName: "ask-hint"
        Layout.fillWidth: true
        text: win.problem || (win.question ? "→ completa · ↑↓ cambia la respuesta · Enter responde · Esc la deja para luego"
                              : win.state.ai ? "Enter envía · Esc cierra · /new empieza otra conversación"
                                             : "Enter envía · Esc cierra · Prueba: «recuérdame en 20 sacar la ropa»")
        textFormat: Text.PlainText
        elide: Text.ElideRight
        color: Theme.c(win.problem ? "warning" : "text_muted")
        font.pixelSize: 11
    }
}
