import QtQuick
import theme 1.0
import "../bar"

// One of the cats of the background: it types by itself, and the nebula it comes
// out of twists where the edge of the bar used to be. Of no size: its point is
// the middle of the cat. DriftingCats moves it.
Item {
    id: cat
    property var who: ({})              // {layers, lean, reach}
    property real size: 110
    property real time: 0
    property real phase: 0
    property real sway: 0               // sideways speed: the tail stays behind
    property color ink: "#8a6cff"
    property color ember: "#ff6fae"
    property bool awake: false
    readonly property bool ready: paws.loaded
    readonly property real floor: size * 0.27
    readonly property string named: String(who.layers || "")
    rotation: Math.sin(time * 0.55 + phase) * 8 + sway * 5

    opacity: ready ? 1 : 0
    Behavior on opacity { NumberAnimation { duration: Theme.duration(260) } }

    component Gas: Image {
        property real across: 1         // in widths of the cat
        property real spin: 0
        property real flat: 1           // seen from the side
        width: cat.size * across; height: width
        sourceSize.width: 128; sourceSize.height: 128
        transform: [
            Rotation { origin.x: width / 2; origin.y: height / 2; angle: spin },
            Scale { origin.x: width / 2; origin.y: height / 2; yScale: flat }
        ]
    }
    function gas(color) { return "image://astro/nebula?ink=" + encodeURIComponent(color) }

    Gas {       // the light it gives, behind the cat
        across: 1.5; flat: 0.55
        x: -width / 2; y: cat.floor - height / 2
        source: cat.gas(cat.ink)
        spin: cat.time * 16
        opacity: 0.55
    }
    CatPaws {
        id: paws
        width: cat.size; height: cat.size
        x: -width / 2; y: cat.floor - height
        drawnSize: cat.size
        imageSize: Math.round(cat.size * 2)
        asynchronous: true
        folder: cat.named
        maxLean: cat.who.lean || 0
        reach: cat.who.reach || 0
        typing: cat.awake
    }
    Repeater {  // the tail: every puff follows the one above, late
        model: 5
        Gas {
            required property int index
            readonly property int row: 5 - index        // the lowest one is painted first
            across: 0.78 - row * 0.115
            x: -width / 2 + cat.size * (Math.sin(cat.time * 1.9 + cat.phase - row * 0.85) * 0.045 * row
                                        - cat.sway * 0.03 * row * row)
            y: cat.floor + cat.size * (0.07 + 0.1 * row) - height / 2
            source: cat.gas(row % 2 ? cat.ember : cat.ink)
            spin: (row % 2 ? -1 : 1) * cat.time * (38 + row * 9) + row * 67
            opacity: 0.95 - row * 0.1
        }
    }
    Gas {       // thick, for the arms: they end a little below the edge
        across: 1.3; flat: 0.3
        x: -width / 2; y: cat.floor + cat.size * 0.13 - height / 2
        source: cat.gas(cat.ink)
        spin: -cat.time * 30
    }
    Repeater {  // and the whirl that hides where the cat ends
        model: 5
        Gas {
            required property int index
            readonly property real turn: cat.time * 0.9 + cat.phase + index * 2 * Math.PI / 5
            across: 0.56; flat: 0.62
            x: -width / 2 + Math.cos(turn) * cat.size * 0.33
            y: cat.floor + cat.size * (0.115 + 0.03 * Math.sin(turn)) - height / 2
            source: cat.gas(index % 2 ? cat.ember : cat.ink)
            spin: (index % 2 ? -1 : 1) * cat.time * 46 + index * 71
        }
    }

    // Nobody touches the keyboard: they type in bursts, each at its own pace.
    Timer {
        property int left: 0            // keys of this burst
        property int hand: 0
        property int pace: 170
        running: cat.awake && cat.ready
        interval: 200
        repeat: true
        onTriggered: {
            if (left-- <= 0) {
                left = 8 + Math.floor(Math.random() * 18)
                pace = 105 + Math.random() * 150
            }
            // Almost always the other paw.
            if (Math.random() < 0.86) hand = 1 - hand
            paws.hear([false, false], hand, Date.now())
            interval = left ? pace * (0.8 + Math.random() * 0.4) : 420
        }
    }
}
