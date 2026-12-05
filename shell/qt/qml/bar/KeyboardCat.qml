import QtQuick

Item {
    id: root
    property url source
    property bool typing: false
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
                       - paintedHeight * (root.typing ? 207 / 299 : 1)
        source: root.source
        sourceSize.width: root.imageSize * 2
        sourceSize.height: root.imageSize * 2
        fillMode: Image.PreserveAspectFit
    }
}
