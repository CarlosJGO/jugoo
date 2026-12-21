import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import "../network"

ColumnLayout {
    id: view
    property var snapshot: ({})
    readonly property bool busy: !!snapshot.busy
    signal activate(string appid)
    signal alternative()
    signal refresh()
    spacing: 12
    onSnapshotChanged: if (flick.contentY > flick.contentHeight) flick.contentY = 0

    Label { Layout.fillWidth: true; visible: !!text; text: view.snapshot.headline || ""; textFormat: Text.PlainText; wrapMode: Text.Wrap; font.pixelSize: 12; lineHeight: 1.25; color: Theme.c("text_muted") }
    RowLayout {
        Layout.fillWidth: true
        NetworkButton { Layout.fillWidth: true; text: "Otras ideas"; enabled: !view.busy && (view.snapshot.recommendations || []).length > 0; onClicked: view.alternative(); Keys.onReturnPressed: view.alternative() }
        NetworkButton { text: "Actualizar"; enabled: !view.busy; onClicked: view.refresh(); Keys.onReturnPressed: view.refresh() }
    }
    Label { Layout.fillWidth: true; text: view.busy ? "Leyendo tu biblioteca…" : (view.snapshot.message || ""); textFormat: Text.PlainText; wrapMode: Text.Wrap; color: Theme.c("text_muted"); visible: !!text }

    Flickable {
        id: flick
        objectName: "steam-insights-list"
        Layout.fillWidth: true; Layout.fillHeight: true
        contentWidth: width; contentHeight: sections.implicitHeight
        clip: true; boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { }
        ColumnLayout {
            id: sections
            width: flick.width - 12
            spacing: 20

            Section { title: "Para estrenar"; subtitle: "Lo que tienes sin probar y encaja contigo"; games: view.snapshot.recommendations || [] }
            Section { title: "Para retomar"; games: view.snapshot.comeback || [] }
            Section { title: "Últimas dos semanas"; games: view.snapshot.recent || []; compact: true }
            Section { title: "Tu top de jugados"; games: view.snapshot.top_played || []; compact: true; ranked: true }
            ColumnLayout {
                Layout.fillWidth: true; spacing: 8
                visible: (view.snapshot.facts || []).length > 0
                Heading { text: "¿Sabías que…?" }
                Repeater {
                    model: view.snapshot.facts || []
                    Label { required property string modelData; Layout.fillWidth: true; text: modelData; textFormat: Text.PlainText; wrapMode: Text.Wrap; font.pixelSize: 12; color: Theme.c("text_muted") }
                }
            }
            Label { Layout.fillWidth: true; text: view.snapshot.note || ""; textFormat: Text.PlainText; visible: !!text; wrapMode: Text.Wrap; font.pixelSize: 11; color: Theme.c("text_muted"); opacity: 0.8 }
        }
    }

    component Heading: Label { Layout.fillWidth: true; font.pixelSize: 17; font.bold: true; textFormat: Text.PlainText; color: Theme.c("text") }

    component Section: ColumnLayout {
        id: section
        property string title
        property string subtitle
        property var games: []
        property bool compact: false
        property bool ranked: false
        Layout.fillWidth: true
        spacing: 8
        visible: games.length > 0
        Heading { text: section.title }
        Label { visible: !!text; text: section.subtitle; Layout.fillWidth: true; Layout.topMargin: -6; font.pixelSize: 12; wrapMode: Text.Wrap; color: Theme.c("text_muted") }
        Repeater {
            model: section.games
            GameCard { compact: section.compact; rank: section.ranked ? index + 1 : 0 }
        }
    }

    component GameCard: Button {
        id: card
        required property var modelData
        required property int index
        property bool compact: false
        property int rank: 0
        Layout.fillWidth: true
        padding: 8
        implicitHeight: Math.max(cover.height, body.implicitHeight) + 2 * padding
        Accessible.name: modelData.name + ". " + modelData.text
        onClicked: view.activate(modelData.appid)
        Keys.onReturnPressed: view.activate(modelData.appid)
        contentItem: Item {
            Rectangle {
                id: cover
                anchors.verticalCenter: parent.verticalCenter
                width: card.compact ? 30 : 54; height: width * 1.5
                radius: Theme.r(4)
                color: Theme.surface("surface_hover")
                Text { anchors.centerIn: parent; visible: art.status !== Image.Ready; text: card.modelData.name.charAt(0).toUpperCase(); font.pixelSize: parent.width * 0.45; color: Theme.c("text_muted") }
                Image {
                    id: art
                    anchors.fill: parent
                    source: card.modelData.image_url || ""
                    asynchronous: true; fillMode: Image.PreserveAspectCrop
                    sourceSize: Qt.size(Math.ceil(width * Screen.devicePixelRatio), Math.ceil(height * Screen.devicePixelRatio))
                }
            }
            ColumnLayout {
                id: body
                anchors { left: cover.right; leftMargin: 12; right: parent.right; verticalCenter: parent.verticalCenter }
                spacing: 3
                RowLayout {
                    Layout.fillWidth: true; spacing: 8
                    Label { Layout.fillWidth: true; text: (card.rank ? card.rank + ". " : "") + card.modelData.name; textFormat: Text.PlainText; elide: Text.ElideRight; maximumLineCount: card.compact ? 1 : 2; wrapMode: card.compact ? Text.NoWrap : Text.Wrap; font.bold: true; color: Theme.c("text") }
                    Label { visible: card.compact; text: card.modelData.text; textFormat: Text.PlainText; font.pixelSize: 12; color: Theme.c("text_muted") }
                    Label { visible: !card.compact && !!card.modelData.installed; text: "Instalado"; font.pixelSize: 11; color: Theme.c("accent") }
                }
                Label { visible: !!text; Layout.fillWidth: true; text: card.modelData.detail || ""; textFormat: Text.PlainText; elide: Text.ElideRight; font.pixelSize: 11; color: Theme.c("accent") }
                Label { visible: !card.compact; Layout.fillWidth: true; text: card.modelData.text; textFormat: Text.PlainText; wrapMode: Text.Wrap; font.pixelSize: 12; color: Theme.c("text_muted") }
                Rectangle {
                    visible: card.modelData.share > 0
                    Layout.fillWidth: true; Layout.topMargin: 2; implicitHeight: 3; radius: 1.5
                    color: Theme.surface("surface_hover")
                    Rectangle { width: parent.width * card.modelData.share; height: parent.height; radius: parent.radius; color: Theme.c("accent") }
                }
            }
        }
        background: Rectangle { radius: Theme.r(9); color: card.hovered || card.visualFocus ? Theme.surface("surface_hover") : Theme.surface("surface_alt"); border.width: card.visualFocus ? 1 : 0; border.color: Theme.c("accent") }
    }
}
