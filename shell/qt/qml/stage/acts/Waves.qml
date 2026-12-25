import QtQuick
import stage 1.0

// Network: the icon becomes an antenna (Stage's disguise) and its waves bring
// the window: what they have reached is what there is. Backwards they return.
Act {
    id: act
    readonly property real tip: iy - ih * 0.2
    readonly property real far: Math.hypot(Math.max(ix - px, px + pw - ix), py + ph - tip) + 12
    readonly property real reach: Stage.mix(0, far, Math.sin(t * Math.PI / 2))
    mask: Component {
        Item {
            Rectangle {
                x: act.ix - act.px - width / 2; y: act.tip - act.py - height / 2
                width: 2 * act.reach; height: width; radius: width / 2
            }
        }
    }
    Repeater {
        model: 5
        Rectangle {
            required property int index
            // The first ones leave while the antenna rises.
            readonly property real r: act.reach + 34 * act.cue * (1 - act.t) - index * 26
            visible: r > 5
            x: act.ix - r; y: act.tip - r; width: 2 * r; height: width; radius: r
            color: "transparent"
            border.width: index ? 2 : 3.5; border.color: act.ink
            // Over the bar they are only a hint.
            opacity: (1 - index * 0.17) * (1 - act.t * act.t) * (act.panel ? 0.85 : 0.85 * Math.max(0, 1 - r / 190))
        }
    }
}
