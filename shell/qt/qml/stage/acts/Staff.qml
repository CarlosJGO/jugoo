import QtQuick
import QtQuick.Shapes
import theme 1.0
import stage 1.0

// Music: the clef jumps out of the player and unrolls a waving staff with its
// notes on it. The window is the paper between its lines: they spread until the
// first one is its top edge and the last one its bottom.
Act {
    id: act
    readonly property real head: Stage.soft(Stage.part(t, 0, 0.42))
    readonly property real spread: Stage.wave(Stage.part(t, 0.3, 0.86))
    readonly property real fade: 1 - Stage.part(t, 0.72, 1)
    // A point of the ribbon: k along it, line from -2 to 2.
    function at(k, line) {
        var x = Stage.mix(ix - 12, px + pw - 24, k), y = iy + ih / 2 + 8 + Math.min(110, ph * 0.5) * k + 20 * Math.sin(k * 7 - t * 10) * k + line * (3.5 + 5 * k)
        // The wave dies away as it becomes a sheet.
        return Qt.point(Stage.mix(x, px - 3 + (pw + 6) * k, spread),
                        Stage.mix(y, py + ph / 2 + line * (ph / 4 + 2) + 10 * Math.sin(k * 7 - t * 10) * (1 - spread), spread))
    }
    function rule(line) {
        var all = []
        for (var i = 0; i <= 26; ++i) all.push(at(head * i / 26, line))
        return all
    }
    mask: Component {
        Item {
            Shape {
                x: -act.px; y: -act.py
                opacity: act.t > 0 ? 1 : 0
                ShapePath {
                    strokeWidth: -1; fillColor: "white"
                    PathPolyline { path: act.t > 0 ? act.rule(-2).concat(act.rule(2).reverse()) : [] }
                }
            }
        }
    }
    Repeater {
        model: 5
        Shape {
            required property int index
            opacity: act.t > 0 ? 0.85 * act.fade : 0
            ShapePath {
                strokeColor: act.ink; strokeWidth: 1.6; fillColor: "transparent"
                PathPolyline { path: act.rule(index - 2) }
            }
        }
    }
    Repeater {
        model: ["♪", "♫", "♩", "♬", "♪", "♫"]
        Text {
            required property string modelData
            required property int index
            readonly property real k: 0.2 + index * 0.135
            readonly property real own: Stage.spring(Stage.part(act.head, k, Math.min(1, k + 0.16)))
            readonly property point spot: act.at(k, (index * 2) % 5 - 2)
            x: spot.x - width / 2; y: spot.y - height * 0.62
            text: modelData; color: index % 2 ? Theme.c("accent") : Theme.c("text")
            font.pixelSize: 25; font.weight: Font.Bold
            rotation: 14 * Math.sin(act.t * 11 + index); scale: act.head > k ? own : 0; opacity: act.fade
        }
    }
    Shape {         // the clef: hardly any font has it
        readonly property point spot: act.at(0.07, 0)
        x: spot.x - 9; y: spot.y - 22 - 16 * Math.sin(Math.PI * act.cue); opacity: act.cue > 0 ? act.fade : 0
        scale: Stage.spring(act.cue)
        rotation: 10 * Math.sin(act.t * 11)
        ShapePath {
            strokeColor: Theme.c("text"); strokeWidth: 2.4; fillColor: "transparent"; capStyle: ShapePath.RoundCap
            PathSvg { path: "M10 27 C6 27 6 21 10.5 21 C17 21 17 31 9.5 31 C1 31 0 21 7 16 C12 12 14 8 12.5 3 C11 -1 8 3 8 8 L12.5 38 C13 43 6 44 5.5 39.5" }
        }
    }
}
