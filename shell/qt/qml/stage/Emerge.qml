import QtQuick
import QtQuick.Effects
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0

// The window's side of an act: it lends the panel a mask or a size while it
// lasts and leaves nothing on it afterwards. The window is mapped from the
// start, so the keyboard never waits for this. Goes over the panel.
Item {
    id: root
    property Item panel
    property Item pieces: null
    property string target: ""
    // Only ordinary windows: Hyprland blurs their whole rectangle, also where
    // there is nothing yet, so they have no blur until they are complete.
    property string blurred: ""
    z: 10
    property var place: null
    property bool busy: false
    property bool leaving: false
    readonly property var act: art.item
    readonly property real t: busy && Stage.scene && Stage.scene.target === target ? Stage.t : 1
    signal gone()                   // it is the icon again: hide the window

    // x, y: the window's corner in px of the bar's screen; inset: the panel's
    // in it. The width comes from the caller: before its first show a window
    // does not size its contents.
    function open(x, y, width, inset) {
        var pad = inset || 0, from = Stage.spot(Stage.actorOf(target))
        // Not from beyond the edge: the corner of a window is a poor place to land.
        var margin = Math.min(48, width / 4)
        var hit = from ? Math.max(margin, Math.min(width - margin, from.x - x - pad)) : 0
        place = {window: {x: x, y: y}, panel: {x: x + pad, y: y + pad, width: width}, hit: {x: x + pad + hit, y: y + pad + 72}}
        play(false)
    }
    // Without an icon in the bar. The panel is a child of the window itself;
    // x: where it is pulled from, if that matters.
    function appear(x) {
        finish()
        place = {window: {x: 0, y: 0}, panel: {x: 0, y: 0, width: 1}, hit: {x: x || 0, y: 0}}
        play(false)
    }
    // A window with more than one way of opening.
    function become(name) {
        if (name === target) return
        finish()
        Stage.release(target)
        place = null
        target = name
    }
    // False: nothing to play, close as always.
    function leave() { return !!place && play(true) }
    function play(home) {
        if (!Stage.play(target, place, home)) { finish(); return false }
        if (blurred && home) { glass.stop(); CenterApi.glass(blurred, false) }
        if (!home && !busy) seen = false
        leaving = home
        busy = true
        late.restart()
        return true
    }
    function finish() {
        late.stop()
        if (blurred && !leaving) glass.restart()
        busy = leaving = false
    }
    Connections {
        target: Stage
        function onOver(name, home) {
            if (name !== root.target || !root.busy) return
            root.finish()
            if (home) root.gone()
        }
    }
    // The window never depends on the show: whatever happens to it, it opens.
    Timer { id: late; interval: Theme.duration(700) + 400; onTriggered: Stage.release(root.target) }
    Connections {
        target: root.Window.window
        function onFrameSwapped() { if (root.busy && !root.seen) { root.seen = true; Stage.windowShown() } }
        function onVisibleChanged() {
            root.seen = false
            if (!root.Window.window.visible) { root.finish(); Stage.release(root.target) }
            else if (root.blurred && !root.busy) glass.restart()
        }
    }
    property bool seen: false
    Timer { id: glass; interval: 100; onTriggered: if (root.Window.window.visible && !root.busy) CenterApi.glass(root.blurred, true) }
    Binding { target: Stage; property: "panelHeight"; value: root.panel ? root.panel.height : 1; when: root.busy; restoreMode: Binding.RestoreNone }

    Item {
        x: root.place ? -root.place.window.x : 0
        y: root.place ? -root.place.window.y : 0
        Loader {
            id: art
            active: root.busy
            source: active ? Qt.resolvedUrl("acts/" + Stage.acts[root.target].file + ".qml") : ""
            onLoaded: { item.panel = Qt.binding(() => root.panel); item.pieces = Qt.binding(() => root.pieces) }
        }
    }
    Item {
        id: sieve
        width: root.panel ? root.panel.width : 0; height: root.panel ? root.panel.height : 0
        visible: false
        layer.enabled: root.busy
        Loader { anchors.fill: parent; active: root.busy; sourceComponent: root.act ? root.act.mask : null }
    }
    Component { id: masked; MultiEffect { autoPaddingEnabled: false; maskEnabled: true; maskSource: sieve } }
    readonly property bool sieved: busy && !!act && !!act.mask
    onSievedChanged: {
        panel.layer.effect = sieved ? masked : null
        panel.layer.enabled = sieved
    }
    Scale {
        id: grow
        origin.x: root.act ? root.act.originX : 0; origin.y: root.act ? root.act.originY : 0
        // Until the act is there, nothing is seen of the window.
        xScale: root.act ? root.act.growX : 0; yScale: root.act ? root.act.growY : 0
    }
    onBusyChanged: panel.transform = busy ? [grow] : []
    Component.onDestruction: if (panel) panel.transform = []
}
