import QtQuick
import QtQuick.Controls
import theme 1.0
import stage 1.0

Item {
    id: root
    objectName: "bar-media"
    property var bar
    property var payload: ({})
    property real factor: 1
    // Where its popup's music comes from (stage/Stage.qml).
    readonly property Item actor: cover.visible ? cover : root
    readonly property color ink: Theme.c("primary")
    Component.onCompleted: Stage.enroll("media", root)
    // Full width only while the spectrum has something to draw.
    readonly property bool sounding: !!payload.show_spectrum && !!bar.spectrum && !!bar.spectrum.visible
    property bool expanded: false
    readonly property int fullWidth: bar.state.active_width || 280
    onSoundingChanged: {
        if (sounding) { shrinkTimer.stop(); expanded = true }
        else shrinkTimer.restart()
    }
    // Longer than the gap between two songs, so it does not fold and unfold.
    Timer { id: shrinkTimer; interval: 1500; onTriggered: root.expanded = false }
    // A fixed short width, not the title's: the bar would shift on every focus change.
    width: expanded ? fullWidth : Math.round(fullWidth * 0.6); height: 51
    Behavior on width { enabled: Theme.animations; NumberAnimation { duration: Theme.duration(260); easing.type: Easing.OutCubic } }
    clip: true
    Spectrum {
        anchors.fill: parent
        anchors.leftMargin: root.payload.mode === "player" ? cover.width - 2 : 0
        visible: !!root.payload.show_spectrum
        payload: bar.spectrum
        style: bar.state.visualizer_style || "cava"
    }
    Image {
        id: cover
        x: 1; y: 1; width: height - 1; height: root.height - 2
        visible: root.payload.mode === "player" && !root.payload.busy
        source: root.payload.artwork ? "file://" + root.payload.artwork : "image://themeIcon/audio-x-generic-symbolic?tint=" + encodeURIComponent(Theme.c("text_muted"))
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }
    BusyIndicator { anchors.centerIn: cover; width: cover.width - 4; height: width; running: !!root.payload.busy && !bar.away; visible: running }
    Column {
        objectName: "media-metadata"
        x: root.payload.mode === "player" ? cover.width + 8 : 10
        anchors.top: parent.top
        width: parent.width - x - (root.payload.mode === "player" ? 10 : 35)
        Text { width: parent.width; text: root.payload.title || "Jugoo"; textFormat: Text.PlainText; color: Theme.c("text"); font.pixelSize: 12; font.weight: Font.DemiBold; elide: Text.ElideRight }
        Text { width: parent.width; text: root.payload.subtitle || ""; textFormat: Text.PlainText; color: Theme.c("text_muted"); font.pixelSize: 10; elide: Text.ElideRight }
    }
    Text {
        anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 3
        text: root.payload.volume === null || root.payload.volume === undefined ? "" : root.payload.volume + "%"
        font.pixelSize: 9; color: Theme.c("text_muted")
    }
    MouseArea {
        id: hit
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onClicked: event => {
            if (root.payload.mode === "player" && event.button === Qt.LeftButton) {
                var target = event.x < width / 3 ? "previous" : event.x < width * 2 / 3 ? "play" : "next"
                bar.send("click", target, 1, bar.itemRect(root), {})
            } else bar.send("click", "media", event.button === Qt.RightButton ? 3 : 1, bar.itemRect(root), {})
        }
    }
    BarButton {
        anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
        visible: root.payload.mode !== "player"
        bar: root.bar; target: "play"; factor: root.factor
        icon: root.payload.playing ? "media-playback-pause-symbolic" : "media-playback-start-symbolic"
        tooltip: "Reproducir / pausar Rustica"; width: 28; iconSize: 16
    }
}
