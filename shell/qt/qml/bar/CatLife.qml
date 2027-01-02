import QtQuick
import theme 1.0
import "catlife.js" as Life

// What keeps a resting cat alive between one trick and the next: it breathes, blinks, looks
// around and moves what is its own (a tail, the embers of its eyes), each thing at its own
// pace, so it never repeats itself. Who moves what is in catlife.js; here, a single picture
// of the cat (`target`) that life.frag bends, 30 times a second and only while it rests.
Item {
    id: root
    property Item target
    property url cat                // its frame on screen: <cat>/<state>/<frame>
    property bool wanted: false
    property real drawnSize: 51
    property real weight: 0         // 0: as it is drawn. It comes and goes little by little
    property var joints: []
    property var moves: [Life.STILL, Life.STILL, Life.STILL, Life.STILL, Life.STILL, Life.STILL, Life.STILL, Life.STILL]
    property real last: 0
    // Painted by software, or with a Qt that does not read the shader, it stays still.
    readonly property bool able: GraphicsInfo.api !== GraphicsInfo.Unknown && GraphicsInfo.api !== GraphicsInfo.Software && bent.status !== ShaderEffect.Error
    readonly property bool moving: able && visible && (wanted || weight > 0)
    readonly property string who: Life.nameOf(String(cat))
    onWhoChanged: joints = Life.wake(who)
    Component.onCompleted: joints = Life.wake(who)
    onMovingChanged: last = Date.now()

    function step(nowMs) {
        var ms = Math.max(0, Math.min(100, nowMs - last))
        last = nowMs
        weight = Math.max(0, Math.min(1, weight + (wanted ? ms / 700 : -ms / 220)))
        place(function(motion) { return Life.value(motion, nowMs) })
    }
    function place(value) { moves = Life.pose(joints, value, weight * weight * (3 - 2 * weight)) }

    Timer { interval: 33; repeat: true; running: root.moving; onTriggered: root.step(Date.now()) }
    ShaderEffectSource {
        id: picture
        sourceItem: root.moving ? root.target : null
        hideSource: root.moving
        // Three times, not two: the middle of each pixel is then a point of the copy, and what
        // does not move looks exactly as without it.
        textureSize: Qt.size(Math.ceil(root.width) * 3, Math.ceil(root.height) * 3)
        visible: false
    }
    ShaderEffect {
        id: bent
        anchors.fill: parent
        visible: root.moving
        property variant source: picture
        property size size: Qt.size(width, height)
        property real unit: root.drawnSize / 360
        property point origin: Qt.point((width - root.drawnSize) / 2, height - 207 * unit)
        property matrix4x4 j0: root.moves[0]
        property matrix4x4 j1: root.moves[1]
        property matrix4x4 j2: root.moves[2]
        property matrix4x4 j3: root.moves[3]
        property matrix4x4 j4: root.moves[4]
        property matrix4x4 j5: root.moves[5]
        property matrix4x4 j6: root.moves[6]
        property matrix4x4 j7: root.moves[7]
        fragmentShader: "life.frag.qsb"
    }
}
