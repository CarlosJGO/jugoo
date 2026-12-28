import QtQuick
import theme 1.0

// Three cats adrift behind the suns, never two of the same. One that leaves the
// screen is another when it comes back in.
Item {
    id: cats
    property var all: []
    property real bang: 1               // they are thrown with the suns
    property bool awake: false
    property bool music: false
    property var levels: []             // bar.spectrum
    property var beat: []
    property int joined: 0              // they start one after another: loading a dance takes a while
    onMusicChanged: joined = 0
    Timer { interval: 110; repeat: true; running: cats.music && cats.joined < cats.count; onTriggered: cats.joined++ }
    readonly property int count: Math.min(3, all.length)

    function start(list) {
        all = list || []
        var deck = all.slice(), places = [0, 1, 2]
        shuffle(deck); shuffle(places)
        for (var i = 0; i < slots.count; i++) {
            var cat = slots.itemAt(i), way = Math.random() * 2 * Math.PI
            dress(cat, deck[i])
            // One in each third of the screen, wherever it goes.
            cat.toX = width * (places[i] + 0.25 + Math.random() * 0.5) / count
            cat.toY = height * (0.2 + Math.random() * 0.6)
            cat.dirX = Math.cos(way); cat.dirY = Math.sin(way) * 0.6
            cat.rush = 0
        }
    }
    function clear() { all = [] }
    function shuffle(list) {
        for (var i = list.length - 1; i > 0; i--) {
            var j = Math.floor(Math.random() * (i + 1)), kept = list[i]
            list[i] = list[j]; list[j] = kept
        }
    }
    function dress(cat, who) {
        cat.near = 0.8 + Math.random() * 0.4
        cat.pace = 16 + Math.random() * 14
        cat.phase = Math.random() * 2 * Math.PI
        // Two gases that can be told apart.
        var inks = [Theme.c("primary"), Theme.c("accent"), "#7a5cff", "#ff5fa8", "#35c9e8", "#ff9a4d"]
        shuffle(inks)
        cat.ink = inks.pop()
        cat.ember = inks.find(function(ink) {
            var apart = Math.abs(Qt.color(ink).hslHue - cat.ink.hslHue)
            return Math.min(apart, 1 - apart) > 0.12
        }) || inks[0]
        cat.who = who
    }
    // Another one, from any edge and towards the middle.
    function replace(cat) {
        var used = {}
        for (var i = 0; i < slots.count; i++) used[slots.itemAt(i).named] = true
        var free = all.filter(function(who) { return !used[who.layers] })
        if (free.length) dress(cat, free[Math.floor(Math.random() * free.length)])
        var edge = Math.floor(Math.random() * 4), along = 0.15 + Math.random() * 0.7
        cat.toX = edge === 0 ? -cat.beyond : edge === 1 ? width + cat.beyond : width * along
        cat.toY = edge === 2 ? -cat.beyond : edge === 3 ? height + cat.beyond : height * along
        var x = width * (0.3 + Math.random() * 0.4) - cat.toX, y = height * (0.3 + Math.random() * 0.4) - cat.toY
        var far = Math.hypot(x, y)
        cat.dirX = x / far; cat.dirY = y / far
        cat.rush = 1            // it comes in fast, not to be missed, and then drifts
    }
    function step(passed) {
        for (var i = 0; i < slots.count; i++) {
            var cat = slots.itemAt(i)
            cat.time += passed
            if (!cat.ready) continue
            var speed = cat.pace * cat.near * (1 + 11 * cat.rush)
            cat.rush *= Math.exp(-passed / 0.75)
            cat.toX += cat.dirX * speed * passed
            cat.toY += cat.dirY * speed * passed
            cat.sway = cat.dirX * Math.min(2.2, speed / 60)
            if (cat.toX < -cat.beyond && cat.dirX < 0 || cat.toX > width + cat.beyond && cat.dirX > 0
                    || cat.toY < -cat.beyond && cat.dirY < 0 || cat.toY > height + cat.beyond && cat.dirY > 0)
                replace(cat)
        }
    }

    Repeater {
        id: slots
        model: cats.count
        DriftingCat {
            required property int index
            property real toX: 0
            property real toY: 0
            property real dirX: 0
            property real dirY: 0
            property real pace: 20
            property real near: 1       // the far ones are smaller and slower
            property real rush: 0
            readonly property real beyond: size * near * 0.95
            objectName: "orbit-cat-" + index
            awake: cats.awake
            music: cats.music && index < cats.joined
            levels: cats.levels
            beat: cats.beat
            // The same for all: another size would be to load the cat again.
            size: Math.round(Math.min(cats.width, cats.height) * 0.17)
            z: near
            x: cats.width / 2 + (toX - cats.width / 2) * cats.bang
            y: cats.height / 2 + (toY - cats.height / 2) * cats.bang + Math.sin(time * 0.8 + phase) * size * near * 0.06
            scale: near * (0.1 + 0.9 * cats.bang)
        }
    }
}
