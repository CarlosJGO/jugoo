import QtQuick
import stage 1.0

// Time goes around once and takes the screen with it; leaving, it goes back.
Opening {
    id: root
    edge: "#f4cf5b"
    rim: height * 0.006
    function hole(o, rim) {
        var all = [Qt.point(width / 2, height / 2)], n = Math.max(2, Math.ceil(60 * o)), slack = o < 1 ? rim / (height * 0.5) : 0
        for (var k = 0; k <= n; ++k) {
            var a = -Math.PI / 2 - slack + (2 * Math.PI * o + 2 * slack) * k / n
            all.push(Qt.point(width / 2 + far * 1.1 * Math.cos(a), height / 2 + far * 1.1 * Math.sin(a)))
        }
        return [all.concat([all[0]])]
    }
    Repeater {
        model: 12
        Rectangle {
            required property int index
            readonly property real long: root.height * (index % 3 ? 0.025 : 0.05)
            width: root.height * 0.008; height: long; radius: width / 2; color: root.edge
            x: (root.width - width) / 2; y: root.height * 0.12
            transform: Rotation { origin.x: width / 2; origin.y: root.height * 0.38; angle: index * 30 }
            scale: Stage.spring(Stage.part(root.enter, index * 0.05, 0.4 + index * 0.05))
        }
    }
    component Hand: Rectangle {
        width: root.height * 0.014; radius: width / 2; color: root.edge
        x: (root.width - width) / 2; y: root.height / 2 - height
        transformOrigin: Item.Bottom
    }
    Hand { height: root.height * 0.36 * root.enter; rotation: 360 * root.o }
    Hand { height: root.height * 0.22 * root.enter; rotation: 30 * root.o }
}
