import QtQuick
import theme 1.0
import stage 1.0

// Calendar: the days that go by come off the date, and under them the page of
// the month drops from its rings. Backwards the page is turned up again.
Act {
    id: act
    readonly property real drop: Stage.part(t, 0.1, 0.9)
    growY: drop > 0 ? Stage.spring(drop) : 0
    originX: pw / 2
    Repeater {
        model: 6
        Rectangle {
            required property int index
            readonly property real own: Stage.part(act.t, index * 0.07, 0.6 + index * 0.07)
            readonly property int side: index % 2 ? 1 : -1
            width: 24; height: 26; radius: 3
            x: act.ix - width / 2 + side * (18 + 17 * index) * Stage.soft(own) + 8 * Math.sin(own * 9 + index)
            y: act.iy - height / 2 + (90 + 16 * index) * own * (0.4 + 0.6 * own)
            rotation: side * (30 + 14 * index) * own
            color: Theme.c("text"); opacity: own > 0 ? 1 - own * own : 0
            transform: Scale { origin.x: 12; xScale: Math.cos(own * 7 + index) * 0.4 + 0.6 }
            Rectangle { width: parent.width; height: 7; radius: 3; color: Theme.c("accent") }
            Text { anchors.horizontalCenter: parent.horizontalCenter; y: 8; text: (new Date().getDate() + index - 1) % 28 + 1; color: Theme.c("background"); font.pixelSize: 12; font.weight: Font.Bold }
        }
    }
    Repeater {      // the rings it hangs from
        model: 4
        Rectangle {
            required property int index
            x: act.px + act.pw * (0.2 + 0.2 * index) - 3; y: act.py - 8; width: 6; height: 16; radius: 3
            color: "transparent"; border.width: 2; border.color: act.ink
            opacity: act.cue * (1 - Stage.part(act.t, 0.8, 1))
        }
    }
}
