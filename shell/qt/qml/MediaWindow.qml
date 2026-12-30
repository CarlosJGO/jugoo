import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import theme 1.0
import "components"

// The music (QtMediaPopup): Rustica's player, or what sounds in the other
// applications and which of them the bar follows.
BarPopup {
    id: win
    panelView: "media"
    title: "Jugoo Qt Media"
    margin: 14
    property bool choosing: false
    readonly property var track: state.track || ({})
    readonly property var sources: state.sources || []
    readonly property bool player: state.mode === "player"
    onOpened: choosing = false
    unfolded: choosing && !player && sources.length > 0
    onFold: choosing = false

    // Not in the row that asks for it: folding the list destroys it.
    function follow(id) { choosing = false; act("source", {id: id}) }
    function icon(name, color) { return "image://themeIcon/" + name + "?tint=" + encodeURIComponent(Theme.c(color)) }
    function time(usec) {
        var s = Math.max(0, Math.floor((usec || 0) / 1e6)), two = n => String(n).padStart(2, "0")
        return s < 3600 ? Math.floor(s / 60) + ":" + two(s % 60) : Math.floor(s / 3600) + ":" + two(Math.floor(s / 60) % 60) + ":" + two(s % 60)
    }

    component Line: Label {
        Layout.fillWidth: true
        textFormat: Text.PlainText; elide: Text.ElideRight; maximumLineCount: 1
        color: Theme.c("text_muted"); font.pixelSize: 11
    }
    component Key: AbstractButton {
        id: key
        property string glyph
        property bool primary: false
        property bool lit: primary
        implicitWidth: primary ? 44 : 34; implicitHeight: implicitWidth
        hoverEnabled: true
        opacity: enabled ? 1 : 0.4
        Accessible.name: text
        ToolTip.visible: hovered; ToolTip.delay: 500; ToolTip.text: text
        background: Rectangle {
            radius: width / 2
            color: key.primary ? (key.hovered || key.visualFocus ? Qt.lighter(Theme.c("accent"), 1.15) : Theme.c("accent"))
                 : key.hovered || key.visualFocus ? Theme.surface("surface_hover") : key.lit ? Qt.alpha(Theme.c("accent"), 0.16) : "transparent"
        }
        contentItem: Item { Image { anchors.centerIn: parent; width: 18; height: 18; sourceSize: Qt.size(36, 36); source: win.icon(key.glyph, key.primary ? "background" : key.lit ? "accent" : "text") } }
    }
    // Follows what the player says, except while it is being dragged.
    component Track: Slider {
        id: slide
        property real told: 0
        function follow() { if (!pressed) value = told }
        onToldChanged: follow()
        // Also when it says the same as before the hand moved it.
        Connections { target: win; function onStateChanged() { slide.follow() } }
        Component.onCompleted: follow()
        Layout.fillWidth: true
        implicitHeight: 20
        padding: 0
        stepSize: 0.05; snapMode: Slider.NoSnap
        wheelEnabled: true
        opacity: enabled ? 1 : 0.5
        background: Rectangle {
            y: (slide.height - height) / 2
            width: slide.width; height: 5; radius: 2.5
            color: Theme.surface("surface_alt")
            Rectangle { width: slide.visualPosition * parent.width; height: parent.height; radius: parent.radius; color: Theme.c("accent") }
        }
        handle: Rectangle {
            x: slide.visualPosition * (slide.width - width); y: (slide.height - height) / 2
            width: slide.pressed ? 15 : 12; height: width; radius: width / 2
            visible: slide.enabled
            color: Theme.c("text"); border.width: slide.visualFocus ? 3 : 1; border.color: Theme.c("accent")
        }
    }

    RowLayout {     // which of the two
        spacing: 4
        Repeater {
            model: [{id: "window", name: "Ventana"}, {id: "player", name: "Reproductor"}]
            delegate: AbstractButton {
                id: mode
                required property var modelData
                objectName: "media-mode-" + modelData.id
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                implicitHeight: 30
                hoverEnabled: true
                checked: win.state.mode === modelData.id
                Accessible.role: Accessible.RadioButton
                Accessible.name: modelData.name
                onClicked: if (!checked) win.act("mode", {id: modelData.id})
                background: Rectangle { radius: Theme.r(10); color: mode.checked ? Qt.alpha(Theme.c("accent"), 0.26) : mode.hovered || mode.visualFocus ? Theme.surface("surface_hover") : Theme.surface("surface_alt") }
                contentItem: Label { text: mode.modelData.name; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; color: Theme.c(mode.checked ? "text" : "text_muted"); font.pixelSize: 12; font.weight: Font.DemiBold }
            }
        }
    }

    // ---- What sounds in the other applications.
    AbstractButton {
        id: source
        objectName: "media-source"
        visible: !win.player && win.sources.length > 0
        Layout.fillWidth: true
        implicitHeight: 32
        hoverEnabled: true
        readonly property string current: (win.sources.find(item => item.chosen) || {}).name || ""
        Accessible.name: "Fuente: " + current
        onClicked: win.choosing = !win.choosing
        background: Rectangle { radius: Theme.r(10); color: source.hovered || source.visualFocus ? Theme.surface("surface_hover") : Theme.surface("surface_alt") }
        contentItem: RowLayout {
            spacing: 8
            Line { Layout.fillWidth: false; Layout.leftMargin: 10; text: "Fuente" }
            Line { text: source.current; color: Theme.c("text"); font.pixelSize: 12 }
            Label { Layout.rightMargin: 10; text: "▾"; rotation: win.unfolded ? 180 : 0; color: Theme.c("text_muted") }
        }
    }
    ListView {
        id: list
        visible: win.unfolded
        Layout.fillWidth: true
        Layout.preferredHeight: Math.min(220, contentHeight)
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        model: win.unfolded ? win.sources : []
        delegate: AbstractButton {
            id: entry
            required property var modelData
            objectName: "media-source-" + modelData.id
            width: list.width; height: 44
            hoverEnabled: true
            Accessible.name: modelData.name
            onClicked: win.follow(modelData.id)
            background: Rectangle { radius: Theme.r(8); color: entry.hovered || entry.visualFocus ? Theme.surface("surface_hover") : entry.modelData.chosen ? Qt.alpha(Theme.c("accent"), 0.16) : "transparent" }
            contentItem: RowLayout {
                spacing: 10
                Image { Layout.leftMargin: 10; Layout.preferredWidth: 16; Layout.preferredHeight: 16; sourceSize: Qt.size(32, 32); source: win.icon(entry.modelData.playing ? "media-playback-start-symbolic" : "audio-x-generic-symbolic", entry.modelData.chosen ? "accent" : "text_muted") }
                ColumnLayout {
                    spacing: 0
                    Line { text: entry.modelData.name; color: Theme.c("text"); font.pixelSize: 12 }
                    Line { text: entry.modelData.detail; font.pixelSize: 10 }
                }
            }
        }
    }
    RowLayout {
        visible: !win.player
        spacing: 12
        CircleImage {
            Layout.preferredWidth: 72; Layout.preferredHeight: 72
            radius: Theme.r(10)
            source: win.track.artwork ? "file://" + win.track.artwork : ""
            fallbackIcon: win.track.kind && win.track.duration === undefined ? "audio-volume-muted-symbolic" : "audio-x-generic-symbolic"
        }
        ColumnLayout {
            spacing: 2
            Line { objectName: "media-status"; text: (win.track.kind || "") + " · " + (win.track.status || ""); color: Theme.c("accent"); font.pixelSize: 10; font.weight: Font.DemiBold }
            Line { text: win.track.title || ""; color: Theme.c("text"); font.pixelSize: 13; font.bold: true }
            Line { visible: !!text; text: win.track.detail || ""; wrapMode: Text.Wrap; maximumLineCount: 2 }
        }
        Key { objectName: "media-window-play"; primary: true; enabled: !!win.track.can_toggle; glyph: win.track.playing ? "media-playback-pause-symbolic" : "media-playback-start-symbolic"; text: win.track.playing ? "Pausar" : "Reanudar"; onClicked: win.act("play") }
    }

    // ---- Rustica.
    CircleImage {
        visible: win.player
        Layout.alignment: Qt.AlignHCenter
        Layout.preferredWidth: Math.min(win.state.artwork_size || 200, win.panelWidth - 2 * win.margin)
        Layout.preferredHeight: Layout.preferredWidth
        radius: Theme.r(16)
        source: win.track.artwork ? "file://" + win.track.artwork : ""
        fallbackIcon: "audio-x-generic-symbolic"
        opacity: win.state.busy ? 0.35 : 1
        BusyIndicator { anchors.centerIn: parent; width: 44; height: 44; running: win.visible && win.player && !!win.state.busy; visible: running }
    }
    ColumnLayout {      // always its three lines: the window does not jump from song to song
        visible: win.player
        spacing: 2
        Line { objectName: "media-title"; text: win.track.title || " "; horizontalAlignment: Text.AlignHCenter; color: Theme.c("text"); font.pixelSize: 15; font.bold: true }
        Line { text: win.track.artist || " "; horizontalAlignment: Text.AlignHCenter; font.pixelSize: 12 }
        Line { text: win.track.album || " "; horizontalAlignment: Text.AlignHCenter; opacity: 0.8 }
    }

    // ---- Of both.
    ColumnLayout {
        visible: win.track.duration > 0
        spacing: 0
        Track {
            id: progress
            objectName: "media-progress"
            enabled: !!win.track.can_seek
            told: win.track.duration > 0 ? Math.min(1, win.track.position / win.track.duration) : 0
            Accessible.name: "Posición"
            onMoved: if (!pressed) win.act("seek", {value: value})
            onPressedChanged: if (!pressed) win.act("seek", {value: value})
        }
        RowLayout {
            Line { objectName: "media-elapsed"; text: win.time(progress.pressed ? progress.value * win.track.duration : win.track.position); font.pixelSize: 10 }
            Line { text: win.time(win.track.duration); horizontalAlignment: Text.AlignRight; font.pixelSize: 10 }
        }
    }
    RowLayout {
        visible: win.player
        Layout.alignment: Qt.AlignHCenter
        spacing: 12
        Key { objectName: "media-previous"; visible: !!win.track.previous; glyph: "media-skip-backward-symbolic"; text: "Anterior"; onClicked: win.act("previous") }
        Key { objectName: "media-play"; primary: true; enabled: !!win.track.can_toggle; glyph: win.track.playing ? "media-playback-pause-symbolic" : "media-playback-start-symbolic"; text: win.track.playing ? "Pausar" : "Reproducir"; onClicked: win.act("play") }
        Key { objectName: "media-next"; visible: !!win.track.next; glyph: "media-skip-forward-symbolic"; text: "Siguiente"; onClicked: win.act("next") }
    }
    RowLayout {
        visible: win.player
        spacing: 8
        Key {
            objectName: "media-loop"
            readonly property string loop: win.track.loop || "None"
            enabled: !!win.track.can_control
            lit: loop !== "None"
            glyph: loop === "Track" ? "media-playlist-repeat-song-symbolic" : "media-playlist-repeat-symbolic"
            text: "Repetición: " + (loop === "Track" ? "pista" : loop === "None" ? "desactivada" : "lista")
            onClicked: win.act("loop")
        }
        Image { Layout.preferredWidth: 16; Layout.preferredHeight: 16; sourceSize: Qt.size(32, 32); source: win.icon("audio-volume-" + (volume.value <= 0.001 ? "muted" : volume.value < 0.34 ? "low" : volume.value < 0.67 ? "medium" : "high") + "-symbolic", "text_muted") }
        Track {
            id: volume
            objectName: "media-volume"
            enabled: !!win.track.can_control
            told: win.track.volume || 0
            Accessible.name: "Volumen"
            onMoved: win.act("volume", {value: value})
        }
    }
    Line { visible: !win.player; text: "El cava de la barra sigue esta fuente"; font.pixelSize: 10 }
}
