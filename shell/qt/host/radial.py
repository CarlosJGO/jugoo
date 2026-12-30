"""Host-owned radial session; QML renders the existing sector geometry."""
from __future__ import annotations

from dataclasses import asdict

from gi.repository import GLib

from ...servicios.aplicaciones.applications import APP_ACTIVATE_REQUESTED, APP_NEW_INSTANCE_REQUESTED
from ...ui.shell_motion import MotionHold
from ...ui.theme import active_theme
from ...widgets.aplicaciones.radial_layout import radial_layout
from ..bridge.protocol import Message


def animation_duration_ms() -> int:
    theme = active_theme()
    if theme is None:
        return 190
    if not theme.animation.enabled or theme.animation.duration <= 0:
        return 0
    return max(140, min(240, int(theme.animation.duration)))


def _icon_theme() -> str:
    """The one the desktop has chosen. Asking for a schema that is not installed would abort."""
    from gi.repository import Gio
    source = Gio.SettingsSchemaSource.get_default()
    schema = "org.gnome.desktop.interface"
    if source is not None and source.lookup(schema, True) is not None:
        return Gio.Settings.new(schema).get_string("icon-theme")
    return ""


class QtRadialLauncher:
    def __init__(self, host):
        self._host = host
        self._payload = {"visible": False, "session": 0}
        self._mapped = False
        self._selected = False
        self._pending_action = None
        self._motion = MotionHold()
        self._timer = 0

    @property
    def visible(self):
        return self._mapped and self._host._server.client_count > 0

    def snapshot(self):
        return dict(self._payload)

    def show(self, monitor, origin=None):
        apps = self._host._applications.snapshot.pinned_apps()
        try:
            from ... import config
            layout = radial_layout(len(apps), monitor["width"], monitor["height"], origin=origin,
                                   ring_limit=config.RADIAL_RING_LIMIT)
        except ValueError as error:
            print(f"shell: radial launcher: {error}", flush=True)
            return False
        self._pending_action = None
        self._selected = False
        self._mapped = True
        self._payload = {
            "session": self._payload["session"] + 1, "visible": True,
            "monitor": monitor, "layout": asdict(layout),
            "apps": [{"id": app.id, "name": app.name, "icon": app.icon} for app in apps],
            "duration": animation_duration_ms(),
        }
        if name := _icon_theme():
            self._payload["icon_theme"] = name
        self._publish()
        return True

    def close(self, *, immediate=False):
        if not self._mapped:
            return
        if not self._payload["visible"] and not immediate:
            return
        self._payload = dict(self._payload, visible=False, immediate=immediate)
        self._publish()
        if immediate:
            self._finish(False)

    def _publish(self):
        self._cancel_timer()
        self._motion.hold()
        session = self._payload["session"]
        visible = self._payload["visible"]
        self._host._server.broadcast(Message(op="radial.state", payload=self.snapshot()))
        # Recover if the UI disconnects or cannot acknowledge its animation.
        def expired():
            self._timer = 0
            if session == self._payload["session"] and visible == self._payload["visible"]:
                self._finish(visible)
            return False
        self._timer = GLib.timeout_add(self._payload.get("duration", 190) + 600, expired)

    def handle(self, payload):
        if payload["session"] != self._payload["session"]:
            return {"ok": False}
        kind = payload["kind"]
        if kind == "finished":
            visible = payload.get("visible", False)
            if visible == self._payload["visible"]:
                self._finish(visible)
            return {"ok": True}
        if kind == "close":
            self.close()
            return {"ok": True}
        if kind in {"activate", "new_instance"}:
            app_id = payload.get("id", "")
            if not self._payload["visible"] or self._selected or not any(
                app["id"] == app_id for app in self._payload.get("apps", [])
            ):
                return {"ok": False}
            self._selected = True
            self._pending_action = (kind, app_id)
            self.close()
            return {"ok": True}
        return {"ok": False}

    def _finish(self, visible):
        self._cancel_timer()
        self._motion.release()
        if visible:
            return
        self._mapped = False
        action, self._pending_action = self._pending_action, None
        if action is not None:
            kind, app_id = action
            self._host._event_bus.emit(
                APP_ACTIVATE_REQUESTED if kind == "activate" else APP_NEW_INSTANCE_REQUESTED,
                app_id,
            )

    def _cancel_timer(self):
        if self._timer:
            GLib.source_remove(self._timer)
            self._timer = 0

    def shutdown(self):
        self._pending_action = None
        self._mapped = False
        self._cancel_timer()
        self._motion.release()
