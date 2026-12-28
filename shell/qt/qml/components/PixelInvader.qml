import QtQuick

// The gaming workspace: a pixel invader.
Item {
    id: invader
    property color ink: "white"
    property real pixel: 1.25
    width: 11 * pixel; height: 8 * pixel
    Repeater {
        model: ["00100000100", "00010001000", "00111111100", "01101110110",
                "11111111111", "10111111101", "10100000101", "00011011000"]
        delegate: Item {
            required property int index
            required property string modelData
            property string pixels: modelData
            y: index * invader.pixel
            Repeater {
                model: 11
                delegate: Rectangle {
                    required property int index
                    x: index * invader.pixel
                    width: invader.pixel; height: invader.pixel
                    visible: parent.pixels.charAt(index) === "1"
                    color: invader.ink
                }
            }
        }
    }
}
