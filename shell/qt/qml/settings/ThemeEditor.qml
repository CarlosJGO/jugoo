import QtQuick
import QtQuick.Layouts
import Jugoo.Theme 1.0
import theme 1.0
import Jugoo.Center 1.0

// Chooses the theme: one card per file in themes/, each drawn with that
// theme's own scene, colors and corners. Nothing here knows any theme by name.
Rectangle {
    id: root
    property var definition: ({})
    property var value: ""
    property string colorMode: "off"
    readonly property string selected: String(value || definition.default || "")
    property string catalogJson: "[]"
    readonly property var themes: JSON.parse(catalogJson)

    function reload() { catalogJson = CenterApi.themeCatalog() }
    Component.onCompleted: reload()
    // The active file is reloaded on save: its card follows.
    Timer { id: refresh; interval: 200; onTriggered: root.reload() }
    Connections {
        target: CenterApi
        function onThemeJsonChanged() { refresh.restart() }
    }

    radius: Theme.r(12)
    color: Theme.surface("surface_alt")
    border.color: Theme.c("border")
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
            text: root.definition.label || ""
            color: Theme.c("text")
            font.pixelSize: 13; font.bold: true
            Layout.fillWidth: true
        }
        Text {
            visible: text.length > 0
            text: root.definition.description || ""
            color: Theme.c("text_muted")
            font.pixelSize: 11
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }
        Text {
            objectName: "theme-adaptive-note"
            visible: root.colorMode !== "off"
            text: "El color adaptativo está activo y sustituye los colores del tema."
            color: Theme.c("warning")
            font.pixelSize: 11
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }
        Flow {
            Layout.fillWidth: true
            spacing: 10
            Repeater {
                model: root.themes
                delegate: Item {
                    id: card
                    required property var modelData
                    objectName: "theme-choice-" + modelData.key
                    readonly property var look: modelData.theme
                    readonly property bool usable: !!look
                    readonly property bool current: modelData.key === root.selected
                    readonly property real corner: look ? Math.min(20, look.shape.radius) : 12
                    function ink(role) { return look ? look.colors[role] : Theme.c("text_muted") }
                    width: 212; height: 146
                    Accessible.role: Accessible.RadioButton
                    Accessible.name: modelData.name + (usable ? "" : ", con errores")
                    Accessible.checked: current

                    Item {
                        id: preview
                        width: parent.width; height: 118
                        NativeThemeBackground {
                            objectName: "theme-scene"
                            anchors.fill: parent
                            visible: card.usable
                            radius: card.corner
                            themeJson: card.usable ? JSON.stringify(card.look) : "{}"
                        }
                        // A small panel, to see the theme at work.
                        Rectangle {
                            visible: card.usable
                            x: 12; y: 12; width: 112; height: 62
                            radius: card.corner * 0.7
                            color: Qt.alpha(card.ink("surface"), 0.88)
                            border.width: 1; border.color: card.ink("border")
                            Text { x: 10; y: 7; width: 92; text: card.modelData.name; elide: Text.ElideRight; color: card.ink("text"); font.pixelSize: 12; font.bold: true }
                            Text { x: 10; y: 23; text: "Texto de ejemplo"; color: card.ink("text_muted"); font.pixelSize: 9 }
                            Rectangle {
                                x: 10; y: 40; width: 46; height: 14; radius: Math.min(7, card.corner * 0.5)
                                color: card.ink("accent")
                                Text { anchors.centerIn: parent; text: "Botón"; color: card.ink("background"); font.pixelSize: 9; font.bold: true }
                            }
                            Rectangle { x: 62; y: 40; width: 40; height: 14; radius: Math.min(7, card.corner * 0.5); color: card.ink("surface_active") }
                        }
                        Row {
                            visible: card.usable
                            x: 12; anchors.bottom: parent.bottom; anchors.bottomMargin: 12
                            spacing: 5
                            Repeater {
                                model: ["primary", "secondary", "accent", "success", "warning", "error", "info"]
                                delegate: Rectangle {
                                    required property string modelData
                                    width: 13; height: 13; radius: 6.5
                                    color: card.ink(modelData)
                                }
                            }
                        }
                        Text {
                            objectName: "theme-error"
                            visible: !card.usable
                            anchors.fill: parent; anchors.margins: 12
                            text: "No se puede usar: " + card.modelData.error
                            color: Theme.c("error")
                            font.pixelSize: 11
                            wrapMode: Text.WrapAtWordBoundaryOrAnywhere; elide: Text.ElideRight
                            verticalAlignment: Text.AlignVCenter
                        }
                        Rectangle {
                            anchors.fill: parent
                            radius: card.corner
                            color: "transparent"
                            border.width: card.current ? 2 : 1
                            border.color: card.current ? Theme.c("accent") : hover.hovered && card.usable ? Theme.c("border_active") : Theme.c("border")
                        }
                    }
                    Text {
                        anchors.top: preview.bottom; anchors.topMargin: 6
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        text: card.modelData.name + (card.current ? " · en uso" : "")
                        color: card.usable ? Theme.c("text") : Theme.c("text_muted")
                        font.pixelSize: 12; font.bold: card.current
                        elide: Text.ElideRight
                    }
                    HoverHandler { id: hover; cursorShape: card.usable ? Qt.PointingHandCursor : Qt.ArrowCursor }
                    TapHandler {
                        onTapped: if (card.usable && !card.current)
                            CenterApi.setSettingJson(root.definition.key, JSON.stringify(card.modelData.key))
                    }
                }
            }
        }
    }
}
