import QtQuick
import stage 1.0

// Tasks: the note falls and unfolds into an empty sheet, and then the window
// is put together piece by piece, like the bar when it starts.
Act {
    id: act
    readonly property real sheet: Stage.soft(Stage.part(t, 0, 0.42))
    property var parts: []
    // Once, when there is something to see: by then the layout is done.
    onTChanged: gather()
    onPiecesChanged: gather()
    function gather() { if (pieces && t > 0 && !parts.length) parts = list() }
    function list() {
        var all = []
        // The pieces of its rows one by one; the rest, whole.
        for (var row of pieces.children) {
            if (!row.visible || row.height <= 0) continue
            var inner = String(row).indexOf("RowLayout") >= 0 ? Array.from(row.children).filter(c => c.visible && c.width > 0) : [row]
            all = all.concat(inner)
        }
        return all
    }
    mask: Component {
        Item {
            Rectangle {
                readonly property real side: act.iw * 1.8
                x: Stage.mix(act.hx - act.px - side / 2, 0, act.sheet); y: Stage.mix(act.hy - act.py - side / 2, 0, act.sheet)
                width: Stage.mix(side, parent.width, act.sheet); height: Stage.mix(side, parent.height, act.sheet)
                radius: Stage.mix(4, 16, act.sheet)
                opacity: act.t > 0 ? 1 : 0
            }
        }
    }
    Actor {
        cx: Stage.mix(act.ix, act.hx, act.cue); cy: Stage.mix(act.iy, act.hy, act.cue * act.cue)
        scale: 1 + 0.8 * act.cue + 2.5 * act.sheet
        opacity: 1 - Stage.part(act.t, 0, 0.3)
    }
    Instantiator {
        model: act.parts
        delegate: QtObject {
            id: piece
            required property var modelData
            required property int index
            readonly property real begin: 0.2 + 0.45 * index / Math.max(1, act.parts.length - 1)
            readonly property real own: Stage.part(act.t, begin, begin + 0.35)
            readonly property real away: 1 - Stage.soft(own)
            readonly property int style: index % 4
            property Translate move: Translate {
                x: piece.style === 0 ? -act.pw * piece.away : piece.style === 2 ? act.pw * piece.away : 0
                y: piece.style === 1 ? -90 * piece.away : piece.style === 3 ? 90 * piece.away : 0
            }
            property Scale size: Scale {
                origin.x: piece.modelData.width / 2; origin.y: piece.modelData.height / 2
                xScale: piece.own <= 0 ? 0 : piece.style % 2 ? Stage.spring(piece.own) : 1; yScale: xScale
            }
            property Rotation turn: Rotation {
                origin.x: piece.modelData.width / 2; origin.y: piece.modelData.height / 2
                angle: (piece.style === 0 ? -14 : piece.style === 2 ? 14 : 0) * piece.away
            }
            Component.onCompleted: modelData.transform = [size, turn, move]
            Component.onDestruction: if (modelData) modelData.transform = []
        }
    }
}
