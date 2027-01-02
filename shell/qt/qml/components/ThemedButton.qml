import QtQuick
import QtQuick.Controls
import theme 1.0

// Theme-aware push button: default Qt Buttons ignore Jugoo's palette.
Button {
    id: control
    property bool primary: false
    property string iconName: ""
    property string picture: ""     // url of an image, before the text
    property bool wraps: false      // a long text goes on in another line, within the width it is given
    readonly property real natural: leftPadding + rightPadding + label.implicitWidth + label.before    // in one line
    readonly property real textTall: label.implicitHeight
    implicitHeight: 36
    leftPadding: 12
    rightPadding: 12
    hoverEnabled: true
    Accessible.name: text
    opacity: enabled ? 1 : 0.45

    contentItem: Row {
        spacing: 6
        Image {
            id: shot
            visible: status === Image.Ready
            anchors.verticalCenter: parent.verticalCenter
            width: 44
            height: control.height - 8
            sourceSize: Qt.size(176, 176)
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            cache: false
            source: control.picture
        }
        Image {
            visible: control.iconName.length > 0
            anchors.verticalCenter: parent.verticalCenter
            width: 16
            height: 16
            sourceSize.width: 16
            sourceSize.height: 16
            source: visible
                    ? "image://themeIcon/" + control.iconName + "?tint="
                      + encodeURIComponent(Theme.c(control.primary ? "primary" : "text", "#f2f0ff"))
                    : ""
        }
        Text {
            id: label
            readonly property real before: (shot.visible ? shot.width + 6 : 0) + (control.iconName ? 22 : 0)
            width: control.wraps ? Math.min(implicitWidth, control.availableWidth - before) : implicitWidth
            wrapMode: control.wraps ? Text.Wrap : Text.NoWrap
            anchors.verticalCenter: parent.verticalCenter
            text: control.text
            color: Theme.c(control.primary ? "primary" : "text", "#f2f0ff")
            font.pixelSize: 12
            font.bold: control.primary
            elide: Text.ElideRight
        }
    }

    background: Rectangle {
        implicitWidth: 44
        radius: Theme.r(10)
        color: control.down ? Qt.alpha(Theme.c("primary", "#8b5cf6"), 0.28)
             : control.hovered || control.visualFocus ? Qt.alpha(Theme.c("primary", "#8b5cf6"), 0.18)
             : control.primary ? Qt.alpha(Theme.c("primary", "#8b5cf6"), 0.12)
             : Theme.surface("surface")
        border.width: 1
        border.color: control.visualFocus || control.primary
                      ? Theme.c("primary", "#8b5cf6")
                      : Theme.c("border", "#3a3358")
        Behavior on color { ColorAnimation { duration: Theme.animMs } }
    }
}
