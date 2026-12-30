import QtQuick
import theme 1.0

// The cat's walks along the bar. It takes the same width wherever it sits: its
// place closes behind it and the next one opens as it arrives, so it always
// fits. This picks when and where; the host makes it walk and says for how
// long (`walk`), and only then does it move.
Item {
    id: root
    property Item cat
    // {name: x of the cat there}. They move with the bar, so they are followed.
    property var spots: ({})
    property int walk: 0        // ms of the walk under way, 0 when there is none
    // ms it takes to change shape, at each end. Asked for when the walk
    // starts: a binding could still hold the value of the message before.
    property var pose: () => 0
    // Between walks it waits a random time from `minutes` to `minutesMax`.
    property int minutes: 0     // 0 = never
    property int minutesMax: 0
    property int wait: 60000    // ms, drawn again for every walk
    property bool free: true    // nothing against leaving now
    signal asked(int distance)

    property string place: "home"
    property string room: "home"    // whose place is open
    property string target: ""
    property bool moving: false
    property bool called: false     // the last walk was asked for by hand
    property bool leftward: false
    property real from: 0
    property real progress: 0
    readonly property bool walking: walk > 0
    readonly property real berth: cat && cat.width > 0 ? cat.width + 8 : 0
    readonly property real homeRoom: opening.home
    readonly property real beforeRoom: opening.before
    readonly property real afterRoom: opening.after
    readonly property real statusRoom: opening.status
    // Where the cat is. The item itself only jumps from place to place: moving
    // anything of the bar would paint the whole bar at every step.
    readonly property real at: moving ? from + (spots[target] - from) * progress : spots[place]
    x: moving ? from : spots[place]

    QtObject {
        id: opening
        property real home: root.room === "home" ? root.berth : 0
        property real before: root.room === "before" ? root.berth : 0
        property real after: root.room === "after" ? root.berth : 0
        property real status: root.room === "status" ? root.berth : 0
        Behavior on home { enabled: root.moving && Theme.animations; Slide {} }
        Behavior on before { enabled: root.moving && Theme.animations; Slide {} }
        Behavior on after { enabled: root.moving && Theme.animations; Slide {} }
        Behavior on status { enabled: root.moving && Theme.animations; Slide {} }
    }
    component Slide: NumberAnimation { duration: 500; easing.type: Easing.InOutCubic }

    function rest() {
        wait = Math.round((minutes + Math.random() * Math.max(0, minutesMax - minutes)) * 60000)
        if (minutes > 0) every.restart()
    }
    // By hand: at any moment, even with the walks turned off.
    function call() {
        if (walking || moving) return
        called = true
        ask()
    }
    function ask() {
        if (walking || moving) return
        again.restart()     // busy, or the host says no: soon after
        if (!free) return
        var others = Object.keys(spots).filter(function(name) { return name !== place })
        target = others[Math.floor(Math.random() * others.length)]
        asked(Math.max(1, Math.round(Math.abs(spots[target] - at))))
    }
    function go(name, ms, still) {
        from = at
        target = name
        progress = 0
        leftward = spots[name] < from
        moving = true
        // The first third of changing back still looks like walking: it arrives
        // with it, or it would seem to walk without moving.
        var gliding = still / 3
        travel.duration = Math.max(1, ms - 2 * still + gliding)
        before.duration = still
        after.duration = still - gliding
        trip.restart()
    }
    function settle() {
        room = target       // still moving: it opens smoothly
        place = target
        moving = false
        if (!called) stay()
    }
    // Walks turned off: back to its usual place.
    function stay() { if (minutes === 0 && !moving && !walking && place !== "home" && berth > 0) go("home", 500, 0) }
    onMinutesChanged: { called = false; rest(); stay() }
    onMinutesMaxChanged: rest()
    onWalkChanged: {
        if (walk > 0) {
            again.stop()
            rest()              // the wait counts from here
            if (target === "" || target === place) return   // the bar was restarted halfway
            go(target, walk - 20, pose())
        } else if (trip.running && progress < 0.95) {
            // Cut short (it says goodbye): to the nearest place.
            var names = Object.keys(spots)
            names.sort(function(a, b) { return Math.abs(spots[a] - at) - Math.abs(spots[b] - at) })
            go(names[0], 300, 0)
        }
    }
    onBerthChanged: if (berth === 0) { trip.stop(); moving = false; place = room = "home" }
    SequentialAnimation {
        id: trip
        PauseAnimation { id: before }
        ScriptAction { script: root.room = "" }
        NumberAnimation { id: travel; target: root; property: "progress"; from: 0; to: 1 }
        PauseAnimation { id: after }
        onFinished: root.settle()
    }
    // The blocks step aside as it arrives, not when it leaves.
    onProgressChanged: if (moving && progress > 0 && room !== target && (1 - progress) * travel.duration < 700) room = target
    Timer { id: every; interval: root.wait; repeat: true; running: root.minutes > 0; onTriggered: { root.rest(); root.called = false; root.ask() } }
    Timer { id: again; interval: 15000; onTriggered: if (root.minutes > 0) root.ask() }
}
