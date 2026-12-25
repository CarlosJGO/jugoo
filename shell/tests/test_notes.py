from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import pytest
from shell.eventbus import EventBus
from shell.servicios.notas.service import NotesService, clean_note, STYLE
from shell.qt.bridge.protocol import Message, encode_message, BridgeError


def test_notes_roundtrip_groups_styles_and_delete(tmp_path):
    service = NotesService(EventBus(), tmp_path)
    try:
        created = service.submit('create', {'group':'Rutina'}).result()
        ident = created['created_id']
        note = dict(created['notes'][0], title='Lunes', text='Pierna\n' * 500,
                    style=dict(STYLE, paper='#eeffee', tilt=5, font_size=22))
        saved = service.submit('save', note).result()
        assert saved['notes'] == [note]
        assert (tmp_path / (ident + '.json')).stat().st_mode & 0o777 == 0o600
        other = NotesService(EventBus(), tmp_path)
        assert other.submit('refresh').result()['notes'] == [note]
        other.close()
        assert service.submit('delete', {'id':ident}).result()['notes'] == []
        assert not list(tmp_path.glob('*.json'))
    finally: service.close()


def test_invalid_files_and_paths_preserve_user_data(tmp_path):
    (tmp_path/'invalid.json').write_text('private')
    service=NotesService(EventBus(),tmp_path)
    try:
        state=service.submit('create').result();ident=state['created_id']
        original=(tmp_path/(ident+'.json')).read_text()
        assert service.submit('save',dict(state['notes'][0],style={'paper':'red'})).result()['error']
        assert (tmp_path/(ident+'.json')).read_text()==original
        assert service.submit('delete',{'id':'../invalid'}).result()['error']
        assert (tmp_path/'invalid.json').read_text()=='private'
        broken=tmp_path/('a'*32+'.json');broken.write_text('{bad')
        assert service.submit('refresh').result()['error']
        assert broken.exists()
    finally:service.close()


@pytest.mark.parametrize('style',[{'paper':'#zzzzzz'},{'tilt':100},{'font_size':float('nan')},{'pinned':'yes'},{'font':''}])
def test_style_validation(style):
    with pytest.raises(ValueError):clean_note({'style':style})


@pytest.mark.parametrize('data',[dict(kind='delete',id='../bad',session=1),dict(kind='save',id='a'*32,session=True),dict(kind='create',group='x'*81,session=1)])
def test_bridge_rejects_bad_note_actions(data):
    with pytest.raises(BridgeError):encode_message(Message(op='notes.action',payload=data))


def test_qml_edit_style_groups_escape_and_flush(tmp_path):
    from shell.tests.qt_support import gui_application
    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.layer_shell import configure_layer_shell
    from PyQt6.QtQml import QQmlApplicationEngine,qmlRegisterSingletonInstance
    from PyQt6.QtCore import QUrl,QObject,Qt
    from PyQt6.QtTest import QTest
    app=gui_application();api=CenterApi();e=QQmlApplicationEngine()
    qmlRegisterSingletonInstance('Jugoo.Center',1,0,'CenterApi',api)
    root=Path('shell/qt/qml').resolve();e.addImportPath(str(root));configure_layer_shell(e)
    warnings=[];e.warnings.connect(lambda rows:warnings.extend(r.toString() for r in rows))
    e.load(QUrl.fromLocalFile(str(root/'NotesWindow.qml')));QTest.qWait(200)
    assert e.rootObjects(),warnings
    win=e.rootObjects()[0];calls=[]
    def request(op,data):
        calls.append((op,deepcopy(data)))
        if op=='hide':api._handle_push(Message(op='hide',payload={'immediate':True}))
        return {'ok':True}
    api._safe_request=request
    notes=[dict(id=f'{i:032x}',title=f'Día {i}',text='Una rutina para hoy.\n'*20,group='Rutina' if i<3 else 'Ideas',style=dict(STYLE,tilt=i-3)) for i in range(1,7)]
    api._apply_notes(dict(notes=notes,session=1,loaded=True))
    api._handle_push(Message(op='show',payload={'view':'notes'}));QTest.qWait(400)
    win.grabWindow().save('/tmp/jugoo-notes-board.png')
    # Invoke the same entry point as mouse/keyboard with a QJS value.
    from PyQt6.QtCore import QMetaObject,Q_ARG,QPointF
    QMetaObject.invokeMethod(win,'openNote',Q_ARG('QVariant',notes[0]),Q_ARG('QVariant',QPointF(20,20)))
    QTest.qWait(300)
    from PyQt6.QtQuick import QQuickItem
    group_entry=win.findChild(QQuickItem,'note-group')
    QTest.keyClick(win,Qt.Key.Key_Tab,Qt.KeyboardModifier.ShiftModifier);QTest.qWait(30)
    assert group_entry.hasActiveFocus()
    win.grabWindow().save("/tmp/jugoo-notes-group-options.png")
    suggestions=group_entry.property('suggestions').toVariant()
    assert suggestions==['Ideas','Rutina']
    QMetaObject.invokeMethod(group_entry,'chooseGroup',Q_ARG('QVariant','Ideas'))
    assert group_entry.property('text')=='Ideas'
    paper=win.findChild(QObject,'note-open-paper')
    assert paper.property('ruleTop')>56
    QTest.qWait(30)
    editor=win.findChild(QObject,'note-editor');assert editor
    [QTest.keyClick(win,ch) for ch in 'nuevo texto'];QTest.qWait(450)
    assert any(op=='notes.action' and data['kind']=='save' and 'nuevo texto' in data['text'] for op,data in calls)
    QMetaObject.invokeMethod(win,'styleChange',Q_ARG('QVariant','paper'),Q_ARG('QVariant','#def0ff'))
    win.setProperty('visuals',True);QTest.qWait(350)
    color_entry=win.findChild(QObject,'note-paper-color')
    assert color_entry
    QMetaObject.invokeMethod(color_entry,'openPicker');QTest.qWait(50)
    QMetaObject.invokeMethod(color_entry,'acceptColor',Q_ARG('QVariant','#def0ff'));QTest.qWait(300)
    win.grabWindow().save('/tmp/jugoo-notes-editor.png')
    QTest.keyClick(win,Qt.Key.Key_Escape);QTest.qWait(350)
    assert win.property('selectedId')==''
    assert win.isVisible()
    win.setProperty('group','Rutina');win.reload();QTest.qWait(40)
    board=win.findChild(QObject,'notes-board');assert board.property('count')==2
    # Cross-close before debounce must still submit the draft.
    QMetaObject.invokeMethod(win,'openNote',Q_ARG('QVariant',notes[1]),Q_ARG('QVariant',QPointF(20,20)))
    QTest.qWait(30);[QTest.keyClick(win,ch) for ch in 'pendiente']
    api._handle_push(Message(op='hide',payload={'immediate':True}));QTest.qWait(30)
    assert any(op=='notes.action' and 'pendiente' in data.get('text','') for op,data in calls)
    assert not win.isVisible()
    assert not warnings,warnings
    e.deleteLater();app.processEvents()


def test_adapter_retains_final_draft_session_but_rejects_old_deletes(tmp_path, monkeypatch):
    from shell.qt.host.notes import QtNotesPanel
    monkeypatch.setattr('shell.qt.host.notes.project_root', lambda: tmp_path)
    host = SimpleNamespace(_event_bus=EventBus(), _show_generation=1, current_view='notes',
        _visible=True, is_visible=True, _pending_show=None, _server=SimpleNamespace(broadcast=Mock()))
    panel=QtNotesPanel(host)
    try:
        state=panel.service.submit('create').result();note=state['notes'][0]
        panel.snapshot()
        host._visible=False;host.is_visible=False;host._show_generation=2
        panel.snapshot()
        assert panel.handle(dict(note, kind='save', session=1, text='final'))['ok']
        assert not panel.handle(dict(kind='delete',id=note['id'],session=1))['ok']
        assert panel.service.submit('refresh').result()['notes'][0]['text']=='final'
        host._visible=True;host.is_visible=True;host._show_generation=3
        panel.snapshot()
        assert not panel.handle(dict(note, kind='save', session=1))['ok']
    finally:panel.close()


def test_group_colors_propagate_persist_and_ignore_stale_text_drafts(tmp_path):
    service=NotesService(EventBus(),tmp_path)
    try:
        first=service.submit('create',{'group':'Rutina'}).result()['notes'][0]
        second_state=service.submit('create',{'group':'Rutina'}).result()
        second=next(n for n in second_state['notes'] if n['id']!=first['id'])
        ungrouped_state=service.submit('create').result()
        ungrouped=next(n for n in ungrouped_state['notes'] if not n['group'])
        other_state=service.submit('create',{'group':'Ideas'}).result()
        other=next(n for n in other_state['notes'] if n['group']=='Ideas')
        changed=dict(first,style=dict(first['style'],paper='#ffccaa',ink='#112233'),color_keys=['paper','ink'])
        saved=service.submit('save',changed).result()
        for note in saved['notes']:
            if note['group']=='Rutina':
                assert note['style']['paper']=='#ffccaa'
                assert note['style']['ink']=='#112233'
            else:assert note['style']['paper']==STYLE['paper']
        saved=service.submit('save',dict(second,text='Texto atrasado',color_keys=[])).result()
        second_saved=next(n for n in saved['notes'] if n['id']==second['id'])
        assert second_saved['text']=='Texto atrasado'
        assert second_saved['style']['paper']=='#ffccaa'
        created=service.submit('create',{'group':'Rutina'}).result()
        new=next(n for n in created['notes'] if n['id']==created['created_id'])
        assert new['style']['paper']=='#ffccaa'
        joined=service.submit('save',dict(other,group='Rutina',color_keys=[])).result()
        assert next(n for n in joined['notes'] if n['id']==other['id'])['style']['ink']=='#112233'
        assert json.loads((tmp_path/(second['id']+'.json')).read_text())['style']['paper']=='#ffccaa'
        assert next(n for n in joined['notes'] if n['id']==ungrouped['id'])['style']['paper']==STYLE['paper']
    finally:service.close()


def test_new_rotation_is_random_bounded_and_persisted(tmp_path,monkeypatch):
    angles=iter([-19.5,12.3,0.7])
    monkeypatch.setattr('shell.servicios.notas.service.random.uniform',lambda low,high:next(angles))
    service=NotesService(EventBus(),tmp_path)
    try:
        ids=[]
        for expected in [-19.5,12.3,0.7]:
            state=service.submit('create').result();ident=state['created_id'];ids.append(ident)
            assert next(n for n in state['notes'] if n['id']==ident)['style']['tilt']==expected
        original={n['id']:n['style']['tilt'] for n in state['notes']}
        assert {n['id']:n['style']['tilt'] for n in service.submit('refresh').result()['notes']}==original
        for angle in [-20,20]:assert clean_note({'style':{'tilt':angle}})['style']['tilt']==angle
    finally:service.close()


@pytest.mark.parametrize('width',[260,500,1000])
def test_group_canvas_packs_every_note_without_overlap(width):
    from shell.servicios.notas.presentation import board_layout
    notes=[dict(id=str(i),group=('Rutina' if i%2 else 'Ideas')) for i in range(9)]
    notes.append(dict(id='solo',group=''))
    layout=board_layout(notes,width)
    assert len(layout['items'])==len(notes)
    assert len(layout['bands'])==2
    for i,item in enumerate(layout['items']):
        assert item['x']>=0 and item['x']+item['width']<=width
        assert item['y']+item['height']<=layout['height']
        assert item['compact']==bool(item['note']['group'])
        for other in layout['items'][i+1:]:
            assert (item['x']+item['width']<=other['x'] or other['x']+other['width']<=item['x']
                    or item['y']+item['height']<=other['y'] or other['y']+other['height']<=item['y'])


def test_floating_note_survives_panel_close_and_keeps_original(tmp_path,monkeypatch):
    from shell.qt.host.notes import QtNotesPanel
    monkeypatch.setattr('shell.qt.host.notes.project_root',lambda:tmp_path)
    monkeypatch.setattr('shell.popup_spawn.publish_absolute_spawn',Mock())
    monkeypatch.setattr('shell.window_identity.schedule_hyprland_popup_box',Mock())
    host=SimpleNamespace(_event_bus=EventBus(),_show_generation=4,current_view='notes',_visible=True,
                         is_visible=True,_pending_show=None,_server=SimpleNamespace(broadcast=Mock()),hide=Mock())
    panel=QtNotesPanel(host)
    try:
        state=panel.service.submit('create').result();note=state['notes'][0];panel.snapshot()
        assert not panel.handle(dict(kind='detach',id=note['id'],session=1,x=0,y=0))['ok']
        assert panel.handle(dict(kind='detach',id=note['id'],session=4,x=50,y=80))['ok']
        assert len(panel.snapshot()['notes'])==1 and len(panel.snapshot()['detached'])==1
        token=panel.snapshot()['detached'][0]['token']
        assert panel.handle(dict(kind='detach',id=note['id'],session=4,x=100,y=120))['ok']
        assert panel.snapshot()['detached'][0]['token']==token
        host._visible=False;host.is_visible=False;host._show_generation=5;host.current_view='search'
        assert not panel.handle(dict(kind='float_save',id=note['id'],token='bad',text='bad'))['ok']
        assert panel.handle(dict(kind='float_save',id=note['id'],token=token,text='Texto flotante'))['ok']
        state=panel.service.submit('refresh').result()
        assert state['notes'][0]['text']=='Texto flotante'
        assert panel.snapshot()['detached'][0]['note']['text']=='Texto flotante'
        assert panel.handle(dict(kind='float_close',id=note['id'],token=token))['ok']
        assert not panel.snapshot()['detached']
        assert (tmp_path/'notas'/(note['id']+'.json')).is_file()
        host._visible=True;host.is_visible=True;host._show_generation=6;host.current_view='notes';panel.snapshot()
        panel.handle(dict(kind='detach',id=note['id'],session=6,x=50,y=80))
        panel.service.submit('delete',{'id':note['id']}).result()
        assert not panel.snapshot()['detached']
    finally:panel.close()


def test_layout_spreads_groups_horizontally_and_reuses_space():
    from shell.servicios.notas.presentation import board_layout
    notes=[dict(id=str(i),group='A' if i<4 else 'B') for i in range(8)]
    wide=board_layout(notes,1600);narrow=board_layout(notes,600)
    assert wide['height']<narrow['height']
    assert len({band['x'] for band in wide['bands']})==2
    # A shorter group leaves room below it for another, without a whole-row gap.
    mixed=board_layout([dict(id=str(i),group='A' if i<8 else str(i)) for i in range(12)],1500)
    right=[item for item in mixed['items'] if item['note']['group']!='A']
    assert any(item['y']<mixed['bands'][0]['height'] for item in right)


def test_qml_drag_outside_creates_independent_editable_window(tmp_path):
    from shell.tests.qt_support import gui_application
    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.layer_shell import configure_layer_shell
    from PyQt6.QtQml import QQmlApplicationEngine,qmlRegisterSingletonInstance
    from PyQt6.QtCore import QUrl,QObject,Qt,QPoint,QPointF
    from PyQt6.QtTest import QTest
    from PyQt6.QtQuick import QQuickItem
    app=gui_application();api=CenterApi();e=QQmlApplicationEngine()
    qmlRegisterSingletonInstance('Jugoo.Center',1,0,'CenterApi',api)
    root=Path('shell/qt/qml').resolve();e.addImportPath(str(root));configure_layer_shell(e)
    warnings=[];e.warnings.connect(lambda rows:warnings.extend(r.toString() for r in rows))
    e.load(QUrl.fromLocalFile(str(root/'NotesWindow.qml')))
    e.load(QUrl.fromLocalFile(str(root/'FloatingNotes.qml')));QTest.qWait(80)
    assert len(e.rootObjects())==2,warnings
    board=e.rootObjects()[0]
    note=dict(id='b'*32,title='Mi nota',text='Texto original',group='',style=dict(STYLE,tilt=0))
    state=dict(notes=[note],detached=[],session=1,loaded=True)
    calls=[]
    def request(op,data):
        calls.append((op,deepcopy(data)))
        if op=='notes.action' and data['kind']=='detach':
            state['detached']=[dict(note=note,token='c'*32,x=data['x'],y=data['y'])]
            api._apply_notes(state)
            api._handle_push(Message(op='hide',payload={'immediate':True}))
        elif op=='notes.action' and data['kind']=='float_save':
            from PyQt6.QtCore import QTimer
            note.update(title=data['title'],text=data['text'])
            QTimer.singleShot(0,lambda:api._apply_notes(state))
        elif op=='notes.action' and data['kind']=='float_close':
            state['detached']=[];api._apply_notes(state)
        return {'ok':True}
    api._safe_request=request;api._apply_notes(state)
    api._handle_push(Message(op='show',payload={'view':'notes'}));QTest.qWait(450)
    def find(item,name):
        if item.objectName()==name:return item
        for child in item.childItems():
            match=find(child,name)
            if match:return match
    area=find(board.contentItem(),'note-drag-'+note['id']);assert area
    start=area.mapToScene(QPointF(area.width()/2,area.height()/2)).toPoint()
    QTest.mousePress(board,Qt.MouseButton.LeftButton,pos=start)
    QTest.mouseMove(board,QPoint(start.x(),40),delay=30)
    QTest.mouseRelease(board,Qt.MouseButton.LeftButton,pos=QPoint(start.x(),40));QTest.qWait(120)
    assert any(data.get('kind')=='detach' for op,data in calls)
    assert not board.isVisible()
    floats=[w for w in app.topLevelWindows() if w.objectName().startswith('jugoo-qt-quick-note-') and w.isVisible()]
    assert len(floats)==1
    card=floats[0];card.grabWindow().save('/tmp/jugoo-floating-note.png')
    assert len(state['notes'])==1
    api._handle_push(Message(op='hide',payload={'immediate':True}));QTest.qWait(30)
    assert card.isVisible()
    editor=card.findChild(QQuickItem,'floating-note-editor');editor.forceActiveFocus()
    QTest.keyClick(card,'X');QTest.qWait(400)
    assert any(data.get('kind')=='float_save' and 'X' in data.get('text','') for op,data in calls)
    card.close();QTest.qWait(40)
    QTest.qWait(700)  # se desclava y cae
    assert not any(w.isVisible() for w in app.topLevelWindows() if w.objectName().startswith('jugoo-qt-quick-note-'))
    assert state['notes']==[note]
    assert not warnings,warnings
    e.deleteLater();app.processEvents()


@pytest.mark.parametrize('title,text,keep',[('', '',False),('', ' \n\t ',False),('Un título','',True),('', 'Una idea',True)])
def test_quick_drafts_only_reach_disk_with_content(tmp_path,title,text,keep):
    service=NotesService(EventBus(),tmp_path)
    try:
        state=service.submit('quick_create',dict(x=100,y=120)).result()
        note=state['notes'][0];ident=note['id']
        assert note['title']==note['text']==''
        assert note['ephemeral']
        assert not list(tmp_path.glob('*.json'))
        state=service.submit('save',dict(note,title=title,text=text)).result()
        assert (tmp_path/(ident+'.json')).exists()==keep
        state=service.submit('discard_empty',dict(id=ident)).result()
        assert bool(state['notes'])==keep
        assert (tmp_path/(ident+'.json')).exists()==keep
    finally:service.close()


def test_quick_note_erased_after_autosave_is_discarded(tmp_path):
    service=NotesService(EventBus(),tmp_path)
    try:
        note=service.submit('quick_create').result()['notes'][0]
        service.submit('save',dict(note,text='Ya escrito')).result()
        assert list(tmp_path.glob('*.json'))
        service.submit('save',dict(note,text='')).result()
        state=service.submit('discard_empty',dict(id=note['id'])).result()
        assert state['notes']==[] and not list(tmp_path.glob('*.json'))
    finally:service.close()


def test_quick_action_opens_each_window_and_discards_only_empty_new_notes(tmp_path,monkeypatch):
    from shell.qt.host.notes import QtNotesPanel
    monkeypatch.setattr('shell.qt.host.notes.project_root',lambda:tmp_path)
    monkeypatch.setattr('shell.popup_spawn.publish_absolute_spawn',Mock())
    monkeypatch.setattr('shell.window_identity.schedule_hyprland_popup_box',Mock())
    host=SimpleNamespace(_event_bus=EventBus(),_show_generation=1,current_view='search',_visible=False,
        is_visible=False,_pending_show=None,_server=SimpleNamespace(broadcast=Mock()),hide=Mock(),start_if_needed=Mock())
    panel=QtNotesPanel(host)
    try:
        panel.new_quick_note(100,120);panel.new_quick_note(150,170)
        panel.service.submit('refresh').result()
        windows=panel.snapshot()['detached'];assert len(windows)==2
        assert not list((tmp_path/'notas').glob('*.json'))
        empty,used=windows
        panel.handle(dict(kind='float_save',id=used['note']['id'],token=used['token'],text='Conservar',title=''))
        panel.service.submit('refresh').result()
        for window in windows:
            assert panel.handle(dict(kind='float_close',id=window['note']['id'],token=window['token']))['ok']
        state=panel.service.submit('refresh').result()
        assert len(state['notes'])==1 and state['notes'][0]['text']=='Conservar'
        assert not panel.snapshot()['detached']
    finally:panel.close()
