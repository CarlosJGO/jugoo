import QtQuick
import theme 1.0
import stage 1.0

// Jugoo is going to say something: the three dots of who is writing, and their
// bubble grows until it is the message. When it goes it shrinks to them again.
Solo {
    id: root
    property real corner: 16
    ms: 560; msOut: 320
    readonly property real pop: Stage.spring(Stage.part(t, 0, 0.18))
    readonly property real open: Stage.part(t, 0.5, 1)
    readonly property real wide: Stage.mix(62 * pop, width, Stage.soft(open))
    readonly property real tall: Stage.mix(32 * pop, height, Stage.wave(open))
    component Bubble: Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        width: root.wide; height: root.tall; radius: Stage.mix(16, root.corner, root.open)
    }
    mask: Component { Item { Bubble {} } }
    Bubble {
        visible: root.busy
        opacity: 1 - Stage.part(root.t, 0.55, 0.9)
        color: Theme.c("surface_alt"); border.width: 1; border.color: Theme.c("accent")
    }
    Repeater {
        model: 3
        Rectangle {
            required property int index
            readonly property real beat: Stage.part(root.t, 0.12 + 0.09 * index, 0.34 + 0.09 * index)
            visible: root.busy
            width: 8; height: 8; radius: 4
            x: root.width / 2 - 4 + (index - 1) * 14
            y: 12 - 7 * Math.sin(Math.PI * beat)
            scale: root.pop
            color: Theme.c("accent"); opacity: 1 - Stage.part(root.t, 0.52, 0.7)
        }
    }
}
