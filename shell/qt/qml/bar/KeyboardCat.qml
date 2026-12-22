import QtQuick
import theme 1.0

Item {
    id: root
    property url source
    property bool typing: false
    // Part of a typing frame above the bar floor (each cat sends its own).
    property real floor: 207 / 299
    property real imageSize: 51
    width: imageSize
    clip: true

    // A sprite from another folder is another cat: the old one fades and
    // shrinks away while the new one grows in, instead of a sudden swap.
    property url shownSource: ""
    property real shownFactor: 1
    function folderOf(url) {
        var text = String(url)
        return text.substring(0, text.lastIndexOf("/"))
    }
    onSourceChanged: {
        var old = String(shownSource)
        if (old !== "" && folderOf(source) !== folderOf(old) && Theme.animations) {
            leaving.factor = shownFactor
            leaving.source = old
            swap.restart()
        }
        shownSource = source
        shownFactor = typing ? floor : 1
    }
    onTypingChanged: shownFactor = typing ? floor : 1

    Image {
        id: picture
        objectName: "keyboard-cat-picture"
        width: root.imageSize; height: root.imageSize
        anchors.horizontalCenter: parent.horizontalCenter
        // The files preserve their original panoramic proportions. Account
        // for Qt's internal letterbox before aligning the actual painted paw.
        y: root.height - (height - paintedHeight) / 2
                       - paintedHeight * (root.typing ? root.floor : 1)
        transformOrigin: Item.Bottom
        source: root.source
        sourceSize.width: root.imageSize * 2
        sourceSize.height: root.imageSize * 2
        fillMode: Image.PreserveAspectFit
    }
    Image {
        id: leaving
        objectName: "keyboard-cat-leaving"
        property real factor: 1
        visible: String(source) !== "" && swap.running
        width: root.imageSize; height: root.imageSize
        anchors.horizontalCenter: parent.horizontalCenter
        y: root.height - (height - paintedHeight) / 2 - paintedHeight * factor
        transformOrigin: Item.Bottom
        sourceSize.width: root.imageSize * 2
        sourceSize.height: root.imageSize * 2
        fillMode: Image.PreserveAspectFit
    }
    ParallelAnimation {
        id: swap
        NumberAnimation { target: leaving; property: "opacity"; from: 1; to: 0; duration: Theme.duration(320); easing.type: Easing.InCubic }
        NumberAnimation { target: leaving; property: "scale"; from: 1; to: 0.6; duration: Theme.duration(320); easing.type: Easing.InCubic }
        NumberAnimation { target: picture; property: "opacity"; from: 0; to: 1; duration: Theme.duration(420); easing.type: Easing.OutCubic }
        NumberAnimation { target: picture; property: "scale"; from: 0.6; to: 1; duration: Theme.duration(480); easing.type: Easing.OutBack }
        onFinished: leaving.source = ""
    }
}
