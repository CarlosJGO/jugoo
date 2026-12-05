"""Serialized, atomic note storage. All filesystem work runs on one worker."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import random
import threading
from uuid import uuid4

NOTES_CHANGED = 'notes_changed'
STYLE = dict(paper='#fffdf7', ink='#273044', lines='#cbd8e5', pin='#df6969',
             font='Sans Serif', font_size=16, spacing=28, tilt=-2, radius=3, ruled=True, pinned=True)


def clean_note(data):
    if not isinstance(data, dict):
        raise ValueError('Nota inválida')
    result = {}
    for key, limit in [('title', 200), ('text', 100000), ('group', 80)]:
        value = data.get(key, '')
        if not isinstance(value, str) or len(value) > limit:
            raise ValueError('Texto demasiado largo o inválido')
        result[key] = value
    style = dict(STYLE)
    source = data.get('style', {})
    if not isinstance(source, dict):
        raise ValueError('Estilo inválido')
    for key in ('paper', 'ink', 'lines', 'pin'):
        value = source.get(key, style[key])
        if not isinstance(value, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', value):
            raise ValueError('Usa colores #RRGGBB')
        style[key] = value
    for key, low, high in [('font_size', 10, 36), ('spacing', 20, 60), ('tilt', -20, 20), ('radius', 0, 24)]:
        value = source.get(key, style[key])
        if type(value) not in (float, int) or not low <= value <= high:
            raise ValueError('Valor visual fuera de rango')
        style[key] = value
    font = source.get('font', style['font'])
    if not isinstance(font, str) or not 1 <= len(font) <= 100:
        raise ValueError('Tipografía inválida')
    style['font'] = font
    for key in ('ruled', 'pinned'):
        value = source.get(key, style[key])
        if type(value) is not bool:
            raise ValueError('Opción visual inválida')
        style[key] = value
    result['group'] = result['group'].strip()
    result['style'] = style
    return result


class NotesService:
    def __init__(self, bus, directory):
        self.bus, self.directory = bus, Path(directory)
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='jugoo-notes')
        self._lock = threading.RLock()
        self._drafts = {}
        self._snapshot = dict(notes=[], error='', loaded=False, created_id='')

    @property
    def snapshot(self):
        with self._lock:
            return deepcopy(self._snapshot)

    def submit(self, kind, data=None):
        return self._executor.submit(self._work, kind, deepcopy(data or {}))

    def _path(self, ident):
        if not isinstance(ident, str) or not re.fullmatch('[0-9a-f]{32}', ident):
            raise ValueError('Identificador de nota inválido')
        return self.directory / (ident + '.json')

    def _write(self, ident, note):
        path = self._path(ident)
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        temporary = self.directory / ('.' + uuid4().hex + '.tmp')
        try:
            with temporary.open('x', encoding='utf-8') as stream:
                os.chmod(temporary, 0o600)
                json.dump(dict(id=ident, **note), stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)

    def _read(self):
        notes, errors = [], []
        for path in sorted(self.directory.glob('*.json')):
            try:
                self._path(path.stem)
                if path.is_symlink() or path.stat().st_size > 700000:
                    continue
                value = json.loads(path.read_text(encoding='utf-8'))
                notes.append(dict(id=path.stem, **clean_note(value)))
            except (ValueError, OSError, TypeError):
                errors.append(path.name)
        return notes, errors

    def _current(self):
        notes, errors = self._read()
        notes.extend(deepcopy(list(self._drafts.values())))
        return sorted(notes, key=lambda note: note['id']), errors

    def _work(self, kind, data):
        created = ''
        try:
            existing, _ = self._current()
            colors = ('paper', 'ink', 'lines', 'pin')
            if kind in {'create', 'quick_create'}:
                created = uuid4().hex
                note = clean_note(dict(title='' if kind == 'quick_create' else 'Nueva nota', group=data.get('group', ''),
                                       style=dict(STYLE, tilt=round(random.uniform(-20, 20), 1))))
                peer = next((n for n in existing if note['group'] and n['group'] == note['group']), None)
                if peer:
                    note['style'].update({key: peer['style'][key] for key in colors})
                if kind == 'quick_create':
                    self._drafts[created] = dict(note, id=created, ephemeral=True,
                                                 quick_position=[data.get('x', 0), data.get('y', 0)])
                else:
                    self._write(created, note)
            elif kind in ('save', 'delete', 'discard_empty'):
                ident = data.get('id')
                path = self._path(ident)
                previous = next((n for n in existing if n['id'] == ident), None)
                if kind == 'discard_empty' and previous is None:
                    pass
                elif path.is_symlink() or previous is None:
                    raise ValueError('La nota ya no existe o no se puede leer')
                elif kind in {'delete', 'discard_empty'}:
                    if kind == 'delete' or not (previous['title'].strip() or previous['text'].strip()):
                        path.unlink(missing_ok=True)
                        self._drafts.pop(ident, None)
                else:
                    note = clean_note(data)
                    peers = [n for n in existing if n['id'] != ident and note['group'] and n['group'] == note['group']]
                    changed = data.get('color_keys', [key for key in colors if note['style'][key] != previous['style'][key]])
                    if not isinstance(changed, list) or any(key not in colors for key in changed):
                        raise ValueError('Colores de grupo inválidos')
                    # Text-only drafts must not restore a palette changed by another note.
                    if peers:
                        for key in colors:
                            if key not in changed:
                                note['style'][key] = peers[0]['style'][key]
                    if ident in self._drafts and not (note['title'].strip() or note['text'].strip()):
                        self._drafts[ident].update(note)
                    else:
                        self._write(ident, note)
                        self._drafts.pop(ident, None)
                    for peer in peers:
                        if any(peer['style'][key] != note['style'][key] for key in changed):
                            peer['style'].update({key: note['style'][key] for key in changed})
                            if peer['id'] in self._drafts:
                                self._drafts[peer['id']].update(clean_note(peer))
                            else:
                                self._write(peer['id'], clean_note(peer))
            elif kind != 'refresh':
                raise ValueError('Acción desconocida')
            notes, errors = self._current()
            state = dict(notes=notes, error='Algunas notas no se pudieron leer; sus archivos se conservan.' if errors else '', loaded=True, created_id=created)
        except (OSError, ValueError, TypeError) as error:
            # Reflect any successful individual writes if a later group write failed.
            notes, _ = self._current()
            state = dict(self.snapshot, notes=notes, error=f'No se pudo guardar el cambio: {error}', created_id='')
        with self._lock:
            self._snapshot = state
        self.bus.emit(NOTES_CHANGED, self.snapshot)
        return self.snapshot

    def close(self):
        self._executor.shutdown(wait=True)
