import QtQuick
import stage 1.0

// For a workspace that slides (it is not over the others): the act covers the
// screen, Hyprland changes underneath when `dark()` tells it, and the act
// uncovers it. `out`: the way out is being played, which is not the way in
// backwards.
Solo {
    id: curtain
    signal dark()
    property bool out: false
    property real full: 0.5     // the `t` at which it is all covered, coming in
    property real shut: 0.2     // the same, in `u`, going out
    property bool told: false

    function change(open) {
        if (open) {
            if (busy && out) busy = false
            out = false
        } else if (!(busy && !out && t < full)) {   // before that, it only turns back
            busy = false
            out = true
        }
        if (!busy) told = false
        open ? arrive() : leave()
    }
    readonly property bool shaded: busy && (out ? u >= shut : t >= full)
    function tell() { if (!told) { told = true; dark() } }
    onShadedChanged: if (shaded) tell()
    onArrived: tell()
    onGone: tell()
}
