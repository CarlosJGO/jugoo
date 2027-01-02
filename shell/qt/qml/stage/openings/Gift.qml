import QtQuick
import stage 1.0

// Santa and Krampus: the screen is a parcel. The bow is pulled and the four corners open.
Opening {
    id: root
    starts: 0.2
    coats: 3
    function cross(o, rim) {
        var x = width * 0.52 * o + rim, y = height * 0.52 * o + rim
        return [box(width / 2 - x, -10, 2 * x, height + 20), box(-10, height / 2 - y, width + 20, 2 * y)]
    }
    function paint(o) { var r = height * 0.03; return [["#1f7a45", cross(o, r * 1.35)], ["#d8323c", cross(o, r)], [dark, cross(o, 0)]] }
    component Ribbon: Rectangle { color: "#d8323c"; border { width: root.height * 0.01; color: "#1f7a45" } visible: !root.leaving && root.o <= 0 }
    Ribbon { x: (root.width - width) / 2; width: root.height * 0.08; height: root.height * root.enter }
    Ribbon { y: (root.height - height) / 2; height: root.height * 0.08; width: root.width * root.enter }
    Repeater {
        model: 2
        Rectangle {
            required property int index
            readonly property real loose: root.leaving ? 1 - Stage.part(root.u, 0.7, 0.9) : Stage.part(root.t, 0.18, 0.36)
            readonly property real size: root.height * 0.17 * Stage.spring(root.enter) * (1 - loose)
            width: size; height: size * 0.62; radius: height / 2; color: "#d8323c"; border { width: root.height * 0.012; color: "#1f7a45" }
            x: root.width / 2 - (index ? 0 : width); y: root.height / 2 - height * 0.5
            transformOrigin: index ? Item.Left : Item.Right; rotation: index ? -24 : 24
        }
    }
}
