import QtQuick
import QtQuick.Shapes
import theme 1.0
import stage 1.0

// How a pet without claws opens the scratch workspace (Claw.qml loads it): a hole
// that grows until it is the whole screen, and shrinks back to leave. Each one only
// says its shape, `hole(o, rim)`, from 0 (nothing) to 1 (all of it), and draws its
// actors over it. Which pet has which: ABRE, in servicios/teclado/gatos.py.
Item {
    id: root
    property Item act
    readonly property real t: act ? act.t : 0
    readonly property real u: act ? act.u : 0
    readonly property bool leaving: !!act && act.leaving
    property real starts: 0.16                  // until then, only its actors
    readonly property real covered: 0.62        // here Hyprland is already showing it
    readonly property real o: leaving ? 1 - Stage.wave(Stage.part(u, 0.04, 0.9)) : Math.pow(Stage.part(t, starts, covered), 1.5)
    readonly property real enter: leaving ? 1 : Stage.soft(Stage.part(t, 0, starts))
    readonly property color dark: "#07070b"
    property color edge: Theme.c("accent")
    property real rim: height * 0.008
    readonly property real far: Math.hypot(width, height) / 2       // from the center to a corner
    default property alias actors: front.data

    function hole(o, rim) { return [] }
    // What is painted, from back to front: [color, polygons]. Always as many as `coats`.
    property int coats: 2
    function paint(o) { return [[edge, hole(o, rim)], [dark, hole(o, 0)]] }
    readonly property var painted: act && act.busy && o > 0 && width > 0 ? paint(o) : []

    function noise(i, k) { var n = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return n - Math.floor(n) }
    // A closed line around a point; `radius` is a number or a function of the angle.
    function round(x, y, radius, joints) {
        var line = [], n = joints || 48
        for (var k = 0; k <= n; ++k) {
            var a = 2 * Math.PI * (k % n) / n, r = typeof radius === "function" ? radius(a, k % n) : radius
            line.push(Qt.point(x + r * Math.cos(a), y + r * Math.sin(a)))
        }
        return line
    }
    function box(x, y, w, h) { return [Qt.point(x, y), Qt.point(x + w, y), Qt.point(x + w, y + h), Qt.point(x, y + h), Qt.point(x, y)] }

    Item {
        anchors.fill: parent
        opacity: root.leaving ? Stage.part(root.u, 0, 0.1) : 1 - Stage.part(root.t, root.covered + 0.02, 1)
        layer.enabled: opacity < 1      // the edge is not seen through the inside
        Repeater {
            model: root.coats
            Shape {
                required property int index
                readonly property var coat: root.painted[index] || null
                visible: !!coat
                ShapePath {
                    strokeWidth: -1; fillRule: ShapePath.WindingFill
                    fillColor: coat ? coat[0] : "transparent"
                    PathMultiline { paths: coat ? coat[1] : [] }
                }
            }
        }
    }
    Item {
        id: front
        anchors.fill: parent
        opacity: root.leaving ? Stage.part(root.u, 0.3, 0.5) * (1 - Stage.part(root.u, 0.9, 1)) : 1 - Stage.part(root.t, 0.48, root.covered)
    }
}
