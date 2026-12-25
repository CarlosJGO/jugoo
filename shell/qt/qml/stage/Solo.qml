import QtQuick
import QtQuick.Effects
import theme 1.0
import stage 1.0

// For what comes without being opened from an icon: letters, the volume, a note.
// Like an act, everything is a function of `t` (0 nothing, 1 the card), but with
// its own clock: several can move at once, and with a window opening. It can
// turn back halfway. Goes over the card, with its same size.
Item {
    id: solo
    property Item card
    property int ms: 400
    property int msOut: ms
    property bool still: false      // its owner does not want it to move
    // What is seen of the card meanwhile (alpha, in its px). As in Act.qml, hide
    // its parts with opacity: `visible` is not noticed inside a hidden layer.
    property Component mask: null
    readonly property bool moves: !still && Theme.animations && Theme.animMs > 0
    property bool busy: false
    property bool leaving: false
    property real t: 1
    readonly property real u: leaving ? 1 - t : 0   // the way out, when it is not the same backwards
    signal arrived()
    signal gone()

    function arrive() { if (!busy) t = 0; go(false) }
    function leave() { if (!busy) t = 1; go(true) }
    function go(home) {
        leaving = home
        busy = true
        if (moves) late.restart()
        else end()
    }
    function end() {
        if (!busy) return
        late.stop()
        t = leaving ? 0 : 1
        busy = false
        if (leaving) gone(); else arrived()
    }
    FrameAnimation {
        running: solo.busy
        onTriggered: {
            var step = Math.min(34, frameTime * 1000) / Math.max(1, Theme.duration(solo.leaving ? solo.msOut : solo.ms))
            solo.t = Math.max(0, Math.min(1, solo.t + (solo.leaving ? -step : step)))
            if (solo.t === (solo.leaving ? 0 : 1)) solo.end()
        }
    }
    // Whatever happens to its surface, it ends.
    Timer { id: late; interval: Theme.duration(solo.leaving ? solo.msOut : solo.ms) + 900; onTriggered: solo.end() }

    Item {
        id: sieve
        width: solo.card ? solo.card.width : 0; height: solo.card ? solo.card.height : 0
        visible: false
        layer.enabled: solo.sieved
        Loader { anchors.fill: parent; active: solo.sieved; sourceComponent: solo.mask }
    }
    Component { id: masked; MultiEffect { autoPaddingEnabled: false; maskEnabled: true; maskSource: sieve } }
    readonly property bool sieved: busy && !!mask && !!card
    onSievedChanged: {
        card.layer.effect = sieved ? masked : null
        card.layer.enabled = sieved
    }
}
