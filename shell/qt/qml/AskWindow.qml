import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Jugoo.Center 1.0
import theme 1.0
import "components"

// What is written to the cat (QtAskPopup): a reminder or a question. It answers in
// bar/CatSpeech.qml; when something is missing, the text stays here to complete it.
BarPopup {
    id: win
    panelView: "ask"
    title: "Jugoo Qt Ask"
    focusItem: entry
    property string problem: ""
    onOpened: { entry.text = ""; problem = "" }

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
            placeholderText: "Háblale a tu mascota…"
            Accessible.name: "Mensaje para tu mascota"
            onTextEdited: win.problem = ""
            onAccepted: {
                if (text.trim()) win.problem = win.act("send", {text: text})
                else CenterApi.requestHide()
            }
        }
    }
    Label {
        objectName: "ask-hint"
        Layout.fillWidth: true
        text: win.problem || (win.state.ai ? "Enter envía · Esc cierra · /new empieza otra conversación"
                                  : "Enter envía · Esc cierra · Prueba: «recuérdame en 20 sacar la ropa»")
        textFormat: Text.PlainText
        elide: Text.ElideRight
        color: Theme.c(win.problem ? "warning" : "text_muted")
        font.pixelSize: 11
    }
}
