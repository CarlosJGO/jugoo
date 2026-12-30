import QtQuick
import QtQuick.Effects
import theme 1.0

// Circular picture with a stored framing: crop.x / crop.y pick which part of the
// image stays visible (0 = left/top edge, 1 = right/bottom edge) and crop.zoom
// enlarges it past "cover" (1 = the whole short side fits the circle).
Item {
    id: root

    property url source: ""
    property var crop: ({})
    property real radius: width / 2      // less: a square with round corners
    property string fallbackIcon: "avatar-default-symbolic"
    property int fallbackSize: Math.round(width * 0.45)
    property color ringColor: Theme.c("border", "#3a3358")
    readonly property bool ready: img.status === Image.Ready
    // Image pixels hidden outside the circle on each axis (0 = nothing to pan).
    readonly property real overflowX: Math.max(0, img.width - width)
    readonly property real overflowY: Math.max(0, img.height - height)

    readonly property real cropX: unit(crop ? crop.x : undefined)
    readonly property real cropY: unit(crop ? crop.y : undefined)
    readonly property real cropZoom: {
        var z = Number(crop ? crop.zoom : undefined)
        return isFinite(z) && z >= 1 ? Math.min(z, 4) : 1
    }

    function unit(value) {
        var n = Number(value)
        return isFinite(n) ? Math.max(0, Math.min(1, n)) : 0.5
    }

    Rectangle {
        anchors.fill: parent
        radius: root.radius
        color: Theme.surface("surface_alt")
    }

    Item {
        id: frame
        anchors.fill: parent
        visible: false
        layer.enabled: true

        Image {
            id: img
            source: root.source
            // Decode larger than display so zoomed/hi-dpi circles stay sharp.
            sourceSize.width: 768
            sourceSize.height: 768
            smooth: true
            mipmap: true
            asynchronous: true
            readonly property real cover: implicitWidth > 0 && implicitHeight > 0
                ? Math.max(frame.width / implicitWidth, frame.height / implicitHeight) * root.cropZoom
                : 1
            width: implicitWidth * cover
            height: implicitHeight * cover
            x: (frame.width - width) * root.cropX
            y: (frame.height - height) * root.cropY
        }
    }

    Rectangle {
        id: mask
        anchors.fill: parent
        radius: root.radius
        visible: false
        layer.enabled: true
        layer.smooth: true
    }

    MultiEffect {
        anchors.fill: parent
        source: frame
        maskEnabled: true
        maskSource: mask
        maskThresholdMin: 0.5
        maskSpreadAtMin: 1.0
        visible: root.ready
    }

    Image {
        anchors.centerIn: parent
        width: root.fallbackSize
        height: root.fallbackSize
        visible: !root.ready
        source: "image://themeIcon/" + root.fallbackIcon + "?tint=" + encodeURIComponent(Theme.c("text_muted"))
        sourceSize.width: root.fallbackSize
        sourceSize.height: root.fallbackSize
    }

    Rectangle {
        anchors.fill: parent
        radius: root.radius
        color: "transparent"
        border.width: 1
        border.color: root.ringColor
    }
}
