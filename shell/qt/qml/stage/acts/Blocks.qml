import QtQuick
import theme 1.0
import stage 1.0

// Games: the panel is put together by falling blocks, from the floor up.
// Backwards they fly away again.
Act {
    id: act
    readonly property int columns: 6
    readonly property real side: pw / columns
    readonly property int rows: side > 20 ? Math.ceil(ph / side) : 0   // it has no size yet
    readonly property var inks: [Theme.c("accent"), Theme.c("info"), Theme.c("success"), Theme.c("warning"), Theme.c("error")]
    // Four of the same color fall together, like a piece: which one is each cell of?
    function piece(column, row) { return Math.floor(row / 2) * 3 + Math.floor((column + Math.floor(row / 2) % 2) / 2) }
    function fallen(column, row) {
        var floor = Math.floor((rows - 1 - row) / 2) / Math.max(1, Math.ceil(rows / 2) - 1)
        var begin = 0.52 * floor + 0.1 * (piece(column, row) * 5 % 4) / 3
        return Stage.part(t, begin, begin + 0.36)
    }
    function drop(column, row) {
        var own = fallen(column, row)
        return row * side - (ph + side) * (1 - own * own)
    }
    mask: Component {
        Item {
            Repeater {
                model: act.columns * act.rows
                Rectangle {
                    required property int index
                    x: index % act.columns * act.side; y: act.drop(index % act.columns, Math.floor(index / act.columns))
                    width: act.side + 0.5; height: width
                }
            }
        }
    }
    Repeater {
        model: act.columns * act.rows
        Rectangle {
            required property int index
            readonly property int column: index % act.columns
            readonly property int row: Math.floor(index / act.columns)
            readonly property real own: act.fallen(column, row)
            readonly property color tone: act.inks[act.piece(column, row) % 5]
            x: act.px + column * act.side; y: act.py + act.drop(column, row)
            width: act.side; height: width; radius: 5
            visible: act.t > 0 && act.t < 1 && y + height > act.py
            color: Qt.alpha(tone, 0.55); border.width: 3; border.color: tone
            // Each one goes out once it is in its place.
            opacity: 1 - Stage.part(act.t, 0.1 + 0.52 * (1 - row / act.rows) + 0.28, 1)
            Rectangle { x: 7; y: 7; width: parent.width - 14; height: 5; radius: 2; color: Qt.alpha("white", 0.4) }
        }
    }
}
