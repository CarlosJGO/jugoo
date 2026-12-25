import QtQuick
import stage 1.0

// The icon itself, while it is out of the bar, held by its middle.
Image {
    readonly property var from: (Stage.scene || Stage.blank).from
    property real cx: 0
    property real cy: 0
    width: from.width; height: from.height
    x: cx - width / 2; y: cy - height / 2
    source: Stage.picture
    smooth: true; mipmap: true
}
