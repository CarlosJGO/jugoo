import QtQuick
import QtQuick.Controls.Basic

AbstractButton {
    id: control
    property string iconName: ""
    property color tint: "#ffffff"
    property real iconSize: 20
    property real rest: 0
    implicitWidth: 44
    implicitHeight: 44
    hoverEnabled: true
    Accessible.name: text
    ToolTip.visible: hovered && text.length > 0
    ToolTip.delay: 500
    ToolTip.text: text

    background: Rectangle {
        radius: height / 2
        color: control.tint
        opacity: control.down ? 0.32 : control.hovered || control.visualFocus ? 0.2 : control.rest
        Behavior on opacity { NumberAnimation { duration: 140 } }
    }
    contentItem: Item {
        Image {
            anchors.centerIn: parent
            width: control.iconSize
            height: control.iconSize
            sourceSize: Qt.size(control.iconSize * 2, control.iconSize * 2)
            source: control.iconName ? "icons/" + control.iconName + ".svg" : ""
            opacity: control.enabled ? 0.92 : 0.4
        }
    }
}
