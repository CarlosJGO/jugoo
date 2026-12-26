import QtQuick
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0

// Chooses the mouse cursor: Hyprland's own or one per folder in assets/cursors,
// each card showing some of its shapes.
Rectangle {
    id: root
    property var definition: ({})
    property var value: ""
    readonly property var cursors: definition.choices || []
    // A cursor that is gone falls back to Hyprland's, as the host does.
    readonly property string selected: {
        var wanted = String(value || "")
        return cursors.some(function (c) { return String(c.value) === wanted }) ? wanted : String(definition.default || "")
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
            text: root.definition.label || root.definition.key || ""
            color: Theme.c("text", "#f2f0ff")
            font.pixelSize: 13
            font.bold: true
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }
        Text {
            visible: text.length > 0
            text: root.definition.description || ""
            color: Theme.c("text_muted", "#a9a4d6")
            font.pixelSize: 11
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }
        Flow {
            Layout.fillWidth: true
            spacing: 8
            Repeater {
                model: root.cursors
                delegate: Rectangle {
                    id: card
                    required property var modelData
                    readonly property bool current: String(modelData.value) === root.selected
                    objectName: "cursor-choice-" + modelData.value
                    width: 236; height: 96
                    radius: Theme.r(10)
                    color: hover.hovered ? Qt.alpha(Theme.c("accent", "#8b5cf6"), 0.12) : Theme.surface("surface")
                    border.width: current ? 2 : 1
                    border.color: current ? Theme.c("accent", "#8b5cf6") : Theme.c("border", "#3a3358")
                    Accessible.role: Accessible.RadioButton
                    Accessible.name: modelData.label || modelData.value
                    Accessible.checked: current

                    Row {
                        anchors.top: parent.top
                        anchors.topMargin: 12
                        anchors.horizontalCenter: parent.horizontalCenter
                        spacing: 6
                        Repeater {
                            model: JSON.parse(CenterApi.cursorPreviews(String(card.modelData.value)) || "[]")
                            delegate: Image {
                                required property string modelData
                                objectName: "cursor-sprite"
                                width: 48; height: 48
                                source: modelData
                                fillMode: Image.PreserveAspectFit
                                mipmap: true
                            }
                        }
                    }
                    Text {
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: 8
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: card.modelData.label || card.modelData.value
                        color: Theme.c("text", "#f2f0ff")
                        font.pixelSize: 12
                        font.bold: card.current
                    }
                    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
                    TapHandler {
                        onTapped: if (!card.current)
                            CenterApi.setSettingJson(root.definition.key, JSON.stringify(card.modelData.value))
                    }
                }
            }
        }
    }
}
