"""The user's two-row example, live additions and the metadata top alignment."""
from PyQt6.QtCore import QObject,QPointF,QUrl
from PyQt6.QtTest import QTest
from shell.tests.test_qt_bar_visuals import visual,QML
from shell.settings.store import SettingsStore


def test_tray_pairs_grow_left_and_new_icons_do_not_reorder_old_pairs(visual):
    _app,_api,engine,_warnings=visual
    engine.loadData(b'''
import QtQuick
import "bar"
Window {
    id: win; width: 300; height: 55
    property var icons: []
    property bool stacked: false
    function scheduleLayout() {}
    TrayIcons { id: tray; anchors.right: parent.right; bar: win; items: win.icons; stacked: win.stacked }
}
''',QUrl.fromLocalFile(str(QML/'TrayProbe.qml')))
    window=engine.rootObjects()[0]
    def icons(names):
        window.setProperty('icons',[{'id':name,'icon':'image://themeIcon/application-x-executable'} for name in names]);QTest.qWait(10)
    def descendants(item):
        for child in item.childItems():
            yield child
            yield from descendants(child)
    def item(name):return next(child for child in descendants(window.contentItem()) if child.objectName()=='bar-button:tray:'+name)
    def pos(name):
        point=item(name).mapToScene(QPointF(0,0));return point.x(),point.y()
    icons(['steam'])
    window.setProperty('stacked',True);QTest.qWait(10)
    assert item('steam').height()==40
    window.setProperty('stacked',False)
    icons(['waywallen','chatgpt','steam'])
    assert pos('waywallen')[0]<pos('chatgpt')[0]<pos('steam')[0]
    window.setProperty('stacked',True);QTest.qWait(10)
    steam=pos('steam')
    assert pos('chatgpt')==(steam[0],steam[1]+20)
    assert pos('waywallen')==(steam[0]-28,steam[1])
    icons(['waywallen','chatgpt','steam','fourth'])
    assert pos('steam')==steam
    assert pos('fourth')==(steam[0]-28,steam[1]+20)
    icons(['waywallen','chatgpt','steam','fourth','fifth'])
    assert pos('steam')==steam
    assert pos('fifth')==(steam[0]-56,steam[1])


def test_only_media_metadata_moves_to_top_in_both_modes(visual):
    _app,_api,engine,_warnings=visual
    engine.loadData(b'''
import QtQuick
import "bar"
Window {
    id: win; width: 300; height: 55
    property var state: ({active_width:280})
    property var spectrum: ({visible:false,bars:[]})
    function scheduleLayout() {}
    MediaBlock { objectName: "media"; bar: win; payload: ({mode:"window",title:"Title",subtitle:"Subtitle"}) }
}
''',QUrl.fromLocalFile(str(QML/'MediaTopProbe.qml')))
    window=engine.rootObjects()[0];media=window.findChild(QObject,'media')
    for mode,x in [('window',10),('player',56)]:
        media.setProperty('payload',{'mode':mode,'title':'Título','subtitle':'Subtítulo'});QTest.qWait(10)
        metadata=window.findChild(QObject,'media-metadata')
        assert metadata.property('y')==0 and metadata.property('x')==x
        assert media.property('height')==51


def test_tray_stacking_setting_persists(tmp_path):
    path=tmp_path/'settings.json'
    store=SettingsStore(path);store.load()
    assert store.get('widgets.tray_stacked') is False
    store.set('widgets.tray_stacked',True);store.save()
    restored=SettingsStore(path);restored.load()
    assert restored.get('widgets.tray_stacked') is True
