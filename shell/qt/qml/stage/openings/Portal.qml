import QtQuick
import QtQuick.Shapes
import stage 1.0

// Wizard: he writes a circle of signs in the air, and the circle opens.
Opening {
    id: root
    edge: "#a98bff"
    starts: 0.24
    readonly property real size: height * 0.16 + far * 1.15 * o
    function hole(o, rim) { return [round(width / 2, height / 2, size * Math.min(1, o * 12) + rim, 64)] }
    Shape {
        ShapePath {
            strokeColor: root.edge; strokeWidth: root.height * 0.006; fillColor: "transparent"; capStyle: ShapePath.RoundCap
            PathAngleArc { centerX: root.width / 2; centerY: root.height / 2; radiusX: root.size * 1.34; radiusY: radiusX; startAngle: -90; sweepAngle: 360 * root.enter }
        }
        ShapePath {
            strokeColor: root.edge; strokeWidth: root.height * 0.003; fillColor: "transparent"
            PathAngleArc { centerX: root.width / 2; centerY: root.height / 2; radiusX: root.size * 1.06; radiusY: radiusX; startAngle: 90; sweepAngle: -360 * root.enter }
        }
    }
    Repeater {
        model: 10
        Item {
            id: sign
            required property int index
            readonly property real a: index * Math.PI / 5 + 1.2 * (root.leaving ? -root.u : root.t)
            x: root.width / 2 + root.size * 1.2 * Math.cos(a); y: root.height / 2 + root.size * 1.2 * Math.sin(a)
            rotation: a * 180 / Math.PI + 90
            scale: root.height / 1000 * (1 + root.o) * Stage.spring(Stage.part(root.enter, index * 0.07, index * 0.07 + 0.35))
            Rectangle { x: -2; y: -15; width: 4; height: 30; color: "#efe6ff" }
            Rectangle { x: -2; y: sign.index % 3 * 7 - 13; width: 15; height: 4; rotation: sign.index % 2 ? 35 : -35; color: "#efe6ff" }
            Rectangle { visible: sign.index % 2 === 0; x: -13; y: 4; width: 13; height: 4; rotation: -35; color: "#efe6ff" }
        }
    }
}
