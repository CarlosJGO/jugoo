pragma Singleton
import QtQuick
import theme 1.0

// The bar's own icons are the actors: each one opens its window its own way
// (acts/*.qml) and closing it is the same act played backwards, until the
// window is the icon again. One clock moves the two surfaces an act is drawn
// on: StageWindow, over the bar, and the window itself (Emerge.qml). The radial
// menu flies its rocket by itself. Nothing runs while nobody opens anything.
QtObject {
    id: root
    property var bar: null          // BarWindow, while it exists
    property var actors: ({})       // target -> BarButton
    property var out: ({})          // target -> picture of the icon that is out
    signal pictured(string target)
    signal over(string target, bool home)

    //   cue: ms of the icon's part · lead: when the window's part begins · ms: how long it is
    //   alone: no icon in the bar, all of it happens in the window
    //   out: the icon leaves the bar while its window is open · disguise: what it is meanwhile
    readonly property var acts: ({
        sound:     {file: "Fall",  cue: 150, lead: 150, ms: 260, out: true},
        network:   {file: "Waves", cue: 120, lead: 80,  ms: 340, disguise: "jugoo-antenna-symbolic"},
        bluetooth: {file: "Pair",  cue: 190, lead: 170, ms: 240, out: true},
        tasks:     {file: "Build", cue: 130, lead: 130, ms: 390, out: true},
        weather:   {file: "Sky",   cue: 150, lead: 110, ms: 380, out: true},
        power:     {file: "Crt",   cue: 110, lead: 90,  ms: 330},
        settings:  {file: "Rack",  cue: 140, lead: 140, ms: 350, out: true},
        crono:     {file: "Hand",  cue: 100, lead: 90,  ms: 380, actor: "clock"},
        search:    {file: "Lens",     cue: 1,   lead: 0,   ms: 400, alone: true},
        clipboard: {file: "Paste",    cue: 1,   lead: 0,   ms: 430, alone: true},
        emoji:     {file: "Pop",      cue: 170, lead: 170, ms: 330, alone: true},
        steam:     {file: "Blocks",   cue: 1,   lead: 0,   ms: 500, alone: true},
        notes:     {file: "Scribble", cue: 1,   lead: 0,   ms: 460, alone: true},
        tray:      {file: "Blind",    cue: 1,   lead: 0,   ms: 240, alone: true},
        clock:     {file: "Leaves", cue: 90,  lead: 60,  ms: 420},
        memory:    {file: "Bits",   cue: 90,  lead: 40,  ms: 420},
        pinned:    {file: "Cargo",  cue: 100, lead: 70,  ms: 430, actor: "radial"},
        // GTK popups: Hyprland opens them, here is only what their icon does.
        media:     {file: "Staff",  cue: 1, lead: 0, ms: 760, whole: true},
        workspace: {file: "Deck",   cue: 1, lead: 0, ms: 580, whole: true},
        control:   {file: "Tiles",  cue: 1, lead: 0, ms: 480, whole: true, actor: "power"}
    })
    function actorOf(target) { return acts[target] && acts[target].actor || target }
    function enroll(target, button) { if (target === "radial" || acts[target]) actors[target] = button }

    // ---- The scene that is being played.
    readonly property var blank: ({target: "", act: {file: "", cue: 1, lead: 0, ms: 1}, from: {x: 0, y: 0, width: 1, height: 1},
                                   panel: {x: 0, y: 0, width: 1}, window: {x: 0, y: 0}, hit: {x: 0, y: 0}, ink: "white", mood: ""})
    property var scene: null
    property bool home: false       // the window is going back to its icon
    property real panelHeight: 1    // told by Emerge, it changes while it plays
    property string picture: ""     // of the icon that is out
    property real clock: 0          // ms, forwards or backwards
    readonly property int length: scene ? Math.max(scene.act.cue, scene.act.lead + scene.act.ms) : 1
    readonly property real cue: scene ? part(clock, 0, scene.act.cue) : 0
    readonly property real t: scene ? part(clock, scene.act.lead, scene.act.lead + scene.act.ms) : 0

    // Shares of a movement and its curves, for the acts.
    function part(x, a, b) { return Math.max(0, Math.min(1, (x - a) / (b - a))) }
    function mix(a, b, x) { return a + (b - a) * x }
    function soft(x) { return 1 - Math.pow(1 - x, 3) }
    function quick(x) { return 1 - Math.pow(1 - x, 5) }
    function wave(x) { return 0.5 - 0.5 * Math.cos(Math.PI * x) }
    function spring(x) { return 1 + 2.7 * Math.pow(x - 1, 3) + 1.7 * Math.pow(x - 1, 2) }

    // Where an icon is now, in px of the bar's screen; null if it cannot act.
    function spot(target) {
        var button = actors[target], actor = button ? button.actor : null
        if (!Theme.animations || Theme.animMs <= 0 || !bar || !bar.visible || !bar.onDuty) return null
        if (!actor || !actor.visible || actor.width <= 0 || actor.height <= 0) return null
        var size = actor.scale
        actor.scale = 1
        var r = actor.mapToItem(bar.contentItem, 0, 0, actor.width, actor.height)
        actor.scale = size
        return {x: r.x + r.width / 2, y: r.y + r.height / 2 + bar.topOffset, width: r.width, height: r.height}
    }
    // Takes the picture of an icon to let it out of the bar.
    function borrow(target, ready) {
        var place = spot(target)
        if (!place || out[target]) return null
        var actor = actors[target].actor, ratio = 2 * (bar.screen ? bar.screen.devicePixelRatio : 1)
        var asked = actor.grabToImage(function(shot) {
            // Qt 6.8 destroys the shot after this call: the address is kept by itself,
            // and an image that nobody sees keeps the picture in memory.
            var url = String(shot.url)
            out[target] = {url: url, keeper: keeper.createObject(bar.contentItem, {source: url})}
            ready(url)
        }, Qt.size(Math.ceil(place.width * ratio), Math.ceil(place.height * ratio)))
        return asked ? place : null
    }
    property Component keeper: Component { Image { visible: false } }
    // The bar shows an empty place while the icon is out.
    function leave(target) { if (out[target]) { actors[target].actor.scale = 0; actors[target].away = true } }
    function giveBack(target) {
        if (!out[target]) return
        if (out[target].keeper) out[target].keeper.destroy()
        delete out[target]
        actors[target].actor.scale = 1
        actors[target].away = false
    }
    // The window is gone: its icon is itself again, in its place.
    function release(target) {
        if (scene && scene.target === target) cut()
        var button = actors[actorOf(target)]
        if (!button || !acts[target]) return
        if (acts[target].out) giveBack(target)
        if (acts[target].disguise) button.disguise = ""
    }

    // Plays an act. `place`: {panel: {x, y, width}, window: {x, y}, hit} in px of
    // the bar's screen. False: it cannot be, open or close without it.
    function play(target, place, homeward) {
        var act = acts[target]
        if (scene && scene.target === target) {  // changed its mind halfway
            home = homeward
            if (!armed) run()
            return true
        }
        if (!act || !Theme.animations || Theme.animMs <= 0) return false
        var from = act.alone ? {x: place.hit.x, y: place.hit.y, width: 1, height: 1} : spot(actorOf(target))
        if (!from) return false
        cut()
        var button = actors[actorOf(target)]
        home = homeward
        clock = homeward ? Math.max(act.cue, act.lead + act.ms) : 0
        picture = out[target] ? out[target].url : ""
        ready = homeward || !!act.whole
        framed = homeward || !!act.alone
        scene = {target: target, act: act, from: from, panel: place.panel, window: place.window, hit: place.hit,
                 ink: String(button ? button.ink : Theme.c("accent")), mood: button && button.mood || ""}
        armed = true
        if (act.out && !picture && !borrow(target, function(url) {
                if (!root.scene || root.scene.target !== target) { root.giveBack(target); return }
                root.picture = url
                root.start()
            })) { scene = null; armed = false; return false }
        patience.restart()
        start()
        return true
    }
    // The icon leaves as soon as its own surface is on screen and it has its
    // picture; at the point where the window begins it waits for it if it must.
    property bool armed: false
    property bool framed: false     // the bar's side is on screen
    property bool ready: false      // the window's side is on screen
    function shown() { framed = true; start() }
    function windowShown() {
        if (!scene || ready) return
        ready = true
        if (!armed && !home) run()
    }
    function start(late) {
        if (!armed || !late && (!framed || scene.act.out && !picture)) return
        armed = false
        patience.stop()
        if (scene.act.out) leave(scene.target)
        if (scene.act.disguise) actors[actorOf(scene.target)].disguise = scene.act.disguise
        run()
    }
    function run() {
        patience.stop()
        goal = home ? 0 : ready ? length : Math.max(clock, scene.act.lead)
        motion.start()
    }
    function arrived() {
        motion.stop()
        if (scene && !home && !ready) patience.restart()
        else cut()
    }
    function cut() {
        if (!scene) return
        motion.stop(); patience.stop()
        armed = false
        var target = scene.target
        scene = null
        over(target, home)
    }
    property Timer patience: Timer { interval: 160; onTriggered: root.armed ? root.start(true) : root.windowShown() }
    // Not by the time that has gone by: the first time a window is made Qt stops
    // for a moment, and that would eat the very part that is worth seeing.
    property real goal: 0
    property FrameAnimation motion: FrameAnimation {
        running: false
        onTriggered: {
            // Leaving is quicker than arriving.
            var step = Math.min(34, frameTime * 1000) * 1000 / Math.max(1, Theme.duration(1000)) * (root.home ? 1.55 : 1)
            root.clock = root.clock < root.goal ? Math.min(root.goal, root.clock + step) : Math.max(root.goal, root.clock - step)
            if (root.clock === root.goal) root.arrived()
        }
    }
}
