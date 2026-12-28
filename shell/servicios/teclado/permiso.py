"""Por qué la mascota no puede leer el teclado, y cómo decírselo al usuario.

``/dev/input`` es de root y del grupo ``input``. Los grupos se asignan al iniciar
sesión: si a alguien lo acaban de añadir, su barra sigue sin el permiso aunque se
reinicie (hereda los grupos de ``systemd --user``) y no hay otra que reiniciar el
equipo.
"""

from __future__ import annotations

import grp
import os
from pathlib import Path
import pwd
import subprocess
from typing import Callable, Iterable

from ...eventbus import EventBus
from ...runtime_paths import xdg_runtime_dir
from .actividad import KEYBOARD_LISTENER_STATUS, NO_PERMISSION, _listen_paths

GRUPO = "input"
REINICIAR = "reiniciar"  # ya está en el grupo, pero esta sesión es anterior
SIN_GRUPO = "sin_grupo"
OTRO = "otro"  # ni añadirlo al grupo ni reiniciar lo arreglan

TITULO = "La mascota no puede seguir el teclado"
TEXTOS = {
    REINICIAR: "El permiso ya está dado, pero esta sesión se abrió antes. "
               "Reinicia el equipo para que la mascota siga el teclado.",
    SIN_GRUPO: "Tu usuario no tiene permiso para leer el teclado.",
    OTRO: "El sistema no deja leer el teclado (/dev/input), aunque la sesión tiene el grupo "
          "«input» o ese grupo no existe. Revisa los permisos de /dev/input.",
}
# Se dice siempre antes de darlo: no es un permiso solo para la mascota.
RIESGO = ("Al darlo, cualquier programa que abras podrá leer todo lo que tecleas, "
          "contraseñas incluidas.")


def _usuario() -> str:
    return pwd.getpwuid(os.getuid()).pw_name


def motivo_de_grupo() -> str:
    """El motivo, sabiendo ya que no se puede leer."""
    try:
        grupo = grp.getgrnam(GRUPO)
        usuario = pwd.getpwuid(os.getuid())
    except KeyError:
        return OTRO
    if grupo.gr_gid in (os.getegid(), *os.getgroups()):
        return OTRO
    if usuario.pw_name in grupo.gr_mem or usuario.pw_gid == grupo.gr_gid:
        return REINICIAR
    return SIN_GRUPO


def motivo(rutas: Iterable[Path] | None = None) -> str:
    """Por qué no se lee ningún teclado ni ratón; vacío si alguno se lee o no hay."""
    rutas = [ruta for ruta in (_listen_paths() if rutas is None else rutas) if ruta.exists()]
    if not rutas or any(os.access(ruta, os.R_OK) for ruta in rutas):
        return ""
    return motivo_de_grupo()


def estado() -> dict[str, object]:
    """Lo que muestra Configuración: vacío si todo va bien."""
    razon = motivo()
    if not razon:
        return {}
    texto = TEXTOS[razon]
    return {"reason": razon, "title": TITULO, "can_grant": razon == SIN_GRUPO,
            "text": f"{texto} {RIESGO}" if razon == SIN_GRUPO else texto}


def conceder(pkexec: Callable[[list[str]], subprocess.CompletedProcess[str]]) -> tuple[bool, str]:
    """Añade al usuario al grupo (pide la contraseña). Bloquea: fuera del hilo principal."""
    resultado = pkexec(["/usr/sbin/usermod", "-aG", GRUPO, _usuario()])
    if resultado.returncode == 0:
        return True, TEXTOS[REINICIAR]
    detalle = (resultado.stderr or "").strip()
    return False, detalle or "Se canceló la autenticación o el sistema no lo permitió."


class AvisoPermiso:
    """Una notificación por motivo y arranque del equipo, aunque la barra se reinicie."""

    def __init__(self, bus: EventBus, avisar: Callable[[str, str], object]) -> None:
        self._bus = bus
        self._avisar = avisar

    def start(self, estado_actual: str = "") -> None:
        """El lector arranca antes que las notificaciones: se mira cómo está ya."""
        self._bus.subscribe(KEYBOARD_LISTENER_STATUS, self._on_lector)
        self._on_lector(estado_actual)

    def close(self) -> None:
        self._bus.unsubscribe(KEYBOARD_LISTENER_STATUS, self._on_lector)

    def _on_lector(self, estado_lector: object) -> None:
        if estado_lector != NO_PERMISSION:
            return
        razon = motivo_de_grupo()
        marca = xdg_runtime_dir() / f"aviso-teclado-{razon}"
        if marca.exists():
            return
        texto = TEXTOS[razon]
        if razon == SIN_GRUPO:
            texto += " Puedes darlo en Configuración, en la página de la mascota."
        self._avisar(TITULO, texto)
        try:
            marca.parent.mkdir(parents=True, exist_ok=True)
            marca.touch()
        except OSError:
            pass
