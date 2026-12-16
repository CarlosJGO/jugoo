import QtQuick
import QtQuick.Controls
import theme 1.0

// Multi-line ThemedField: grows with the text (wraps, Enter = new line) and
// shrinks back when text is removed. Past maxHeight it stops growing and
// scrolls, so a long note never pushes the rest of the panel off-screen.
ScrollView {
    id: root
    property alias text: area.text
    property alias placeholderText: area.placeholderText
    property alias area: area
    property real minHeight: 32
    property real maxHeight: 220

    implicitHeight: Math.max(minHeight, Math.min(area.implicitHeight, maxHeight))
    clip: true
    ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
    contentWidth: availableWidth

    function forceActiveFocus() { area.forceActiveFocus() }

    background: Rectangle {
        radius: Theme.r(10)
        color: Theme.surface("surface")
        border.width: 1
        border.color: area.activeFocus
                     ? Theme.c("accent", "#8b5cf6")
                     : Theme.c("border", "#3a3358")
    }

    TextArea {
        id: area
        width: root.availableWidth
        wrapMode: TextEdit.Wrap
        textFormat: TextEdit.PlainText
        color: Theme.c("text", "#f2f0ff")
        placeholderTextColor: Theme.c("text_muted", "#a9a4d6")
        selectedTextColor: Theme.c("text", "#f2f0ff")
        selectionColor: Theme.c("accent", "#8b5cf6")
        font.pixelSize: 13
        background: null
        // Tab moves focus instead of inserting a tab character.
        KeyNavigation.priority: KeyNavigation.BeforeItem
        Keys.onTabPressed: function(event) { area.nextItemInFocusChain().forceActiveFocus(); event.accepted = true }
        Keys.onBacktabPressed: function(event) { area.nextItemInFocusChain(false).forceActiveFocus(); event.accepted = true }
    }
}
