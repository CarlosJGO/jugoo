import QtQuick
import stage 1.0

// Emoji: a face holds its breath, swells and bursts, and the window is what it
// had inside. Backwards it swallows it all.
Act {
    id: act
    readonly property real mx: px + pw / 2
    readonly property real my: py + ph / 2
    readonly property real far: Math.hypot(pw, ph) / 2 + 6
    readonly property real blow: Stage.soft(t)
    readonly property var faces: ["😂", "😍", "😎", "🥳", "🤩", "😜", "🐱", "🔥", "🎉", "💖", "🚀", "⭐", "👻", "🍕", "🌈", "👍", "🤖", "🦄"]
    mask: Component {
        Item { Rectangle { x: act.pw / 2 - width / 2; y: act.ph / 2 - height / 2; width: 2 * act.far * act.blow; height: width; radius: width / 2 } }
    }
    Repeater {
        model: act.faces
        Text {
            required property string modelData
            required property int index
            readonly property real angle: index * 2.399
            readonly property real reach: act.far * (0.45 + 0.5 * ((index * 7) % 18) / 18)
            x: act.mx + Math.cos(angle) * reach * act.blow - width / 2
            y: act.my + Math.sin(angle) * reach * act.blow + 90 * act.t * act.t - height / 2
            text: modelData; font.pixelSize: 26 + index % 3 * 7
            rotation: (index % 2 ? 260 : -260) * act.t
            opacity: act.t > 0 ? 1 - Stage.part(act.t, 0.6, 1) : 0
        }
    }
    Text {
        x: act.mx - width / 2; y: act.my - height / 2
        text: act.home ? "😋" : act.cue < 0.45 ? "🙂" : act.cue < 0.8 ? "😗" : "😆"
        font.pixelSize: 84
        scale: 0.35 + 0.65 * Stage.spring(Stage.part(act.cue, 0, 0.6)) + 0.3 * Stage.part(act.cue, 0.6, 1) + 1.4 * act.t
        rotation: 7 * Math.sin(act.cue * 26) * act.cue
        opacity: act.cue > 0 ? 1 - Stage.part(act.t, 0, 0.3) : 0
    }
}
