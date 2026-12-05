"""Power menu state and server-side confirmation, using the existing executor."""
from uuid import uuid4

from ...servicios.energia.menu import POWER_MENU_ENTRIES, POWER_CONFIRM_COPY
from ..bridge.protocol import Message
from .panel_geometry import place_control_panel


class QtPowerMenu:
    def __init__(self, host, execute):
        self.host, self.execute = host, execute
        self.pending = ""
        self.token = ""
        self.geometry = None

    def reset(self):
        self.pending = ""
        self.token = ""

    def snapshot(self):
        return dict(session=self.host._show_generation, card_geometry=self.geometry,
            max_height=getattr(self, "max_height", None),
            entries=[dict(action=action, label=label, icon=icon, destructive=destructive)
                     for action, label, icon, destructive in POWER_MENU_ENTRIES],
            pending=self.pending, token=self.token,
            confirmation=POWER_CONFIRM_COPY.get(self.pending, ("", "")))

    def place(self, anchor):
        from ...identity import TITLE_QT_POWER
        from ...config import POWER_MENU_OFFSET
        placement, self.geometry = place_control_panel(self.host, anchor, TITLE_QT_POWER,
            preferred_width=320, preferred_height=430, offset=POWER_MENU_OFFSET)
        self.max_height = self.geometry["height"]
        return dict(placement, popup_max_height=self.max_height)

    def publish(self):
        self.host._server.broadcast(Message(op="power.changed", payload=self.snapshot()))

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
