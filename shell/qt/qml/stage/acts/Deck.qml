import QtQuick
import theme 1.0
import stage 1.0

// The sound of a workspace: its windows come out of it like a hand of cards,
// each with its app and its meter going, and fall into the panel.
Act {
    id: act
    readonly property var windows: {
        var all = JSON.parse(scene.mood || "[]").slice(0, 5)
        return all.length ? all : [""]
    }
    Repeater {
        model: act.windows
        Rectangle {
            id: sheet
            required property string modelData
            required property int index
            readonly property real own: Stage.spring(Stage.part(act.t, 0.05 * index, 0.38 + 0.05 * index))
            readonly property real fall: Stage.part(act.t, 0.5 + 0.04 * index, 0.95)
            readonly property real angle: (index - (act.windows.length - 1) / 2) * 30 * own * Math.PI / 180
            readonly property real reach: 84 * own + 6 * Math.sin(act.t * 26 + index * 2)
            width: 58; height: 44; radius: 6
            x: act.ix - Math.sin(angle) * reach - width / 2
            y: act.iy + Math.cos(angle) * reach + 80 * fall * fall - height / 2
            rotation: angle * 180 / Math.PI
            scale: Math.min(1, 0.25 + 0.75 * own) * (1 - 0.3 * fall)
            opacity: act.t > 0.05 * index ? 1 - Stage.part(fall, 0.35, 1) : 0
            color: Qt.alpha(Theme.c("surface_alt"), 1); border.width: 1.5; border.color: act.ink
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
