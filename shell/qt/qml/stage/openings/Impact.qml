import QtQuick
import stage 1.0

// A blow from the other side: the star of a comic, that bounces before it lets go.
Opening {
    id: root
    starts: 0.06
    coats: 3
    function star(o, rim) {
        var spikes = 14, hit = o < 0.3 ? 0.3 * Stage.spring(o / 0.3) : 0.3 + 0.7 * Math.pow((o - 0.3) / 0.7, 1.4)
        return [round(width / 2, height / 2, function(a, k) { return far * hit * (k % 2 ? 1.12 : 1.6 + 0.5 * noise(k, 3)) * rim }, spikes * 2)]
    }
    function paint(o) { return [["#ff4d3d", star(o, 1.3)], ["#ffd84a", star(o, 1.15)], [dark, star(o, 1)]] }
    Repeater {      // the lines of the blow
        model: 16
        Rectangle {
            required property int index
            readonly property real go: Stage.soft(Stage.part(root.t, 0.02, 0.4))
            visible: !root.leaving
            width: root.height * 0.13 * (1 - go); height: root.height * 0.009; radius: height / 2; color: "#fff4d0"
            x: root.width / 2 + root.far * (0.25 + 0.7 * go); y: (root.height - height) / 2
            transform: Rotation { origin.x: root.width / 2 - x; origin.y: height / 2; angle: index * 22.5 + 9 * root.noise(index, 4) }
        }
    }
}
