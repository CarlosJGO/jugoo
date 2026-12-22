import QtQuick

// Draws one bar widget bigger or smaller and takes that room in the bar. The
// widget keeps its own sizes; pictures inside use `factor` to stay sharp.
Item {
    id: root
    property var bar
    property real factor: 1
    default property alias content: body.data
    readonly property Item widget: body.children.length ? body.children[0] : null
    width: widget ? widget.width * factor : 0
    height: widget ? widget.height * factor : 0
    onXChanged: if (bar) bar.scheduleLayout()
    onFactorChanged: if (bar) bar.scheduleLayout()
    Item {
        id: body
        width: root.widget ? root.widget.width : 0
        height: root.widget ? root.widget.height : 0
        transformOrigin: Item.TopLeft
        scale: root.factor
    }
}
