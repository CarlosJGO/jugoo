import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import "../network"

ColumnLayout {
    id: view
    property var snapshot: ({})
    signal activate(string appid)
    signal refresh(bool alternative)
    spacing: 12
    Label { Layout.fillWidth: true; text: view.snapshot.headline || ""; textFormat: Text.PlainText; wrapMode: Text.Wrap; color: Theme.c("text_muted") }
    RowLayout {
        Layout.fillWidth: true
        NetworkButton { Layout.fillWidth: true; text: "Otras ideas"; enabled: !view.snapshot.busy && (view.snapshot.recommendations || []).length > 0; onClicked: view.refresh(true); Keys.onReturnPressed: view.refresh(true) }
        NetworkButton { text: "Actualizar"; enabled: !view.snapshot.busy; onClicked: view.refresh(false); Keys.onReturnPressed: view.refresh(false) }
    }
    Label { Layout.fillWidth: true; text: view.snapshot.busy ? "Actualizando…" : (view.snapshot.message || ""); textFormat: Text.PlainText; wrapMode: Text.Wrap; color: Theme.c("text_muted"); visible: !!text }
    ScrollView {
        Layout.fillWidth: true; Layout.fillHeight: true
        contentWidth: availableWidth; clip: true
        ColumnLayout {
            width: parent.width; spacing: 13
            Label { text: "Deberías mirar estos"; font.pixelSize: 17; font.bold: true; color: Theme.c("text") }
            Repeater { model: view.snapshot.recommendations || []; delegate: insightCard }
            Label { visible: !(view.snapshot.recommendations || []).length; Layout.fillWidth: true; text: "Por ahora no hay sugerencias con datos suficientes."; wrapMode: Text.Wrap; color: Theme.c("text_muted") }
            Label { text: "Tu top de jugados"; font.pixelSize: 17; font.bold: true; color: Theme.c("text") }
            Repeater { model: (view.snapshot.top_played || []).map(function(game, index) { return Object.assign({}, game, {rank: index + 1}) }); delegate: insightCard }
            Label { visible: !(view.snapshot.top_played || []).length; Layout.fillWidth: true; text: "Aún no hay tiempo de juego confirmado."; wrapMode: Text.Wrap; color: Theme.c("text_muted") }
            Label { visible: (view.snapshot.facts || []).length > 0; text: "¿Sabías que…?"; font.pixelSize: 17; font.bold: true; color: Theme.c("text") }
            Repeater {
                model: view.snapshot.facts || []
                Label { required property string modelData; Layout.fillWidth: true; text: "• " + modelData; textFormat: Text.PlainText; wrapMode: Text.Wrap; color: Theme.c("text_muted") }
            }
            Label { Layout.fillWidth: true; text: view.snapshot.note || ""; textFormat: Text.PlainText; visible: !!text; wrapMode: Text.Wrap; color: Theme.c("text_muted") }
        }
    }
    Component {
        id: insightCard
        Button {
            id: card
            required property var modelData
            required property int index
            Layout.fillWidth: true
            implicitHeight: body.implicitHeight + 20
            Accessible.name: modelData.name
            onClicked: view.activate(modelData.appid)
            Keys.onReturnPressed: view.activate(modelData.appid)
            contentItem: ColumnLayout {
                id: body
                spacing: 5
                Label { Layout.fillWidth: true; text: (card.modelData.rank ? card.modelData.rank + ". " : "") + card.modelData.name; textFormat: Text.PlainText; wrapMode: Text.Wrap; font.bold: true; color: Theme.c("text") }
                Label { Layout.fillWidth: true; text: card.modelData.text; textFormat: Text.PlainText; wrapMode: Text.Wrap; font.pixelSize: 12; color: Theme.c("text_muted") }
            }
            background: Rectangle { radius: Theme.r(9); color: card.hovered || card.visualFocus ? Theme.surface("surface_hover") : Theme.surface("surface_alt"); border.width: card.visualFocus ? 1 : 0; border.color: Theme.c("accent") }
        }
    }
}
