import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import Jugoo.Center 1.0
import "../components"

Rectangle {
    id: root
    property var definition: ({})
    property var value: null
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
        spacing: 6

        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Text {
                    text: definition.label || definition.key || ""
                    color: Theme.c("text", "#f2f0ff")
                    font.pixelSize: 13
                    font.bold: true
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
                Text {
                    text: definition.description || ""
                    color: Theme.c("text_muted", "#a9a4d6")
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                    visible: text.length > 0
                    Layout.fillWidth: true
                }
            }

            Loader {
                id: controlLoader
                Layout.alignment: Qt.AlignVCenter
                sourceComponent: {
                    var t = definition.value_type || "string"
                    if (t === "bool") return boolComp
                    if (t === "choice") return choiceComp
                    if (definition.slider) return sliderComp
                    if (t === "int" || t === "float") return spinComp
                    if (t === "path") return pathComp
                    return stringComp
                }
            }
        }

        Text {
            visible: (definition.apply || "") !== "live" && (definition.apply || "") !== ""
            text: definition.apply === "restart"
                  ? "Requiere reiniciar Jugoo"
                  : "Requiere recargar Jugoo"
            color: Theme.c("warning", "#fbbf24")
            font.pixelSize: 11
        }
    }

    Component {
        id: boolComp
        Switch {
            checked: !!root.value
            onToggled: root.commit(checked)
        }
    }

    Component {
        id: choiceComp
        ComboBox {
            id: box
            model: {
                var choices = definition.choices || []
                return choices.map(function (c) { return c.label || c.value })
            }
            currentIndex: {
                var choices = definition.choices || []
                for (var i = 0; i < choices.length; ++i) {
                    if (String(choices[i].value) === String(root.value))
                        return i
                }
                return 0
            }
            onActivated: function (index) {
                var choices = definition.choices || []
                if (index >= 0 && index < choices.length)
                    root.commit(choices[index].value)
            }
            implicitWidth: 180
            contentItem: Text {
                leftPadding: 10
                rightPadding: box.indicator.width + 8
                text: box.displayText
                color: Theme.c("text", "#f2f0ff")
                verticalAlignment: Text.AlignVCenter
                elide: Text.ElideRight
            }
            background: Rectangle {
                radius: Theme.r(10)
                color: Theme.surface("surface")
                border.width: 1
                border.color: box.activeFocus
                             ? Theme.c("accent", "#8b5cf6")
                             : Theme.c("border", "#3a3358")
            }
            popup: Popup {
                y: box.height
                width: box.width
                implicitHeight: Math.min(240, contentItem.implicitHeight + 2)
                padding: 1
                contentItem: ListView {
                    clip: true
                    implicitHeight: contentHeight
                    model: box.popup.visible ? box.delegateModel : null
                    currentIndex: box.highlightedIndex
                    ScrollBar.vertical: ScrollBar {}
                }
                background: Rectangle {
                    radius: Theme.r(10)
                    color: Theme.surface("surface")
                    border.color: Theme.c("border", "#3a3358")
                    border.width: 1
                }
            }
            delegate: ItemDelegate {
                width: box.width
                contentItem: Text {
                    text: modelData
                    color: Theme.c("text", "#f2f0ff")
                    elide: Text.ElideRight
                    verticalAlignment: Text.AlignVCenter
                }
                highlighted: box.highlightedIndex === index
                background: Rectangle {
                    color: highlighted ? Qt.alpha(Theme.c("accent"), 0.28) : "transparent"
                }
            }
        }
    }

    Component {
        id: sliderComp
        RowLayout {
            spacing: 8
            readonly property int decimals: definition.value_type === "int" || definition.step >= 1
                                            ? 0 : (definition.step >= 0.1 ? 1 : 2)
            Slider {
                id: slider
                objectName: definition.key + "-slider"
                Layout.preferredWidth: 180
                from: Number(definition.minimum)
                to: Number(definition.maximum)
                stepSize: Number(definition.step)
                snapMode: Slider.SnapAlways
                value: Number(root.value || 0)
                palette.highlight: Theme.c("accent", "#8b5cf6")
                Accessible.name: definition.label || ""
                function save() { root.commit(Number(value.toFixed(parent.decimals))) }
                // Saved on release (or per key press), not on every pixel.
                onPressedChanged: if (!pressed) save()
                onMoved: if (!pressed) save()
            }
            Text {
                objectName: definition.key + "-value"
                Layout.preferredWidth: 52
                horizontalAlignment: Text.AlignRight
                text: slider.value.toFixed(parent.decimals) + (definition.unit ? " " + definition.unit : "")
                color: Theme.c("text", "#f2f0ff")
                font.pixelSize: 12
            }
        }
    }

    Component {
        id: spinComp
        SpinBox {
            id: spin
            from: definition.minimum != null ? Number(definition.minimum) : 0
            to: definition.maximum != null ? Number(definition.maximum) : 10000
            stepSize: definition.step != null ? Number(definition.step) : 1
            value: Number(root.value || 0)
            onValueModified: root.commit(definition.value_type === "int" ? Math.round(value) : value)
            editable: true
            contentItem: TextInput {
                text: spin.textFromValue(spin.value, spin.locale)
                color: Theme.c("text", "#f2f0ff")
                selectionColor: Theme.c("accent", "#8b5cf6")
                selectedTextColor: Theme.c("text", "#f2f0ff")
                horizontalAlignment: Qt.AlignHCenter
                readOnly: !spin.editable
                validator: spin.validator
                inputMethodHints: Qt.ImhFormattedNumbersOnly
            }
            background: Rectangle {
                radius: Theme.r(10)
                color: Theme.surface("surface")
                border.width: 1
                border.color: Theme.c("border", "#3a3358")
            }
        }
    }

    Component {
        id: stringComp
        ThemedField {
            text: root.value == null ? "" : String(root.value)
            onEditingFinished: root.commit(text)
            implicitWidth: 180
        }
    }

    Component {
        id: pathComp
        RowLayout {
            spacing: 6
            ThemedField {
                id: pathField
                Layout.preferredWidth: 180
                text: root.value == null ? "" : String(root.value)
                onEditingFinished: root.commit(text)
            }
            Button {
                text: "…"
                onClicked: root.commit(pathField.text)
                contentItem: Text {
                    text: parent.text
                    color: Theme.c("text", "#f2f0ff")
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
                background: Rectangle {
                    radius: Theme.r(8)
                    color: Theme.surface("surface")
                    border.color: Theme.c("border", "#3a3358")
                    border.width: 1
                }
            }
        }
    }

    function commit(v) {
        CenterApi.setSettingJson(definition.key, JSON.stringify(v))
    }
}
