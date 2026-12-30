"""Abrir una carpeta con el administrador de archivos que esté en SUPER+E.

Con una configuración en Lua, ``hyprctl binds`` no dice qué lanza cada atajo:
se lee del archivo, resolviendo las variables (``FILE_MANAGER = "aidycexplorer"``).
Si no se averigua, AidyCExplorer; si falta, decide el sistema (``xdg-open``).
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
from typing import Callable

from ..atajos.hyprland import fetch_hyprctl_binds_json

_SUPER = 64
_BIND = re.compile(r'''^\s*hl\.bind\(\s*(?:\w+\s*\.\.\s*["']\s*\+\s*E|["']\s*SUPER\s*\+\s*E)\s*["']\s*,(.*)$''',
                   re.MULTILINE | re.IGNORECASE)
_VARIABLE = re.compile(r'''^\s*(?:local\s+)?(\w+)\s*=\s*(?:"([^"\n]*)"|'([^'\n]*)')''', re.MULTILINE)
_PIEZA = re.compile(r'''"([^"\n]*)"|'([^'\n]*)'|([A-Za-z_]\w*)''')


def carpeta_hypr() -> Path:
    return Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'hypr'


def _de_hyprctl(binds: list[dict] | None) -> str:
    for bind in binds or ():
        if (bind.get('dispatcher') == 'exec' and bind.get('modmask') == _SUPER and not bind.get('submap')
                and str(bind.get('key', '')).lower() == 'e'):
            return re.sub(r'^\s*\[[^\]]*\]\s*', '', str(bind.get('arg') or ''))
    return ''


def _de_lua(carpeta: Path) -> str:
    variables, orden = {}, ''
    for archivo in sorted(carpeta.rglob('*.lua')):
        try:
            texto = archivo.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        for nombre, doble, simple in _VARIABLE.findall(texto):
            variables.setdefault(nombre, doble or simple)
        if hallado := _BIND.search(texto):
            orden = hallado[1].split('--', 1)[0].split('{', 1)[0]
    return ''.join(doble or simple or variables.get(nombre, '') for doble, simple, nombre in _PIEZA.findall(orden))


def orden_gestor(*, binds: Callable[[], list[dict] | None] = fetch_hyprctl_binds_json,
                 carpeta: Path | None = None) -> list[str]:
    for leer in (lambda: _de_hyprctl(binds()), lambda: _de_lua(carpeta or carpeta_hypr())):
        try:
            orden = shlex.split(os.path.expandvars(leer()))
        except ValueError:
            continue
        # La última palabra también: el prefijo de lanzamiento existe aunque la app no.
        if orden and shutil.which(orden[0]) and (len(orden) == 1 or orden[-1].startswith('-') or shutil.which(orden[-1])):
            return orden
    return ['aidycexplorer' if shutil.which('aidycexplorer') else 'xdg-open']


def abrir_carpeta(ruta: str, *, orden: Callable[[], list[str]] = orden_gestor, popen=subprocess.Popen) -> str:
    """Devuelve el error para mostrar, o ''."""
    if not os.path.isdir(ruta):
        return 'Esa carpeta ya no existe.'
    try:
        popen([*orden(), ruta], cwd=Path.home(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
              stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError as error:
        return f'No pude abrir la carpeta: {error}'
    return ''
