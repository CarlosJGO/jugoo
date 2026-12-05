import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import "../components"
import "../network"

RowLayout {
    id: control
    property string label: "Color"
    property string value: "#ffffff"
    signal edited(string value)
    function openPicker() { picker.selectedColor = value; picker.open() }
    function acceptColor(value) { control.edited(value); picker.close() }
    Label { text: control.label; Layout.preferredWidth: 48; color: Theme.c("text_muted"); font.pixelSize: 12 }
    Button {
        implicitWidth: 30; implicitHeight: 30
        Accessible.name: "Elegir " + control.label
        background: Rectangle { color: control.value; radius: 6; border.width: 1; border.color: Theme.c("border") }
        onClicked: control.openPicker()
    }
    ThemedField {
        Layout.fillWidth: true
        text: control.value; maximumLength: 7
        validator: RegularExpressionValidator { regularExpression: /#[0-9a-fA-F]{6}/ }
        onEditingFinished: { if (acceptableInput) control.edited(text); else text = Qt.binding(function() { return control.value }) }
        Accessible.name: control.label + " hexadecimal"
    }
    Popup {
        id: picker
        objectName: "note-color-picker"
        parent: Overlay.overlay
        x: parent ? (parent.width - width) / 2 : 0
        y: parent ? (parent.height - height) / 2 : 0
        width: 320; height: 310; padding: 18
        modal: true; focus: true
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
        property color selectedColor: "#ffffff"
        onClosed: control.forceActiveFocus()
        background: Rectangle { radius: Theme.r(14); color: Theme.c("surface"); border.width: 1; border.color: Theme.c("border") }
        contentItem: ColumnLayout {
            spacing: 10
            Label { text: control.label; color: Theme.c("text"); font.bold: true }
            Rectangle { Layout.fillWidth: true; height: 44; radius: 6; color: picker.selectedColor }
            Repeater {
                model: ["Rojo", "Verde", "Azul"]
                RowLayout {
                    required property int index
                    required property string modelData
                    Label { text: modelData; Layout.preferredWidth: 42; color: Theme.c("text_muted") }
                    Slider {
                        Layout.fillWidth: true; from: 0; to: 255; stepSize: 1
                        palette.highlight: Theme.c("accent")
                        value: Math.round((index === 0 ? picker.selectedColor.r : index === 1 ? picker.selectedColor.g : picker.selectedColor.b) * 255)
                        onMoved: picker.selectedColor = Qt.rgba(index === 0 ? value / 255 : picker.selectedColor.r, index === 1 ? value / 255 : picker.selectedColor.g, index === 2 ? value / 255 : picker.selectedColor.b, 1)
                        Accessible.name: modelData
                    }
                }
            }
            Label { text: picker.selectedColor.toString(); color: Theme.c("text"); Layout.alignment: Qt.AlignHCenter }
            RowLayout {
                NetworkButton { text: "Cancelar"; onClicked: picker.close() }
                Item { Layout.fillWidth: true }
                NetworkButton { text: "Aplicar"; primary: true; onClicked: control.acceptColor(picker.selectedColor.toString()) }
            }
        }
    }
}
