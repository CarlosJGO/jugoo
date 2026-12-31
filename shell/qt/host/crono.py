"""Timer/stopwatch/alarm window: where it opens, and the notice when time is up.

It is a window of its own, like the floating notes: it takes no part in the
panels' show/hide. While a clock counts, a click outside sends it to the bar;
the window asks for that watch (``crono.watch``). The counting lives in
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
    def __init__(self, host, post, speak=None):
        self.host, self.post = host, post
        self.speak = speak  # the cat; it returns None when it cannot now
        self.watching = False  # a click outside closes the window now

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

    def dismiss_outside(self):
        """After every click: tell the window if it fell outside."""
        if not self.watching:
            return
        from threading import Thread

        def probe():
            from ...identity import TITLE_QT_CRONO, qt_compositor_title
            from ...window_identity import client_rect, hyprland_cursor_position
            point = hyprland_cursor_position()
            window = client_rect(qt_compositor_title(TITLE_QT_CRONO))
            # The clock of the bar opens and closes it by itself.
            areas = [window, self.host._bar_button("clock")]
            if point is None or window is None or any(
                    x <= point[0] < x + w and y <= point[1] < y + h for x, y, w, h in filter(None, areas)):
                return

            def finish():
                if self.watching:
                    self.host._server.broadcast(Message(op="crono.outside", payload={}))
                return False
            self.host._dispatch_main(finish)

        Thread(target=probe, name="qt-crono-outside", daemon=True).start()

    def handle(self, payload):
        subject = ("alarma", {"que": payload["alarm"]}) if "alarm" in payload else (
            "temporizador", {"tiempo": duration_text(payload["seconds"])})
        if self.speak is not None and self.speak(*subject, expire_timeout_ms=0, actions=(("default", "Listo"),)):
            return {"ok": True}
        if "alarm" in payload:
            self.post(app_name="Jugoo", summary="Alarma", body=f"Son las {payload['alarm']}",
                      app_icon="alarm-symbolic")
        else:
            self.post(app_name="Jugoo", summary="Se acabó el tiempo",
                      body=f"Temporizador de {duration_text(payload['seconds'])}",
                      app_icon="alarm-symbolic")
        return {"ok": True}
