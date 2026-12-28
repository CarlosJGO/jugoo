import QtQuick
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import "components"
import "orbit"

// The workspaces as suns and their windows as planets. It opens with a big bang:
// a point bursts and throws the suns to their places, and each one its planets.
// Clicking a sun dives into it, dragging a planet to another sun moves the window
// there, and Escape shrinks it all back into the point.
Window {
    id: win
    objectName: "jugoo-qt-orbit"
    title: "Jugoo Qt Orbit"
    color: "transparent"
    visible: false
    transientParent: null
    flags: Qt.FramelessWindowHint | (choosing ? 0 : Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput)
    width: target ? target.geometry.width : 1366
    height: target ? target.geometry.height : 768
    // The bar's namespace for its own animations: Hyprland does not animate it.
    LayerShell.Window.scope: "shell-qt-stage"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom
                               | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
    LayerShell.Window.screen: target
    LayerShell.Window.activateOnShow: choosing
    LayerShell.Window.keyboardInteractivity: choosing ? LayerShell.Window.KeyboardInteractivityExclusive
                                                      : LayerShell.Window.KeyboardInteractivityNone

    property var target: null           // the screen
    property int session: -1
    property bool choosing: false       // open and answering
    property bool settled: false        // the suns are in their places
    property real night: 0              // the dark behind everything
    property real bang: 0               // how far the suns have been thrown
    property real flare: 0              // they are born too bright
    property Item over: null            // the planet or sun under the pointer
    property Item held: null            // the planet in the hand
    property Item lure: null            // the sun that would take it

    function starOf(id) {
        for (var i = 0; i < stars.count; i++) {
            var star = stars.itemAt(i)
            if (star && star.key === id) return star
        }
        return null
    }
    function planetOf(address) {
        for (var i = 0; i < planets.count; i++) {
            var planet = planets.itemAt(i)
            if (planet && planet.address === address) return planet
        }
        return null
    }
    // Nothing is made again if it was already there: it moves to its new place.
    function sync(next) {
        var i, row, wanted = {}
        next.suns.forEach(function(sun) { wanted[sun.id] = sun })
        for (i = sky.count - 1; i >= 0; i--)
            if (!wanted[sky.get(i).key]) sky.remove(i)
        next.suns.forEach(function(sun) {
            if (!starOf(sun.id)) sky.append({key: sun.id})
            starOf(sun.id).place(sun)
        })
        wanted = {}
        next.planets.forEach(function(planet) { wanted[planet.address] = planet })
        for (i = worlds.count - 1; i >= 0; i--)
            if (!wanted[worlds.get(i).address]) {
                row = planets.itemAt(i)
                if (over === row) over = null
                if (held === row) { held = null; lure = null }
                worlds.remove(i)
            }
        next.planets.forEach(function(planet) {
            if (!planetOf(planet.address)) worlds.append({address: planet.address})
            planetOf(planet.address).settle(planet)
        })
    }
    function apply(text) {
        var next = JSON.parse(text)
        if (!next.visible) {
            if (next.session === session) leave()
            return
        }
        if (next.session === session) {
            if (next.dance !== undefined) cats.music = next.dance
            if (choosing) sync(next)
            return
        }
        if (!next.screen) return            // news of one that this window never opened
        end()
        session = next.session
        target = CenterApi.screenNamed(next.screen)
        backdrop.source = next.image || ""
        sync(next)
        cats.music = !!next.dance
        cats.start(next.cats)
        choosing = true
        visible = true
        hand.forceActiveFocus()
        if (Theme.animMs > 0) { birth.restart(); return }
        night = 1; bang = 1; settled = true
        for (var i = 0; i < planets.count; i++) planets.itemAt(i).born = 1
    }
    function leave() {
        if (!choosing) return
        CenterApi.orbitEvent(session, "close", 0, "")
        finish(width / 2, height / 2, 0.02)
    }
    function go(star) {
        if (!choosing || !star) return
        CenterApi.orbitEvent(session, "workspace", star.key, "")
        star.chosen = true
        finish(star.x, star.y, 3.4)
    }
    function goTo(planet) {
        if (!choosing || !planet) return
        CenterApi.orbitEvent(session, "window", 0, planet.address)
        finish(planet.x, planet.y, 3.4)
    }
    function finish(x, y, size) {
        choosing = false
        birth.stop()
        if (Theme.animMs <= 0) { end(); return }
        lens.origin.x = x; lens.origin.y = y
        away.to = size
        ending.restart()
    }
    function end() {
        birth.stop(); ending.stop()
        choosing = false; settled = false
        visible = false
        over = null; held = null; lure = null
        worlds.clear(); sky.clear(); cats.clear(); cats.music = false
        backdrop.source = ""
        night = 0; bang = 0; flare = 0
        spark.size = 0; shock.reach = 0
        lens.xScale = 1
        space.opacity = 1
    }

    SequentialAnimation {
        id: birth
        ParallelAnimation {     // all there is, in a point
            NumberAnimation { target: win; property: "night"; from: 0; to: 1; duration: Theme.duration(120) }
            NumberAnimation { target: spark; property: "size"; from: 0; to: 0.14; duration: Theme.duration(110); easing.type: Easing.OutQuad }
            PropertyAction { target: spark; property: "opacity"; value: 1 }
            PropertyAction { target: win; property: "flare"; value: 1 }
        }
        ParallelAnimation {
            NumberAnimation { target: win; property: "bang"; from: 0; to: 1; duration: Theme.duration(620); easing.type: Easing.OutQuint }
            NumberAnimation { target: spark; property: "size"; to: 3; duration: Theme.duration(420); easing.type: Easing.OutCubic }
            NumberAnimation { target: spark; property: "opacity"; to: 0; duration: Theme.duration(420); easing.type: Easing.InQuad }
            NumberAnimation { target: shock; property: "reach"; from: 0; to: 1; duration: Theme.duration(560); easing.type: Easing.OutCubic }
            SequentialAnimation {
                PauseAnimation { duration: Theme.duration(170) }
                ScriptAction {
                    script: { for (var i = 0; i < planets.count; i++) planets.itemAt(i).appear(Math.min(i * 26, 260)) }
                }
                PauseAnimation { duration: Theme.duration(130) }
                NumberAnimation { target: win; property: "flare"; to: 0; duration: Theme.duration(520); easing.type: Easing.InOutQuad }
            }
        }
        PropertyAction { target: win; property: "settled"; value: true }
    }
    ParallelAnimation {
        id: ending
        NumberAnimation { id: away; target: lens; property: "xScale"; duration: Theme.duration(210); easing.type: Easing.InQuad }
        SequentialAnimation {
            PauseAnimation { duration: Theme.duration(60) }
            ParallelAnimation {
                NumberAnimation { target: space; property: "opacity"; to: 0; duration: Theme.duration(150) }
                NumberAnimation { target: win; property: "night"; to: 0; duration: Theme.duration(150) }
            }
        }
        onFinished: win.end()
    }
    FrameAnimation {
        running: win.visible
        onTriggered: {
            var passed = Math.min(0.05, frameTime)
            if (win.choosing) hand.look()       // the sky moves under a still pointer too
            cats.step(passed)
            for (var i = 0; i < stars.count; i++) {
                var star = stars.itemAt(i)
                // Time stops in the system one is looking at, so its planets can be caught.
                var still = hand.containsMouse && !win.held && star.reaches(hand.mouseX, hand.mouseY)
                star.pace += ((still ? 0 : 1) - star.pace) * Math.min(1, passed * 9)
                star.time += passed * star.pace
            }
        }
    }
    Connections {
        target: CenterApi
        function onOrbitChanged(text) { win.apply(text) }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
        // Without the shell nobody would answer: do not leave the screen covered.
        function onConnectionChanged() { if (!CenterApi.connected && win.visible) win.end() }
    }
    Component.onCompleted: Theme.applyJson(CenterApi.themeJson)
    onClosing: function(close) { close.accepted = false; leave() }

    ListModel { id: sky }
    ListModel { id: worlds }

    Image {     // the screen as it was, out of focus
        id: backdrop
        objectName: "orbit-backdrop"
        anchors.fill: parent
        cache: false
        asynchronous: false
        opacity: win.night
    }
    Rectangle {
        anchors.fill: parent
        color: Qt.tint("#04050c", Qt.alpha(Theme.c("background"), 0.35))
        opacity: win.night * (backdrop.status === Image.Ready ? 0.52 : 0.86)
    }

    Item {
        id: space
        anchors.fill: parent
        transform: Scale { id: lens; yScale: xScale }

        Image {
            width: win.width; height: win.height
            sourceSize.width: win.width; sourceSize.height: win.height
            source: win.visible ? "image://astro/stars?ink=" + encodeURIComponent(Theme.c("primary")) : ""
            scale: 0.05 + 0.95 * win.bang
            opacity: win.bang
        }
        Rectangle {     // the wave of the explosion
            id: shock
            property real reach: 0
            anchors.centerIn: parent
            width: reach * 1.3 * Math.max(win.width, win.height); height: width
            radius: width / 2
            color: "transparent"
            border.width: 1 + 9 * (1 - reach)
            border.color: Qt.tint(Theme.c("primary"), "#90ffffff")
            opacity: 0.75 * (1 - reach)
            visible: reach > 0 && reach < 1
        }

        DriftingCats {
            id: cats
            objectName: "orbit-cats"
            width: win.width; height: win.height    // known before it is shown
            bang: win.bang
            awake: win.choosing
            // The sound of the bar, only while they dance to it.
            readonly property var sound: music ? JSON.parse(CenterApi.barSpectrumJson || "{}") : ({})
            levels: (sound.visible ? sound.bars : sound.levels) || []
            beat: sound.beat || []
        }

        Repeater {
            id: stars
            model: sky
            Item {      // of no size: its point is the center of the sun
                id: star
                required property var key
                property var s: ({x: 0, y: 0, r: 0, sun: 0, planet: 0, rings: [], label: "", icon: "", accent: "", name: ""})
                property real toX: 0
                property real toY: 0
                property real size: 0       // radius of the sun
                property real time: 0
                property real pace: 1
                property bool chosen: false
                readonly property bool lit: win.over === star || win.lure === star || chosen
                readonly property color ink: s.accent || Theme.c("warning")
                readonly property color carved: Qt.darker(ink, 4.2)
                readonly property int crowd: {
                    var all = 0
                    for (var i = 0; i < planets.count; i++) {
                        var planet = planets.itemAt(i)
                        if (planet && planet.star === star) all++
                    }
                    return all
                }
                readonly property real half: size * 1.1
                readonly property string called: s.label
                readonly property string detail: crowd === 0 ? "Sin ventanas" : crowd === 1 ? "1 ventana" : crowd + " ventanas"
                objectName: "sun:" + s.name
                x: win.width / 2 + (toX - win.width / 2) * win.bang
                y: win.height / 2 + (toY - win.height / 2) * win.bang
                Behavior on toX { enabled: win.settled; NumberAnimation { duration: Theme.duration(420); easing.type: Easing.OutCubic } }
                Behavior on toY { enabled: win.settled; NumberAnimation { duration: Theme.duration(420); easing.type: Easing.OutCubic } }
                Behavior on size { enabled: win.settled; NumberAnimation { duration: Theme.duration(420); easing.type: Easing.OutCubic } }
                function place(next) { s = next; toX = next.x; toY = next.y; size = next.sun }
                function reaches(px, py) { return Math.hypot(px - x, py - y) < s.r }
                function touches(px, py) { return Math.hypot(px - x, py - y) < size + 5 }

                Repeater {      // the orbits
                    model: star.s.rings.length
                    Rectangle {
                        required property int index
                        readonly property real reach: (star.s.rings[index] || 0) * win.bang
                        x: -reach; y: -reach
                        width: 2 * reach; height: width; radius: reach
                        color: "transparent"
                        border.width: win.lure === star ? 2 : 1
                        border.color: Qt.alpha(star.ink, win.lure === star ? 0.85 : 0.26)
                    }
                }
                Rectangle {     // a sun without planets shows its reach only when one is coming
                    readonly property real reach: star.s.r
                    visible: win.lure === star && !star.s.rings.length
                    x: -reach; y: -reach
                    width: 2 * reach; height: width; radius: reach
                    color: "transparent"
                    border.width: 2
                    border.color: Qt.alpha(star.ink, 0.85)
                }
                Image {
                    readonly property real reach: star.size * 2.7
                    x: -reach; y: -reach; width: 2 * reach; height: width
                    sourceSize.width: 256; sourceSize.height: 256
                    source: "image://astro/glow?ink=" + encodeURIComponent(star.ink)
                    rotation: star.time * 3
                    scale: win.bang * (1 + 0.9 * win.flare) * (star.lit ? 1.2 : 1)
                    opacity: Math.min(1, (star.lit ? 1 : star.s.active ? 0.95 : 0.7) + 0.4 * win.flare)
                    Behavior on scale { enabled: win.settled; NumberAnimation { duration: Theme.duration(140); easing.type: Easing.OutQuad } }
                }
                Item {
                    x: -star.size; y: -star.size; width: 2 * star.size; height: width
                    scale: win.bang * (star.lit ? 1.1 : 1)
                    Behavior on scale { enabled: win.settled; NumberAnimation { duration: Theme.duration(140); easing.type: Easing.OutBack } }
                    Image {
                        anchors.fill: parent
                        sourceSize.width: 128; sourceSize.height: 128
                        source: "image://astro/sun?ink=" + encodeURIComponent(star.ink)
                        rotation: -star.time * 2
                    }
                    Text {
                        anchors.centerIn: parent
                        visible: !star.s.icon
                        text: star.s.name
                        color: star.carved
                        font.pixelSize: Math.max(12, Math.round(star.s.sun * 0.95)); font.bold: true
                    }
                    Image {
                        anchors.centerIn: parent
                        visible: !!star.s.icon && star.s.name !== "gaming"
                        width: Math.round(star.s.sun * 0.95); height: width
                        sourceSize.width: 64; sourceSize.height: 64
                        source: visible ? "image://themeIcon/" + encodeURIComponent(star.s.icon) + "?tint=" + encodeURIComponent(star.carved) : ""
                    }
                    PixelInvader {
                        anchors.centerIn: parent
                        visible: star.s.name === "gaming"
                        ink: star.carved
                        pixel: star.s.sun * 0.095
                    }
                    Rectangle {     // too bright to see it, as it is born
                        anchors.fill: parent
                        radius: width / 2
                        color: "#ffffff"
                        opacity: win.flare
                        visible: opacity > 0
                    }
                }
                Rectangle {     // the workspace one comes from
                    readonly property real reach: star.size + 5
                    visible: !!star.s.active
                    x: -reach; y: -reach; width: 2 * reach; height: width; radius: reach
                    color: "transparent"
                    border.width: 2; border.color: Theme.c("text")
                    opacity: win.settled ? 0.9 : 0
                    Behavior on opacity { NumberAnimation { duration: Theme.duration(160) } }
                }
            }
        }

        Repeater {
            id: planets
            model: worlds
            Item {      // of no size too
                id: planet
                required property string address
                property var home: ({sun: 0, ring: 0, slot: 0, of: 1, icon: "", name: "", title: "", label: ""})
                property Item star: null
                property real born: 0       // it leaves the sun and bounces in its orbit
                property bool caught: false // in the hand, or waiting where it was dropped
                property bool waiting: false
                property real handX: 0
                property real handY: 0
                // On changing places it glides: what is left to the new one goes to zero.
                property real lagX: 0
                property real lagY: 0
                property real lag: 0
                readonly property real reach: star ? (star.s.rings[home.ring] || 0) * born : 0
                readonly property real angle: star ? star.time * 0.24 / (1 + 0.45 * home.ring)
                                                     + 2 * Math.PI * home.slot / home.of + home.ring * 0.8 + 0.5 : 0
                readonly property real orbitX: star ? star.x + Math.cos(angle) * reach : 0
                readonly property real orbitY: star ? star.y + Math.sin(angle) * reach : 0
                readonly property real size: star ? star.s.planet : 0
                readonly property bool lit: win.over === planet || win.held === planet
                readonly property real half: size * 0.58
                readonly property string called: home.name
                readonly property string detail: home.title !== home.name ? home.title : ""
                objectName: "planet:" + address
                x: caught ? handX : orbitX + lagX * lag
                y: caught ? handY : orbitY + lagY * lag
                z: caught ? 3 : lit ? 2 : 0

                function settle(next) {
                    var away = next.sun !== home.sun
                    if (win.held === planet || waiting && !away) { home = next; star = win.starOf(next.sun); return }
                    var wasX = x, wasY = y, first = !star
                    var moved = away || next.ring !== home.ring || next.slot !== home.slot || next.of !== home.of
                    home = next
                    star = win.starOf(next.sun)
                    caught = false; waiting = false; patience.stop()
                    if (first) { if (win.settled) appear(0) }
                    else if (moved) glide(wasX, wasY)
                }
                function glide(fromX, fromY) {
                    lagX = fromX - orbitX; lagY = fromY - orbitY
                    lag = 1
                    gliding.restart()
                }
                function take(px, py) { gliding.stop(); lag = 0; handX = px; handY = py; caught = true }
                function release() {
                    var fromX = x, fromY = y
                    caught = false; waiting = false; patience.stop()
                    glide(fromX, fromY)
                }
                function wait() { waiting = true; patience.restart() }
                function appear(delay) { birthDelay.duration = Theme.duration(delay); bounce.restart() }

                NumberAnimation { id: gliding; target: planet; property: "lag"; from: 1; to: 0; duration: Theme.duration(440); easing.type: Easing.OutBack; easing.overshoot: 1.1 }
                Timer { id: patience; interval: 1500; onTriggered: planet.release() }   // Hyprland did not move it
                SequentialAnimation {
                    id: bounce
                    PauseAnimation { id: birthDelay; duration: 0 }
                    NumberAnimation { target: planet; property: "born"; from: 0; to: 1; duration: Theme.duration(430); easing.type: Easing.OutBack; easing.overshoot: 2.4 }
                }

                Rectangle {
                    id: globe
                    x: -planet.size / 2; y: x; width: planet.size; height: width; radius: width / 2
                    scale: Math.max(0, planet.born) * (planet.lit ? 1.16 : 1)
                    Behavior on scale { enabled: planet.born === 1; NumberAnimation { duration: Theme.duration(120); easing.type: Easing.OutBack } }
                    color: Qt.tint(Theme.c("surface_alt"), planet.star ? Qt.alpha(planet.star.ink, 0.14) : "transparent")
                    border.width: planet.lit || planet.home.focused ? 2 : 1
                    border.color: planet.lit ? Theme.c("text") : planet.home.focused ? Theme.c("accent")
                                : Qt.alpha(planet.star ? planet.star.ink : Theme.c("border"), 0.6)
                    Image {
                        anchors.centerIn: parent
                        width: Math.round(planet.size * 0.62); height: width
                        sourceSize.width: 64; sourceSize.height: 64
                        source: planet.home.icon ? planet.home.icon.indexOf("/") === 0 ? "file://" + planet.home.icon
                              : "image://themeIcon/" + encodeURIComponent(planet.home.icon) : ""
                    }
                    Image {     // its night, always away from the sun
                        anchors.fill: parent
                        sourceSize.width: 96; sourceSize.height: 96
                        source: "image://astro/shade"
                        rotation: planet.star ? Math.atan2(planet.y - planet.star.y, planet.x - planet.star.x) * 180 / Math.PI : 0
                        opacity: planet.lit ? 0 : 1
                    }
                }
                Text {
                    readonly property real room: planet.home.of > 1 ? 2 * planet.reach * Math.sin(Math.PI / planet.home.of) - 6 : 116
                    visible: !!planet.star && planet.star.s.names && !planet.lit
                    // Two orbits turn at different paces: their names pass by each other.
                    width: Math.max(planet.size, Math.min(planet.star && planet.star.s.rings.length > 1 ? 78 : 116, room))
                    x: -width / 2; y: planet.size / 2 + 2
                    horizontalAlignment: Text.AlignHCenter
                    elide: Text.ElideRight
                    maximumLineCount: 1
                    textFormat: Text.PlainText
                    text: planet.home.label
                    color: Theme.c("text")
                    style: Text.Outline; styleColor: "#b0000000"
                    font.pixelSize: 11
                    opacity: Math.max(0, Math.min(1, planet.born * 2 - 1))
                }
            }
        }
        Image {     // the point where it all was, above what comes out of it
            id: spark
            property real size: 0
            anchors.centerIn: parent
            width: size * win.height; height: width
            sourceSize.width: 256; sourceSize.height: 256
            source: "image://astro/flash?ink=%23ffffff"
            visible: size > 0 && opacity > 0
        }
    }

    Rectangle {     // what is under the pointer, whole
        id: card
        objectName: "orbit-card"
        readonly property Item about: win.held ? win.lure : win.over
        readonly property real half: about ? about.half : 0
        visible: win.settled && win.choosing && !!about
        width: Math.min(340, Math.max(first.implicitWidth, second.implicitWidth) + 22)
        height: lines.implicitHeight + 12
        x: about ? Math.max(8, Math.min(win.width - width - 8, about.x - width / 2)) : 0
        y: !about ? 0 : about.y - half - height - 10 > 8 ? about.y - half - height - 10 : about.y + half + 10
        radius: Theme.r(8)
        color: Qt.alpha(Theme.c("surface"), 0.96)
        border.width: 1; border.color: Theme.c("border")
        Column {
            id: lines
            x: 11; y: 6
            width: parent.width - 22
            Text {
                id: first
                width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText
                text: !card.about ? "" : (win.held && win.held.star !== card.about ? "Mover a " : "") + card.about.called
                color: Theme.c("text"); font.pixelSize: 13; font.bold: true
            }
            Text {
                id: second
                width: parent.width; elide: Text.ElideRight; textFormat: Text.PlainText
                visible: text !== ""
                text: card.about ? card.about.detail : ""
                color: Theme.c("text_muted"); font.pixelSize: 12
            }
        }
    }

    Row {
        anchors.horizontalCenter: parent.horizontalCenter
        y: win.height - height - 14
        spacing: 18
        opacity: win.choosing && win.settled ? 0.85 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.duration(160) } }
        Repeater {
            model: [["Clic", "ir al sol o a la ventana"], ["Arrastra", "llevar un planeta a otro sol"], ["Esc", "salir"]]
            Row {
                required property var modelData
                spacing: 6
                Text { text: modelData[0]; color: Theme.c("text"); font.pixelSize: 12; font.bold: true }
                Text { text: modelData[1]; color: Theme.c("text_muted"); font.pixelSize: 12 }
            }
        }
    }

    MouseArea {
        id: hand
        objectName: "orbit-hand"
        anchors.fill: parent
        enabled: win.choosing
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton
        focus: true
        property Item pressedOn: null
        property point from
        cursorShape: win.held ? Qt.ClosedHandCursor : !win.over ? Qt.ArrowCursor
                   : win.over.address !== undefined ? Qt.OpenHandCursor : Qt.PointingHandCursor
        // Planets first, the closest one: they pass in front of the suns.
        function at(px, py) {
            var best = null, least = Infinity, i
            if (win.bang < 0.7) return null     // all of them are still in the same point
            for (i = 0; i < planets.count; i++) {
                var planet = planets.itemAt(i)
                var far = Math.hypot(px - planet.x, py - planet.y)
                if (!planet.waiting && planet.born > 0.7 && far < Math.max(17, planet.size / 2) + 4 && far < least) { best = planet; least = far }
            }
            for (i = 0; !best && i < stars.count; i++)
                if (stars.itemAt(i).touches(px, py)) best = stars.itemAt(i)
            return best
        }
        function look() {
            if (win.held) return
            win.over = pressed ? pressedOn : containsMouse ? at(mouseX, mouseY) : null
        }
        onPressed: function(mouse) {
            from = Qt.point(mouse.x, mouse.y)
            pressedOn = at(mouse.x, mouse.y)
            win.over = pressedOn
        }
        onPositionChanged: function(mouse) {
            if (!pressed) return
            if (!win.held) {
                if (!pressedOn || pressedOn.address === undefined
                        || Math.hypot(mouse.x - from.x, mouse.y - from.y) < 6) return
                win.held = pressedOn
            }
            win.held.take(mouse.x, mouse.y)
            var next = null
            for (var i = 0; !next && i < stars.count; i++)
                if (stars.itemAt(i).reaches(mouse.x, mouse.y)) next = stars.itemAt(i)
            win.lure = next
        }
        onReleased: function(mouse) {
            var planet = win.held, star = win.lure, hit = pressedOn
            pressedOn = null
            win.held = null; win.lure = null
            if (planet) {
                if (star && star !== planet.star) {
                    planet.wait()       // it stays there until Hyprland has moved it
                    CenterApi.orbitEvent(win.session, "move", star.key, planet.address)
                } else planet.release()
            } else if (hit && at(mouse.x, mouse.y) === hit) {
                if (hit.address !== undefined) win.goTo(hit)
                else win.go(hit)
            }
        }
        onCanceled: {
            if (win.held) win.held.release()
            pressedOn = null; win.held = null; win.lure = null
        }
        Keys.onPressed: function(event) {
            event.accepted = true
            if (event.key === Qt.Key_Escape) win.leave()
        }
    }
}
