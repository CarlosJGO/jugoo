import QtQuick
import QtQuick.Controls
import QtQuick.Shapes
import QtQuick.Window
import Jugoo.Center 1.0
import theme 1.0
import stage 1.0
import "components"
import "crono"

// Timer, stopwatch and alarms, opened with a right click on the clock. An
// ordinary window (pinned by its Hyprland rule): its ✕, Esc or another right
// click close it, and so does a click outside while a clock counts: then the
// time goes on beside the cat (bar/CronoChip.qml). The counting is in
// runtime/crono.py and goes on while it is closed.
Window {
    id: win
    objectName: "jugoo-qt-crono"
    title: "Jugoo Qt Crono"
    color: "transparent"
    transientParent: null
    flags: Qt.Window | Qt.FramelessWindowHint
    visible: false
    // host/crono.py places it with this same size.
    width: 320; height: 424
    minimumWidth: width; maximumWidth: width
    minimumHeight: height; maximumHeight: height

    readonly property var clock: CronoApi.counter
    readonly property bool countdown: CronoApi.mode === "timer"
    readonly property bool alarmMode: CronoApi.mode === "alarm"
    readonly property var alarms: CronoApi.alarms
    readonly property string ringingAlarm: CronoApi.ringingAlarm
    readonly property bool counting: CronoApi.timer.running || CronoApi.stopwatch.running
    // It had the keyboard since it opened: losing it now is a click outside.
    property bool hadFocus: false
    readonly property int seconds: clock ? clock.seconds : 0
    readonly property bool running: !!clock && clock.running
    readonly property bool ringing: CronoApi.ringing
    // The last ten seconds of a countdown are shown in another color.
    readonly property bool ending: countdown && (ringing || running && seconds <= 10)
    readonly property color ringInk: ringing ? Theme.c("error") : ending ? Theme.c("warning") : Theme.c("accent")

    property int part: 1            // selected wheel: hours, minutes, seconds
    property string typed: ""
    property int side: 1            // each blow comes from the other side
    readonly property var wheels: [hours, minutes, secs]
    readonly property var alarmWheels: [alarmHours, alarmMinutes]

    function present(focus) {
        if (emergence.leaving) emergence.play(false)
        visible = true
        raise()
        if (focus) { keys.forceActiveFocus(); activation.restart() }
    }
    // Its Hyprland rule gives it no focus on arrival (the alarm opens it too),
    // so it asks for it until it is on screen and has it.
    Timer {
        id: activation
        property int tries: 0
        interval: 80; repeat: true
        onRunningChanged: tries = 0
        onTriggered: {
            if (win.active || !win.visible || ++tries > 6) stop()
            else CronoApi.takeFocus()
        }
    }
    function dismiss() { endTyping(); hadFocus = false; activation.stop(); CronoApi.setWindowVisible(false); if (!visible || !emergence.leave()) visible = false }
    onActiveChanged: {
        if (active) { hadFocus = true; return }
        // A click outside sends a counting clock beside the cat. Stopped, or
        // while something rings or the time is being typed, it stays.
        if (hadFocus && visible && !emergence.leaving && counting && !ringing && !typing.running)
            dismiss()
    }

    function pick(index) { endTyping(); part = Math.max(0, Math.min(2, index)) }
    function type(digit) {
        if (wheels[part].turning) return
        clock.hold()
        typed += digit
        clock.setPart(part, parseInt(typed))
        // No second digit can follow a 6 in the minutes: go to the next wheel.
        if (typed.length === 2 || part > 0 && digit > 5) {
            typed = ""
            if (part < 2) part += 1
        }
        typing.restart()
    }
    function endTyping() {
        typed = ""
        if (typing.running) { typing.stop(); clock.release() }
    }
    function toggle() {
        endTyping()
        if (ringingAlarm) CronoApi.stopAlarm()
        else if (alarmMode) alarms.add()
        else if (ringing) clock.reset()
        else clock.toggle()
    }
    // A running clock waits while the time is being typed.
    Timer { id: typing; interval: 1200; onTriggered: { win.typed = ""; win.clock.release() } }

    onVisibleChanged: CronoApi.setWindowVisible(visible)
    Emerge {
        id: emergence
        objectName: "emerge"
        panel: card
        target: "crono"
        blurred: win.title
        onGone: win.visible = false
    }
    // Accepted: closing only hides it, and refusing would also cancel the quit of the whole process.
    onClosing: dismiss()
    Component.onCompleted: Theme.applyJson(CenterApi.themeJson)
    Connections {
        target: CenterApi
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
        function onCronoToggled(x, y) {
            if (win.visible && !emergence.leaving) { win.dismiss(); return }
            var bar = CenterApi.barScreen
            if (bar) emergence.open(x - bar.geometry.x, y - bar.geometry.y, win.width)
            win.present(true)
        }
    }
    Connections {
        target: CronoApi
        function onAlarm() { win.present(false) }
        function onModeChanged() { win.typed = ""; typing.stop() }
    }
    Connections {
        target: win.clock
        function onTicked() {
            if (!win.visible) return
            win.side = -win.side
            win.wheels.forEach(wheel => wheel.hit(win.side))
        }
    }

    GlassPanel {
        id: card
        anchors.fill: parent
        still: true

        FocusScope {
            id: keys
            anchors.fill: parent
            focus: true
            Keys.onPressed: event => {
                if (win.alarmMode) {
                    if (event.modifiers & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier)) return
                    if (event.key === Qt.Key_Up) alarmWheels[win.part % 2].step(1)
                    else if (event.key === Qt.Key_Down) alarmWheels[win.part % 2].step(-1)
                    else if (event.key === Qt.Key_Left || event.key === Qt.Key_Backtab) win.part = 0
                    else if (event.key === Qt.Key_Right || event.key === Qt.Key_Tab) win.part = 1
                    else if (event.isAutoRepeat) return
                    else if (event.key === Qt.Key_Space || event.key === Qt.Key_Return || event.key === Qt.Key_Enter) win.toggle()
                    else if (event.key === Qt.Key_Escape) win.dismiss()
                    else return
                    event.accepted = true
                    return
                }
                var digit = event.text.length === 1 ? "0123456789".indexOf(event.text) : -1
                if (event.modifiers & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier)) return
                if (digit >= 0) win.type(digit)
                else if (event.key === Qt.Key_Up) { win.endTyping(); win.wheels[win.part].step(1) }
                else if (event.key === Qt.Key_Down) { win.endTyping(); win.wheels[win.part].step(-1) }
                else if (event.key === Qt.Key_Left || event.key === Qt.Key_Backtab) win.pick(win.part - 1)
                else if (event.key === Qt.Key_Right || event.key === Qt.Key_Tab) win.pick(win.part + 1)
                else if (event.key === Qt.Key_Backspace || event.key === Qt.Key_Delete) {
                    win.typed = ""; win.clock.hold(); win.clock.setPart(win.part, 0); typing.restart()
                }
                else if (event.isAutoRepeat) return
                else if (event.key === Qt.Key_Space || event.key === Qt.Key_Return || event.key === Qt.Key_Enter) win.toggle()
                else if (event.key === Qt.Key_R) { win.endTyping(); win.clock.reset() }
                else if (event.key === Qt.Key_Escape) win.dismiss()
                else return
                event.accepted = true
            }

            // Any empty spot moves the window.
            MouseArea {
                objectName: "crono-drag"
                anchors.fill: parent
                onPressed: { keys.forceActiveFocus(); CenterApi.moveNoteWindow(win) }
            }

            Row {
                id: tabs
                spacing: 4
                Repeater {
                    model: [{mode: "timer", name: "Temporizador"}, {mode: "stopwatch", name: "Cronómetro"},
                            {mode: "alarm", name: "Alarmas"}]
                    AbstractButton {
                        id: tab
                        required property var modelData
                        readonly property bool current: CronoApi.mode === modelData.mode
                        objectName: "crono-tab:" + modelData.mode
                        focusPolicy: Qt.NoFocus
                        hoverEnabled: true
                        implicitHeight: 30
                        leftPadding: 9; rightPadding: 9
                        onClicked: { win.endTyping(); CronoApi.mode = modelData.mode }
                        contentItem: Text {
                            text: tab.modelData.name
                            color: tab.current ? Theme.c("text") : Theme.c("text_muted")
                            font.pixelSize: 12; font.weight: tab.current ? Font.DemiBold : Font.Normal
                            verticalAlignment: Text.AlignVCenter
                        }
                        background: Rectangle {
                            radius: Theme.r(10)
                            color: Theme.c("primary")
                            opacity: tab.current ? 0.2 : tab.hovered ? 0.1 : 0
                            Behavior on opacity { NumberAnimation { duration: Theme.duration(140) } }
                        }
                        Accessible.name: modelData.name
                    }
                }
            }
            ThemedButton {
                objectName: "crono-close"
                anchors.right: parent.right
                implicitHeight: 30; leftPadding: 7; rightPadding: 7
                focusPolicy: Qt.NoFocus
                iconName: "window-close-symbolic"
                Accessible.name: "Cerrar"
                onClicked: win.dismiss()
            }

            Item {
                id: dial
                visible: !win.alarmMode
                width: 290; height: 290
                anchors.horizontalCenter: parent.horizontalCenter
                y: 40

                // ── countdown: the ring that empties ──
                Shape {
                    objectName: "crono-ring"
                    anchors.fill: parent
                    visible: win.countdown
                    preferredRendererType: Shape.CurveRenderer
                    // It moves in jumps, one with each click.
                    property real remaining: win.ringing ? 1 : win.clock && win.clock.total > 0 ? win.seconds / win.clock.total : 0
                    id: ring
                    Behavior on remaining { enabled: win.visible; NumberAnimation { duration: Theme.duration(260); easing.type: Easing.OutBack; easing.overshoot: 1.2 } }
                    readonly property real shown: Math.max(0, Math.min(1, remaining))
                    ShapePath {
                        strokeWidth: 9; strokeColor: Qt.alpha(Theme.c("text_muted"), 0.18); fillColor: "transparent"
                        PathAngleArc { centerX: 145; centerY: 145; radiusX: 136; radiusY: 136; startAngle: 0; sweepAngle: 360 }
                    }
                    ShapePath {
                        strokeWidth: 9; strokeColor: ring.shown > 0 ? win.ringInk : "transparent"; fillColor: "transparent"
                        capStyle: ShapePath.RoundCap
                        PathAngleArc {
                            centerX: 145; centerY: 145; radiusX: 136; radiusY: 136
                            startAngle: -90 + 360 * (1 - ring.shown); sweepAngle: 360 * ring.shown
                        }
                    }
                    SequentialAnimation on opacity {
                        running: win.ringing && win.visible && Theme.animations
                        loops: Animation.Infinite
                        onRunningChanged: if (!running) ring.opacity = 1
                        NumberAnimation { to: 0.35; duration: 450; easing.type: Easing.InOutSine }
                        NumberAnimation { to: 1; duration: 450; easing.type: Easing.InOutSine }
                    }
                }
                // ── stopwatch: one mark for each second of the minute ──
                Repeater {
                    model: win.countdown ? 0 : 60
                    Item {
                        required property int index
                        anchors.fill: parent
                        rotation: index * 6
                        Rectangle {
                            readonly property bool lit: win.seconds > 0 && parent.index <= win.seconds % 60
                            anchors.horizontalCenter: parent.horizontalCenter
                            y: 5
                            width: 3; height: parent.index % 5 ? 7 : 12; radius: 1.5
                            antialiasing: true
                            color: lit ? Theme.c("accent") : Qt.alpha(Theme.c("text_muted"), 0.28)
                            Behavior on color { ColorAnimation { duration: Theme.duration(200) } }
                        }
                    }
                }

                Row {
                    anchors.centerIn: parent
                    TimeWheel {
                        id: hours
                        objectName: "crono-hours"
                        width: 68; height: 150; count: 100; unit: "horas"
                        value: Math.floor(win.seconds / 3600); selected: win.active && win.part === 0
                        ink: win.ending ? win.ringInk : Theme.c("text")
                        onPicked: win.pick(0)
                        onGrabbed: win.clock.hold()
                        onEdited: value => win.clock.setPart(0, value)
                        onReleased: win.clock.release()
                    }
                    Text { anchors.verticalCenter: parent.verticalCenter; text: ":"; color: Theme.c("text_muted"); font.pixelSize: 34; bottomPadding: 6 }
                    TimeWheel {
                        id: minutes
                        objectName: "crono-minutes"
                        width: 68; height: 150; unit: "min"
                        value: Math.floor(win.seconds / 60) % 60; selected: win.active && win.part === 1
                        ink: win.ending ? win.ringInk : Theme.c("text")
                        onPicked: win.pick(1)
                        onGrabbed: win.clock.hold()
                        onEdited: value => win.clock.setPart(1, value)
                        onReleased: win.clock.release()
                    }
                    Text { anchors.verticalCenter: parent.verticalCenter; text: ":"; color: Theme.c("text_muted"); font.pixelSize: 34; bottomPadding: 6 }
                    TimeWheel {
                        id: secs
                        objectName: "crono-seconds"
                        width: 68; height: 150; unit: "seg"
                        value: win.seconds % 60; selected: win.active && win.part === 2
                        ink: win.ending ? win.ringInk : Theme.c("text")
                        onPicked: win.pick(2)
                        onGrabbed: win.clock.hold()
                        onEdited: value => win.clock.setPart(2, value)
                        onReleased: win.clock.release()
                    }
                }
                // A stopped stopwatch also says the hundredths.
                Text {
                    objectName: "crono-hundredths"
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 46
                    visible: !win.countdown && !win.running && !!win.clock && !win.clock.pristine
                    text: "," + String(win.clock ? win.clock.hundredths : 0).padStart(2, "0") + " s"
                    color: Theme.c("accent"); font.pixelSize: 15; font.weight: Font.DemiBold
                }
            }


            // ── alarms: the time on two wheels, and the list ──
            Item {
                id: alarmView
                objectName: "crono-alarms"
                visible: win.alarmMode
                width: 290; height: 320
                anchors.horizontalCenter: parent.horizontalCenter
                y: 40

                // Ringing: the time, big and pulsing.
                Column {
                    id: ringingView
                    anchors.centerIn: parent
                    anchors.verticalCenterOffset: -20
                    visible: !!win.ringingAlarm
                    spacing: 6
                    SequentialAnimation on opacity {
                        running: !!win.ringingAlarm && win.visible && Theme.animations
                        loops: Animation.Infinite
                        onRunningChanged: if (!running) ringingView.opacity = 1
                        NumberAnimation { to: 0.4; duration: 450; easing.type: Easing.InOutSine }
                        NumberAnimation { to: 1; duration: 450; easing.type: Easing.InOutSine }
                    }
                    Image {
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: 40; height: 40; sourceSize.width: 40; sourceSize.height: 40
                        source: "image://themeIcon/alarm-symbolic?tint=" + encodeURIComponent(Theme.c("error"))
                    }
                    Text {
                        objectName: "crono-alarm-ringing"
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: win.ringingAlarm
                        color: Theme.c("error"); font.pixelSize: 64; font.weight: Font.DemiBold
                        font.features: ({ "tnum": 1 })
                    }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: "Alarma"; color: Theme.c("text_muted"); font.pixelSize: 14
                    }
                }

                Row {
                    id: alarmTime
                    visible: !win.ringingAlarm
                    anchors.horizontalCenter: parent.horizontalCenter
                    TimeWheel {
                        id: alarmHours
                        objectName: "crono-alarm-hours"
                        width: 68; height: 112; count: 24; unit: "hora"
                        value: win.alarms ? win.alarms.draftHour : 0; selected: win.active && win.part % 2 === 0
                        onPicked: win.part = 0
                        onEdited: value => win.alarms.setDraft(0, value)
                    }
                    Text { anchors.verticalCenter: parent.verticalCenter; text: ":"; color: Theme.c("text_muted"); font.pixelSize: 34; bottomPadding: 6 }
                    TimeWheel {
                        id: alarmMinutes
                        objectName: "crono-alarm-minutes"
                        width: 68; height: 112; unit: "min"
                        value: win.alarms ? win.alarms.draftMinute : 0; selected: win.active && win.part % 2 === 1
                        onPicked: win.part = 1
                        onEdited: value => win.alarms.setDraft(1, value)
                    }
                }

                ListView {
                    id: alarmList
                    objectName: "crono-alarm-list"
                    visible: !win.ringingAlarm
                    x: 0; y: 134; width: parent.width; height: parent.height - y
                    clip: true
                    spacing: 2
                    boundsBehavior: Flickable.StopAtBounds
                    model: win.alarms ? win.alarms.items : []
                    Text {
                        anchors.centerIn: parent
                        width: parent.width - 20
                        visible: alarmList.count === 0
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        text: "Elige la hora arriba y pulsa Agregar."
                        color: Theme.c("text_muted"); font.pixelSize: 12
                    }
                    delegate: Item {
                        id: row
                        required property var modelData
                        objectName: "crono-alarm:" + modelData.text
                        width: alarmList.width; height: 42
                        Rectangle {
                            anchors.fill: parent
                            radius: Theme.r(10)
                            color: Theme.c("primary")
                            opacity: rowHover.hovered ? 0.08 : 0
                            Behavior on opacity { NumberAnimation { duration: Theme.duration(140) } }
                        }
                        HoverHandler { id: rowHover }
                        Text {
                            anchors.left: parent.left; anchors.leftMargin: 10
                            anchors.verticalCenter: parent.verticalCenter
                            text: row.modelData.text
                            color: row.modelData.on ? Theme.c("text") : Theme.c("text_muted")
                            font.pixelSize: 24; font.weight: Font.DemiBold; font.features: ({ "tnum": 1 })
                        }
                        Row {
                            anchors.right: parent.right; anchors.rightMargin: 4
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 6
                            // Once or every day: a click switches.
                            AbstractButton {
                                id: repeat
                                objectName: "crono-alarm-repeat:" + row.modelData.text
                                anchors.verticalCenter: parent.verticalCenter
                                focusPolicy: Qt.NoFocus
                                hoverEnabled: true
                                implicitHeight: 24
                                leftPadding: 8; rightPadding: 8
                                onClicked: win.alarms.setRepeat(row.modelData.id, !row.modelData.repeat)
                                contentItem: Text {
                                    text: row.modelData.repeat ? "Cada día" : "Una vez"
                                    color: row.modelData.repeat ? Theme.c("primary") : Theme.c("text_muted")
                                    font.pixelSize: 11
                                    verticalAlignment: Text.AlignVCenter
                                }
                                background: Rectangle {
                                    radius: Theme.r(8)
                                    color: Theme.c("primary")
                                    opacity: row.modelData.repeat ? 0.18 : repeat.hovered ? 0.1 : 0
                                }
                                Accessible.name: row.modelData.repeat ? "Se repite cada día" : "Suena una vez"
                            }
                            // On / off.
                            AbstractButton {
                                id: onOff
                                objectName: "crono-alarm-on:" + row.modelData.text
                                anchors.verticalCenter: parent.verticalCenter
                                focusPolicy: Qt.NoFocus
                                implicitWidth: 34; implicitHeight: 18
                                checkable: true
                                checked: row.modelData.on
                                onClicked: win.alarms.setOn(row.modelData.id, checked)
                                background: Rectangle {
                                    radius: height / 2
                                    color: onOff.checked ? Theme.c("accent") : Qt.alpha(Theme.c("text_muted"), 0.3)
                                    Behavior on color { ColorAnimation { duration: Theme.duration(140) } }
                                    Rectangle {
                                        width: 14; height: 14; radius: 7
                                        y: 2; x: onOff.checked ? parent.width - width - 2 : 2
                                        color: Theme.c("background")
                                        Behavior on x { NumberAnimation { duration: Theme.duration(140); easing.type: Easing.OutCubic } }
                                    }
                                }
                                Accessible.name: checked ? "Alarma encendida" : "Alarma apagada"
                            }
                            ThemedButton {
                                objectName: "crono-alarm-remove:" + row.modelData.text
                                anchors.verticalCenter: parent.verticalCenter
                                implicitHeight: 28; leftPadding: 5; rightPadding: 5
                                focusPolicy: Qt.NoFocus
                                iconName: "window-close-symbolic"
                                Accessible.name: "Quitar la alarma de las " + row.modelData.text
                                onClicked: win.alarms.remove(row.modelData.id)
                            }
                        }
                    }
                }
            }

            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom
                spacing: 10
                visible: win.alarmMode
                ThemedButton {
                    objectName: "crono-snooze"
                    visible: !!win.ringingAlarm
                    focusPolicy: Qt.NoFocus
                    iconName: "alarm-symbolic"; text: "Posponer 5 min"
                    onClicked: CronoApi.snooze()
                }
                ThemedButton {
                    objectName: "crono-alarm-add"
                    focusPolicy: Qt.NoFocus
                    primary: true
                    iconName: win.ringingAlarm ? "media-playback-pause-symbolic" : "list-add-symbolic"
                    text: win.ringingAlarm ? "Parar" : "Agregar"
                    onClicked: win.toggle()
                }
            }
            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom
                spacing: 10
                visible: !win.alarmMode
                ThemedButton {
                    objectName: "crono-reset"
                    focusPolicy: Qt.NoFocus
                    iconName: "view-refresh-symbolic"; text: "Reiniciar"
                    enabled: !!win.clock && !win.clock.pristine
                    onClicked: { win.endTyping(); win.clock.reset() }
                }
                ThemedButton {
                    objectName: "crono-toggle"
                    focusPolicy: Qt.NoFocus
                    primary: true
                    iconName: win.running || win.ringing ? "media-playback-pause-symbolic" : "media-playback-start-symbolic"
                    text: win.ringing ? "Parar" : win.running ? "Pausar" : "Iniciar"
                    enabled: win.ringing || !win.countdown || !!win.clock && win.clock.total > 0
                    onClicked: win.toggle()
                }
            }
        }
    }
}
