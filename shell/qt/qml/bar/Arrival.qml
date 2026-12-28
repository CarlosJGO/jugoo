import QtQuick
import theme 1.0

// How one block gets into the bar when it starts. It lends the block its
// transforms and takes them back at the end: nothing stays on it afterwards.
Item {
    id: root
    property Item target
    property string style: "fade"
    property int delay: 0
    property real barWidth: 0
    property real barHeight: 0
    signal arriving()              // its turn: from now on it can be seen
    signal arrived()

    readonly property var styles: ({
        fade:      {ms: 650, easing: Easing.InOutQuad},
        appear:    {ms: 1, easing: Easing.Linear},     // it brings its own entrance
        drop:      {ms: 750, easing: Easing.OutBounce},
        rise:      {ms: 520, easing: Easing.OutBack},
        hit:       {ms: 800, easing: Easing.Linear},
        fromRight: {ms: 850, easing: Easing.OutCubic},
        fromLeft:  {ms: 850, easing: Easing.OutCubic},
        stretch:   {ms: 850, easing: Easing.OutElastic},
        flip:      {ms: 800, easing: Easing.OutBack},
        roll:      {ms: 900, easing: Easing.OutCubic},
        stamp:     {ms: 340, easing: Easing.InCubic}
    })
    property real t: 0              // 0 outside, 1 in its place (may overshoot)
    readonly property real away: 1 - t
    readonly property real middleX: target ? target.width / 2 : 0
    readonly property real middleY: target ? target.height / 2 : 0
    // The blow: a swing that calms down.
    readonly property real blow: style === "hit" ? Math.exp(-4 * t) * Math.sin(t * Math.PI * 6) * away : 0

    Translate {
        id: move
        x: root.style === "fromRight" ? root.barWidth * root.away
         : root.style === "fromLeft" ? -root.barWidth * root.away
         : root.style === "roll" ? 140 * root.away
         : root.blow * 14
        y: root.style === "drop" ? -(root.barHeight + 8) * root.away
         : root.style === "rise" ? (root.barHeight + 8) * root.away
         // Flying across, it draws a low arc.
         : root.style === "fromRight" || root.style === "fromLeft" ? -10 * Math.sin(Math.PI * root.t) : 0
    }
    Rotation {
        id: turn
        origin.x: root.middleX; origin.y: root.middleY
        axis: root.style === "flip" ? Qt.vector3d(1, 0, 0) : Qt.vector3d(0, 0, 1)
        angle: root.style === "flip" ? 90 * root.away
             : root.style === "roll" ? 540 * root.away
             : root.style === "fromRight" ? -9 * Math.sin(Math.PI * root.t)
             : root.style === "fromLeft" ? 9 * Math.sin(Math.PI * root.t)
             : root.blow * 48
    }
    Scale {
        id: grow
        origin.x: root.middleX; origin.y: root.middleY
        xScale: root.style === "stretch" ? Math.max(0.01, root.t)
              : root.style === "stamp" ? 1 + 2.2 * root.away
              : 1 + Math.abs(root.blow) * 0.35
        yScale: root.style === "stretch" ? 1 : xScale
    }

    function restore() {
        if (!target) return
        target.transform = []
        target.opacity = 1
        target.z = 0
    }
    Component.onCompleted: {
        target.opacity = 0
        target.z = 10
        target.transform = [grow, turn, move]
        motion.start()
    }
    // Cut short (the bar went away): the block is left as if it had arrived.
    Component.onDestruction: restore()

    SequentialAnimation {
        id: motion
        PauseAnimation { duration: Theme.duration(root.delay) }
        ScriptAction { script: root.arriving() }
        ParallelAnimation {
            NumberAnimation {
                target: root; property: "t"; from: 0; to: 1
                duration: Theme.duration(root.styles[root.style].ms)
                easing.type: root.styles[root.style].easing
                easing.overshoot: 2.2; easing.amplitude: 1; easing.period: 0.45
            }
            NumberAnimation {
                target: root.target; property: "opacity"; from: 0; to: 1
                duration: Theme.duration(root.style === "fade" ? 650 : root.style === "stamp" ? 200 : root.style === "appear" ? 1 : 90)
            }
        }
        ScriptAction { script: { root.restore(); root.arrived() } }
    }
}
