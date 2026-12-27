import QtQuick
import QtQuick.Controls
import QtQuick.Effects
import QtQuick.Shapes
import org.kde.layershell 1.0 as LayerShell
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0
import "components"

// A revolver seen from behind: the apps are its rounds. The chosen one is always
// in front of the barrel. With the keys or the wheel the cylinder turns, chamber
// by chamber, until the next one gets there. With the pointer it is the other way
// round: the cylinder is held still, so that no app moves under the pointer, and
// the gun goes round it until it gets to the app. Launching it is pulling the
// trigger: the gun turns to the pointer and shoots the app that way.
Window {
    id: win
    objectName: "jugoo-qt-radial"
    title: "Jugoo Qt Radial Launcher"
    color: "transparent"
    visible: false
    flags: Qt.FramelessWindowHint
    transientParent: null
    width: state.monitor ? state.monitor.width : 800
    height: state.monitor ? state.monitor.height : 600
    LayerShell.Window.scope: "shell-radial-launcher"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom
                               | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
    LayerShell.Window.screen: CenterApi.radialScreen
    LayerShell.Window.keyboardInteractivity: visible ? LayerShell.Window.KeyboardInteractivityExclusive
                                                     : LayerShell.Window.KeyboardInteractivityNone

    property var state: ({})
    property var apps: []
    property var geometry: ({positions: [], origin_x: 400, origin_y: 300, center_x: 400, center_y: 300})
    property int selected: 0
    property string selectedId: ""
    property int session: -1
    property bool opening: false
    property bool dispatched: false
    property real progress: 0
    readonly property real animatedX: geometry.origin_x + (geometry.center_x - geometry.origin_x) * progress
    readonly property real animatedY: geometry.origin_y + (geometry.center_y - geometry.origin_y) * progress
    readonly property real sectorScale: 0.48 + 0.52 * progress
    readonly property real discRadius: apps.length ? Math.max.apply(null, (geometry.positions || []).map(function(p) { return p.outer_radius })) : 96

    // ---- The cylinder. `turn`: how far it is turned in the gun; `aimed`: where
    // it will stop, with the chosen app in front of the barrel. `aim`: where the
    // barrel points, 0 to the right; `bore`: where it will. `entry`: what is left
    // of its first spin.
    property real turn: 0
    property real aimed: 0
    property real aim: 0
    property real bore: 0
    property real entry: 0
    readonly property real spin: turn + entry + aim
    readonly property real sector: angleOf(selected).sweep
    function angleOf(index) {
        var p = (geometry.positions || [])[index]
        return p ? {middle: (p.start_angle + p.end_angle) / 2, sweep: p.end_angle - p.start_angle} : {middle: 0, sweep: 2 * Math.PI}
    }
    function select(index, way) {
        if (dispatched || !apps.length) return
        settle()
        if (index === selected) return
        selected = index
        turnTo(way)
    }
    function step(way) { select((selected + way + apps.length) % apps.length, way) }
    // way: 1 to the next, -1 to the previous one, 0 the short way round.
    function turnTo(way) {
        var left = wrap(-angleOf(selected).middle - aimed)
        if (way > 0 && left > 0.01) left -= 2 * Math.PI
        if (way < 0 && left < -0.01) left += 2 * Math.PI
        aimed += left
        go()
    }
    // The gun goes to the app instead. What the barrel advances, the cylinder goes
    // back in it: on the screen the cylinder stays where it is, all the way.
    function pivot(index) {
        revolve.stop()
        selected = index
        var left = wrap(angleOf(index).middle + turn)
        bore = aim + left
        aimed = turn - left
        go()
    }
    // To `aimed` and `bore` from wherever it is now, even halfway to another app.
    function go() {
        revolve.stop()
        engage()
        rollOver(bore)
        var chambers = Math.abs(aimed - turn) / sector
        var ms = state.duration > 0 && (!locked || Math.abs(bore - aim) > 0.01)
            ? Theme.duration(Math.min(260, 75 + 45 * chambers)) : 0
        if (locked) click()     // the other ring, already in line
        if (ms <= 0) { turn = aimed; aim = bore; return }
        // The same small bounce against the bolt however far it comes from. Both go
        // with the same curve: what `pivot` holds still depends on it.
        var curve = [0.3, 0.35, 0.5, 1 + 0.32 / Math.max(1, chambers), 1, 1]
        revolveTurn.to = aimed; revolveAim.to = bore
        revolveTurn.duration = revolveAim.duration = ms
        revolveTurn.easing.bezierCurve = revolveAim.easing.bezierCurve = curve
        revolve.start()
    }
    ParallelAnimation {
        id: revolve
        NumberAnimation { id: revolveTurn; target: win; property: "turn"; easing.type: Easing.BezierSpline }
        NumberAnimation { id: revolveAim; target: win; property: "aim"; easing.type: Easing.BezierSpline }
    }
    // To the left the gun is upside down: it rolls over, so that the sight is up.
    // Seen from here that only changes what is not the same on both sides.
    // Almost upright it stays as it was, not to roll with every small move.
    property bool over: false
    property real roll: over ? -1 : 1
    Behavior on roll { enabled: win.opening && win.state.duration > 0; NumberAnimation { duration: Theme.duration(110); easing.type: Easing.InOutSine } }
    function rollOver(angle) { if (Math.abs(Math.cos(angle)) > 0.12) over = Math.cos(angle) < 0 }

    // ---- The pointer. It chooses by moving, not by being there: when the menu opens
    // under it, or the keys turn the cylinder, a tremble must not change the app.
    property bool settled: true
    property point rest                 // where it was then
    // Opening: first comes where it was the last time, and only then where it is.
    property int lost: 2
    function settle() {
        settled = true
        rest = Qt.point(interaction.mouseX, interaction.mouseY)
    }
    function look(x, y) {
        if (dispatched || !opening || !apps.length) return
        if (settled) {
            if (lost > 0) { --lost; rest = Qt.point(x, y) }
            if (Math.hypot(x - rest.x, y - rest.y) < 6) return
            settled = false
        }
        if (entrance.running) return    // the apps are still going by: when it stops
        var index = under(x, y)
        // Out of the cylinder, or on the axle, the last one is still chosen.
        if (index >= 0 && index !== selected) pivot(index)
    }
    // The chosen app keeps a few pixels of its neighbours: on the line between two
    // the gun does not go back and forth.
    function under(x, y) {
        var index = hitTest(x, y), p = (geometry.positions || [])[selected]
        if (index < 0 || index === selected || !p) return index
        var slack = 4, dx = x - animatedX, dy = y - animatedY, radius = Math.hypot(dx, dy)
        var off = Math.abs(wrap(Math.atan2(dy, dx) - spin - (p.start_angle + p.end_angle) / 2))
        return radius >= p.inner_radius * sectorScale - slack && radius <= p.outer_radius * sectorScale + slack
            && (off - (p.end_angle - p.start_angle) / 2) * radius <= slack ? selected : index
    }
    // It sounds when a chamber falls into line with the barrel, not before.
    property int chambersLeft: 0
    property int way: 1
    property bool locked: true
    function countChambers() { return Math.ceil((aimed - turn) * way / sector - 0.02) }
    function engage() {
        way = turn < aimed ? 1 : -1
        chambersLeft = countChambers()
        locked = chambersLeft <= 0
    }
    onTurnChanged: {
        if (locked || !opening) return
        var left = countChambers()
        if (left >= chambersLeft) return
        chambersLeft = left
        locked = left <= 0
        click()
    }
    function click() {
        CenterApi.radialSound("change")
        if (state.duration > 0) pawl.restart()
    }
    property real lifted: 0             // the pawl, pushed out by a tooth
    NumberAnimation { id: pawl; target: win; property: "lifted"; from: 1; to: 0; duration: 70; easing.type: Easing.InQuad }

    // It comes in with a whole turn, which is the sound of spin.wav: its teeth go
    // by every 13 ms up to 185 ms, then farther and farther apart up to the last
    // one, at 387 ms. The menu answers all the while.
    readonly property int teeth: 23
    NumberAnimation {
        id: entrance
        target: win; property: "entry"; from: -2 * Math.PI; to: 0
        duration: 387
        easing.type: Easing.BezierSpline
        easing.bezierCurve: [0.159, 0.204, 0.319, 0.409, 0.478, 0.613, 0.652, 0.836, 0.826, 1, 1, 1]
        onFinished: if (interaction.containsMouse) win.look(interaction.mouseX, interaction.mouseY)
    }
    NumberAnimation { id: unwind; target: win; property: "entry"; easing.type: Easing.InQuad }

    // ---- The shot: it lasts what the menu takes to close, not a moment more.
    property string trigger: ""         // pulled, waiting for the gun to point
    property bool fired: false
    property real shot: 0
    readonly property real flash: fired ? Math.max(0, 1 - shot / 0.5) : 0
    // It kicks once the bullet is out: until then the barrel stays on its line.
    readonly property real kick: !fired || shot < 0.17 ? 0 : shot < 0.3 ? (shot - 0.17) / 0.13 : Math.pow((1 - shot) / 0.7, 2)
    NumberAnimation { id: shooting; target: win; property: "shot"; from: 0; to: 1 }
    function wrap(angle) { return Math.atan2(Math.sin(angle), Math.cos(angle)) }
    // Where the pointer is. On the axle, or not known yet: where it points already.
    function bearing() {
        var dx = interaction.mouseX - geometry.center_x, dy = interaction.mouseY - geometry.center_y
        return interaction.containsMouse && Math.hypot(dx, dy) > 24 ? Math.atan2(dy, dx) : aim
    }
    // The whole gun swings round to the pointer. An app that was clicked is there
    // already: it hardly moves, and it is the barrel that comes to it.
    function choose(newInstance, index) {
        if (dispatched || !opening || !apps.length) return
        dispatched = true
        trigger = newInstance ? "new_instance" : "activate"
        revolve.stop(); entrance.stop()
        locked = true
        turn += wrap(entry)
        entry = 0
        var by = wrap(bearing() - aim)
        if (index !== undefined && index !== selected) {
            selected = index
            var there = turn - by
            aimed = there + wrap(-angleOf(index).middle - there)
        }
        rememberSelection()
        engage()
        bore = aim + by
        rollOver(bore)
        var far = Math.max(Math.abs(by), Math.abs(aimed - turn))
        swing.ms = state.duration > 0 && far > 0.03 ? Theme.duration(Math.min(70, 30 + 14 * far)) : 0
        if (swing.ms <= 0) {
            aim = bore; turn = aimed
            shoot()
            return
        }
        swing.start()
    }
    // It gets there, is seen pointing for a couple of frames, and only then fires.
    SequentialAnimation {
        id: swing
        property int ms: 0
        ParallelAnimation {
            NumberAnimation { target: win; property: "aim"; to: win.bore; duration: swing.ms; easing.type: Easing.OutCubic }
            NumberAnimation { target: win; property: "turn"; to: win.aimed; duration: swing.ms; easing.type: Easing.OutCubic }
        }
        PauseAnimation { duration: 34 }
        onFinished: if (win.trigger) win.shoot()
    }
    function shoot() {
        var kind = trigger
        trigger = ""
        if (state.duration > 0) {
            shot = 0
            fired = true
            shooting.duration = state.duration
        }
        CenterApi.radialSound("shot")
        // This waits for the answer: the bullet leaves after it, not to skip its first frames.
        CenterApi.radialEvent(kind, apps[selected].id, false)
        if (fired) shooting.restart()
    }

    function rememberSelection() {
        if (apps.length && selected >= 0 && selected < apps.length)
            selectedId = apps[selected].id
    }
    function reload() {
        var next = JSON.parse(CenterApi.radialJson || "{}")
        if (next.visible && next.session !== session) {
            rememberSelection()
            state = next
            session = next.session
            apps = next.apps || []
            geometry = next.layout
            var found = apps.findIndex(function(app) { return app.id === selectedId })
            selected = found >= 0 ? found : Math.min(selected, Math.max(0, apps.length - 1))
            revolve.stop(); shooting.stop(); swing.stop(); entrance.stop(); unwind.stop()
            locked = true       // getting into place makes no sound
            turn = aimed = -angleOf(selected).middle
            aim = bore = entry = 0
            over = false
            settled = true
            lost = 2
            dispatched = fired = false
            trigger = ""
            shot = 0
            beam.aim(true)
            engage()
            CenterApi.radialSound("arm")
            CenterApi.prepareRadialWindow(win)
            boardRocket()
            visible = true
            interaction.forceActiveFocus()
        } else {
            state = next
        }
        opening = !!next.visible
        if (!opening) { trigger = ""; swing.stop() }
        if (opening && pad && !next.immediate) { boarding = true; lateBoarding.restart(); update(); ignite(false); return }
        boarding = false
        animateTo(opening ? 1 : 0, !!next.immediate)
        if (!opening) flyRocket(0, animation.duration)
    }
    function animateTo(target, immediate) {
        animation.stop()
        entrance.stop(); unwind.stop()
        if (target) CenterApi.radialSound("spin")
        animation.easing.type = opening && pad ? Easing.OutCubic : fired ? Easing.InCubic : Easing.InOutSine
        var duration = immediate ? 0 : Math.round((state.duration || 0) * (fired ? 1 : Math.abs(target - progress))
            // The time the rocket took to leave, so that the menu is not later for it.
            * (opening && pad ? 0.75 : 1))
        if (duration <= 0 || progress === target) {
            progress = target
            finish()
        } else {
            animation.from = progress
            animation.to = target
            animation.duration = duration
            animation.start()
            if (target) { entrance.start(); return }
            unwind.to = entry - 1.05
            unwind.duration = duration
            unwind.start()
        }
    }
    function finish() {
        if (!opening) {
            rememberSelection()
            visible = false
            landRocket()
        }
        if (session >= 0)
            CenterApi.radialEvent("finished", "", opening)
    }
    function closeRadial() {
        trigger = ""
        swing.stop()
        if (visible && opening) CenterApi.radialEvent("close", "", false)
    }
    function hitTest(x, y) {
        var dx = x - animatedX, dy = y - animatedY
        var radius = Math.sqrt(dx * dx + dy * dy)
        if (radius <= 36 * progress) return -1
        var angle = Math.atan2(dy, dx) - spin
        var positions = geometry.positions || []
        for (var i = 0; i < positions.length; ++i) {
            var p = positions[i]
            var middle = (p.start_angle + p.end_angle) / 2
            var delta = Math.atan2(Math.sin(angle - middle), Math.cos(angle - middle))
            if (radius <= p.outer_radius * sectorScale && Math.abs(delta) <= (p.end_angle - p.start_angle) / 2)
                return i
        }
        return -1
    }
    function light(name, ink) {
        return "image://themeIcon/jugoo-" + name + "-symbolic?tint=" + encodeURIComponent(ink)
    }
    function iconSource(icon) {
        if (!icon) return "image://themeIcon/application-x-executable"
        if (icon.indexOf("file:") === 0) return icon
        if (icon.indexOf("/") === 0) return "file://" + icon
        return "image://themeIcon/" + icon
    }
    // ---- The rocket: the bar's own icon flies to where the menu opens and
    // goes back when it closes. The disc opens while it is still on its way and
    // answers from the first moment: nobody waits for the rocket.
    property var pad: null              // its place in the bar; null: no flight
    property string rocketPicture: ""
    property bool framed: false
    property real flown: 0              // 0 in the bar, 1 at the center of the menu
    property real tail: 0               // the end of its trail, always behind
    function boardRocket() {
        if (Stage.out.radial) return    // opened again while it was coming back
        rocketFlight.stop()
        flown = tail = 0
        rocketPicture = ""
        framed = false
        pad = CenterApi.radialScreen === CenterApi.barScreen
            ? Stage.borrow("radial", function(url) { win.rocketPicture = url; win.ignite(false) }) : null
    }
    // On the first frame with the rocket ready, or without it if it is late.
    property bool boarding: false
    function ignite(late) {
        if (!boarding || !late && (!framed || !rocketPicture)) return
        boarding = false
        if (rocketPicture) { Stage.leave("radial"); flyRocket(1, Math.round((state.duration || 0) * 0.75)) }
        headStart.restart()
    }
    onFrameSwapped: if (!framed && visible) { framed = true; ignite(false) }
    Timer { id: lateBoarding; interval: 90; onTriggered: win.ignite(true) }
    Timer {
        id: headStart
        interval: Math.round((win.state.duration || 0) * 0.1)
        onTriggered: if (win.opening) win.animateTo(1, false)
    }
    function flyRocket(target, ms) {
        rocketFlight.stop()
        headStart.stop()
        if (!pad || !rocketPicture || ms <= 0) return
        rocketFlight.goal = target
        rocketFlight.ms = ms
        rocketFlight.start()
    }
    function landRocket() {
        boarding = false
        headStart.stop(); rocketFlight.stop()
        Stage.giveBack("radial")
        pad = null
        rocketPicture = ""
    }
    // It leaves along the bar and then dives to the center.
    function route(t) {
        var a = pad || {x: 0, y: 0}, c = {x: geometry.center_x, y: geometry.center_y}
        var bend = {x: a.x + (c.x - a.x) * 0.7, y: a.y + (c.y - a.y) * 0.12}
        var u = 1 - t
        return {x: u * u * a.x + 2 * u * t * bend.x + t * t * c.x, y: u * u * a.y + 2 * u * t * bend.y + t * t * c.y,
                dx: u * (bend.x - a.x) + t * (c.x - bend.x), dy: u * (bend.y - a.y) + t * (c.y - bend.y)}
    }
    ParallelAnimation {
        id: rocketFlight
        property real goal: 1
        property int ms: 0
        NumberAnimation { target: win; property: "flown"; to: rocketFlight.goal; duration: rocketFlight.ms; easing.type: rocketFlight.goal ? Easing.InOutSine : Easing.OutCubic }
        NumberAnimation { target: win; property: "tail"; to: rocketFlight.goal; duration: rocketFlight.ms * (rocketFlight.goal ? 2 : 1); easing.type: Easing.InOutSine }
    }
    onVisibleChanged: if (!visible) landRocket()
    Component.onDestruction: Stage.giveBack("radial")
    NumberAnimation {
        id: animation
        target: win; property: "progress"
        easing.type: Easing.InOutSine
        onFinished: win.finish()
    }
    Connections {
        target: CenterApi
        function onRadialJsonChanged() { win.reload() }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
    }
    Component.onCompleted: { Theme.applyJson(CenterApi.themeJson); reload() }
    onClosing: function(close) { close.accepted = false; closeRadial() }

    Rectangle {
        anchors.fill: parent
        color: Theme.c("backdrop", "#000000")
        opacity: 0.22 * win.progress
    }
    onSelectedChanged: beam.aim(false)
    Image {     // the flash lights the screen
        x: muzzle.at.x - width / 2; y: muzzle.at.y - height / 2
        width: 900; height: 900
        visible: win.flash > 0
        sourceSize.width: 256; sourceSize.height: 256
        source: win.light("glow", Theme.c("warning"))
        opacity: 0.4 * win.flash
    }
    // The app itself is the bullet: it goes out of the barrel, from under the gun.
    Item {
        objectName: "radial-bullet"
        readonly property var from: (win.geometry.positions || [])[win.selected]
        readonly property real size: from ? 1.25 * from.size : 0
        readonly property real dx: Math.cos(win.aim)
        readonly property real dy: Math.sin(win.aim)
        // Until it is out of the screen, and never slower than half of it.
        readonly property real range: Math.max(win.width / 2, Math.min(
            Math.abs(((dx > 0 ? win.width : 0) - win.geometry.center_x) / (dx || 1e-6)),
            Math.abs(((dy > 0 ? win.height : 0) - win.geometry.center_y) / (dy || 1e-6))))
        readonly property real flight: (range - win.discRadius + 2 * size) * win.shot
        visible: win.fired && win.shot < 1
        x: win.geometry.center_x + (win.discRadius + flight) * dx
        y: win.geometry.center_y + (win.discRadius + flight) * dy
        rotation: win.aim * 180 / Math.PI
        Rectangle {
            width: Math.min(300, parent.flight); height: parent.size * 0.45; radius: height / 2
            x: -width; y: -height / 2
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Qt.alpha(Theme.c("warning"), 0) }
                GradientStop { position: 1; color: Qt.alpha(Theme.c("warning"), 0.85) }
            }
        }
        Image {
            x: -width / 2; y: -height / 2
            width: parent.size * 1.1; height: width
            rotation: -parent.rotation
            fillMode: Image.PreserveAspectFit
            // The bore is narrower than the app.
            scale: 0.5 + 0.5 * Math.max(0, Math.min(1, (parent.flight - frame.reach) / 60))
            source: win.iconSource(win.apps[win.selected] ? win.apps[win.selected].icon : "")
            sourceSize: Qt.size(64, 64)
        }
    }
    // The whole gun, which kicks when it is fired.
    Item {
        anchors.fill: parent
        transform: [
            Rotation { origin.x: win.animatedX; origin.y: win.animatedY; angle: (win.over ? 9 : -9) * win.kick },
            Translate { x: -20 * win.kick * Math.cos(win.aim); y: -20 * win.kick * Math.sin(win.aim) }
        ]
        Item {
            x: win.animatedX; y: win.animatedY
            scale: win.sectorScale
            opacity: win.progress
            Image {
                readonly property real r: win.discRadius / 0.8
                x: -r; y: -r; width: 2 * r; height: 2 * r
                sourceSize.width: 256; sourceSize.height: 256
                source: win.light("atmosphere", Theme.c("primary"))
                opacity: 0.6
            }
            // The frame holds the barrel, and the pawl on top.
            Item {
                transform: Rotation { angle: win.aim * 180 / Math.PI }
                Shape {     // the sight goes down behind the barrel and comes out on the other side
                    visible: frame.visible
                    x: frame.x
                    transform: Scale { yScale: win.roll }
                    preferredRendererType: Shape.CurveRenderer
                    ShapePath {
                        strokeWidth: 1.5; strokeColor: Qt.alpha(Theme.c("primary"), 0.7); fillColor: Theme.c("surface_active")
                        joinStyle: ShapePath.RoundJoin
                        PathSvg { path: "M" + (frame.r + frame.reach - 9) + " -8 V-17 l3 -3 h3 V-8Z" }
                    }
                }
                Shape {
                    id: frame
                    objectName: "radial-barrel"
                    readonly property real r: win.discRadius
                    readonly property real reach: Math.round(38 + 0.12 * r)
                    readonly property real bow: 0.62    // half of the arc that holds the cylinder
                    function at(radius, angle) { return (radius * Math.cos(angle)).toFixed(2) + " " + (radius * Math.sin(angle)).toFixed(2) }
                    readonly property string outline: {
                        var o = r + 11, i = r + 3, a = Math.asin(14 / o)
                        return "M" + at(i, -bow) + "L" + at(o, -bow) + "A" + o + " " + o + " 0 0 1 " + at(o, -a)
                             + "L" + (r + reach - 9) + " -12 h9 V12 H" + (r + reach - 9) + "L" + at(o, a)
                             + "A" + o + " " + o + " 0 0 1 " + at(o, bow) + "L" + at(i, bow) + "A" + i + " " + i + " 0 0 0 " + at(i, -bow) + "Z"
                    }
                    visible: win.apps.length > 0
                    preferredRendererType: Shape.CurveRenderer
                    // It comes out from behind the cylinder.
                    x: -reach * (1 - win.progress)
                    ShapePath {
                        strokeWidth: 1.5; strokeColor: Qt.alpha(Theme.c("primary"), 0.7)
                        joinStyle: ShapePath.RoundJoin
                        fillGradient: LinearGradient {
                            // The light comes from above, whichever side that is.
                            readonly property real side: win.roll < 0 ? Math.min(-0.2, win.roll) : Math.max(0.2, win.roll)
                            x1: 0; y1: -20 * side; x2: 0; y2: 16 * side
                            GradientStop { position: 0; color: Theme.c("surface_active") }
                            GradientStop { position: 0.4; color: Qt.tint(Theme.c("surface_active"), Qt.alpha(Theme.c("primary"), 0.45)) }
                            GradientStop { position: 1; color: Theme.c("background") }
                        }
                        PathSvg { path: frame.outline }
                    }
                }
                Rectangle {     // the rib along the barrel
                    visible: frame.visible
                    x: frame.x + frame.r + 17; y: -6 * win.roll - height / 2
                    width: frame.reach - 29; height: 1
                    color: Qt.alpha(Theme.c("text"), 0.28)
                }
                Item {
                    visible: frame.visible
                    rotation: (win.roll < 0 ? 1 : -1) * (frame.bow * 180 / Math.PI + 5)
                    opacity: Math.abs(win.roll)
                    Rectangle {
                        // While it spins in, it chatters with the teeth.
                        x: frame.r - 1 + 5 * (entrance.running ? 1 - (-win.entry / (2 * Math.PI) * win.teeth) % 1 : win.lifted); y: -4
                        width: 14; height: 8; radius: 3
                        color: Theme.c(win.locked ? "accent" : "surface_active")
                        border.width: 1.5; border.color: Qt.alpha(Theme.c("primary"), 0.8)
                    }
                }
            }
            // The steel, with the flutes cut out: they are really holes.
            Item {
                x: -win.discRadius; y: -win.discRadius
                width: 2 * win.discRadius; height: width
                layer.enabled: win.visible
                layer.effect: MultiEffect { autoPaddingEnabled: false; maskEnabled: true; maskSource: stencil }
                ThemeSurface {
                    objectName: "radial-disc"
                    width: parent.width; height: width
                    radius: width / 2
                }
                Shape {     // the light is still while the metal turns under it
                    anchors.fill: parent
                    ShapePath {
                        strokeWidth: -1
                        fillGradient: ConicalGradient {
                            centerX: win.discRadius; centerY: win.discRadius; angle: 20
                            GradientStop { position: 0; color: Qt.alpha(Theme.c("primary"), 0) }
                            GradientStop { position: 0.14; color: Qt.alpha(Theme.c("primary"), 0.26) }
                            GradientStop { position: 0.3; color: Qt.alpha(Theme.c("primary"), 0) }
                            GradientStop { position: 0.5; color: Qt.alpha(Theme.c("primary"), 0) }
                            GradientStop { position: 0.64; color: Qt.alpha(Theme.c("primary"), 0.18) }
                            GradientStop { position: 0.8; color: Qt.alpha(Theme.c("primary"), 0) }
                            GradientStop { position: 1; color: Qt.alpha(Theme.c("primary"), 0) }
                        }
                        PathAngleArc { centerX: win.discRadius; centerY: win.discRadius; radiusX: win.discRadius; radiusY: radiusX; startAngle: 0; sweepAngle: 360 }
                    }
                }
            }
            Item {
                id: stencil
                width: 2 * win.discRadius; height: width
                visible: false
                layer.enabled: win.visible
                Shape {
                    x: win.discRadius; y: win.discRadius
                    transformOrigin: Item.TopLeft   // a Shape is as big as its path
                    rotation: win.spin * 180 / Math.PI
                    preferredRendererType: Shape.CurveRenderer
                    ShapePath { strokeWidth: -1; fillColor: "white"; PathSvg { path: drum.outline } }
                }
            }
            // What turns: the rim, the chambers and the star of the ratchet.
            Item {
                id: drum
                objectName: "radial-drum"
                rotation: win.spin * 180 / Math.PI
                // A flute between every two chambers of the outer ring (and never less than five).
                readonly property string outline: {
                    var positions = win.geometry.positions || [], r = win.discRadius
                    var last = positions.length ? positions[positions.length - 1] : null
                    var count = last ? Math.round(2 * Math.PI / (last.end_angle - last.start_angle)) : 6
                    count *= Math.ceil(5 / count)
                    var pitch = 2 * Math.PI / count, f = Math.min(0.13 * r, 0.2 * r * pitch), half = f / r
                    var start = (last ? last.start_angle : 0), d = "M" + frame.at(r, start + half)
                    for (var i = 1; i <= count; ++i) {
                        var a = start + i * pitch
                        d += "A" + r + " " + r + " 0 0 1 " + frame.at(r, a - half) + "A" + f + " " + f + " 0 0 0 " + frame.at(r, a + half)
                    }
                    return d + "Z"
                }
                readonly property string star: {
                    var positions = win.geometry.positions || []
                    if (!positions.length) return ""
                    var pitch = positions[0].end_angle - positions[0].start_angle
                    var count = Math.round(2 * Math.PI / pitch), more = Math.ceil(5 / count), d = ""
                    count *= more; pitch /= more
                    for (var i = 0; i < count; ++i) {
                        var a = positions[0].start_angle + i * pitch
                        d += (i ? "A38 38 0 0 1 " : "M") + frame.at(38, a - 0.26 * pitch) + "L" + frame.at(45, a) + "L" + frame.at(38, a + 0.05 * pitch)
                    }
                    return d + "A38 38 0 0 1 " + frame.at(38, positions[0].start_angle - 0.26 * pitch) + "Z"
                }
                Shape {
                    preferredRendererType: Shape.CurveRenderer
                    ShapePath {
                        strokeWidth: 1.5; strokeColor: Qt.alpha(Theme.c("primary"), 0.65); fillColor: "transparent"
                        joinStyle: ShapePath.RoundJoin
                        PathSvg { path: drum.outline }
                    }
                    ShapePath {
                        strokeWidth: 1; strokeColor: Qt.alpha(Theme.c("primary"), 0.6); fillColor: Theme.c("surface_active")
                        joinStyle: ShapePath.RoundJoin
                        PathSvg { path: drum.star }
                    }
                }
                Repeater {
                    model: win.geometry.positions || []
                    delegate: Rectangle {
                        required property var modelData
                        // As wide as its neighbours and its ring let it.
                        width: Math.min(modelData.size + 11, modelData.size + 4 + 0.12 * (modelData.outer_radius - modelData.inner_radius))
                        height: width; radius: width / 2
                        x: modelData.center_x - win.geometry.center_x - width / 2
                        y: modelData.center_y - win.geometry.center_y - width / 2
                        color: Qt.alpha(Theme.c("background"), 0.8)
                        border.width: 1.5; border.color: Qt.alpha(Theme.c("primary"), 0.55)
                    }
                }
            }
            // Light over the wedge in line with the barrel: the apps come to it.
            Shape {
                id: beam
                objectName: "radial-beam"
                property real sweep: 0
                property real inner: 0
                property real outer: 1
                property bool still: true
                function aim(jump) {
                    var p = (win.geometry.positions || [])[win.selected]
                    if (!p) return
                    still = jump
                    sweep = p.end_angle - p.start_angle
                    inner = p.inner_radius
                    outer = p.outer_radius
                    still = false
                }
                readonly property bool glides: !still && Theme.animations
                Behavior on sweep { enabled: beam.glides; NumberAnimation { duration: Theme.duration(170); easing.type: Easing.OutCubic } }
                Behavior on inner { enabled: beam.glides; NumberAnimation { duration: Theme.duration(170); easing.type: Easing.OutCubic } }
                Behavior on outer { enabled: beam.glides; NumberAnimation { duration: Theme.duration(170); easing.type: Easing.OutCubic } }
                readonly property real r: win.discRadius
                readonly property real from: -sweep / 2
                readonly property real to: from + sweep
                readonly property color ink: Theme.c("accent")
                visible: win.apps.length > 0
                preferredRendererType: Shape.CurveRenderer
                x: -r; y: -r; width: 2 * r; height: 2 * r
                rotation: win.aim * 180 / Math.PI
                ShapePath {
                    strokeWidth: -1
                    fillGradient: RadialGradient {
                        centerX: beam.r; centerY: beam.r; focalX: beam.r; focalY: beam.r
                        centerRadius: Math.max(1, beam.outer); focalRadius: 0
                        GradientStop { position: 0; color: Qt.alpha(beam.ink, 0.05) }
                        GradientStop { position: Math.min(0.9, beam.inner / Math.max(1, beam.outer)); color: Qt.alpha(beam.ink, 0.08) }
                        GradientStop { position: 1; color: Qt.alpha(beam.ink, 0.5) }
                    }
                    PathAngleArc {
                        centerX: beam.r; centerY: beam.r
                        radiusX: beam.outer; radiusY: beam.outer
                        startAngle: beam.from * 180 / Math.PI
                        sweepAngle: beam.sweep * 180 / Math.PI
                    }
                    PathLine {
                        x: beam.r + beam.inner * Math.cos(beam.to)
                        y: beam.r + beam.inner * Math.sin(beam.to)
                    }
                    PathAngleArc {
                        moveToStart: false
                        centerX: beam.r; centerY: beam.r
                        radiusX: beam.inner; radiusY: beam.inner
                        startAngle: beam.to * 180 / Math.PI
                        sweepAngle: -beam.sweep * 180 / Math.PI
                    }
                    PathLine {
                        x: beam.r + beam.outer * Math.cos(beam.from)
                        y: beam.r + beam.outer * Math.sin(beam.from)
                    }
                }
                // The horizon: the bright edge the light comes from.
                ShapePath {
                    strokeWidth: 2.5; strokeColor: beam.ink; fillColor: "transparent"
                    capStyle: ShapePath.RoundCap
                    PathAngleArc {
                        centerX: beam.r; centerY: beam.r
                        radiusX: beam.outer - 1; radiusY: beam.outer - 1
                        startAngle: beam.from * 180 / Math.PI
                        sweepAngle: beam.sweep * 180 / Math.PI
                    }
                }
            }
            // At the mouth of the barrel.
            Item {
                rotation: win.aim * 180 / Math.PI
                Item {
                    id: muzzle
                    readonly property var at: ({x: win.animatedX + (frame.r + frame.reach) * win.sectorScale * Math.cos(win.aim),
                                                y: win.animatedY + (frame.r + frame.reach) * win.sectorScale * Math.sin(win.aim)})
                    x: frame.r + frame.reach
                    visible: win.fired
                    Repeater {
                        model: 5
                        Image {
                            required property int index
                            width: 22 + (34 + 16 * (index % 3)) * win.shot; height: width
                            x: (10 + 17 * index) * win.shot - width / 2
                            y: (index % 2 ? -1 : 1) * 7 * index * win.shot - 24 * win.shot * win.shot - height / 2
                            sourceSize.width: 96; sourceSize.height: 96
                            source: win.light("glow", Theme.c("text_muted"))
                            opacity: 0.5 * Math.min(1, 5 * win.shot) * (1 - win.shot)
                        }
                    }
                    Shape {
                        transformOrigin: Item.TopLeft
                        scale: 0.55 + 0.6 * Math.min(1, win.shot / 0.2)
                        opacity: Math.min(1, 1.6 * win.flash)
                        preferredRendererType: Shape.CurveRenderer
                        ShapePath {
                            strokeWidth: -1; fillColor: Theme.c("warning")
                            PathSvg { path: "M-4 -9 L6 -44 L16 -17 L50 -40 L40 -12 L112 0 L40 12 L50 40 L16 17 L6 44 L-4 9Z" }
                        }
                        ShapePath {
                            strokeWidth: -1; fillColor: "white"
                            PathSvg { path: "M-3 -6 L8 -20 L15 -8 L30 -16 L27 -5 L68 0 L27 5 L30 16 L15 8 L8 20 L-3 6Z" }
                        }
                    }
                }
            }
        }
        // The rounds: they come out of the axle into their chambers, and stay upright.
        Repeater {
            model: win.geometry.positions || []
            delegate: Item {
                id: round
                required property var modelData
                required property int index
                readonly property bool chosen: index === win.selected
                readonly property real dx: modelData.center_x - win.geometry.center_x
                readonly property real dy: modelData.center_y - win.geometry.center_y
                width: modelData.size * win.sectorScale
                height: width
                x: win.animatedX + (dx * Math.cos(win.spin) - dy * Math.sin(win.spin)) * win.progress - width / 2
                y: win.animatedY + (dx * Math.sin(win.spin) + dy * Math.cos(win.spin)) * win.progress - height / 2
                opacity: win.progress
                visible: !(chosen && win.fired)     // it is the bullet
                Image {
                    anchors.centerIn: parent
                    width: parent.width * 2; height: width
                    sourceSize.width: 96; sourceSize.height: 96
                    source: win.light("glow", Theme.c("accent"))
                    opacity: round.chosen ? 0.55 : 0
                    visible: opacity > 0
                    Behavior on opacity { enabled: Theme.animations; NumberAnimation { duration: Theme.duration(150) } }
                }
                Image {
                    anchors.fill: parent
                    scale: round.chosen ? 1.16 : 1
                    Behavior on scale { enabled: Theme.animations; NumberAnimation { duration: Theme.duration(150); easing.type: Easing.OutBack } }
                    source: win.iconSource(win.apps[round.index] ? win.apps[round.index].icon : "")
                    fillMode: Image.PreserveAspectFit
                    sourceSize: Qt.size(Math.ceil(round.modelData.size * 1.16 * win.screen.devicePixelRatio),
                                        Math.ceil(round.modelData.size * 1.16 * win.screen.devicePixelRatio))
                }
            }
        }
        // The axle is still the planet the rocket goes into, with the name of the chosen app.
        Item {
            x: win.animatedX - 36; y: win.animatedY - 36
            width: 72; height: 72
            visible: win.apps.length > 0
            scale: win.progress
            opacity: win.progress
            Image {
                anchors.centerIn: parent
                width: 116; height: 116
                sourceSize.width: 128; sourceSize.height: 128
                source: win.light("glow", Theme.c("accent"))
                opacity: 0.5
            }
            Rectangle {
                anchors.fill: parent
                radius: 36
                color: Theme.c("background")
                border.width: 1; border.color: Qt.alpha(Theme.c("accent"), 0.45)
            }
            Image {
                anchors.fill: parent
                sourceSize.width: 144; sourceSize.height: 144
                source: win.light("planet", Theme.c("accent"))
            }
            Text {
                anchors.centerIn: parent
                width: 60
                readonly property var app: win.apps[win.selected]
                text: app ? app.name : ""
                color: Theme.c("text")
                font.pixelSize: 10; font.weight: Font.DemiBold
                wrapMode: Text.Wrap
                maximumLineCount: 2
                elide: Text.ElideRight
                horizontalAlignment: Text.AlignHCenter
            }
        }
    }
    Text {
        visible: !win.apps.length
        x: win.animatedX - width / 2; y: win.animatedY - height / 2
        width: 150
        scale: win.progress; opacity: win.progress
        text: "Sin aplicaciones fijadas"
        color: Theme.c("text_muted"); font.pixelSize: 12
        wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter
    }
    Repeater {
        objectName: "radial-trail"
        model: win.pad ? 24 : 0
        Image {
            required property int index
            readonly property real share: (index + 1) / 24      // 1 next to the rocket
            readonly property var place: win.route(win.tail + (win.flown - win.tail) * share)
            visible: Math.abs(win.flown - win.tail) > 0.01
            width: 10 + 26 * share; height: width
            x: place.x - width / 2; y: place.y - height / 2
            sourceSize.width: 96; sourceSize.height: 96
            source: win.light("glow", Theme.c(index % 4 ? "accent" : "warning"))
            opacity: 0.7 * share
        }
    }
    Image {
        id: rocket
        objectName: "radial-rocket"
        readonly property var place: win.route(win.flown)
        // The icon is drawn with its nose at 42 degrees; on the pad it stays so.
        readonly property real course: {
            var turn = Math.atan2(place.dx, -place.dy) * 180 / Math.PI - 42 + (rocketFlight.goal ? 0 : 180)
            turn = turn - 360 * Math.round(turn / 360)
            return turn * Math.min(1, win.flown / 0.16)
        }
        visible: !!win.pad && !!win.rocketPicture && opacity > 0
        width: win.pad ? win.pad.width : 0; height: win.pad ? win.pad.height : 0
        x: place.x - width / 2; y: place.y - height / 2
        rotation: course
        // Nearer in the middle of its way; at the end it goes into the planet.
        scale: 1 + 0.9 * Math.sin(Math.PI * Math.min(1, win.flown)) - 0.4 * win.flown
        opacity: win.flown > 0.88 ? (1 - win.flown) / 0.12 : 1
        source: win.rocketPicture
        smooth: true
    }
    MouseArea {
        id: interaction
        anchors.fill: parent
        focus: true
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        enabled: win.opening
        onPositionChanged: function(mouse) { win.look(mouse.x, mouse.y) }
        // One notch of the wheel, one chamber.
        property real rolled: 0
        onWheel: function(wheel) {
            rolled += wheel.angleDelta.y
            while (Math.abs(rolled) >= 120) {
                var way = rolled > 0 ? -1 : 1
                rolled += 120 * way
                win.step(way)
            }
        }
        onClicked: function(mouse) {
            var index = win.under(mouse.x, mouse.y)
            if (index < 0) {
                if (mouse.button === Qt.LeftButton) win.closeRadial()
            } else {
                win.choose(mouse.button === Qt.RightButton, index)
            }
        }
        Keys.onPressed: function(event) {
            if (event.key === Qt.Key_Escape) win.closeRadial()
            else if ([Qt.Key_Right, Qt.Key_Down, Qt.Key_Left, Qt.Key_Up].indexOf(event.key) >= 0) {
                win.step(event.key === Qt.Key_Right || event.key === Qt.Key_Down ? 1 : -1)
            } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) win.choose(false)
            else return
            event.accepted = true
        }
    }
}
