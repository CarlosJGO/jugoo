import QtQuick
import QtQuick.Shapes
import stage 1.0

// Ape: a liana swings from one side to the other and sweeps the screen along.
Opening {
    id: root
    edge: "#7fbf4d"
    starts: 0.04
    readonly property real high: -height * 0.35     // where it hangs from
    readonly property real long: Math.hypot(width / 2, height - high) * 1.15
    function at(a, r) { return Qt.point(width / 2 - r * Math.sin(a), high + r * Math.cos(a)) }
    // The end goes behind: a liana is not a stick.
    function vine(o, r) { return Stage.mix(1.42, -1.42, o) + 0.22 * Math.sin(Math.PI * o) * Math.pow(r / long, 2) }
    function hole(o, rim) {
        var line = [], n = 16
        for (var k = 0; k <= n; ++k) line.push(at(vine(o, long * k / n) - rim / Math.max(60, long * k / n), long * k / n))
        for (k = 0; k <= n; ++k) line.push(at(Stage.mix(vine(o, long), 1.5, k / n), long * 1.3))
        return [line.concat([line[0]])]
    }
    Shape {
        ShapePath {
            strokeColor: "#5b8f35"; strokeWidth: root.height * 0.018; fillColor: "transparent"; capStyle: ShapePath.RoundCap
            PathPolyline { path: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map(function(k) { return root.at(root.vine(root.o, root.long * k / 10), root.long * k / 10) }) }
        }
    }
    Repeater {
        model: 7
        Rectangle {
            required property int index
            readonly property real r: root.long * (0.32 + 0.1 * index)
            readonly property real a: root.vine(root.o, r)
            readonly property point spot: root.at(a, r)
            width: root.height * 0.075; height: width * 0.42; radius: height / 2; color: "#8fd158"
            x: spot.x; y: spot.y - height / 2; transformOrigin: Item.Left
            rotation: a * 180 / Math.PI + (index % 2 ? 35 : 145)
        }
    }
}
