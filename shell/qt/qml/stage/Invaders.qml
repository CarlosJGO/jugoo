import QtQuick
import theme 1.0
import stage 1.0

// The gaming workspace: a herd of invaders (with cat ears) runs over the screen
// and drags the dark behind it; there the game appears, block by block. To leave,
// a ship shoots the formation, and what blows up lets the desktop be seen.
// Hyprland changes underneath when it is all dark: `dark()` tells it.
Solo {
    id: root
    signal dark()
    property bool out: false            // it is the way out what is being played
    property bool told: false
    ms: 360; msOut: 400
    readonly property real full: 0.64   // the herd has gone by
    readonly property real shut: 0.2    // on the way out, the blocks have closed
    readonly property color night: "#050508"
    readonly property var inks: [String(Theme.c("accent")), String(Theme.c("info")), String(Theme.c("success"))]

    function change(open) {
        if (open) {
            if (busy && out) busy = false
            out = false
        } else if (!(busy && !out && t < full)) {   // before that, the herd turns back
            busy = false
            out = true
        }
        if (!busy) told = false
        open ? arrive() : leave()
    }
    readonly property bool shaded: busy && (out ? u >= shut : t >= full)
    onShadedChanged: if (shaded && !told) { told = true; dark() }
    onArrived: if (!told) dark()
    onGone: if (!told) dark()

    // ---- The invaders: three kinds, two steps.
    readonly property var kinds: [
        [["#.........#", "##.......##", "###########", "##..###..##", "###########", "####.#.####", ".#########.", "..#.#.#.#..", ".#.#...#.#."],
         ["#.........#", "##.......##", "###########", "##..###..##", "###########", "####.#.####", ".#########.", "..#.#.#.#..", "#..#...#..#"]],
        [["..#.....#..", "..##...##..", "..#######..", ".##.###.##.", "###########", "#.###.###.#", "#.#######.#", "...#...#...", "..##...##.."],
         ["..#.....#..", "#.##...##.#", "#.#######.#", "###.###.###", "###########", "..###.###..", "..#######..", "..#.....#..", ".##.....##."]],
        [[".#.......#.", ".##.....##.", ".#########.", "###########", "#...###...#", "###########", "..###.###..", ".##.###.##.", "##.......##"],
         [".#.......#.", ".##.....##.", ".#########.", "###########", "#...###...#", "###########", "...##.##...", "..#.###.#..", "...#...#..."]]
    ]
    readonly property var cannon: ["...#...#...", "...##.##...", "...#####...", ".#########.", "###########", "###########"]
    function sprite(rows, ink) {
        var d = ""
        for (var y = 0; y < rows.length; ++y)
            for (var x = 0; x < rows[y].length; ++x)
                if (rows[y][x] === "#") d += "M" + x + " " + y + "h1v1h-1z"
        return "data:image/svg+xml;utf8," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="11" height="' + rows.length + '" viewBox="0 0 11 ' + rows.length
               + '" shape-rendering="crispEdges"><path fill="' + ink + '" d="' + d + '"/></svg>')
    }
    readonly property var faces: kinds.map(function(steps, k) { return steps.map(function(rows) { return root.sprite(rows, root.inks[k]) }) })
    readonly property size grain: Qt.size(11 * 12, 9 * 12)
    Repeater {      // always loaded: the herd takes them from memory
        model: 6
        Image { required property int index; visible: false; source: root.faces[index >> 1][index % 2]; sourceSize: root.grain }
    }
    component Invader: Image {
        property int kind: 0
        property int step: 0
        source: root.faces[kind][step % 2]
        sourceSize: root.grain
        smooth: false
        height: width * 9 / 11
    }
    function chance(n) { var v = Math.sin(n * 127.1 + 11.7) * 43758.5453; return v - Math.floor(v) }

    // ---- The way in.
    readonly property int rows: 6
    readonly property int files: 3
    readonly property real cell: height / rows
    readonly property real herd: files * cell * 1.12
    // Where the front of a row is: they run, but by steps, and not all at once.
    function front(row) {
        var x = Math.max(0, t - 0.03 * chance(row)) / (full - 0.06 + 0.02 * chance(row + 9)) * 9    // 9: all dark
        var jump = Math.floor(x) + Stage.wave(x - Math.floor(x))
        return (0.6 * x + 0.4 * jump) / 9 * (width + 0.55 * herd + 0.8 * cell)
    }
    readonly property bool marching: busy && !out && t < full
    Repeater {      // the dark they drag, with its edge in pixels
        model: root.marching ? root.rows * 4 : 0
        Rectangle {
            required property int index
            readonly property int row: index >> 2
            x: 0; y: index * height; height: root.height / (root.rows * 4)
            width: Math.max(0, root.front(row) - root.herd * 0.55 - root.cell * 0.25 * Math.floor(4 * root.chance(index + 40)))
            color: root.night
        }
    }
    Repeater {
        model: root.busy && !root.out ? root.rows * root.files : 0
        Invader {
            required property int index
            readonly property int row: Math.floor(index / root.files)
            readonly property int hop: Math.floor(root.t / root.full * 9 + root.chance(row))
            kind: row % 3; step: hop
            width: root.cell * 0.86
            x: root.front(row) - (index % root.files + 1) * root.cell * 1.12
            visible: x < root.width
            y: (row + 0.12) * root.cell - (hop % 2) * root.cell * 0.09
        }
    }

    // ---- The blocks: they go away one by one, on the way in from where the herd
    // came, on the way out around the explosions.
    readonly property int across: 16
    readonly property int down: 9
    readonly property bool blocks: busy && (out || t >= full)
    Repeater {
        model: root.blocks ? root.across * root.down : 0
        Rectangle {
            required property int index
            readonly property int i: index % root.across
            readonly property int j: Math.floor(index / root.across)
            readonly property real luck: root.chance(index + 100)
            readonly property real far: Math.hypot((i + 0.5) / root.across - 0.5, (j + 0.5) / root.down - 0.42) / 0.75
            readonly property real leaves: root.out ? 0.44 + 0.36 * far + 0.1 * luck : 0.76 + 0.1 * i / root.across + 0.08 * luck
            readonly property real there: root.out ? (root.u >= root.shut * 0.8 * luck ? 1 - Stage.part(root.u, leaves, leaves + 0.1) : 0) : 1 - Stage.part(root.t, leaves, leaves + 0.06)
            readonly property real side: Math.ceil(root.width / root.across) + 1
            width: side * there; height: (Math.ceil(root.height / root.down) + 1) * there
            x: (i + 0.5) * root.width / root.across - width / 2; y: (j + 0.5) * root.height / root.down - height / 2
            visible: there > 0
            color: root.night
        }
    }

    // ---- The way out.
    readonly property bool shooting: busy && out
    readonly property real gun: width * Stage.mix(0.36, 0.64, Stage.part(u, 0.1, 0.62))
    Repeater {
        model: root.shooting ? 15 : 0
        Item {
            id: target
            required property int index
            readonly property int file: index % 5
            readonly property int row: Math.floor(index / 5)
            readonly property real size: root.height * 0.13
            readonly property real hit: 0.3 + 0.055 * file + 0.05 * (2 - row)
            readonly property real burst: Stage.part(root.u, hit, hit + 0.34)
            x: root.width / 2 + (file - 2) * size * 1.3; y: root.height * 0.42 + (row - 1) * size * 1.12
            visible: root.u > root.shut * 0.5
            Invader {
                visible: target.burst === 0
                kind: target.row; step: root.u * 12
                width: target.size; x: -width / 2; y: -height / 2
            }
            Repeater {
                model: 9
                Rectangle {
                    required property int index
                    readonly property real way: 6.283 * (index + root.chance(index + target.index * 9)) / 9
                    readonly property real reach: target.size * (0.35 + 1.1 * root.chance(index * 3 + target.index)) * Stage.soft(target.burst)
                    visible: target.burst > 0 && target.burst < 1
                    width: target.size / 7 * (1 - 0.7 * target.burst); height: width
                    x: Math.cos(way) * reach - width / 2
                    y: Math.sin(way) * reach + target.size * 0.6 * target.burst * target.burst - height / 2
                    color: target.burst < 0.25 ? "white" : root.inks[target.row]
                }
            }
        }
    }
    Repeater {      // the shots, one for each file
        model: root.shooting ? 5 : 0
        Rectangle {
            required property int index
            readonly property real fly: Stage.part(root.u, 0.22 + 0.055 * index, 0.36 + 0.055 * index)
            visible: fly > 0 && fly < 1
            width: Math.max(3, root.height * 0.008); height: root.height * 0.07
            x: root.width / 2 + (index - 2) * root.height * 0.169 - width / 2
            y: Stage.mix(root.height * 0.84, root.height * 0.24, fly)
            color: "white"
        }
    }
    Image {
        visible: root.shooting && root.u > root.shut * 0.5
        source: root.sprite(root.cannon, "#ffffff")
        sourceSize: Qt.size(11 * 12, 6 * 12); smooth: false
        width: root.height * 0.13; height: width * 6 / 11
        x: root.gun - width / 2; y: root.height * 0.88 + root.height * 0.3 * Math.pow(Stage.part(root.u, 0.66, 0.9), 2)
    }
}
