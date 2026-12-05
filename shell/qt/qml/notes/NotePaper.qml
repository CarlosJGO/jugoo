import QtQuick

Rectangle {
    id: paper
    property var style: ({})
    property real ruleOffset: 0
    property real ruleTop: 56
    color: style.paper || "#fffdf7"
    radius: style.radius === undefined ? 3 : style.radius
    clip: true
    Rectangle { x: 32; y: 0; width: 1; height: parent.height; color: paper.style.pin || "#df6969"; opacity: 0.25; visible: paper.style.ruled !== false }
    Repeater {
        model: paper.style.ruled === false ? 0 : Math.ceil(paper.height / Math.max(20, paper.style.spacing || 28)) + 1
        Rectangle {
            required property int index
            x: 12; width: paper.width - 24; height: 1
            y: paper.ruleTop + index * (paper.style.spacing || 28) - paper.ruleOffset % (paper.style.spacing || 28)
            color: paper.style.lines || "#cbd8e5"
        }
    }
    Rectangle {
        visible: paper.style.pinned !== false
        anchors.horizontalCenter: parent.horizontalCenter; y: 10
        width: 13; height: 13; radius: 7
        color: paper.style.pin || "#df6969"
        Rectangle { x: 3; y: 2; width: 4; height: 3; radius: 2; color: "#ffffff"; opacity: 0.55 }
    }
}
