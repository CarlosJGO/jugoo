import QtQuick
import stage 1.0

// Bluetooth: it comes down, splits in two that look for each other, and the
// beam that pairs them unrolls the window. Backwards the halves join again.
Act {
    id: act
    readonly property real down: Stage.wave(Stage.part(cue, 0, 0.5))
    readonly property real apart: Stage.soft(Stage.part(cue, 0.42, 1))
    readonly property real low: Stage.mix(iy, py + 14, down) + (ph - 28) * Stage.wave(t)
    readonly property real leftX: Stage.mix(Stage.mix(ix, hx, down), px + 22, apart)
    readonly property real rightX: Stage.mix(Stage.mix(ix, hx, down), px + pw - 22, apart)
    readonly property real fade: 1 - Stage.part(t, 0.82, 1)
    mask: Component { Item { Rectangle { width: parent.width; height: act.t > 0 ? act.low - act.py + 14 * act.t : 0 } } }

    Rectangle {     // the beam
        x: act.leftX; y: act.low - height / 2; width: Math.max(0, act.rightX - act.leftX); height: 10; radius: 5
        color: Qt.alpha(act.ink, 0.28); opacity: act.apart * act.fade
        Rectangle { anchors.centerIn: parent; width: parent.width; height: 2.5; radius: 1; color: act.ink }
    }
    Repeater {      // what they say to each other
        model: 6
        Rectangle {
            required property int index
            readonly property real way: (index / 6 + (act.cue + act.t) * (index % 2 ? 1.3 : -1.3) + 4) % 1
            x: Stage.mix(act.leftX, act.rightX, way) - 3; y: act.low - 3; width: 6; height: 6; radius: 3
            color: "white"; opacity: act.apart * act.fade * 0.9
        }
    }
    Repeater {      // the halves
        model: 2
        Item {
            required property int index
            width: act.iw / 2; height: act.ih
            x: index ? act.rightX : act.leftX - width; y: act.low - height / 2
            scale: 1 + 0.9 * act.down; transformOrigin: index ? Item.Left : Item.Right
            opacity: act.fade
            clip: true
            Image { x: parent.index ? -parent.width : 0; width: act.iw; height: act.ih; source: Stage.picture; smooth: true; mipmap: true }
        }
    }
}
