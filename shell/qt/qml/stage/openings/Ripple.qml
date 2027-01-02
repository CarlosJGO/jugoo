import QtQuick
import stage 1.0

// Capybara: one drop on still water. Nothing else happens.
Opening {
    id: root
    edge: "#a9dcef"
    rim: height * 0.004
    function hole(o, rim) {
        var rings = [], flat = Stage.mix(0.4, 1, Stage.part(o, 0.55, 1))       // seen from the shore
        for (var k = 0; k < 4; ++k) {
            var out = far * (1.9 * o - 0.26 * k), thick = far * (0.02 + 0.27 * Stage.part(o, 0.25, 0.85))
            if (out <= 0) continue
            var inside = k === 3 && o > 0.85 ? 0 : Math.max(0, out - thick - rim)
            rings.push(round(width / 2, height / 2, out + rim, 56).concat(round(width / 2, height / 2, inside, 56).reverse()))
        }
        if (o > 0.6) rings.push(round(width / 2, height / 2, far * 1.15 * Stage.part(o, 0.6, 1) + rim, 56))
        return rings.map(function(ring) { return ring.map(function(q) { return Qt.point(q.x, height / 2 + (q.y - height / 2) * flat) }) })
    }
    Rectangle {
        readonly property real size: root.height * 0.035
        visible: root.leaving ? root.u > 0.85 : root.t < root.starts
        width: size; height: size * 1.35; radius: size / 2; color: root.edge
        x: (root.width - size) / 2
        y: root.height / 2 - height - root.height * 0.5 * (root.leaving ? Stage.part(root.u, 0.85, 1) : 1 - Math.pow(Stage.part(root.t, 0, root.starts), 2))
    }
}
