import QtQuick
import QtQuick.Shapes
import theme 1.0
import stage 1.0

// The question: a "?" straightens until it is the line one writes on, its dot
// is the caret at the beginning, and the window opens from the line.
Act {
    id: act
    readonly property real born: Stage.spring(Stage.part(t, 0, 0.2))
    readonly property real straight: Stage.wave(Stage.part(t, 0.22, 0.68))
    readonly property real wide: Stage.part(t, 0.6, 1)
    readonly property real middle: ph / 2
    // A stroke of one length and one curvature: the hook, less and less bent.
    readonly property var stroke: {
        var n = 36, step = Stage.mix(74, pw - 56, straight * straight) / (n - 1), all = [], x = 0, y = 0, right = 0, left = 0, top = 0, bottom = 0
        for (var i = 0; i < n; ++i) {
            var s = i / (n - 1)
            var turn = s < 0.64 ? Math.PI * (1.25 * s / 0.64 - 0.5) : Math.PI * (0.75 - 0.25 * (s - 0.64) / 0.36)
            all.push(Qt.point(x, y))
            left = Math.min(left, x); right = Math.max(right, x)
            top = Math.min(top, y); bottom = Math.max(bottom, y)
            x += step * Math.cos(turn * (1 - straight)); y += step * Math.sin(turn * (1 - straight))
        }
        var dx = px + pw / 2 - (left + right) / 2, dy = py + middle - (top + bottom) / 2 - 8 * (1 - straight)
        return all.map(p => Qt.point(p.x + dx, p.y + dy))
    }
    mask: Component {
        Item {
            Rectangle {
                anchors.centerIn: parent
                width: parent.width * Stage.soft(act.wide); height: act.wide > 0 ? Stage.mix(6, act.ph + 4, act.wide * act.wide) : 0
                radius: 3
            }
        }
    }
    Item {
        visible: act.t > 0
        opacity: 1 - Stage.part(act.t, 0.76, 1)
        width: act.pw; height: act.ph
        scale: act.born
        Shape {
            ShapePath {
                strokeWidth: Stage.mix(7, 3, act.straight); strokeColor: Theme.c("accent"); fillColor: "transparent"
                capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
                PathPolyline { path: act.stroke }
            }
        }
        Rectangle {     // the dot, and then the caret
            readonly property point end: act.stroke[act.stroke.length - 1]
            width: Stage.mix(8, 2, act.straight); height: Stage.mix(8, 22, act.straight); radius: width / 2
            x: Stage.mix(end.x, act.stroke[0].x + 8, act.straight) - width / 2
            y: Stage.mix(end.y + 13, act.py + act.middle - 14, act.straight) - height / 2 - 18 * Math.sin(Math.PI * act.straight)
            color: Theme.c("text")
        }
    }
}
