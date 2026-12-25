import QtQuick
import QtQuick.Shapes
import theme 1.0
import stage 1.0

// Notes: a pencil scribbles the board from top to bottom. Backwards it is
// turned round and rubs it out.
Act {
    id: act
    readonly property int strokes: 7
    readonly property real thick: ph / strokes * 2.3
    readonly property real way: strokes * (t < 1 ? 0.12 * t + 0.88 * Stage.wave(t) : 1)
    function corner(i) { return Qt.point(i % 2 ? pw + 20 : -20, ph * (i + 0.15) / strokes) }
    readonly property var line: {
        var all = [corner(0)], whole = Math.floor(way)
        for (var i = 1; i <= whole; ++i) all.push(corner(i))
        var a = corner(whole), b = corner(whole + 1), k = way - whole
        all.push(Qt.point(Stage.mix(a.x, b.x, k), Stage.mix(a.y, b.y, k)))
        return all
    }
    readonly property point tip: line[line.length - 1]
    mask: Component {
        Item {
            Shape {
                opacity: act.t > 0 ? 1 : 0
                ShapePath {
                    strokeColor: "white"; strokeWidth: act.thick; fillColor: "transparent"
                    capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
                    PathPolyline { path: act.line }
                }
            }
        }
    }
    Item {      // the pencil, held by its tip
        x: act.px + Math.max(0, Math.min(act.pw, act.tip.x)); y: act.py + act.tip.y
        rotation: (act.home ? 205 : 28) + 9 * Math.sin(act.way * Math.PI)
        opacity: act.t > 0 ? 1 - Stage.part(act.t, 0.9, 1) : 0
        Item {
            y: act.home ? 0 : -150; x: -12
            Shape {
                visible: true; y: 118
                ShapePath { strokeWidth: -1; fillColor: "#f0cfa0"; PathPolyline { path: [Qt.point(0, 0), Qt.point(24, 0), Qt.point(12, 32), Qt.point(0, 0)] } }
                ShapePath { strokeWidth: -1; fillColor: "#33303f"; PathPolyline { path: [Qt.point(8, 21), Qt.point(16, 21), Qt.point(12, 32), Qt.point(8, 21)] } }
            }
            Rectangle { y: 24; width: 24; height: 94; color: Theme.c("warning") }
            Rectangle { y: 24; x: 8; width: 8; height: 94; color: Qt.lighter(Theme.c("warning"), 1.25) }
            Rectangle { y: 14; width: 24; height: 12; color: "#b9bccb" }
            Rectangle { width: 24; height: 16; radius: 5; color: "#f08fa8" }
        }
    }
}
