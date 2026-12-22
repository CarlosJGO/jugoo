import QtQuick

Item {
    id: root
    property var bar
    property var items: []
    property bool stacked: false
    property real factor: 1
    property var entries: []
    property var priority: []
    property bool wasStacked: false
    readonly property bool twoRows: stacked && entries.length > 1
    readonly property int columns: stacked ? Math.ceil(entries.length / 2) : entries.length
    width: columns ? columns * 26 + (columns - 1) * 2 : 0
    height: 40

    function sync() {
        if (!stacked) {
            entries = items
            priority = []
        } else {
            var byId = {}
            for (var i = 0; i < items.length; ++i) byId[items[i].id] = items[i]
            // Preserve the current rightmost icon as the first/top icon.
            // New arrivals fill the next slot; they don't reshuffle old pairs.
            var order = wasStacked ? priority.filter(function(id) { return !!byId[id] }) : []
            for (var j = items.length - 1; j >= 0; --j)
                if (order.indexOf(items[j].id) < 0) order.push(items[j].id)
            if (items.length && items.every(function(item) { return item.rank !== undefined && item.rank >= 0 }))
                order = items.slice().sort(function(a, b) { return a.rank - b.rank }).map(function(item) { return item.id })
            priority = order
            entries = order.map(function(id) { return byId[id] })
        }
        wasStacked = stacked
        if (bar) bar.scheduleLayout()
    }
    function report(anchors) {
        for (var i = 0; i < cells.count; ++i) {
            var cell = cells.itemAt(i)
            if (cell) anchors[cell.target] = bar.itemRect(cell)
        }
    }
    onItemsChanged: sync()
    onStackedChanged: sync()
    onWidthChanged: if (bar) bar.scheduleLayout()
    Component.onCompleted: sync()
    Repeater {
        id: cells
        model: root.entries.length
        delegate: BarButton {
            required property int index
            property var item: root.entries[index]
            bar: root.bar
            factor: root.factor
            target: "tray:" + item.id
            icon: item.icon
            tooltip: item.tooltip || ""
            attention: !!item.attention
            width: 26
            height: root.twoRows ? 20 : 40
            iconSize: root.twoRows ? 16 : 20
            x: root.stacked ? (root.columns - 1 - Math.floor(index / 2)) * 28 : index * 28
            y: root.twoRows ? (index % 2) * 20 : 0
        }
    }
}
