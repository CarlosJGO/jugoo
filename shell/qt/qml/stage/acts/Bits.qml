import QtQuick
import theme 1.0
import stage 1.0

// Memory: what it keeps pours out, bit by bit, and the bits pile up in columns
// until they are the window. Backwards they are read back into it.
Act {
    id: act
    readonly property int columns: 12
    readonly property int blocks: 9
    // How full a column is, in whole blocks.
    function level(column) {
        var begin = ((column * 7) % columns) / columns * 0.4
        return Math.ceil(Stage.part(t, 0.08 + begin, 0.58 + begin) * blocks) / blocks
    }
    mask: Component {
        Item {
            Repeater {
                model: act.columns
                Rectangle {
                    required property int index
                    x: Math.floor(act.pw * index / act.columns); width: Math.ceil(act.pw / act.columns) + 1
                    height: act.ph * act.level(index); y: act.ph - height
                }
            }
        }
    }
    Repeater {      // the block that has just landed
        model: act.columns
        Rectangle {
            required property int index
            readonly property real full: act.level(index)
            x: act.px + act.pw * index / act.columns; width: act.pw / act.columns - 1
            y: act.py + act.ph * (1 - full); height: act.ph / act.blocks
            color: index % 4 ? act.ink : Theme.c("accent")
            opacity: full > 0 && full < 1 ? 0.45 : 0
        }
    }
    Repeater {
        model: 30
        Text {
            required property int index
            readonly property int column: (index * 5) % act.columns
            readonly property real begin: ((index * 41) % 100) / 100 * 0.55
            readonly property real own: Stage.part(act.cue * 0.1 + act.t * 0.9, begin, begin + 0.4)
            x: Stage.mix(act.ix, act.px + act.pw * (column + 0.5) / act.columns, Stage.soft(own)) - 4
            y: Stage.mix(act.iy, act.py + act.ph * (1 - act.level(column)), own * own) - 8
            text: (index * 7) % 3 ? "1" : "0"
            color: index % 4 ? act.ink : Theme.c("accent")
            font.pixelSize: 13; font.weight: Font.Bold; font.family: "monospace"
            opacity: own > 0 && own < 1 ? 1 : 0
        }
    }
}
