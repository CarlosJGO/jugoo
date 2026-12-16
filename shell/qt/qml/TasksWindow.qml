import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Jugoo.Center 1.0
import theme 1.0
import "components"
import "network"

// Tasks panel anchored to the bar button. Sections come computed from Python
// (shell/servicios/tareas/panel.py); AIDYC only reads the local cache here and
// syncs when Jugoo starts, after login, or when the user presses Sync.
AnchoredPanelWindow {
    id: win
    panelView: "tasks"
    panelPlacement: placement
    objectName: "jugoo-qt-tasks"
    title: "Jugoo Qt Tasks Panel"
    color: "transparent"
    visible: false
    width: placement.popup_width || 380
    height: sizing.height
    minimumWidth: width
    maximumWidth: width
    minimumHeight: 100
    maximumHeight: sizing.maximumHeight
    PanelSizing {
        id: sizing
        objectName: "panel-sizing"
        window: win
        view: "tasks"
        naturalHeight: outer.implicitHeight + 28
        maximumHeight: placement.popup_max_height || placement.popup_height || 640
    }
    property var placement: ({})
    property var state: ({sections: [], aidyc: {enabled: false}, categories: [], priorities: []})
    property string feedback: ""
    // Composer: "" closed · "new" · <task id>
    property string editing: ""
    property string repeat: "none"
    property var expanded: ({})
    readonly property var aidyc: state.aidyc || ({enabled: false})
    readonly property bool aidycMode: state.source === "aidyc"
    readonly property bool needsLogin: aidycMode && !!aidyc.needs_login

    function reload() {
        try { state = JSON.parse(CenterApi.tasksJson || "{}") } catch (e) { state = {sections: []} }
    }
    function act(kind, data) {
        feedback = CenterApi.tasksAction(kind, JSON.stringify(data || {}))
        return feedback === ""
    }
    function pad(n) { return (n < 10 ? "0" : "") + n }
    function shiftDate(iso, days) {
        var p = (iso || state.today || "").split("-")
        var d = new Date(+p[0], +p[1] - 1, +p[2])
        d.setDate(d.getDate() + days)
        return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate())
    }
    function indexOfId(list, id) {
        for (var i = 0; i < (list || []).length; i++)
            if (list[i].id === id) return i
        return -1
    }
    function openComposer(row) {
        feedback = ""
        var e = row ? (row.edit || {}) : {}
        editing = row ? row.id : "new"
        repeat = e.repeat || "none"
        titleField.text = e.title || ""
        notesField.text = e.notes || ""
        dueField.text = e.due_date || (row ? "" : state.today || "")
        monthDay.value = e.month_day || new Date().getDate()
        categoryBox.currentIndex = Math.max(0, indexOfId(categoryBox.model, e.category_id || ""))
        priorityBox.currentIndex = Math.max(0, indexOfId(priorityBox.model, e.priority_id || ""))
        assigneeBox.currentIndex = Math.max(0, indexOfId(aidyc.users || [], e.assignee || ""))
        Qt.callLater(function() { titleField.forceActiveFocus() })
    }
    function saveComposer() {
        if (!titleField.text.trim()) { titleField.forceActiveFocus(); return }
        var data = {
            id: editing === "new" ? "" : editing,
            title: titleField.text, notes: notesField.text, repeat: repeat,
            due_date: repeat === "none" ? dueField.text.trim() : "",
            month_day: monthDay.value,
            category_id: (categoryBox.model[categoryBox.currentIndex] || {}).id || "",
            priority_id: (priorityBox.model[priorityBox.currentIndex] || {}).id || "",
            assignee: aidycMode ? (((aidyc.users || [])[assigneeBox.currentIndex] || {}).id || "") : ""
        }
        if (act("save", data)) editing = ""
    }
    function present() {
        fade.stop()
        panel.opacity = 1
        feedback = ""
        editing = ""
        expanded = ({})
        placement = JSON.parse(CenterApi.tasksAnchorJson || "{}")
        reload()
        visible = true
        raise()
        requestActivate()
        Qt.callLater(function() { panel.forceActiveFocus() })
    }
    function dismiss() {
        if (CenterApi.animateClose && CenterApi.view === "tasks") { panel.opacity = 0; fade.restart() }
        else { fade.stop(); visible = false }
    }
    onClosing: function(close) { close.accepted = false; CenterApi.requestHide() }
    Timer { id: fade; interval: Theme.animMs; onTriggered: win.visible = false }
    Connections {
        target: CenterApi
        function onTasksJsonChanged() { win.reload() }
        function onTasksAnchorJsonChanged() { win.placement = JSON.parse(CenterApi.tasksAnchorJson || "{}") }
        function onVisibleChanged() { if (CenterApi.visible && CenterApi.view === "tasks") win.present(); else win.dismiss() }
        function onViewChanged() { if (CenterApi.visible && CenterApi.view === "tasks") win.present(); else win.dismiss() }
        function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) }
    }
    Component.onCompleted: { Theme.applyJson(CenterApi.themeJson); reload() }

    component Tab: NetworkButton {
        property bool active: false
        Layout.fillWidth: true
        implicitHeight: 30
        primary: active
    }
    // Themed ComboBox over [{id, label}] (same look as the network panel).
    component Combo: ComboBox {
        id: combo
        textRole: "label"
        implicitHeight: 32
        contentItem: Text { text: combo.displayText; color: Theme.c("text"); font.pixelSize: 12; verticalAlignment: Text.AlignVCenter; leftPadding: 10; elide: Text.ElideRight }
        background: Rectangle { radius: Theme.r(9); color: Theme.surface("surface"); border.width: 1; border.color: combo.visualFocus ? Theme.c("primary") : Theme.c("border") }
        indicator: Text { x: combo.width - width - 10; anchors.verticalCenter: parent.verticalCenter; text: "⌄"; color: Theme.c("text") }
        popup: Popup {
            y: combo.height + 4
            width: combo.width
            implicitHeight: Math.min(contentItem.implicitHeight + 8, 220)
            padding: 4
            background: Rectangle { radius: Theme.r(9); color: Theme.c("surface_alt"); border.width: 1; border.color: Theme.c("border") }
            contentItem: ListView { implicitHeight: contentHeight; model: combo.popup.visible ? combo.delegateModel : null; currentIndex: combo.highlightedIndex; clip: true; ScrollBar.vertical: ScrollBar {} }
        }
        delegate: ItemDelegate {
            required property int index
            required property var modelData
            width: combo.width - 8
            height: 30
            highlighted: combo.highlightedIndex === index
            contentItem: Text { text: modelData.label; color: Theme.c("text"); font.pixelSize: 12; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
            background: Rectangle { radius: Theme.r(6); color: parent.highlighted || parent.hovered ? Qt.alpha(Theme.c("primary"), 0.18) : "transparent" }
        }
    }
    component IconButton: ToolButton {
        id: iconButton
        property string iconName: ""
        property color ink: Theme.c("text_muted")
        implicitWidth: 26
        implicitHeight: 26
        ToolTip.visible: hovered && !!ToolTip.text
        ToolTip.delay: 500
        Accessible.name: ToolTip.text
        contentItem: Image {
            source: "image://themeIcon/" + iconButton.iconName + "?tint=" + encodeURIComponent(iconButton.hovered ? Theme.c("text") : iconButton.ink)
            sourceSize.width: 16; sourceSize.height: 16
            fillMode: Image.PreserveAspectFit
        }
        background: Rectangle { radius: Theme.r(6); color: iconButton.hovered ? Qt.alpha(Theme.c("primary"), 0.16) : "transparent" }
    }

    ThemeSurface {
        id: panel
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: win.height
        sceneHeight: sizing.maximumHeight
        clip: true
        radius: Theme.r(16)
        focus: true
        Keys.onEscapePressed: { if (win.editing) win.editing = ""; else CenterApi.requestHide() }
        Behavior on opacity { NumberAnimation { duration: Theme.animMs } }

        ColumnLayout {
            id: outer
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
            height: sizing.targetHeight - 28
            spacing: 8

            // —— Header ——
            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                Label { Layout.fillWidth: true; text: "Tareas"; font.pixelSize: 20; font.bold: true; color: Theme.c("text") }
                NetworkButton {
                    objectName: "tasks-sync"
                    visible: win.aidycMode && !win.needsLogin
                    enabled: !win.aidyc.busy
                    text: win.aidyc.busy ? "Sincronizando…" : "Sync"
                    implicitHeight: 30
                    onClicked: win.act("sync")
                }
                NetworkButton {
                    visible: win.aidycMode && !!win.aidyc.session
                    text: "Salir"
                    implicitHeight: 30
                    onClicked: win.act("logout")
                }
                NetworkButton {
                    objectName: "tasks-new"
                    visible: !win.needsLogin
                    primary: true
                    text: win.editing ? "Cerrar" : "Nueva"
                    implicitHeight: 30
                    onClicked: { if (win.editing) win.editing = ""; else win.openComposer(null) }
                }
                NetworkButton { text: "✕"; implicitWidth: 30; implicitHeight: 30; Accessible.name: "Cerrar tareas"; onClicked: CenterApi.requestHide() }
            }

            // —— Locales | AIDYC (only with the integration on) ——
            RowLayout {
                objectName: "tasks-sources"
                visible: !!win.aidyc.enabled
                Layout.fillWidth: true
                spacing: 4
                Tab { text: "Locales"; active: !win.aidycMode; onClicked: { win.editing = ""; win.act("view", {source: "local"}) } }
                Tab { objectName: "tasks-source-aidyc"; text: "AIDYC"; active: win.aidycMode; onClicked: { win.editing = ""; win.act("view", {source: "aidyc"}) } }
            }
            Label {
                visible: win.aidycMode
                Layout.fillWidth: true
                text: win.aidyc.status || ""
                color: Theme.c("text_muted"); font.pixelSize: 11; elide: Text.ElideRight
            }
            Label {
                visible: !!win.feedback || (win.aidycMode && !!win.aidyc.notice)
                Layout.fillWidth: true
                text: win.feedback || win.aidyc.notice || ""
                color: Theme.c("warning"); font.pixelSize: 11; wrapMode: Text.Wrap
                Accessible.role: Accessible.AlertMessage
            }

            // —— AidyC login ——
            ColumnLayout {
                visible: win.needsLogin
                Layout.fillWidth: true
                spacing: 6
                ThemedField { id: userField; objectName: "tasks-login-user"; Layout.fillWidth: true; placeholderText: "Usuario"; onAccepted: passField.forceActiveFocus() }
                ThemedField { id: passField; objectName: "tasks-login-password"; Layout.fillWidth: true; placeholderText: "Contraseña"; echoMode: TextInput.Password; onAccepted: loginButton.clicked() }
                RowLayout {
                    Layout.fillWidth: true
                    CheckBox { id: remember; text: "Recordarme" }
                    Item { Layout.fillWidth: true }
                    NetworkButton {
                        id: loginButton
                        primary: true
                        text: win.aidyc.busy ? "Entrando…" : "Entrar"
                        enabled: !win.aidyc.busy
                        onClicked: {
                            win.act("login", {username: userField.text, password: passField.text, remember: remember.checked})
                            passField.clear()
                        }
                    }
                }
                Label { visible: !!win.aidyc.login_error; Layout.fillWidth: true; text: win.aidyc.login_error || ""; color: Theme.c("error"); font.pixelSize: 11; wrapMode: Text.Wrap }
            }

            // —— Composer ——
            Rectangle {
                objectName: "tasks-composer"
                visible: !!win.editing
                Layout.fillWidth: true
                implicitHeight: composer.implicitHeight + 16
                radius: Theme.r(10)
                color: Theme.surface("surface_alt")
                ColumnLayout {
                    id: composer
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 8 }
                    spacing: 6
                    ThemedField { id: titleField; objectName: "tasks-title"; Layout.fillWidth: true; placeholderText: "Nueva tarea"; onAccepted: win.saveComposer() }
                    ThemedTextArea { id: notesField; objectName: "tasks-notes"; Layout.fillWidth: true; placeholderText: "Notas (opcional)" }
                    RowLayout {
                        Layout.fillWidth: true
                        Combo { id: categoryBox; Layout.fillWidth: true; model: [{id: "", label: "Sin categoría"}].concat(win.state.categories || []) }
                        Combo { id: priorityBox; Layout.fillWidth: true; model: [{id: "", label: "Sin prioridad"}].concat(win.state.priorities || []) }
                    }
                    RowLayout {
                        visible: !win.aidycMode
                        Layout.fillWidth: true
                        spacing: 4
                        Label { text: "Repetir"; color: Theme.c("text_muted"); font.pixelSize: 11 }
                        Tab { text: "Una vez"; active: win.repeat === "none"; onClicked: win.repeat = "none" }
                        Tab { text: "Cada día"; active: win.repeat === "daily"; onClicked: win.repeat = "daily" }
                        Tab { text: "Cada mes"; active: win.repeat === "monthly"; onClicked: win.repeat = "monthly" }
                    }
                    RowLayout {
                        visible: win.repeat === "none"
                        Layout.fillWidth: true
                        Label { text: "Vence"; color: Theme.c("text_muted"); font.pixelSize: 11 }
                        ThemedField { id: dueField; Layout.fillWidth: true; placeholderText: "AAAA-MM-DD"; onAccepted: win.saveComposer() }
                        NetworkButton { text: "Hoy"; implicitHeight: 30; onClicked: dueField.text = win.state.today || "" }
                    }
                    RowLayout {
                        visible: win.repeat === "monthly" && !win.aidycMode
                        Layout.fillWidth: true
                        Label { Layout.fillWidth: true; text: "Día del mes"; color: Theme.c("text_muted"); font.pixelSize: 11 }
                        SpinBox { id: monthDay; from: 1; to: 31; editable: true }
                    }
                    RowLayout {
                        visible: win.aidycMode
                        Layout.fillWidth: true
                        Label { text: "Asignar"; color: Theme.c("text_muted"); font.pixelSize: 11 }
                        Combo { id: assigneeBox; Layout.fillWidth: true; model: win.aidyc.users || [] }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Item { Layout.fillWidth: true }
                        NetworkButton { text: "Cancelar"; implicitHeight: 30; onClicked: win.editing = "" }
                        NetworkButton { objectName: "tasks-save"; primary: true; implicitHeight: 30; text: win.editing === "new" ? "Añadir" : "Guardar"; onClicked: win.saveComposer() }
                    }
                }
            }

            // —— Hoy | Completadas | Por fecha (local) ——
            RowLayout {
                visible: !win.aidycMode
                Layout.fillWidth: true
                spacing: 4
                Tab { text: "Hoy"; active: win.state.tab === "hoy"; onClicked: win.act("view", {tab: "hoy"}) }
                Tab { text: "Completadas"; active: win.state.tab === "completadas"; onClicked: win.act("view", {tab: "completadas"}) }
                Tab { objectName: "tasks-tab-date"; text: "Por fecha"; active: win.state.tab === "por_fecha"; onClicked: win.act("view", {tab: "por_fecha"}) }
            }
            RowLayout {
                visible: !win.aidycMode && win.state.tab === "por_fecha"
                Layout.fillWidth: true
                spacing: 4
                NetworkButton { text: "‹"; implicitWidth: 32; implicitHeight: 30; Accessible.name: "Día anterior"; onClicked: win.act("view", {date: win.shiftDate(win.state.date, -1)}) }
                ThemedField {
                    id: dateField
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    text: win.state.date || ""
                    onAccepted: win.act("view", {date: text.trim()})
                }
                NetworkButton { text: "›"; implicitWidth: 32; implicitHeight: 30; Accessible.name: "Día siguiente"; onClicked: win.act("view", {date: win.shiftDate(win.state.date, 1)}) }
                NetworkButton { text: "Hoy"; implicitHeight: 30; onClicked: win.act("view", {date: win.state.today}) }
            }

            // —— Sections ——
            Flickable {
                id: listFlick
                visible: !win.needsLogin
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: 0
                Layout.preferredHeight: listColumn.implicitHeight
                contentHeight: listColumn.implicitHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
                ColumnLayout {
                    id: listColumn
                    width: listFlick.width
                    spacing: 6
                    Label {
                        visible: !!win.state.empty
                        Layout.fillWidth: true
                        Layout.topMargin: 10
                        Layout.bottomMargin: 10
                        horizontalAlignment: Text.AlignHCenter
                        text: win.state.empty || ""
                        color: Theme.c("text_muted"); font.pixelSize: 12; wrapMode: Text.Wrap
                    }
                    Repeater {
                        model: win.state.sections || []
                        delegate: ColumnLayout {
                            required property var modelData
                            Layout.fillWidth: true
                            spacing: 4
                            Label { text: modelData.title; color: Theme.c("text"); font.pixelSize: 12; font.bold: true; Layout.topMargin: 4 }
                            Label {
                                visible: modelData.rows.length === 0 && !!modelData.empty
                                text: modelData.empty || ""
                                color: Theme.c("text_muted"); font.pixelSize: 11
                            }
                            Repeater {
                                model: modelData.rows
                                delegate: Rectangle {
                                    id: row
                                    required property var modelData
                                    objectName: "task-row-" + modelData.id
                                    readonly property bool open: !!win.expanded[modelData.id]
                                    readonly property color statusInk: modelData.status === "overdue" ? Theme.c("error")
                                        : modelData.status === "missed" ? Theme.c("warning") : Theme.c("text")
                                    Layout.fillWidth: true
                                    implicitHeight: rowColumn.implicitHeight + 12
                                    radius: Theme.r(9)
                                    color: rowHover.hovered ? Theme.surface("surface_alt") : Theme.surface("surface")
                                    HoverHandler { id: rowHover }
                                    ColumnLayout {
                                        id: rowColumn
                                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 6 }
                                        spacing: 2
                                        RowLayout {
                                            Layout.fillWidth: true
                                            spacing: 4
                                            CheckBox {
                                                objectName: "task-check"
                                                checked: row.modelData.done
                                                enabled: row.modelData.can_toggle
                                                focusPolicy: Qt.NoFocus
                                                onClicked: win.act("toggle", {id: row.modelData.id, date: row.modelData.date})
                                            }
                                            ColumnLayout {
                                                Layout.fillWidth: true
                                                spacing: 0
                                                Label {
                                                    Layout.fillWidth: true
                                                    text: row.modelData.title
                                                    color: row.modelData.done ? Theme.c("text_muted") : row.statusInk
                                                    font.pixelSize: 13
                                                    font.strikeout: row.modelData.done
                                                    elide: Text.ElideRight
                                                }
                                                Label {
                                                    Layout.fillWidth: true
                                                    text: row.modelData.meta
                                                    color: Theme.c("text_muted"); font.pixelSize: 10
                                                    elide: Text.ElideRight
                                                }
                                                Flow {
                                                    visible: !!row.modelData.category || !!row.modelData.priority
                                                    Layout.fillWidth: true
                                                    spacing: 4
                                                    Repeater {
                                                        model: [row.modelData.category, row.modelData.priority].filter(function(x) { return !!x })
                                                        delegate: Rectangle {
                                                            required property var modelData
                                                            radius: Theme.r(6)
                                                            color: Qt.alpha(Theme.c("primary"), 0.14)
                                                            implicitWidth: chip.implicitWidth + 10
                                                            implicitHeight: chip.implicitHeight + 2
                                                            Label { id: chip; anchors.centerIn: parent; text: modelData; color: Theme.c("text"); font.pixelSize: 10 }
                                                        }
                                                    }
                                                }
                                                TapHandler {
                                                    enabled: !!row.modelData.notes
                                                    onTapped: {
                                                        var next = Object.assign({}, win.expanded)
                                                        next[row.modelData.id] = !row.open
                                                        win.expanded = next
                                                    }
                                                }
                                            }
                                            IconButton {
                                                visible: !!row.modelData.notes
                                                iconName: row.open ? "pan-down-symbolic" : "pan-end-symbolic"
                                                ToolTip.text: "Ver nota"
                                                onClicked: {
                                                    var next = Object.assign({}, win.expanded)
                                                    next[row.modelData.id] = !row.open
                                                    win.expanded = next
                                                }
                                            }
                                            IconButton {
                                                visible: row.modelData.can_snooze
                                                iconName: "alarm-symbolic"
                                                ToolTip.text: "Posponer alerta 15 min"
                                                onClicked: win.act("snooze", {id: row.modelData.id})
                                            }
                                            IconButton {
                                                visible: !!row.modelData.edit
                                                iconName: "document-edit-symbolic"
                                                ToolTip.text: "Editar"
                                                onClicked: win.openComposer(row.modelData)
                                            }
                                            IconButton {
                                                visible: row.modelData.can_delete
                                                iconName: "window-close-symbolic"
                                                ToolTip.text: "Eliminar"
                                                onClicked: win.act("delete", {id: row.modelData.id})
                                            }
                                        }
                                        Label {
                                            visible: row.open
                                            Layout.fillWidth: true
                                            Layout.leftMargin: 34
                                            text: row.modelData.notes
                                            color: Theme.c("text_muted"); font.pixelSize: 11
                                            wrapMode: Text.WrapAtWordBoundaryOrAnywhere
                                            textFormat: Text.PlainText
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
