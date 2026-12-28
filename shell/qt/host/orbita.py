"""Los espacios de trabajo como soles y sus ventanas como planetas en órbita.

Decide qué hay y dónde va cada sistema; ``qt/qml/OrbitWindow.qml`` lo dibuja, lo
hace girar y cuenta qué se ha pulsado o arrastrado. Abierta, sigue a Hyprland:
una ventana que se abre, se cierra o se mueve cambia de sitio en el momento.
"""
from __future__ import annotations

import json
from collections import Counter
from threading import Thread
from typing import Any

from ... import config
from ...hypr_socket import hypr_query
from ...models import compose_workspace_blocks
from ...runtime_paths import xdg_runtime_dir
from ...servicios.escritorio.hyprland import (
    ACTIVE_WINDOW_CHANGED,
    WINDOW_CLOSED,
    WINDOW_FOCUS_REQUESTED,
    WINDOW_MOVE_REQUESTED,
    WINDOW_OPENED,
    WORKSPACE_CHANGED,
    WORKSPACE_REQUESTED,
)
from ...servicios.pantalla import captura
from ...servicios.teclado.gatos import tecleadores
from ...ui.orbita_layout import repartir
from ...ui.workspace_accents import accent_key_for_workspace, resolve_accent_color, workspace_presentation
from ..bridge.protocol import Message

_PROPIAS = {"com.jugoo.shell", "jugoo"}  # los paneles de Jugoo no son planetas
_PIE = 44  # abajo, para la ayuda
_FONDO = "orbita-fondo-"


def pantalla() -> dict[str, Any] | None:
    """La enfocada, con el tamaño que ve una ventana (ya girado y escalado)."""
    try:
        monitores = json.loads(hypr_query("j/monitors", 1.0))
        monitor = next((m for m in monitores if m.get("focused")), None) or monitores[0]
        ancho, alto = int(monitor["width"]), int(monitor["height"])
        if int(monitor.get("transform") or 0) % 2:
            ancho, alto = alto, ancho
        escala = float(monitor.get("scale") or 1) or 1.0
        return {"name": str(monitor["name"]), "width": round(ancho / escala), "height": round(alto / escala)}
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return None


def cielo(workspaces, ancho: int, alto: int) -> dict[str, Any]:
    """Soles y planetas, ya con su sitio, para ``OrbitWindow.qml``."""
    workspaces = tuple(workspaces)
    orden = [ws for bloque in compose_workspace_blocks(workspaces, config.WORKSPACES_PER_BLOCK) for ws in bloque.workspaces]
    orden += [ws for ws in workspaces if ws.is_special or ws.id < 1]
    ventanas = [[w for w in ws.windows if w.address and w.app_class.casefold() not in _PROPIAS] for ws in orden]
    repetidas = Counter(_nombre(w) for grupo in ventanas for w in grupo)
    soles, planetas = [], []
    sistemas = repartir([len(g) for g in ventanas], ancho, alto - _PIE, por_orbita=int(config.ORBIT_RING_LIMIT))
    for ws, grupo, sistema in zip(orden, ventanas, sistemas):
        rotulo, icono = workspace_presentation(ws.name)
        clave = accent_key_for_workspace(ws.name)
        soles.append({
            "id": ws.id, "name": ws.name, "label": rotulo,
            "icon": "" if ws.name.isdigit() else icono,  # sin icono: su número
            "accent": resolve_accent_color(clave) if clave else "",
            "active": ws.active,
            "x": round(sistema.x, 1), "y": round(sistema.y, 1), "r": round(sistema.radio, 1),
            "sun": round(sistema.sol, 1), "planet": round(sistema.planeta, 1), "names": sistema.nombres,
            "rings": [round(radio, 1) for radio, _cuantos in sistema.anillos],
        })
        for indice, w in enumerate(grupo):
            anillo, puesto, comparten = sistema.lugar(indice)
            nombre = _nombre(w)
            planetas.append({
                "address": w.address, "sun": ws.id, "ring": anillo, "slot": puesto, "of": comparten,
                "icon": w.icon or "application-x-executable", "name": nombre, "title": w.title,
                # Dos ventanas de la misma app solo se distinguen por su título.
                "label": (w.title or nombre) if repetidas[nombre] > 1 else nombre,
                "focused": w.address == ws.focused_window_address,
            })
    return {"suns": soles, "planets": planetas}


def _nombre(w) -> str:
    return w.application_name or w.app_class or w.title or "Ventana"


class QtOrbita:
    def __init__(self, host, event_bus, hyprland, *, run=None):
        self._host, self._bus, self._hyprland = host, event_bus, hyprland
        self._run = run or (lambda work: Thread(target=work, name="orbita", daemon=True).start())
        self._session = 0
        self._visible = False
        self._opening = False
        self._screen: dict[str, Any] = {}
        self._workspace = 0         # el que estaba a la vista al abrir
        self._last: dict[str, Any] = {}
        self._dancing = False       # los gatos del fondo
        self._clean()
        for event in (WORKSPACE_CHANGED, WINDOW_OPENED, WINDOW_CLOSED, ACTIVE_WINDOW_CHANGED):
            event_bus.subscribe(event, self._changed)

    @property
    def visible(self) -> bool:
        return self._visible and self._host._server.client_count > 0

    def toggle(self) -> None:
        if self.visible:
            self.close()
        elif not self._opening:
            self._open()

    def close(self) -> None:
        if self._visible:
            self._visible = False
            self._send(visible=False)
            self._clean()

    def dance(self, dancing: bool) -> None:
        """Lo dice la barra, que ya mira si suena música para su gato."""
        if self._visible and dancing != self._dancing:
            self._dancing = dancing
            self._send(visible=True, dance=dancing, **self._last)

    def reset(self) -> None:
        """La interfaz acaba de conectarse: lo que enseñaba ya no está."""
        self._visible = False
        self._clean()

    def handle(self, payload):
        if not self._visible or payload["session"] != self._session:
            return {"ok": False}
        kind = payload["kind"]
        snapshot = self._hyprland.snapshot
        workspaces = snapshot.workspaces if snapshot else ()
        if kind in {"window", "move"} and not any(
                w.address == payload["address"] for ws in workspaces for w in ws.windows):
            return {"ok": False}
        target = next((ws for ws in workspaces if ws.id == payload.get("id")), None)
        if kind in {"workspace", "move"} and target is None:
            return {"ok": False}
        if kind == "move":
            self._bus.emit(WINDOW_MOVE_REQUESTED, {"address": payload["address"], "workspace": target.name})
            return {"ok": True}
        self._visible = False       # la ventana ya se está cerrando sola
        self._clean()
        if kind == "workspace":
            self._bus.emit(WORKSPACE_REQUESTED, target.id)
        elif kind == "window":
            self._bus.emit(WINDOW_FOCUS_REQUESTED, payload["address"])
        return {"ok": True}

    def _open(self) -> None:
        if not self._host._server.client_count:
            self._host.start_if_needed()
            return
        self._opening = True
        self._session += 1
        session = self._session

        def work():
            screen = pantalla()
            image = self._backdrop(session) if screen else ""
            cats = tecleadores() if screen else []

            def finish():
                self._opening = False
                if screen is None or self._hyprland.snapshot is None:
                    print("shell: orbit: Hyprland does not answer", flush=True)
                    self._clean()
                    return False
                self._screen, self._visible = screen, True
                self._workspace = self._hyprland.active_workspace_id
                self._last = self._sky()
                bar = getattr(self._host, "bar", None)
                self._dancing = bar is not None and bar.music_for_cats()
                self._send(visible=True, screen=screen["name"], image=image, cats=cats, dance=self._dancing, **self._last)
                if self._dancing:
                    bar.changed()   # que pida ya el pulso de la música
                return False
            self._host._dispatch_main(finish)
        self._run(work)

    @staticmethod
    def _backdrop(session: int) -> str:
        """Sin grim no hay foto: la vista se abre igual, sobre un fondo más oscuro."""
        try:
            frame = captura.tomar(session, prefijo=f"{_FONDO}pantalla-")
        except captura.CapturaError as reason:
            print(f"shell: orbit: {reason}", flush=True)
            return ""
        try:
            from ...servicios.pantalla.difuminado import difuminar
            return difuminar(frame, xdg_runtime_dir() / f"{_FONDO}{session}.ppm").as_uri()
        except (ImportError, OSError, ValueError) as reason:
            print(f"shell: orbit: {reason}", flush=True)
            return ""
        finally:
            frame.soltar()

    def _sky(self) -> dict[str, Any]:
        return cielo(self._hyprland.snapshot.workspaces, self._screen["width"], self._screen["height"])

    def _changed(self, _payload=None) -> None:
        if not self._visible or self._hyprland.snapshot is None:
            return
        if self._hyprland.active_workspace_id != self._workspace:
            self.close()            # se fue a otro espacio con el teclado
            return
        sky = self._sky()
        if sky != self._last:
            self._last = sky
            self._send(visible=True, **sky)

    def _send(self, **state) -> None:
        self._host._server.broadcast(Message(op="orbit.state", payload={"session": self._session, **state}))

    @staticmethod
    def _clean() -> None:
        for path in xdg_runtime_dir().glob(f"{_FONDO}*.ppm"):
            path.unlink(missing_ok=True)
