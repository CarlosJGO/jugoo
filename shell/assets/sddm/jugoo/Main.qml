import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Effects
import QtQuick.Layouts
import QtQml

Item {
    id: root
    width: Screen.width
    height: Screen.height

    readonly property color bgColor: config.backgroundColor || "#04060E"
    readonly property color surfaceColor: config.surfaceColor || "#0B1020"
    readonly property color primaryColor: config.primaryColor || "#7C8CFF"
    readonly property color accentColor: config.accentColor || "#D946EF"
    readonly property color textColor: config.textColor || "#E8E9F2"
    readonly property color mutedColor: config.textMutedColor || "#9298B5"
    readonly property color errorColor: config.errorColor || "#FF6B8A"
    readonly property color dimColor: config.dimColor || bgColor
    readonly property real dimAmount: parseFloat(config.dimBackground || "0.45")
    readonly property real formOpacity: parseFloat(config.formOpacity || "0.55")
    readonly property int formRadius: parseInt(config.formRadius || "12")
    readonly property bool showAvatar: (config.showAvatar || "true") === "true"
    readonly property bool showClock: (config.showClock || "true") === "true"
    readonly property bool clock12h: (config.clock12h || "false") === "true"
    readonly property bool cropBackground: (config.backgroundFill || "crop") === "crop"
    readonly property string defaultUser: config.defaultUser || ""
    // Blur needs a GPU scene graph; without one the card is just translucent.
    readonly property bool effects: GraphicsInfo.api !== GraphicsInfo.Software
    readonly property real unit: Math.max(0.8, Math.min(1.6, height / 900))

    property int sessionIndex: sessionModel.lastIndex
    property string errorText: ""
    property bool busy: false

    function doLogin() {
        if (busy || usernameField.text.length === 0)
            return
        errorText = ""
        busy = true
        sddm.login(usernameField.text, passwordField.text, sessionIndex)
    }

    // First login ever: SDDM has no last session, so start on plain Hyprland.
    Instantiator {
        model: sessionModel
        delegate: QtObject {
            required property int index
            required property var model
            Component.onCompleted: {
                var file = String(model.file || "").split("/").pop()
                if (userModel.lastUser === "" && file === (config.defaultSession || ""))
                    root.sessionIndex = index
            }
        }
    }

    // ---- Background ----
    Item {
        id: backdrop
        anchors.fill: parent

        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.0; color: root.bgColor }
                GradientStop { position: 1.0; color: Qt.tint(root.bgColor, Qt.alpha(root.primaryColor, 0.22)) }
            }
        }
        Image {
            anchors.fill: parent
            source: config.background ? Qt.resolvedUrl(config.background) : ""
            visible: status === Image.Ready
            fillMode: root.cropBackground ? Image.PreserveAspectCrop : Image.PreserveAspectFit
            sourceSize.width: root.width
            asynchronous: true
            smooth: true
            opacity: visible ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 500 } }
        }
        Rectangle {
            anchors.fill: parent
            color: root.dimColor
            opacity: root.dimAmount
        }
        // Darker edges keep the clock and the bottom row readable on any picture.
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.alpha(root.bgColor, 0.55) }
                GradientStop { position: 0.35; color: "transparent" }
                GradientStop { position: 0.7; color: "transparent" }
                GradientStop { position: 1.0; color: Qt.alpha(root.bgColor, 0.7) }
            }
        }
    }

    // ---- Clock ----
    Column {
        visible: root.showClock
        anchors.horizontalCenter: parent.horizontalCenter
        y: root.height * 0.075
        opacity: form.opacity

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Qt.formatTime(clock.now, root.clock12h ? "h:mm AP" : "HH:mm")
            color: root.textColor
            font.pixelSize: 84 * root.unit
            font.weight: Font.Light
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: {
                var day = clock.now.toLocaleDateString(Qt.locale("es"), "dddd, d 'de' MMMM")
                return day.charAt(0).toUpperCase() + day.slice(1)
            }
            color: Qt.alpha(root.textColor, 0.8)
            font.pixelSize: 19 * root.unit
        }
    }
    Timer {
        id: clock
        property date now: new Date()
        interval: 1000
        running: root.showClock
        repeat: true
        onTriggered: now = new Date()
    }

    // ---- Login card ----
    Item {
        id: form
        readonly property real avatarSize: root.showAvatar ? 116 * root.unit : 0
        property real slide: 24
        property real shake: 0
        width: Math.min(380 * root.unit, root.width * 0.88)
        height: content.implicitHeight + avatarSize / 2 + 52 * root.unit
        x: (root.width - width) / 2 + shake
        y: (root.height - height) / 2 + (root.showClock ? root.height * 0.1 : avatarSize / 4) + slide
        opacity: 0

        ParallelAnimation {
            running: true
            NumberAnimation { target: form; property: "opacity"; to: 1; duration: 520; easing.type: Easing.OutCubic }
            NumberAnimation { target: form; property: "slide"; to: 0; duration: 620; easing.type: Easing.OutCubic }
        }
        SequentialAnimation {
            id: shakeAnimation
            NumberAnimation { target: form; property: "shake"; to: -12; duration: 55 }
            NumberAnimation { target: form; property: "shake"; to: 10; duration: 80 }
            NumberAnimation { target: form; property: "shake"; to: -6; duration: 75 }
            NumberAnimation { target: form; property: "shake"; to: 0; duration: 65 }
        }

        Loader {
            anchors.fill: parent
            active: root.effects
            sourceComponent: Item {
                ShaderEffectSource {
                    id: behind
                    anchors.fill: parent
                    sourceItem: backdrop
                    sourceRect: Qt.rect(form.x, form.y, form.width, form.height)
                    visible: false
                }
                Rectangle {
                    id: cardMask
                    anchors.fill: parent
                    radius: root.formRadius * 1.6
                    visible: false
                    layer.enabled: true
                }
                MultiEffect {
                    anchors.fill: parent
                    source: behind
                    autoPaddingEnabled: false
                    blurEnabled: true
                    blur: 1
                    blurMax: 56
                    saturation: 0.15
                    maskEnabled: true
                    maskSource: cardMask
                    maskThresholdMin: 0.5
                    maskSpreadAtMin: 1
                }
            }
        }
        Rectangle {
            anchors.fill: parent
            radius: root.formRadius * 1.6
            color: Qt.alpha(root.surfaceColor, root.formOpacity)
            border.width: 1
            border.color: Qt.alpha(root.textColor, 0.14)
        }

        // Avatar: half out of the card, with a ring in the theme's colors.
        Rectangle {
            id: avatar
            objectName: "avatar"
            readonly property bool pictured: picture.status === Image.Ready && usernameField.text === root.defaultUser
            visible: root.showAvatar
            width: form.avatarSize
            height: width
            radius: width / 2
            anchors.horizontalCenter: parent.horizontalCenter
            y: -height / 2
            gradient: Gradient {
                GradientStop { position: 0; color: root.primaryColor }
                GradientStop { position: 1; color: root.accentColor }
            }
            Rectangle {
                anchors.fill: parent
                anchors.margins: 3
                radius: width / 2
                color: root.surfaceColor
                Text {
                    anchors.centerIn: parent
                    visible: !avatar.pictured
                    text: (usernameField.text || "?").charAt(0).toUpperCase()
                    color: root.textColor
                    font.pixelSize: 44 * root.unit
                    font.weight: Font.Light
                }
                Image {
                    id: picture
                    anchors.fill: parent
                    anchors.margins: 2
                    // Already cropped to a circle by Jugoo when applying.
                    source: config.avatar ? Qt.resolvedUrl(config.avatar) : ""
                    visible: avatar.pictured
                    smooth: true
                    mipmap: true
                }
            }
        }

        ColumnLayout {
            id: content
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.margins: 28 * root.unit
            spacing: 14 * root.unit

            TextField {
                id: usernameField
                objectName: "username"
                Layout.fillWidth: true
                text: userModel.lastUser || root.defaultUser
                placeholderText: "Usuario"
                horizontalAlignment: TextInput.AlignHCenter
                color: root.textColor
                placeholderTextColor: root.mutedColor
                font.pixelSize: 23 * root.unit
                font.weight: Font.Medium
                selectByMouse: true
                selectionColor: root.primaryColor
                // Reads as a title; the line shows it can be edited.
                background: Rectangle {
                    anchors.bottom: parent.bottom
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: usernameField.activeFocus ? parent.width * 0.7 : usernameField.hovered ? parent.width * 0.4 : 0
                    height: 2
                    radius: 1
                    color: root.primaryColor
                    Behavior on width { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
                }
                onAccepted: passwordField.forceActiveFocus()
            }

            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 50 * root.unit
                radius: height / 2
                color: Qt.alpha(root.bgColor, 0.55)
                border.width: passwordField.activeFocus ? 2 : 1
                border.color: root.errorText ? root.errorColor
                              : passwordField.activeFocus ? root.primaryColor : Qt.alpha(root.textColor, 0.16)
                Behavior on border.color { ColorAnimation { duration: 160 } }

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 18 * root.unit
                    anchors.rightMargin: 5 * root.unit
                    spacing: 2

                    TextField {
                        id: passwordField
                        objectName: "password"
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        leftPadding: 0
                        enabled: !root.busy
                        placeholderText: "Contraseña"
                        echoMode: reveal.checked ? TextInput.Normal : TextInput.Password
                        passwordCharacter: "•"
                        color: root.textColor
                        placeholderTextColor: root.mutedColor
                        font.pixelSize: 16 * root.unit
                        verticalAlignment: TextInput.AlignVCenter
                        selectionColor: root.primaryColor
                        background: null
                        onAccepted: root.doLogin()
                        onTextEdited: root.errorText = ""
                    }
                    IconButton {
                        id: reveal
                        Layout.preferredWidth: 36 * root.unit
                        Layout.preferredHeight: 36 * root.unit
                        visible: passwordField.text.length > 0
                        checkable: true
                        focusPolicy: Qt.NoFocus
                        iconName: checked ? "eye-off" : "eye"
                        iconSize: 18 * root.unit
                        tint: root.textColor
                        text: checked ? "Ocultar contraseña" : "Mostrar contraseña"
                    }
                    AbstractButton {
                        id: enterButton
                        objectName: "enter"
                        Layout.preferredWidth: 40 * root.unit
                        Layout.preferredHeight: 40 * root.unit
                        enabled: !root.busy
                        hoverEnabled: true
                        Accessible.name: "Entrar"
                        onClicked: root.doLogin()
                        scale: down ? 0.92 : hovered || visualFocus ? 1.06 : 1
                        Behavior on scale { NumberAnimation { duration: 120 } }
                        background: Rectangle {
                            radius: height / 2
                            gradient: Gradient {
                                GradientStop { position: 0; color: root.primaryColor }
                                GradientStop { position: 1; color: root.accentColor }
                            }
                        }
                        contentItem: Item {
                            Image {
                                anchors.centerIn: parent
                                width: 20 * root.unit
                                height: width
                                sourceSize: Qt.size(48, 48)
                                source: "icons/enter.svg"
                                visible: !root.busy
                            }
                            BusyIndicator {
                                anchors.fill: parent
                                anchors.margins: 8
                                padding: 0
                                running: root.busy
                                palette.dark: "#ffffff"
                            }
                        }
                    }
                }
            }

            Text {
                objectName: "message"
                readonly property bool caps: typeof keyboard !== "undefined" && !!keyboard && keyboard.capsLock === true
                Layout.fillWidth: true
                // Always takes its line, so the card does not jump.
                text: root.errorText || (root.busy ? "Entrando…" : caps ? "Bloq Mayús está activado" : " ")
                color: root.errorText ? root.errorColor : root.mutedColor
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                font.pixelSize: 13 * root.unit
            }
        }
    }

    // ---- Bottom row ----
    ComboBox {
        id: sessionCombo
        objectName: "session"
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.margins: 28 * root.unit
        implicitWidth: 230 * root.unit
        implicitHeight: 42 * root.unit
        opacity: form.opacity
        model: sessionModel
        textRole: "name"
        currentIndex: root.sessionIndex
        onActivated: function (index) {
            root.sessionIndex = index
            passwordField.forceActiveFocus()
        }
        Accessible.name: "Sesión"

        contentItem: Text {
            leftPadding: 18 * root.unit
            text: sessionCombo.displayText
            color: root.textColor
            font.pixelSize: 14 * root.unit
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
        indicator: Image {
            x: sessionCombo.width - width - 14
            anchors.verticalCenter: parent.verticalCenter
            width: 18 * root.unit
            height: width
            sourceSize: Qt.size(48, 48)
            source: "icons/chevron.svg"
            rotation: sessionCombo.popup.visible ? 0 : 180
            opacity: 0.8
        }
        background: Rectangle {
            radius: height / 2
            color: Qt.alpha(root.surfaceColor, sessionCombo.hovered ? 0.85 : 0.6)
            border.width: 1
            border.color: sessionCombo.visualFocus ? root.primaryColor : Qt.alpha(root.textColor, 0.14)
        }
        delegate: ItemDelegate {
            id: option
            required property int index
            required property var model
            width: ListView.view ? ListView.view.width : 0
            highlighted: sessionCombo.highlightedIndex === index
            contentItem: Text {
                text: option.model.name
                color: root.textColor
                font.pixelSize: 14 * root.unit
                elide: Text.ElideRight
            }
            background: Rectangle {
                radius: 8
                color: option.highlighted ? Qt.alpha(root.primaryColor, 0.28) : "transparent"
            }
        }
        popup: Popup {
            y: -height - 8
            width: sessionCombo.width
            padding: 6
            contentItem: ListView {
                clip: true
                implicitHeight: Math.min(contentHeight, 300)
                model: sessionCombo.popup.visible ? sessionCombo.delegateModel : null
                currentIndex: sessionCombo.highlightedIndex
            }
            background: Rectangle {
                radius: 14
                color: root.surfaceColor
                border.width: 1
                border.color: Qt.alpha(root.textColor, 0.14)
            }
        }
    }

    Row {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 28 * root.unit
        spacing: 10
        opacity: form.opacity
        IconButton { iconName: "suspend"; text: "Suspender"; tint: root.textColor; rest: 0.1; onClicked: sddm.suspend() }
        IconButton { iconName: "reboot"; text: "Reiniciar"; tint: root.textColor; rest: 0.1; onClicked: sddm.reboot() }
        IconButton { iconName: "power"; text: "Apagar"; tint: root.errorColor; rest: 0.16; onClicked: sddm.powerOff() }
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            root.busy = false
            root.errorText = "Contraseña incorrecta"
            passwordField.text = ""
            passwordField.forceActiveFocus()
            shakeAnimation.restart()
        }
        function onLoginSucceeded() { root.errorText = "" }
    }

    Component.onCompleted: {
        if (usernameField.text.length > 0)
            passwordField.forceActiveFocus()
        else
            usernameField.forceActiveFocus()
    }
}
