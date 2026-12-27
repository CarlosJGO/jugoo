import QtQuick
import QtQuick.Shapes
import theme 1.0

// The six blades of a camera shutter over its rectangle. `open`: 1 out of sight,
// 0 shut. The blades never change shape: they only slide and turn.
Item {
    id: iris
    property real open: 1
    readonly property real reach: Math.hypot(width, height) / 2
    clip: true
    visible: open < 1

    Repeater {
        model: 6
        Item {
            id: blade
            required property int index
            readonly property real angle: index * 60 + (1 - iris.open) * 70
            // The hole is a hexagon: at 1 the whole rectangle fits in it.
            readonly property real away: iris.reach * 1.16 * iris.open
            x: iris.width / 2 + away * Math.cos(angle * Math.PI / 180)
            y: iris.height / 2 + away * Math.sin(angle * Math.PI / 180)
            rotation: angle
            transformOrigin: Item.TopLeft
            Shape {
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeWidth: 1.5
                    strokeColor: Qt.alpha(Theme.c("text"), 0.28)
                    fillColor: Qt.darker(Theme.c("background"), 1.15 + 0.12 * (blade.index % 3))
                    startX: 0; startY: 0
                    PathLine { x: iris.reach * 1.5; y: iris.reach * 2.598 }
                    PathLine { x: -iris.reach * 1.5; y: iris.reach * 2.598 }
                    PathLine { x: 0; y: 0 }
                }
            }
        }
    }
}
