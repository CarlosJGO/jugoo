import QtQuick
import stage 1.0

// Search: a magnifying glass looks for it here and there, and when it finds it
// the glass opens until it is the window. Backwards the glass closes.
Act {
    id: act
    readonly property real look: Stage.wave(Stage.part(t, 0, 0.5))
    readonly property real found: Stage.part(t, 0.42, 1)
    readonly property real cx: px + pw / 2 - 210 + 250 * look
    readonly property real cy: py + ph / 2 + 70 * Math.sin(look * Math.PI * 1.7)
    readonly property real far: Math.hypot(Math.max(cx - px, px + pw - cx), Math.max(cy - py, py + ph - cy)) + 8
    readonly property real r: 54 * Stage.spring(Stage.part(t, 0, 0.16)) + (far - 54) * found * found
    readonly property real fade: 1 - Stage.part(t, 0.72, 0.95)
    mask: Component {
        Item { Rectangle { x: act.cx - act.px - act.r; y: act.cy - act.py - act.r; width: 2 * act.r; height: width; radius: act.r } }
    }
    Item {
        x: act.cx; y: act.cy; opacity: act.t > 0 ? act.fade : 0
        rotation: 45 + 16 * Math.sin(act.look * Math.PI * 2)
        Rectangle { x: act.r + 1; y: -height / 2; width: 62 + act.r * 0.2; height: 15; radius: 7; color: Qt.darker(act.ink, 1.5) }
        Rectangle { x: act.r + 1; y: -height / 2; width: 16; height: 9; color: act.ink }
        Rectangle { x: -act.r - 3; y: x; width: 2 * act.r + 6; height: width; radius: width / 2; color: "transparent"; border.width: 7; border.color: act.ink }
        Rectangle { x: -act.r + 9; y: x; width: 2 * act.r - 18; height: width; radius: width / 2; color: "transparent"; border.width: 2; border.color: Qt.alpha("white", 0.35) }
    }
}
