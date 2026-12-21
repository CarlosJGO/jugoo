"""Buscar carpetas del home por nombre o por ruta (``/.config``, ``/proyectos/jug``).

La lista de carpetas se lee con ``find`` en otro proceso, solo cuando se busca
una, y se queda en memoria. Mientras llega (la primera vez tras encender puede
tardar unos segundos) ya se ofrecen las de la propia ruta escrita.
"""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import threading
import time
from typing import Callable

from .texto import fold_search_text

_MAX = 30
_TOPE = 80_000
_RELEER_SEG = 30
# Salen en la búsqueda, pero no lo que tienen dentro (escribir su ruta sí entra).
_SIN_ENTRAR = ('node_modules', '.git', '__pycache__', '.cache', '.venv', 'venv', 'steamapps', 'steamrt64')


class Carpetas:
    def __init__(self, on_ready: Callable[[], object] = lambda: None, *, home: Path | None = None,
                 clock=time.monotonic) -> None:
        self._home, self._on_ready, self._clock = home or Path.home(), on_ready, clock
        self._indice: list[tuple[str, str]] = []  # (ruta relativa, la misma sin acentos ni mayúsculas)
        self._leido = float('-inf')
        self._leyendo = threading.Lock()

    def preparar(self) -> None:
        """Lee la lista en segundo plano si no hay una reciente."""
        if self._clock() - self._leido < _RELEER_SEG or not self._leyendo.acquire(blocking=False):
            return
        threading.Thread(target=self._leer, name='busqueda-carpetas', daemon=True).start()

    def _leer(self) -> None:
        try:
            indice = self._listar()
            if indice:
                self._indice = indice
            self._leido = self._clock()
        finally:
            self._leyendo.release()
        self._on_ready()

    def _listar(self) -> list[tuple[str, str]]:
        nombres = [parte for nombre in _SIN_ENTRAR for parte in ('-o', '-name', nombre)][1:]
        orden = ['nice', '-n', '10', 'find', '.', '-xdev', '-mindepth', '1', '-type', 'd', '(', '(', *nombres, ')', '-prune', '-print0',
                 '-o', '-print0', ')']
        try:
            salida = subprocess.run(orden, cwd=self._home, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL, timeout=60).stdout
        except (OSError, subprocess.SubprocessError):
            return []
        rutas = [os.fsdecode(ruta)[2:] for ruta in salida.split(b'\0')[:_TOPE] if ruta]
        return [(ruta, ruta.lower() if ruta.isascii() else fold_search_text(ruta)) for ruta in rutas]

    def buscar(self, texto: str) -> list[dict]:
        """``texto`` es lo escrito después de la primera barra."""
        rutas = dict.fromkeys(self._directas(texto))
        partes = [parte for parte in fold_search_text(texto).split('/') if parte]
        if partes:
            rutas |= dict.fromkeys(self._del_indice(partes))
        return [self._fila(ruta) for ruta in list(rutas)[:_MAX]]

    def _directas(self, texto: str) -> list[str]:
        """La carpeta escrita y las que la completan, leídas del disco en el momento."""
        padre, _, inicio = texto.rpartition('/')
        padre = os.path.normpath(padre) if padre.strip('/') else ''
        if padre.startswith(('..', '/')):
            return []
        try:
            with os.scandir(self._home / padre) as entradas:
                nombres = [entrada.name for entrada in entradas if entrada.is_dir()]
        except (OSError, ValueError):
            return []
        buscado = fold_search_text(inicio)
        nombres = [(fold_search_text(nombre), nombre) for nombre in nombres]
        nombres = sorted((plegado != buscado, plegado.startswith('.'), plegado, nombre) for plegado, nombre in nombres
                         if plegado.startswith(buscado))
        rutas = [os.path.join(padre, nombre) for *_orden, nombre in nombres]
        return [padre, *rutas] if padre and not inicio else rutas

    def _del_indice(self, partes: list[str]) -> list[str]:
        *padres, ultima = partes
        ocultas = any(parte.startswith('.') for parte in partes)
        halladas = []
        for ruta, plegada in self._indice:
            # Descartar por la ruta entera es mucho más barato que partirla.
            if ultima not in plegada:
                continue
            padre, _, nombre = plegada.rpartition('/')
            if ultima not in nombre or not _en_orden(padres, padre):
                continue
            nota = 0 if nombre == ultima else 1 if nombre.startswith(ultima) else 2
            escondida = not ocultas and (plegada[0] == '.' or '/.' in plegada)
            halladas.append((nota > 0, escondida, nota, plegada.count('/'), len(plegada), ruta))
        halladas.sort()
        return [ruta for *_orden, ruta in halladas[:_MAX]]

    def _fila(self, ruta: str) -> dict:
        return {'kind': 'folder', 'id': str(self._home / ruta), 'name': os.path.basename(ruta) or ruta,
                'comment': '~/' + ruta, 'icon': 'folder'}


def _en_orden(partes: list[str], ruta: str) -> bool:
    desde = 0
    for parte in partes:
        lugar = ruta.find(parte, desde)
        if lugar < 0:
            return False
        desde = lugar + len(parte)
    return True
