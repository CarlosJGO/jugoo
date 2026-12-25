import QtQuick
import QtQuick.Shapes
import stage 1.0

// Stopwatch: a clock hand goes round once and leaves the window behind it.
// Backwards it is wound back.
Act {
    id: act
    readonly property real mx: px + pw / 2
    readonly property real my: py + ph / 2
    readonly property real turn: 360 * Stage.wave(t)
    readonly property real fade: 1 - Stage.part(t, 0.9, 1)
    readonly property real far: Math.hypot(pw, ph) / 2 + 4
    mask: Component {
        Item {
            Shape {
                opacity: act.t > 0 ? 1 : 0
                ShapePath {
                    strokeWidth: -1; fillColor: "white"
                    startX: act.pw / 2; startY: act.ph / 2
                    PathLine { x: act.pw / 2; y: act.ph / 2 - act.far }
                    PathAngleArc { moveToStart: false; centerX: act.pw / 2; centerY: act.ph / 2; radiusX: act.far; radiusY: act.far; startAngle: -90; sweepAngle: act.turn }
                    PathLine { x: act.pw / 2; y: act.ph / 2 }
                }
            }
        }
    }
    Repeater {      // the hours it has passed
        model: 12
        Rectangle {
            required property int index
            readonly property real since: act.turn - index * 30
            x: act.mx - 1.5; y: act.my - act.pw * 0.47; width: 3; height: index % 3 ? 9 : 16; radius: 1.5
            transform: Rotation { origin.x: 1.5; origin.y: act.pw * 0.47; angle: index * 30 }
            color: act.ink; opacity: act.t > 0 && since >= 0 ? act.fade * Math.max(0.25, 1 - since / 150) : 0
        }
    }
    Rectangle {
        readonly property real reach: act.pw * 0.44 * Stage.soft(Stage.part(act.t, 0, 0.14))
        x: act.mx - 2; y: act.my - reach; width: 4; height: reach; radius: 2
        transform: Rotation { origin.x: 2; origin.y: act.pw * 0.44 * Stage.soft(Stage.part(act.t, 0, 0.14)); angle: act.turn }
        color: act.ink; opacity: act.fade
    }
    Rectangle {     // falls from the time in the bar and is the axis
        readonly property real size: 9 + 5 * act.cue
        width: size; height: size; radius: size / 2
        x: Stage.mix(act.ix, act.mx, act.cue) - size / 2; y: Stage.mix(act.iy, act.my, act.cue * act.cue) - size / 2
        color: act.ink; opacity: act.cue > 0 ? act.fade : 0
    }
}
