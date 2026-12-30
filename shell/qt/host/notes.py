"""Adapt local notes to the shared Qt bridge and overlay lifecycle."""
from uuid import uuid4

from ...identity import project_root
from ...servicios.notas.service import NotesService, NOTES_CHANGED, clean_note
from ..bridge.protocol import Message


class QtNotesPanel:
    def __init__(self, host):
        self.host = host
        self._last_session = -1
        self.detached = {}
        self.service = NotesService(host._event_bus, project_root() / 'notas')
        host._event_bus.subscribe(NOTES_CHANGED, self.changed)

    def snapshot(self):
        if self.host.current_view == "notes" and (self.host._visible or self.host._pending_show is not None):
            self._last_session = self.host._show_generation
        state = self.service.snapshot
        return dict(state, session=self._last_session,
                    detached=[dict(window, note=note) for note in state['notes']
                              if (window := self.detached.get(note['id'])) is not None])

    def new_quick_note(self, x, y):
        self.host.start_if_needed()
        self.host.hide(animate=False)
        self.service.submit('quick_create', dict(x=x, y=y))

    def _open_detached(self, note, x, y, *, quick=False):
        title = 'Jugoo Qt Quick Note ' + note['id']
        from ...popup_spawn import publish_absolute_spawn
        from ...identity import qt_compositor_title
        from ...window_identity import schedule_hyprland_popup_box
        publish_absolute_spawn(title=qt_compositor_title(title), x=x, y=y,
                               width=340, height=380, no_anim=True)
        schedule_hyprland_popup_box(title, x, y, 340, 380, exact_title=False, preserve_entry=True)
        self.detached[note['id']] = dict(token=self.detached.get(note['id'], {}).get('token', uuid4().hex),
                                        x=x, y=y, quick=quick or self.detached.get(note['id'], {}).get('quick', False))
        self.host._server.broadcast(Message(op='notes.changed', payload=self.snapshot()))

    def changed(self, _state=None):
        # Use the event's creation id: several shortcut presses can queue before the main loop dispatches.
        if isinstance(_state, dict) and _state.get('created_id'):
            created = next((note for note in _state['notes'] if note['id'] == _state['created_id'] and note.get('ephemeral')), None)
            if created and created['id'] not in self.detached:
                self._open_detached(created, *created['quick_position'], quick=True)
        existing = {note['id'] for note in self.service.snapshot['notes']}
        was_detached = bool(self.detached)
        self.detached = {ident: window for ident, window in self.detached.items() if ident in existing}
        if was_detached or (self.host.current_view == 'notes' and self.host.is_visible):
            self.host._server.broadcast(Message(op='notes.changed', payload=self.snapshot()))

    def handle(self, payload):
        kind = payload.get('kind')
        if kind in {'float_close', 'float_save'}:
            window = self.detached.get(payload.get('id'))
            if window is None or payload.get('token') != window['token']:
                return dict(ok=False, error='La nota flotante ya no está abierta')
            if kind == 'float_close':
                del self.detached[payload['id']]
                if window.get('quick'):
                    self.service.submit('discard_empty', dict(id=payload['id']))
                self.host._server.broadcast(Message(op='notes.changed', payload=self.snapshot()))
            else:
                note = next((n for n in self.service.snapshot['notes'] if n['id'] == payload['id']), None)
                if note is None:
                    return dict(ok=False, error='La nota ya no existe')
                note.update(title=payload.get('title', note['title']), text=payload.get('text', note['text']))
                try:
                    clean_note(note)
                except ValueError as error:
                    return dict(ok=False, error=str(error))
                self.service.submit('save', dict(note, color_keys=[]))
            return dict(ok=True)
        saving_draft = payload.get('kind') == 'save' and payload.get('session') == self._last_session and self._last_session >= 0
        if not saving_draft and (not self.host.is_visible or self.host.current_view != 'notes' or payload.get('session') != self.host._show_generation):
            return dict(ok=False, error='El tablero ya no está activo')
        kind = payload.get('kind')
        if kind not in {'create', 'save', 'delete', 'detach'}:
            return dict(ok=False, error='Acción inválida')
        if kind == 'detach':
            note = next((n for n in self.service.snapshot['notes'] if n['id'] == payload.get('id')), None)
            if note is None:
                return dict(ok=False, error='La nota ya no existe')
            self._open_detached(note, int(payload.get('x', 0)), int(payload.get('y', 0)))
            self.host.hide(animate=False)
            return dict(ok=True)
        if kind == 'save':
            try:
                clean_note(payload)
            except ValueError as error:
                return dict(ok=False, error=str(error))
        self.service.submit(kind, payload)
        return dict(ok=True)

    def close(self):
        self.host._event_bus.unsubscribe(NOTES_CHANGED, self.changed)
        self.service.close()
