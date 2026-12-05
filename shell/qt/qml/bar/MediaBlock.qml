import QtQuick
import QtQuick.Controls
import theme 1.0

Item {
    id: root
    property var bar
    property var payload: ({})
    width: bar.state.active_width || 280; height: 51
    clip: true
    Spectrum {
        anchors.fill: parent
        anchors.leftMargin: root.payload.mode === "player" ? 46 : 0
        visible: !!root.payload.show_spectrum
        payload: bar.spectrum
        style: bar.state.visualizer_style || "cava"
    }
    Image {
        id: cover
        x: 1; y: 1; width: 48; height: 49
        visible: root.payload.mode === "player" && !root.payload.busy
        source: root.payload.artwork ? "file://" + root.payload.artwork : "image://themeIcon/audio-x-generic-symbolic?tint=" + encodeURIComponent(Theme.c("text_muted"))
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }
    BusyIndicator { x: 2; y: 3; width: 44; height: 44; running: !!root.payload.busy; visible: running }
    Column {
        objectName: "media-metadata"
        x: root.payload.mode === "player" ? 56 : 10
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
        bar: root.bar; target: "play"; glyph: root.payload.playing ? "Ⅱ" : "▶"
        tooltip: "Reproducir / pausar Strawberry"; width: 28; iconSize: 16
    }
}
