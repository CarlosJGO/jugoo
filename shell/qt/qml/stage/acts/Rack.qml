import QtQuick
import stage 1.0

// Settings: the gear drops on the edge of the window and rolls along it, and
// tooth by tooth it pulls the window out. Backwards it winds it in.
Act {
    id: act
    readonly property real size: 1.9
    readonly property real gear: iw * size / 2
    readonly property real edge: pw * (1 - Stage.wave(t))      // of the panel, what is not out yet
    readonly property real railX: px + Math.max(gear, Math.min(pw - gear, edge))
    // Low enough to be whole inside the window while it rolls: half on each
    // surface, the halves would not always move in the same frame.
    readonly property real rail: py + gear - (py - scene.window.y)
    readonly property real fade: 1 - Stage.part(t, 0.88, 1)
    mask: Component { Item { Rectangle { x: act.edge; width: parent.width - x; height: parent.height } } }

    Repeater {      // the rack
        model: Math.ceil(act.pw / 16)
        Rectangle {
            required property int index
            x: act.px + index * 16 + 4; y: act.py - 4; width: 8; height: 6; radius: 1.5
            visible: x > act.px + act.edge && act.t > 0
            color: act.ink; opacity: 0.9 * act.fade * Math.max(0.15, 1 - (x - act.railX) / 420)
        }
    }
    Rectangle { // the cut
        x: act.px + act.edge - 1; y: act.py; width: 2; height: act.ph
        color: act.ink; opacity: act.t > 0 ? 0.7 * act.fade : 0
    }
    Actor {
        cx: act.t > 0 ? act.railX : Stage.mix(act.ix, act.px + act.pw - act.gear, act.cue)
        cy: Stage.mix(act.iy, act.rail, act.cue * act.cue)
        scale: Stage.mix(1, act.size, act.cue)
        rotation: -120 * act.cue - (act.px + act.pw - act.gear - act.railX) / act.gear * 180 / Math.PI
        opacity: act.panel || act.cue < 1 ? act.fade : 0
    }
}
