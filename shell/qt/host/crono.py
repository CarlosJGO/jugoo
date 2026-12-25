"""Timer/stopwatch/alarm window: where it opens, and the notice when time is up.

It is a window of its own, like the floating notes: it takes no part in the
panels' show/hide, so a click outside does not close it. The counting lives in
the Qt process (``runtime/crono.py``).
"""
from ..bridge.protocol import Message

# CronoWindow.qml has this same size.
WIDTH, HEIGHT = 320, 424


def duration_text(seconds):
    hours, minutes, rest = seconds // 3600, seconds // 60 % 60, seconds % 60
    parts = [f"{value} {unit}" for value, unit in ((hours, "h"), (minutes, "min"), (rest, "s")) if value]
    return " ".join(parts) or "0 s"


class QtCronoWindow:
    def __init__(self, host, post):
        self.host, self.post = host, post

    def toggle(self, anchor):
        """Right click on the clock: open under it, or close."""
        from ...identity import TITLE_QT_CRONO, qt_compositor_title
        from ...popup_spawn import publish_absolute_spawn
        from .panel_geometry import place_control_panel
        _placement, box = place_control_panel(self.host, anchor, TITLE_QT_CRONO,
                                              preferred_width=WIDTH, preferred_height=HEIGHT)
        publish_absolute_spawn(title=qt_compositor_title(TITLE_QT_CRONO), x=box["x"], y=box["y"],
                               width=WIDTH, height=HEIGHT, no_anim=True)
        self.host._server.broadcast(Message(op="crono.toggle", payload={"x": box["x"], "y": box["y"]}))

    def handle(self, payload):
        if "alarm" in payload:
            self.post(app_name="Jugoo", summary="Alarma", body=f"Son las {payload['alarm']}",
                      app_icon="alarm-symbolic")
        else:
            self.post(app_name="Jugoo", summary="Se acabó el tiempo",
                      body=f"Temporizador de {duration_text(payload['seconds'])}",
                      app_icon="alarm-symbolic")
        return {"ok": True}
