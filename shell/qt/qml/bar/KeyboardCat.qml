import QtQuick

Item {
    id: root
    property url source
    property bool typing: false
    // Part of a typing frame above the bar floor (each cat sends its own).
    property real floor: 207 / 299
    property real imageSize: 51
    width: imageSize
    clip: true
    Image {
        id: picture
        objectName: "keyboard-cat-picture"
        width: root.imageSize; height: root.imageSize
        anchors.horizontalCenter: parent.horizontalCenter
        // The files preserve their original panoramic proportions. Account
        // for Qt's internal letterbox before aligning the actual painted paw.
        y: root.height - (height - paintedHeight) / 2
                       - paintedHeight * (root.typing ? root.floor : 1)
        source: root.source
        sourceSize.width: root.imageSize * 2
        sourceSize.height: root.imageSize * 2
        fillMode: Image.PreserveAspectFit
    }
}
