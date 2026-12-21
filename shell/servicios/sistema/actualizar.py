"""Actualizar el sistema en una terminal (qué orden usar: ``shell/helpers/jugoo-actualizar``)."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
from typing import Callable

SCRIPT = Path(__file__).resolve().parents[2] / 'helpers/jugoo-actualizar'
# Terminal → argumentos que van antes de la orden.
_TERMINALES = {'kitty': (), 'ghostty': ('-e',), 'foot': (), 'alacritty': ('-e',), 'konsole': ('-e',),
               'xdg-terminal-exec': (), 'gnome-terminal': ('--wait', '--'), 'xfce4-terminal': ('--disable-server', '-x'),
               'xterm': ('-e',)}


def orden_terminal(which: Callable[[str], str | None] = shutil.which) -> list[str] | None:
    """La terminal de $TERMINAL si se puede usar, o la primera conocida."""
    preferida = Path(os.environ.get('TERMINAL', '')).name
    for nombre in (preferida, *_TERMINALES):
        if nombre in _TERMINALES and which(nombre):
            return [nombre, *_TERMINALES[nombre], str(SCRIPT)]
    return None


class Actualizador:
    """Una sola terminal de actualización a la vez; si ya está abierta, la enfoca."""

    def __init__(self, enfocar: Callable[[int], object], avisar: Callable[[str, str], object], *,
                 orden=orden_terminal, popen=subprocess.Popen) -> None:
        self._enfocar, self._avisar, self._orden, self._popen = enfocar, avisar, orden, popen
        self._proceso = None

    def lanzar(self) -> None:
        if self._proceso is not None and self._proceso.poll() is None:
            self._enfocar(self._proceso.pid)
            return
        orden = self._orden()
        if orden is None:
            self._avisar('No pude abrir la actualización', 'No encontré ninguna terminal instalada.')
            return
        try:
            self._proceso = self._popen(orden, cwd=Path.home(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError as error:
            self._avisar('No pude abrir la actualización', str(error))
