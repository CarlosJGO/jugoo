import QtQuick
import QtQuick.Shapes
import stage 1.0

// Íride: her eye is a shutter. Six blades turn and let the other side in.
Opening {
    id: root
    edge: "#b79cff"
    starts: 0.1
    readonly property real size: far * 1.28 * o
    readonly property real turn: 1.9 * o
    function corner(k, r) { var a = turn + k * Math.PI / 3; return Qt.point(width / 2 + r * Math.cos(a), height / 2 + r * Math.sin(a)) }
    function hole(o, rim) { var line = []; for (var k = 0; k <= 6; ++k) line.push(corner(k % 6, size + rim * 1.15)); return [line] }
    Shape {     // where one blade lies over the next
        opacity: root.enter
        ShapePath {
            strokeColor: root.edge; strokeWidth: root.height * 0.004; fillColor: "transparent"
            PathMultiline {
                paths: [0, 1, 2, 3, 4, 5].map(function(k) {
                    var a = root.corner(k, root.size), b = root.corner(k + 1, root.size + 1), d = Math.hypot(b.x - a.x, b.y - a.y) || 1
                    return [b, Qt.point(b.x + (b.x - a.x) / d * root.far * 2, b.y + (b.y - a.y) / d * root.far * 2)]
                })
            }
        }
    }
}
