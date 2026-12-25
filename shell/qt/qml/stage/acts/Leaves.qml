import QtQuick
import theme 1.0
import stage 1.0

// Calendar: the days that go by come off the date.
Act {
    id: act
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
}
