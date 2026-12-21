"""Power menu state and server-side confirmation, using the existing executor."""
from uuid import uuid4

from gi.repository import GLib

from ...servicios.energia.menu import POWER_MENU_ENTRIES, POWER_CONFIRM_COPY
from ...servicios.energia.perfil import PERFILES
from ...servicios.sistema.battery import (battery_icon_name, battery_visual_state, read_battery,
    read_supply_health, remaining_text, status_label)
from ..bridge.protocol import Message
from .panel_geometry import place_control_panel


_REFRESH_SEC = 3


class QtPowerMenu:
    def __init__(self, host, execute):
        self.host, self.execute = host, execute
        self.pending = ""
        self.token = ""
        self.geometry = None
        self.profiles = None  # PerfilesEnergia; lo pone la app
        self.auto = None  # PerfilAutomatico
        self.notify = lambda summary, body: None
        self._source = 0
        self._shown = None

    def reset(self):
        self.pending = ""
        self.token = ""

    def snapshot(self):
        return dict(session=self.host._show_generation, card_geometry=self.geometry,
            max_height=getattr(self, "max_height", None),
            entries=[dict(action=action, label=label, icon=icon, destructive=destructive)
                     for action, label, icon, destructive in POWER_MENU_ENTRIES],
            pending=self.pending, token=self.token,
            confirmation=POWER_CONFIRM_COPY.get(self.pending, ("", "")), energy=self.energy())

    def energy(self):
        battery = read_battery()
        if battery is None:
            data = dict(icon="computer-symbolic", state="normal", title="Conectado a la corriente", detail="",
                        health=read_supply_health() or "∞")
        else:
            data = dict(icon=battery_icon_name(battery), state=battery_visual_state(battery),
                        title=f"{battery.percent} % · {status_label(battery)}", detail=remaining_text(battery),
                        health=f"{battery.health} %" if battery.health else "")
        profiles = self.profiles
        rows = [] if profiles is None else [
            dict(id=key, label=label, icon=f"power-profile-{key}-symbolic", active=key == profiles.estado.activo)
            for key, label in PERFILES if key in profiles.estado.disponibles]
        auto = None
        if self.auto is not None and rows:
            reason = self.auto.motivo
            if not self.auto.activado:
                reason = f"{reason} · al salir vuelve el tuyo" if reason else "Elige el perfil según la carga"
            auto = dict(enabled=self.auto.activado, reason=reason)
        return dict(data, profiles=rows, auto=auto, busy=bool(profiles and profiles.ocupado),
                    needs_password=bool(profiles and profiles.pide_contrasena))

    def place(self, anchor):
        from ...identity import TITLE_QT_POWER
        from ...config import POWER_MENU_OFFSET
        placement, self.geometry = place_control_panel(self.host, anchor, TITLE_QT_POWER,
            preferred_width=320, preferred_height=640, offset=POWER_MENU_OFFSET)
        self.max_height = self.geometry["height"]
        if self.profiles is not None:
            self.profiles.actualizar()
        if not self._source:
            self._source = GLib.timeout_add_seconds(_REFRESH_SEC, self._tick)
        return dict(placement, popup_max_height=self.max_height)

    def _open(self):
        return self.host.is_visible and self.host.current_view == "power"

    def _tick(self):
        """Batería al día solo mientras el panel está abierto."""
        if not self._open():
            self._source = 0
            return False
        self.refresh()
        return True

    def refresh(self):
        if self._open() and self.energy() != self._shown:
            self.publish()
        return False

    def _set_auto(self, enabled):
        if self.auto is None:
            return {"ok": False, "error": "El perfil automático no está disponible"}
        self.auto.activar(enabled)
        if enabled and self.profiles.pide_contrasena:
            # Sin el ayudante no podría cambiar nada: instalarlo ahora.
            return self._apply(self.profiles.estado.activo)
        self.publish()
        return {"ok": True}

    def _set_profile(self, profile):
        if self.profiles is None:
            return {"ok": False, "error": "Los perfiles de energía no están disponibles"}
        if self.auto is not None:
            self.auto.a_mano()
        return self._apply(profile)

    def _apply(self, profile):
        profiles = self.profiles
        asks = profiles.pide_contrasena

        def done(error):
            if error or asks:
                label = dict(PERFILES)[profile]
                self.host._dispatch_main(lambda: self.notify(
                    "No se cambió el perfil de energía" if error else f"Perfil de energía: {label}",
                    error or "Listo: a partir de ahora no te pedirá la contraseña.") and False)

        if not profiles.cambiar(profile, done):
            return {"ok": False, "error": "Espera a que termine el cambio anterior"}
        if asks:  # el panel taparía la ventana de la contraseña
            self.host.hide(animate=False)
        else:
            self.publish()
        return {"ok": True}

    def publish(self):
        payload = self.snapshot()
        self._shown = payload["energy"]
        self.host._server.broadcast(Message(op="power.changed", payload=payload))

    def handle(self, payload):
        host = self.host
        if not host.is_visible or host.current_view != "power" or payload.get("session") != host._show_generation:
            return {"ok": False, "error": "El menú de energía ya no está activo"}
        kind = payload.get("kind")
        if kind == "cancel":
            self.reset()
            self.publish()
            return {"ok": True}
        action = payload.get("action")
        if kind == "profile":
            return self._set_profile(action)
        if kind == "auto":
            return self._set_auto(action == "on")
        entry = next((entry for entry in POWER_MENU_ENTRIES if entry[0] == action), None)
        if entry is None or kind not in {"select", "confirm"}:
            return {"ok": False, "error": "Acción de energía desconocida"}
        if kind == "select" and entry[3]:
            self.pending, self.token = action, uuid4().hex
            self.publish()
            return {"ok": True, "confirmation_required": True}
        if kind == "confirm":
            if not entry[3] or action != self.pending or not self.token or payload.get("token") != self.token:
                return {"ok": False, "error": "La confirmación ya no está pendiente"}
        elif self.pending:
            return {"ok": False, "error": "Cancela primero la confirmación actual"}
        if self.execute is None:
            return {"ok": False, "error": "El servicio de energía no está disponible"}
        self.reset()
        # Invalidate this session before queuing execution: duplicate clicks/replies
        # cannot invoke an action twice. No compositor-close effect before locking.
        host.hide(animate=False)

        def execute():
            self.execute(action)
            return False

        host._dispatch_main(execute)
        return {"ok": True}
