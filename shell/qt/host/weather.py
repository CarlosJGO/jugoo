"""Adapt ServicioClima to the Qt weather panel (forecast for today and next days)."""
from ..bridge.protocol import Message


class QtWeatherPanel:
    def __init__(self, host, service, open_settings=None):
        self.host = host
        self.service = service
        self.open_settings = open_settings or (lambda: None)
        self.geometry = None

    def snapshot(self):
        data = self.service.payload_panel() if self.service is not None else {"hay_datos": False, "mensaje": "Clima no disponible"}
        return dict(data, session=self.host._show_generation, card_geometry=self.geometry,
                    max_height=getattr(self, "max_height", None))

    def changed(self, _payload=None):
        if self.host.is_visible and self.host.current_view == "weather":
            self.host._server.broadcast(Message(op="weather.changed", payload=self.snapshot()))

    def place(self, anchor):
        from ...identity import TITLE_QT_WEATHER
        from .panel_geometry import place_control_panel
        placement, self.geometry = place_control_panel(self.host, anchor, TITLE_QT_WEATHER,
                                                       preferred_width=380, preferred_height=600)
        self.max_height = self.geometry["height"]
        return dict(placement, popup_max_height=self.max_height)

    def handle(self, payload):
        host = self.host
        if (not host.is_visible or host.current_view != "weather"
                or payload.get("session") != host._show_generation):
            return {"ok": False, "error": "El panel del clima ya no está activo"}
        if payload.get("kind") == "settings":
            host.hide(animate=False)
            self.open_settings()
            return {"ok": True}
        return {"ok": False, "error": "Acción del clima desconocida"}
