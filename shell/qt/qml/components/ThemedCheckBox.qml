import QtQuick
import QtQuick.Controls
import theme 1.0

// CheckBox drawn with the Jugoo theme instead of the stock Qt style:
// rounded box with border, accent fill + drawn check mark when checked.
CheckBox {
    id: root
    property real boxSize: 18
    spacing: 6
    padding: 2
    hoverEnabled: true
    // The indicator is not part of implicitContentWidth: count it explicitly,
    // or a checkbox without text collapses to its padding and neighbours
    // overlap it (and steal its clicks).
    implicitWidth: leftPadding + rightPadding + Math.max(indicator.implicitWidth, implicitContentWidth)
    implicitHeight: topPadding + bottomPadding + Math.max(indicator.implicitHeight, implicitContentHeight)

    indicator: Rectangle {
        implicitWidth: root.boxSize
        implicitHeight: root.boxSize
        x: root.leftPadding
        y: root.topPadding + (root.availableHeight - height) / 2
        radius: Theme.r(5)
        opacity: root.enabled ? 1 : 0.45
        color: root.checked
               ? Theme.c("accent", "#8b5cf6")
               : (root.hovered ? Theme.c("surface_hover", "#2c2648") : Theme.surface("surface"))
        border.width: root.checked ? 0 : 1.5
        border.color: root.visualFocus || root.hovered
                      ? Theme.c("accent", "#8b5cf6")
                      : Theme.c("border", "#3a3358")
        Behavior on color { ColorAnimation { duration: Theme.animMs } }

        Canvas {
            id: mark
            anchors.fill: parent
            visible: root.checked
            property color ink: Theme.c("background", "#15121f")
            onInkChanged: requestPaint()
            onWidthChanged: requestPaint()
            onPaint: {
                var ctx = getContext("2d")
                ctx.reset()
                ctx.strokeStyle = ink
                ctx.lineWidth = Math.max(1.6, width * 0.13)
                ctx.lineCap = "round"
                ctx.lineJoin = "round"
                ctx.beginPath()
                ctx.moveTo(width * 0.25, height * 0.52)
                ctx.lineTo(width * 0.43, height * 0.70)
                ctx.lineTo(width * 0.76, height * 0.32)
                ctx.stroke()
            }
        }
    }

    contentItem: Text {
        // The control lays contentItem at leftPadding; shift the text past the box.
        leftPadding: text.length > 0 ? root.indicator.width + root.spacing : 0
        text: root.text
        visible: text.length > 0
        color: Theme.c("text", "#f2f0ff")
        opacity: root.enabled ? 1 : 0.45
        font.pixelSize: 12
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
}
