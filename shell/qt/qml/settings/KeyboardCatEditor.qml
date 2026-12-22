import QtQuick
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0

// Chooses the bar cat: one card per folder in assets/cat/keyboard, each
// showing that cat's idle sprite. Below, whether cats swap by themselves
// (barra.keyboard_cat_rotation*), edited here instead of in rows of their own.
Rectangle {
    id: root
    property var definition: ({})
    property var value: ""
    property var catalog: ({ categories: [], values: {} })
    readonly property string selected: String(value || definition.default || "")
    readonly property var values: catalog.values || {}
    readonly property string rotation: String(values["barra.keyboard_cat_rotation"] || "off")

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
        Flow {
            Layout.fillWidth: true
            spacing: 8
            Repeater {
                model: definition.choices || []
                delegate: Rectangle {
                    id: card
                    required property var modelData
                    readonly property bool current: String(modelData.value) === root.selected
                    objectName: "keyboard-cat-choice-" + modelData.value
                    width: 116; height: 96
                    radius: Theme.r(10)
                    color: hover.hovered ? Qt.alpha(Theme.c("accent", "#8b5cf6"), 0.12) : Theme.surface("surface")
                    border.width: current ? 2 : 1
                    border.color: current ? Theme.c("accent", "#8b5cf6") : Theme.c("border", "#3a3358")
                    Accessible.role: Accessible.RadioButton
                    Accessible.name: modelData.label || modelData.value
                    Accessible.checked: current

                    Image {
                        objectName: "keyboard-cat-sprite"
                        anchors.top: parent.top
                        anchors.topMargin: 8
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: parent.width - 16; height: 56
                        source: CenterApi.keyboardCatPreviewUrl(String(card.modelData.value))
                        sourceSize.width: width * 2
                        sourceSize.height: height * 2
                        fillMode: Image.PreserveAspectFit
                        verticalAlignment: Image.AlignBottom
                        smooth: true
                        mipmap: true
                    }
                    Text {
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: 7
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
