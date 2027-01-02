import QtQuick
import stage 1.0

// Black hole: a point that swallows the screen in a spiral. Leaving, it swallows itself.
Opening {
    id: root
    edge: "#ffb45e"
    rim: height * 0.016
    function hole(o, rim) {
        return [round(width / 2, height / 2, function(a) { return far * 1.3 * o * (1 + 0.16 * Math.sin(3 * a - 9 * o)) + rim }, 72)]
    }
    Repeater {      // what falls into it
        model: 22
        Rectangle {
            required property int index
            readonly property real fall: Stage.part(root.leaving ? root.u : root.t, 0.02 * (index % 6), 0.42 + 0.02 * (index % 6))
            readonly property real away: root.far * (0.35 + 0.5 * root.noise(index, 1)) * (1 - fall * fall)
            readonly property real turn: index * 2.4 + 5 * fall * fall
            width: root.height * 0.05 * (0.3 + fall) ; height: root.height * 0.007; radius: height / 2
            x: root.width / 2 + away * Math.cos(turn) - width / 2; y: root.height / 2 + away * Math.sin(turn) * 0.7 - height / 2
            rotation: turn * 180 / Math.PI + 60
            color: index % 3 ? root.edge : "#fff3dc"
            opacity: fall < 1 ? fall : 0
        }
    }
    Rectangle {     // the point of light it starts and ends as
        readonly property real size: root.height * 0.09 * (root.leaving ? Math.sin(Math.PI * Stage.part(root.u, 0.72, 1)) : Math.sin(Math.PI * Stage.part(root.t, 0, 0.3)))
        anchors.centerIn: parent
        width: size; height: size * 0.35; radius: height / 2; rotation: -20; color: "#fff3dc"
    }
}
