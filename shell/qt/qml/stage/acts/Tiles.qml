import QtQuick
import theme 1.0
import stage 1.0

// Control center: its switches jump out of the button and flip on.
Act {
    id: act
    Repeater {
        model: 6
        Rectangle {
            required property int index
            readonly property real own: Stage.part(act.t, index * 0.06, 0.5 + index * 0.06)
            readonly property real gone: Stage.part(act.t, 0.65, 1)
            width: 34; height: 20; radius: 10
            x: Stage.mix(act.ix, act.hx + (index % 3 - 1) * 44, Stage.spring(own)) - width / 2
            y: Stage.mix(act.iy, act.hy + 30 + 30 * Math.floor(index / 3), Stage.spring(own)) - height / 2
            scale: own
            color: Qt.tint(Theme.c("surface_alt"), Qt.alpha(Theme.c("accent"), own)); opacity: own > 0 ? 1 - gone : 0
            Rectangle { width: 14; height: 14; radius: 7; y: 3; x: 3 + 14 * Stage.part(parent.own, 0.6, 1); color: Theme.c("text") }
        }
    }
}
