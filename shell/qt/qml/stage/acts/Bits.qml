import QtQuick
import theme 1.0
import stage 1.0

// Memory: what it keeps pours out, bit by bit.
Act {
    id: act
    Repeater {
        model: 26
        Text {
            required property int index
            readonly property real begin: ((index * 41) % 100) / 100 * 0.5
            readonly property real own: Stage.part(act.t, begin, begin + 0.5)
            x: act.ix + ((index % 9) - 4) * 13 * (0.6 + 0.8 * own) - 4
            y: act.iy + 150 * own * own
            text: (index * 7) % 3 ? "1" : "0"
            color: index % 4 ? act.ink : Theme.c("accent")
            font.pixelSize: 13; font.weight: Font.Bold; font.family: "monospace"
            opacity: own > 0 ? 1 - own : 0
        }
    }
}
