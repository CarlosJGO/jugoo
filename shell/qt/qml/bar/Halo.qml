import QtQuick
import theme 1.0

// What makes a block stand out without a box: a dark cloud that hides the
// stars behind the icons and a glow over it, both fading out with no edge.
Item {
    id: root
    property color tint: Theme.c("primary")
    property real glow: 0.2
    property real shade: 0.85
    // How far the fade reaches past the block.
    property real bleed: 10
    readonly property int cap: Math.round(Math.min(width / 2 + bleed, height * 0.75))

    component Cloud: Item {
        id: cloud
        property color ink
        function art(part) { return "image://themeIcon/jugoo-halo-" + part + "-symbolic?tint=" + encodeURIComponent(ink) }
        anchors.fill: parent
        anchors.leftMargin: -root.bleed; anchors.rightMargin: -root.bleed
        Image { id: start; width: root.cap; height: parent.height; sourceSize.width: 64; sourceSize.height: 64; source: cloud.art("cap") }
        Image { x: root.cap; width: Math.max(0, parent.width - 2 * root.cap); height: parent.height; sourceSize.width: 64; sourceSize.height: 64; source: cloud.art("mid") }
        Image { x: parent.width - width; width: root.cap; height: parent.height; sourceSize.width: 64; sourceSize.height: 64; source: cloud.art("cap"); mirror: true }
    }
    Cloud { ink: Theme.c("background"); opacity: root.shade; visible: opacity > 0 }
    Cloud { ink: root.tint; opacity: root.glow; visible: opacity > 0 }
}
