import QtQuick
import QtQuick.Shapes
import theme 1.0
import stage 1.0

// Music: a staff comes out of the player waving, with its notes on it.
Act {
    id: act
    readonly property real head: Stage.soft(Stage.part(t, 0, 0.6))
    readonly property real fade: 1 - Stage.part(t, 0.62, 1)
    readonly property real long: 270
    // A point of the ribbon: k along it, line from -2 to 2.
    function at(k, line) {
        return Qt.point(ix - 20 + long * k,
                        iy + ih / 2 + 14 + 70 * k + 24 * Math.sin(k * 6 - t * 9) * k + line * (4 + 5 * k))
    }
    Repeater {
        model: 5
        Shape {
            required property int index
            opacity: act.t > 0 ? 0.8 * act.fade : 0
            ShapePath {
                strokeColor: act.ink; strokeWidth: 1.6; fillColor: "transparent"
                PathPolyline {
                    path: {
                        var all = []
                        for (var i = 0; i <= 26; ++i) all.push(act.at(act.head * i / 26, index - 2))
                        return all
                    }
                }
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
            x: spot.x - width / 2; y: spot.y - height * 0.62 - 26 * Stage.part(act.t, 0.55, 1)
            text: modelData; color: index % 2 ? Theme.c("accent") : Theme.c("text")
            font.pixelSize: 25; font.weight: Font.Bold
            rotation: 14 * Math.sin(act.t * 11 + index); scale: act.head > k ? own : 0; opacity: act.fade
        }
    }
    Shape {         // the clef: hardly any font has it
        readonly property point spot: act.at(0.07, 0)
        x: spot.x - 9; y: spot.y - 22; opacity: act.fade
        scale: act.head > 0.07 ? Stage.spring(Stage.part(act.head, 0.07, 0.25)) : 0
        rotation: 10 * Math.sin(act.t * 11)
        ShapePath {
            strokeColor: Theme.c("text"); strokeWidth: 2.4; fillColor: "transparent"; capStyle: ShapePath.RoundCap
            PathSvg { path: "M10 27 C6 27 6 21 10.5 21 C17 21 17 31 9.5 31 C1 31 0 21 7 16 C12 12 14 8 12.5 3 C11 -1 8 3 8 8 L12.5 38 C13 43 6 44 5.5 39.5" }
        }
    }
}
