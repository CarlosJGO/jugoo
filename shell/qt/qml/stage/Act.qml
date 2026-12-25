import QtQuick
import stage 1.0

// What an icon does to open its window, as a function of two shares: `cue`, the
// icon's part, and `t`, the window's. Drawn in px of the bar's screen, once over
// the bar and once in the window; whoever loads it moves it to its place.
Item {
    readonly property var scene: Stage.scene || Stage.blank
    property Item panel: null       // only in the window
    property Item pieces: null      // what the window is built of, if it says so
    readonly property bool home: Stage.home
    readonly property real cue: Stage.cue
    readonly property real t: Stage.t
    readonly property color ink: scene.ink
    // The icon in the bar, the panel, and where the icon meets it.
    readonly property real ix: scene.from.x
    readonly property real iy: scene.from.y
    readonly property real iw: scene.from.width
    readonly property real ih: scene.from.height
    // (Alone in its window, the panel itself knows: it gets its size on the way.)
    readonly property bool alone: !!scene.act.alone && !!panel
    readonly property real px: alone ? panel.x : scene.panel.x
    readonly property real py: alone ? panel.y : scene.panel.y
    readonly property real pw: alone ? panel.width : scene.panel.width
    readonly property real ph: Stage.panelHeight
    readonly property real hx: scene.hit.x
    readonly property real hy: scene.hit.y

    // What it does to the panel: what is seen of it (alpha of `mask`, in px of
    // the panel) or its size (from a point, also in px of the panel).
    // (Hide its parts with opacity: `visible` is not noticed inside a hidden layer.)
    property Component mask: null
    property real growX: 1
    property real growY: 1
    property real originX: 0
    property real originY: 0
}
