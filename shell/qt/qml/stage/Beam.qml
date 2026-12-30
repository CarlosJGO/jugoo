import QtQuick
import stage 1.0

// Instead of ripping the screen open (Claw.qml), two hands gather a ball of energy
// and let it go: the beam crosses the screen and widens until it is the whole of it.
// To leave it narrows back to a thread and goes out. `ray` is its color.
Item {
    id: root
    property real t: 0
    property real u: 0
    property bool leaving: false
    property alias hands: arms.source
    property color ray: "#4fc3ff"
    readonly property color dark: "#07070b"
    readonly property real lean: 0.6        // where the hands come from (rad), as in Claw
    readonly property real fires: 0.4       // when it lets go
    readonly property real size: height * 0.42
    // Enough to cover every corner from the axis of the beam.
    readonly property real across: width * Math.cos(lean) + height * Math.sin(lean)
    readonly property real along: width * Math.sin(lean) + height * Math.cos(lean)
    readonly property real palms: -0.17 * height        // up the axis, from the center of the screen
    readonly property real charge: Stage.part(t, 0.1, fires)
    readonly property real grown: leaving ? 1 - Stage.wave(Stage.part(u, 0, 0.55)) : Math.pow(Stage.part(t, 0.52, 0.92), 2)
    readonly property real shot: leaving ? 1 : Stage.soft(Stage.part(t, fires, fires + 0.12))
    readonly property real thin: leaving ? 1 - Stage.part(u, 0.55, 0.85) : 1
    readonly property real pulse: 1 + 0.06 * Math.sin((leaving ? u : t) * 120)
    readonly property real core: height * 0.075 * pulse * thin

    Item {
        anchors.centerIn: parent
        rotation: root.lean * 180 / Math.PI
        // Its parts, along the axis: y grows towards where it shoots.
        component Band: Rectangle {
            property real rim: 0
            readonly property real start: Stage.mix(root.palms, -root.along * 0.75, root.grown)
            readonly property real half: Math.max(0, root.core + rim * root.thin + root.across * 0.55 * root.grown)
            width: 2 * half; x: -half
            y: start - Math.min(half, root.size * 0.3)
            height: (root.along * 0.75 - start) * root.shot + Math.min(half, root.size * 0.3)
            radius: Math.min(half, root.size * 0.3)
            visible: root.shot > 0 && half > 0
        }
        Item {
            opacity: root.leaving ? Math.min(Stage.part(root.u, 0, 0.1), 1 - Stage.part(root.u, 0.8, 0.95)) : 1 - Stage.part(root.t, 0.72, 1)
            Band { rim: root.height * 0.06; color: root.ray; opacity: 0.35 }
            Band { rim: root.height * 0.03; color: root.ray }
            Band { rim: root.height * 0.005; color: "white" }
            // What is behind shows inside once it is wide enough.
            Band { rim: -root.height * 0.095; color: root.dark }
        }
        Item {
            y: root.palms - root.size * 0.24
            visible: !root.leaving && root.t < 0.8
            opacity: 1 - Stage.part(root.t, 0.6, 0.78)
            Image {
                id: arms
                readonly property real come: Stage.soft(Stage.part(root.t, 0, 0.16))
                asynchronous: true
                width: root.size; height: width * 760 / 132
                sourceSize: Qt.size(Math.ceil(width), Math.ceil(height))
                x: -width / 2 + (root.t < root.fires ? 3 * root.charge * Math.sin(root.t * 260) : 0)
                // They come in, and the shot kicks them back.
                y: -height + root.size * 0.3 - (1 - come) * root.size * 1.4 - root.size * 0.12 * Math.sin(Math.PI * Stage.part(root.t, root.fires, root.fires + 0.2))
                transformOrigin: Item.Center
                rotation: 180
            }
            Repeater {      // the energy that comes to the ball
                model: 10
                Rectangle {
                    required property int index
                    readonly property real gone: (root.charge * 2.2 + index * 0.37) % 1
                    readonly property real turn: index * 2.4 + gone
                    readonly property real far: root.size * 0.75 * (1 - gone)
                    visible: root.charge > 0 && root.charge < 1
                    width: root.size * 0.045 * (1.2 - gone); height: width; radius: width / 2
                    x: far * Math.cos(turn) - width / 2; y: root.size * 0.1 + far * Math.sin(turn) - height / 2
                    color: root.ray
                }
            }
            Repeater {
                model: [[1, 0.4], [0.78, 1], [0.5, 1]]
                Rectangle {
                    required property int index
                    required property var modelData
                    readonly property real big: root.size * 0.54 * Stage.spring(root.charge) * root.pulse * (1 + 0.5 * Stage.part(root.t, root.fires, root.fires + 0.06)) * modelData[0]
                    visible: root.charge > 0
                    width: Math.max(0, big); height: width; radius: width / 2
                    x: -width / 2; y: root.size * 0.1 - height / 2
                    color: index === 2 ? "white" : root.ray
                    opacity: modelData[1]
                }
            }
        }
    }
}
