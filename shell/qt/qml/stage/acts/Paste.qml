import QtQuick
import QtQuick.Shapes
import theme 1.0
import stage 1.0

// Clipboard: the pointer drags a selection the size of the window and Ctrl+V
// pastes it there. Backwards it is Ctrl+X: cut, and the selection closes.
Act {
    id: act
    readonly property real drag: Stage.wave(Stage.part(t, 0, 0.5))
    readonly property real pasted: Stage.part(t, 0.52, 0.72)
    readonly property real w: pw * drag
    readonly property real h: ph * drag
    growX: 0.93 + 0.07 * Stage.soft(Stage.part(t, 0.52, 0.85)); growY: growX
    originX: pw / 2; originY: ph / 2
    mask: Component { Item { Rectangle { width: parent.width; height: parent.height; radius: 16; opacity: act.pasted } } }

    Rectangle { // what is selected
        x: act.px; y: act.py; width: act.w; height: act.h
        color: act.ink; opacity: act.t > 0 ? 0.3 * (1 - Stage.part(act.t, 0.6, 1)) : 0
    }
    Shape {     // marching ants
        x: act.px; y: act.py; opacity: act.t > 0 ? 1 - Stage.part(act.t, 0.7, 0.95) : 0
        ShapePath {
            strokeColor: act.ink; strokeWidth: 2.5; fillColor: "transparent"
            strokeStyle: ShapePath.DashLine; dashPattern: [4, 3]; dashOffset: -act.t * 24
            startX: 1; startY: 1
            PathLine { x: act.w - 1; y: 1 }
            PathLine { x: act.w - 1; y: act.h - 1 }
            PathLine { x: 1; y: act.h - 1 }
            PathLine { x: 1; y: 1 }
        }
    }
    Shape {     // the pointer
        x: act.px + act.w - 4; y: act.py + act.h - 4
        opacity: act.t > 0 ? 1 - Stage.part(act.t, 0.5, 0.62) : 0
        ShapePath {
            strokeColor: Theme.c("background"); strokeWidth: 1.5; fillColor: "white"
            PathPolyline { path: [Qt.point(0, 0), Qt.point(0, 22), Qt.point(5, 17.5), Qt.point(9, 26), Qt.point(13, 24), Qt.point(9, 16), Qt.point(16, 16), Qt.point(0, 0)] }
        }
    }
    Row {       // the keys
        x: act.px + act.pw / 2 - width / 2; y: act.py + act.ph / 2 - height / 2; spacing: 10
        opacity: Math.min(Stage.part(act.t, 0.22, 0.34), 1 - Stage.part(act.t, 0.66, 0.86))
        Repeater {
            model: ["Ctrl", act.home ? "X" : "V"]
            Rectangle {
                id: key
                required property string modelData
                required property int index
                readonly property real press: Math.max(0, 1 - Math.abs(act.t - 0.5) / 0.1)
                width: index ? 58 : 84; height: 58; radius: 10
                y: 6 * press
                color: Theme.c("surface_alt"); border.width: 2; border.color: act.ink
                Rectangle { z: -1; y: 7 - 6 * key.press; width: parent.width; height: parent.height; radius: 10; color: Qt.darker(act.ink, 1.8) }
                Text { anchors.centerIn: parent; text: key.modelData; color: Theme.c("text"); font.pixelSize: 21; font.weight: Font.Bold }
            }
        }
    }
}
