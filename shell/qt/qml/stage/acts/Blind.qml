import QtQuick
import stage 1.0

// Tray: its icon pulls down a blind. Backwards it is let go and rolls up.
Act {
    id: act
    readonly property real low: ph * Stage.soft(t)
    readonly property real fade: 1 - Stage.part(t, 0.8, 1)
    mask: Component { Item { Rectangle { width: parent.width; height: act.low } } }
    Rectangle {     // what is still rolled: thinner the less there is
        readonly property real thick: 5 + 11 * (1 - act.t)
        x: act.px + 1; width: act.pw - 2; height: thick; radius: thick / 2
        y: Math.min(act.py + act.low - thick / 2, act.py + act.ph - thick)
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.lighter(act.ink, 1.3) }
            GradientStop { position: 1; color: Qt.darker(act.ink, 1.9) }
        }
        opacity: act.t > 0 ? act.fade : 0
        Rectangle { // the pull
            x: Math.max(8, Math.min(parent.width - 10, act.hx - act.px)) - 1; y: parent.height; width: 2; height: 13; color: act.ink
            Rectangle { x: -5; y: 12; width: 12; height: 12; radius: 6; color: "transparent"; border.width: 2.5; border.color: act.ink }
        }
    }
}
