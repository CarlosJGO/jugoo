import QtQuick
import stage 1.0

// White cat: a soft ball falls, squashes, and the screen gives way wobbling like dough.
Opening {
    id: root
    edge: "#fff6ea"
    rim: height * 0.03
    starts: 0.24
    function hole(o, rim) {
        var calm = 1 - o
        return [round(width / 2, height / 2, function(a) { return (far * 1.25 * o) * (1 + 0.22 * calm * Math.cos(2 * a) + 0.1 * calm * Math.sin(5 * a + 12 * o)) + rim }, 64)]
    }
    Rectangle {
        readonly property real drop: root.leaving ? 1 - Stage.part(root.u, 0.84, 1) : Math.pow(Stage.part(root.t, 0, 0.17), 2)
        readonly property real flat: root.leaving ? 0 : Math.sin(Math.PI * Stage.part(root.t, 0.15, 0.27))
        readonly property real size: root.height * 0.17
        visible: root.leaving ? root.u > 0.8 : root.t < 0.27
        width: size * (1 + 0.7 * flat); height: size * (1 - 0.45 * flat); radius: height / 2
        x: (root.width - width) / 2; y: Stage.mix(-size, root.height / 2 + size / 2, drop) - height
        color: root.edge
    }
}
