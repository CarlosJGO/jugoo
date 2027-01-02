import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"
import "../bar"

// Chooses the bar cat: one card per folder in assets/cat/keyboard, each
// showing that cat's idle sprite, in a bubble of three rows with its own scroll:
// more cats must not make the page longer. Under the mouse it greets, over and
// over, and a greeting always gets to its end. Its ✕ vetoes the cat, after asking: it never
// comes back, and only editing gatos-vetados.txt by hand undoes it. Below, whether cats swap by themselves
// (barra.keyboard_cat_rotation*), edited here instead of in rows of their own.
Rectangle {
    id: root
    property var definition: ({})
    property var value: ""
    property var catalog: ({ categories: [], values: {} })
    readonly property string selected: String(value || definition.default || "")
    readonly property var values: catalog.values || {}
    readonly property var cats: definition.choices || []
    // The cat whose veto is waiting for an answer.
    property string vetoing: ""
    // How far down the bubble is. Below 0 when it opens: go to the chosen cat.
    property real startY: -1
    readonly property alias listY: list.contentY
    readonly property string rotation: String(values["barra.keyboard_cat_rotation"] || "off")

    // Why the cats cannot follow the keyboard ({} when they can).
    property var access: JSON.parse(CenterApi.keyboardAccess() || "{}")

    // Only after asking for the permission: the password dialog has no answer here.
    Timer {
        id: accessCheck
        property int left: 0
        interval: 2000
        repeat: true
        running: left > 0
        onTriggered: {
            left -= 1
            var now = JSON.parse(CenterApi.keyboardAccess() || "{}")
            if (now.reason !== root.access.reason) {
                left = 0
                root.access = now
            }
        }
    }

    function definitionOf(key) {
        var cats = catalog.categories || []
        for (var i = 0; i < cats.length; ++i) {
            var settings = cats[i].settings || []
            for (var j = 0; j < settings.length; ++j)
                if (settings[j].key === key) return settings[j]
        }
        return ({ key: key })
    }

    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border", "#3a3358")
    border.width: 1
    implicitHeight: column.implicitHeight + 20
    Layout.fillWidth: true

    ColumnLayout {
        id: column
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 10
        spacing: 8

        Text {
            text: definition.label || definition.key || ""
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: 13
            font.bold: true
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }
        Text {
            visible: text.length > 0
            text: definition.description || ""
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }
        Rectangle {
            objectName: "keyboard-cat-access"
            visible: !!root.access.reason
            Layout.fillWidth: true
            implicitHeight: accessColumn.implicitHeight + 20
            radius: Theme.r(10)
            color: Qt.alpha(Theme.c("warning", "#f5b942"), 0.12)
            border.width: 1
            border.color: Theme.c("warning", "#f5b942")
            ColumnLayout {
                id: accessColumn
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: 10
                spacing: 6
                Text {
                    text: root.access.title || ""
                    color: Theme.c("text", "#f2f0ff")
                    font.pixelSize: 12
                    font.bold: true
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                }
                Text {
                    objectName: "keyboard-cat-access-text"
                    text: root.access.text || ""
                    color: Theme.c("text", "#f2f0ff")
                    font.pixelSize: 11
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                }
                ThemedButton {
                    objectName: "keyboard-cat-access-grant"
                    visible: !!root.access.can_grant
                    enabled: !accessCheck.running
                    text: "Dar permiso"
                    onClicked: if (CenterApi.grantKeyboardAccess()) accessCheck.left = 60
                }
            }
        }
        Rectangle {
            objectName: "keyboard-cat-bubble"
            Layout.fillWidth: true
            implicitHeight: list.height + 16
            radius: Theme.r(12)
            color: Theme.surface("surface")
            border.width: 1
            border.color: Theme.c("border", "#3a3358")

            Flickable {
                id: list
                objectName: "keyboard-cat-list"
                readonly property int cardWidth: 116
                readonly property int cardHeight: 96
                readonly property int columns: Math.max(1, Math.floor((width - 16 + grid.spacing) / (cardWidth + grid.spacing)))
                readonly property int rowStep: cardHeight + grid.spacing
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: 8
                height: rowStep * Math.min(3, Math.ceil(root.cats.length / columns)) - grid.spacing
                contentHeight: grid.height
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar {
                    policy: list.contentHeight > list.height ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff
                }

                // The width, and with it the columns, arrives after the cards: it is placed again,
                // from where it was at first and not from where the wrong columns left it.
                property real opened: -1
                function place() {
                    var row = Math.floor(root.cats.findIndex(function (c) { return String(c.value) === root.selected }) / columns)
                    var wanted = opened >= 0 ? opened : (row - 1) * rowStep
                    contentY = Math.max(0, Math.min(wanted, contentHeight - height))
                }
                Component.onCompleted: { opened = root.startY; Qt.callLater(place) }
                onColumnsChanged: Qt.callLater(place)

                Flow {
                    id: grid
                    width: list.columns * (list.cardWidth + spacing) - spacing
                    anchors.horizontalCenter: parent.horizontalCenter
                    spacing: 8
                    Repeater {
                        model: root.cats
                        delegate: Rectangle {
                            id: card
                            required property var modelData
                            readonly property bool current: String(modelData.value) === root.selected
                            readonly property bool asking: root.vetoing === String(modelData.value)
                            readonly property string idle: CenterApi.keyboardCatPreviewUrl(String(modelData.value))
                            property var greeting: ({ ms: 0, frames: [], rig: "" })
                            property int frame: -1  // of a greeting without pieces; -1 is at rest
                            // The panel can close with the mouse still on the card.
                            readonly property bool away: Window.visibility === Window.Hidden
                            onAwayChanged: if (away) { rig.running = false; frame = -1 }

                            function greet() {
                                if (!Theme.animations || rig.running || frame >= 0) return
                                if (!greeting.ms) greeting = JSON.parse(CenterApi.keyboardCatGreeting(String(modelData.value)))
                                if (!greeting.rig) { frame = greeting.frames.length ? 0 : -1; return }
                                if (!rig.scene) {
                                    rig.folder = greeting.rig
                                    rig.scene = CenterApi.catScene(greeting.rig)
                                }
                                rig.running = true
                            }
                            objectName: "keyboard-cat-choice-" + modelData.value
                            width: list.cardWidth; height: list.cardHeight
                            radius: Theme.r(10)
                            color: hover.hovered ? Qt.alpha(Theme.c("accent", "#8b5cf6"), 0.12) : Theme.surface("surface")
                            border.width: current ? 2 : 1
                            border.color: current ? Theme.c("accent", "#8b5cf6") : Theme.c("border", "#3a3358")
                            Accessible.role: Accessible.RadioButton
                            Accessible.name: modelData.label || modelData.value
                            Accessible.checked: current

                            Image {
                                objectName: "keyboard-cat-sprite"
                                visible: !card.asking && !rig.shown
                                anchors.top: parent.top
                                anchors.horizontalCenter: parent.horizontalCenter
                                // Greetings are taller than the rest pose: with room for
                                // both, the width rules and the cat keeps its size.
                                width: 90; height: 70
                                source: card.frame >= 0 ? card.greeting.frames[card.frame] : card.idle
                                sourceSize.width: width * 2
                                sourceSize.height: height * 2
                                fillMode: Image.PreserveAspectFit
                                verticalAlignment: Image.AlignBottom
                                smooth: true
                                mipmap: true
                            }
                            CatRig {
                                id: rig
                                objectName: "keyboard-cat-greeting"
                                visible: !card.asking && shown
                                anchors.horizontalCenter: parent.horizontalCenter
                                width: 90; height: 70
                                drawnSize: width
                                clip: true
                                asynchronous: true
                                smooth: true
                                again: true
                                onLapped: if (!hover.hovered) running = false
                            }
                            Text {
                                visible: !card.asking
                                anchors.bottom: parent.bottom
                                anchors.bottomMargin: 7
                                anchors.horizontalCenter: parent.horizontalCenter
                                text: card.modelData.label || card.modelData.value
                                color: Theme.c("text", "#f2f0ff")
                                font.pixelSize: 12
                                font.bold: card.current
                            }
                            ThemedButton {
                                objectName: "keyboard-cat-veto"
                                // The last cat stays: to see none, turn the cat off.
                                visible: root.cats.length > 1 && !card.asking
                                opacity: hover.hovered || activeFocus ? 1 : 0.35
                                anchors.top: parent.top
                                anchors.right: parent.right
                                anchors.margins: 4
                                width: 22; height: 22
                                leftPadding: 6; rightPadding: 6
                                text: "✕"
                                Accessible.name: "Vetar a " + (card.modelData.label || card.modelData.value)
                                onClicked: root.vetoing = String(card.modelData.value)
                            }
                            Column {
                                visible: card.asking
                                anchors.centerIn: parent
                                width: parent.width - 12
                                spacing: 8
                                Text {
                                    width: parent.width
                                    text: "¿Vetar a " + (card.modelData.label || card.modelData.value) + " para siempre?"
                                    color: Theme.c("text", "#f2f0ff")
                                    font.pixelSize: 11
                                    horizontalAlignment: Text.AlignHCenter
                                    wrapMode: Text.WordWrap
                                }
                                Row {
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    spacing: 6
                                    ThemedButton {
                                        objectName: "keyboard-cat-veto-no"
                                        height: 28
                                        text: "No"
                                        onClicked: root.vetoing = ""
                                    }
                                    ThemedButton {
                                        objectName: "keyboard-cat-veto-yes"
                                        height: 28
                                        text: "Vetar"
                                        primary: true
                                        onClicked: {
                                            root.vetoing = ""
                                            CenterApi.vetoCat(String(card.modelData.value))
                                        }
                                    }
                                }
                            }
                            HoverHandler {
                                id: hover
                                cursorShape: Qt.PointingHandCursor
                                onHoveredChanged: if (hovered) card.greet()
                            }
                            Timer {
                                interval: card.greeting.ms
                                repeat: true
                                running: card.frame >= 0
                                onTriggered: {
                                    var last = card.frame + 1 === card.greeting.frames.length
                                    card.frame = !last ? card.frame + 1 : hover.hovered ? 0 : -1
                                }
                            }
                            TapHandler {
                                onTapped: if (!card.current && !card.asking)
                                    CenterApi.setSettingJson(root.definition.key, JSON.stringify(card.modelData.value))
                            }
                        }
                    }
                }
            }
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.topMargin: 2
            implicitHeight: 1
            color: Theme.c("border", "#3a3358")
        }
        SettingRow {
            objectName: "keyboard-cat-row-barra.keyboard_cat_rotation"
            visible: true
            Layout.fillWidth: true
            Layout.leftMargin: -10
            Layout.rightMargin: -10
            color: "transparent"
            border.width: 0
            definition: root.definitionOf("barra.keyboard_cat_rotation")
            value: root.values["barra.keyboard_cat_rotation"]
        }
        SettingRow {
            objectName: "keyboard-cat-row-barra.keyboard_cat_rotation_minutes"
            visible: root.rotation === "time"
            Layout.fillWidth: true
            Layout.leftMargin: -10
            Layout.rightMargin: -10
            color: "transparent"
            border.width: 0
            definition: root.definitionOf("barra.keyboard_cat_rotation_minutes")
            value: root.values["barra.keyboard_cat_rotation_minutes"]
        }
        SettingRow {
            objectName: "keyboard-cat-row-barra.keyboard_cat_rotation_presses"
            visible: root.rotation === "presses"
            Layout.fillWidth: true
            Layout.leftMargin: -10
            Layout.rightMargin: -10
            color: "transparent"
            border.width: 0
            definition: root.definitionOf("barra.keyboard_cat_rotation_presses")
            value: root.values["barra.keyboard_cat_rotation_presses"]
        }
    }
}
