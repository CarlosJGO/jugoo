import QtQuick
import theme 1.0

// The bar puts itself together when it starts: it falls empty from above and
// then its blocks arrive, each in its own way. BarWindow loads this only while
// it lasts.
Item {
    id: root
    property var pieces: []         // [{item, style, wait}], in order of arrival
    property real barHeight: 0      // known before the window gets its size
    property real lift: barHeight      // how far above its place the bar is
    property int pending: pieces.length
    signal arriving(Item item)
    signal finished()

    anchors.fill: parent

    SequentialAnimation {
        running: true
        // The first frame is the expensive one: let it pass out of sight.
        PauseAnimation { duration: 150 }
        NumberAnimation { target: root; property: "lift"; to: 0; duration: Theme.duration(620); easing.type: Easing.OutBounce }
    }
    // The last block lands hard and the bar feels it.
    SequentialAnimation {
        id: thud
        NumberAnimation { target: root; property: "lift"; to: 4; duration: Theme.duration(60); easing.type: Easing.OutQuad }
        NumberAnimation { target: root; property: "lift"; to: 0; duration: Theme.duration(260); easing.type: Easing.OutBounce }
        ScriptAction { script: root.finished() }
    }
    Repeater {
        model: root.pieces
        Arrival {
            required property var modelData
            required property int index
            target: modelData.item
            style: modelData.style
            delay: 640 + index * 170 + (modelData.wait || 0)
            barWidth: root.width; barHeight: root.barHeight
            onArriving: root.arriving(target)
            onArrived: if (--root.pending === 0) thud.start()
        }
    }
}
