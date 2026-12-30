import QtQuick
import theme 1.0
import stage 1.0

// The sound of a workspace: its windows come out of it like a hand of cards,
// each with its app and its meter going, and are dealt: each one grows until it
// is its strip of the panel. Backwards, the hand is gathered.
Act {
    id: act
    readonly property var windows: {
        var all = JSON.parse(scene.mood || "[]").slice(0, 5)
        return all.length ? all : [""]
    }
    // Card i in px of the bar's screen: center, size, turn, and how much it is panel already.
    function card(i) {
        var n = windows.length
        var own = Stage.spring(Stage.part(t, 0.04 * i, 0.3 + 0.04 * i))
        var dealt = Stage.wave(Stage.part(t, 0.3 + 0.05 * i, 0.75 + 0.05 * i))
        var angle = (i - (n - 1) / 2) * 30 * own * Math.PI / 180
        var reach = 14 * cue + 74 * own + 5 * Math.sin(t * 26 + i * 2)
        var size = 0.3 * Stage.soft(cue) + 0.7 * own
        return {x: Stage.mix(ix - Math.sin(angle) * reach, px + pw / 2, dealt),
                y: Stage.mix(iy + Math.cos(angle) * reach, py + ph * (i + 0.5) / n, dealt),
                width: Stage.mix(58 * size, pw + 4, dealt), height: Stage.mix(44 * size, ph / n + 4, dealt),
                turn: (1 - dealt) * angle * 180 / Math.PI, size: size, dealt: dealt}
    }
    mask: Component {
        Item {
            Repeater {
                model: act.windows.length
                Rectangle {
                    required property int index
                    readonly property var at: act.card(index)
                    x: at.x - act.px - width / 2; y: at.y - act.py - height / 2
                    width: at.width; height: at.height; rotation: at.turn; radius: 6
                    opacity: at.dealt > 0 ? 1 : 0
                }
            }
        }
    }
    Repeater {
        model: act.windows
        Rectangle {
            id: sheet
            required property string modelData
            required property int index
            readonly property var at: act.card(index)
            x: at.x - width / 2; y: at.y - height / 2
            width: at.width; height: at.height; rotation: at.turn; radius: 6
            opacity: act.cue > 0 ? 1 - Stage.part(at.dealt, 0.35, 0.95) : 0
            color: Qt.alpha(Theme.c("surface_alt"), 1); border.width: 1.5; border.color: act.ink
            Item {      // its picture keeps its size while it grows
                anchors.centerIn: parent
                width: 58; height: 44; scale: Math.max(0.01, sheet.at.size)
                Rectangle { width: parent.width; height: 9; radius: 5; color: act.ink }
                Repeater { model: 3; Rectangle { required property int index; x: 5 + index * 6; y: 3; width: 3.5; height: 3.5; radius: 2; color: Theme.c("background") } }
                Image {
                    x: 8; y: 16; width: 21; height: 21; sourceSize: Qt.size(42, 42)
                    source: !sheet.modelData ? "" : sheet.modelData.indexOf("/") === 0 ? "file://" + sheet.modelData : "image://themeIcon/" + encodeURIComponent(sheet.modelData)
                }
                Repeater {      // its meter
                    model: 4
                    Rectangle {
                        required property int index
                        readonly property real high: 4 + 15 * Math.abs(Math.sin(act.t * 17 + index * 1.9 + sheet.index))
                        x: 34 + index * 5; y: 37 - high; width: 3; height: high; radius: 1.5; color: Theme.c("accent")
                    }
                }
            }
        }
    }
}
