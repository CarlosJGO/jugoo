import QtQuick
import stage 1.0

// Sound and notifications: the speaker falls, hits, and the blow is the window.
// Backwards the window closes up into the speaker, which jumps to its place.
Act {
    id: act
    growX: Stage.quick(t); growY: growX
    originX: hx - px; originY: hy - py

    Repeater {      // waves of the blow, seen a little from above
        model: 3
        Rectangle {
            required property int index
            readonly property real own: Stage.part(act.t, index * 0.14, 0.7 + index * 0.14)
            x: act.hx - width / 2; y: act.hy - height / 2
            width: 16 + 210 * Stage.soft(own); height: width * 0.45; radius: height / 2
            color: "transparent"
            border.width: 2.5; border.color: act.ink
            opacity: act.home || own <= 0 ? 0 : 0.8 * (1 - own)
        }
    }
    Actor {
        cx: Stage.mix(act.ix, act.hx, act.cue); cy: Stage.mix(act.iy, act.hy, act.cue * act.cue)
        scale: 1 + 0.8 * act.cue + 2 * act.t
        opacity: 1 - Stage.part(act.t, 0.1, 0.5)
        transform: Scale {
            readonly property real blow: act.t > 0 ? Math.max(0, 1 - act.t * 5) : 0
            origin.x: act.iw / 2; origin.y: act.ih
            xScale: 1 - 0.12 * act.cue * (act.t > 0 ? 0 : 1) + 0.5 * blow
            yScale: 1 + 0.22 * act.cue * (act.t > 0 ? 0 : 1) - 0.4 * blow
        }
    }
}
