"""Bar presentation adapter: the bar is drawn by Qt, services and controllers stay in the host.

QML reports the rectangle of each block; the host keeps it in ``shell.bar_anchors``,
which is all the popups need to open below the right one.
"""
from __future__ import annotations

import base64
import json
import math
import time
from datetime import datetime

from gi.repository import GLib

from ... import config
from ...runtime_paths import xdg_data_dir
from ...settings.widget_sizes import bar_height, widget_scales
from ...controllers.stats import gpu_tooltip, temperature_fill
from ...models import ActiveWindow, compose_workspace_blocks
from ...servicios.audio.audio import audio_output_icon_name
from ...servicios.escritorio.hyprland import (
    WINDOW_FOCUS_REQUESTED, WORKSPACE_REORDER_REQUESTED, WORKSPACE_REQUESTED,
)
from ...ui.theme import active_theme
from ...ui.workspace_accents import accent_key_for_workspace, resolve_accent_color, workspace_presentation
from ...widgets.multimedia.media_format import (
    compact_bar_primary, compact_bar_secondary, window_bar_primary, window_bar_secondary,
)
from ...servicios.multimedia.media import MEDIA_DISPLAY_PLAYER, MEDIA_DISPLAY_WINDOW, is_rustica_player
from ...servicios.multimedia.musica import suena_musica
from ...servicios.red.network import network_bar_state
from ...servicios.bluetooth.bluetooth import bluetooth_icon_name, bluetooth_visual_state, build_bluetooth_tooltip
from ...servicios.teclado.gatos import ABRE, rayo, zarpa
from ...servicios.sistema.battery import battery_icon_name, battery_visual_state, build_battery_tooltip, read_battery
from ..bridge.protocol import Message

_EVENTS = (
    "workspace_changed", "window_opened", "window_closed", "active_window_changed",
    "audio_changed", "media_changed", "media_display_mode_changed", "network_changed",
    "bluetooth_changed", "notifications_changed", "notifications_paused_changed",
    "tasks_changed", "settings_changed", "theme_changed", "workspace_accents_changed",
    "monitor_changed", "clima_changed", "downloads_changed", "fullscreen_changed", "floating_layout_changed",
)

# Shown until Hyprland answers for the first time.
_NO_WINDOW = ActiveWindow("", "", "", "", "window-new-symbolic")

# Blocks with a popup or panel below them. Workspaces and tray icons come and go.
_BLOCKS = frozenset({"media", "radial", "sound", "network", "bluetooth", "memory", "clock", "tasks",
                     "power", "settings"})

# Sections that change often and by themselves. They travel alone in
# ``bar.live``: the whole ``bar.state`` re-evaluates every binding of the bar.
# ``dock`` carries every window title (tooltips) and only its own window reads it.
_LIVE_SECTIONS = ("stats", "cat", "downloads", "dock")


# What only works for the bar: stopped while nobody can see it.
_BAR_ONLY = ("keyboard_activity", "descargas_service", "stats_controller")


# Between two songs the player stops for a moment: the cat keeps dancing.
_MUSIC_GRACE_SEC = 1.5
# The player may go on saying that it plays long after the sound stops (a browser
# keeps its stream open for seconds): without sound for this long, no dance.
_SILENCE_SEC = 1.0
# Under this, a level of the spectrum is silence; quiet music is above it.
_AUDIBLE = 0.005


def _steady(payload):
    """The part of the state whose changes need a whole ``bar.state``."""
    steady = {key: value for key, value in payload.items()
              if key not in _LIVE_SECTIONS and key != "spectrum"}  # bar.spectrum
    # Minutes left: only an accessible name, it can wait for the next message.
    steady["battery"] = {key: value for key, value in payload["battery"].items() if key != "tooltip"}
    return steady


def _shown(value):
    """Round as the QML does, so that invisible decimals are not a change."""
    return None if value is None else math.floor(value + 0.5)


def _shown_gib(value):
    return None if value is None else round(value / 1024**3, 1) * 1024**3


class QtBarHost:
    def __init__(self, shell, center, monitor=None):
        self.shell, self.center = shell, center
        self.bus = shell.event_bus
        self.geometry = None
        self.monitor_geometry = None
        self.monitor_name = ""
        self.monitor_origin = None
        if monitor is not None:
            self.monitor_origin = (monitor.x + monitor.width // 2, monitor.y + monitor.height // 2)
        self.retract = 0
        self.retract_keep_zone = False
        self.retract_ms = 0
        self._resting = False
        self._deaf = False          # nobody needs the sound
        self.ready = False
        self._greeted = False
        from .tray_menu import QtTrayMenu
        self.menu = QtTrayMenu(self)
        from .app_dock import AppDock
        self.dock = AppDock()
        self._closed = False
        self._music_until = 0.0
        self._listening = False     # the sound is being captured for the cats
        self._heard = 0.0           # when something sounded last, while listening
        self._hush = 0
        self._source = 0
        self._timer = 0
        self._last = None
        self._tray_order_path = xdg_data_dir() / "tray-order.json"
        try:
            order = json.loads(self._tray_order_path.read_text())
            self._tray_order = list(dict.fromkeys(order)) if isinstance(order, list) and all(isinstance(key, str) for key in order) else []
        except (OSError, ValueError):
            self._tray_order = []
        self._pixbuf_cache = {}
        self._anchors = {}
        self._spectrum = {"visible": False, "bars": []}
        self._subscriptions = [(event, self.changed) for event in _EVENTS]
        self._subscriptions.append(("audio_visualizer_changed", self.spectrum_changed))
        self._subscriptions.append(("keyboard_cat_frame", self.cat_changed))
        self._subscriptions.append(("keyboard_cat_paws", self.paws_changed))
        for event, callback in self._subscriptions:
            self.bus.subscribe(event, callback)

    def start(self):
        self._timer = GLib.timeout_add_seconds(1, self.tick)
        self.changed()

    def close(self):
        self._closed = True
        self.menu.close()
        for source in (self._timer, self._source, self._hush):
            if source:
                GLib.source_remove(source)
        self._timer = self._source = self._hush = 0
        for event, callback in self._subscriptions:
            self.bus.unsubscribe(event, callback)
        self.clear_anchors()

    def clear_anchors(self):
        for widget in self._anchors.values():
            widget._jugoo_qt_geometry = None
        self._anchors.clear()

    def tick(self):
        if self._closed:
            return False
        if self.ready and not self.center._server.client_count:
            self.ready = False
            self.geometry = None
            self.clear_anchors()
            self.menu.close()
        if not self.center._server.client_count:
            self.center.start_if_needed()
        self.publish()
        return True

    def changed(self, *_args):
        if not self._source and not self._closed:
            self._source = GLib.timeout_add(33, self.publish)

    def spectrum_changed(self, snapshot):
        self._spectrum = {"visible": snapshot.visible, "bars": list(snapshot.bars),
                          "peaks": list(snapshot.peaks), "colors": list(snapshot.colors),
                          "levels": list(snapshot.levels), "beat": [value * 1000 for value in snapshot.beat]}
        self.shell.keyboard_cat.golpe(snapshot.beat)
        self._hear(max((*snapshot.levels, *snapshot.bars), default=0.0) > _AUDIBLE)
        self.center._server.broadcast(Message(op="bar.spectrum", payload=self._spectrum))

    def _hear(self, sounds):
        """The dance ends with the sound, whatever the player says, and comes back with it."""
        if not self._listening or self._closed:
            return
        if sounds:
            now = time.monotonic()
            back = now - self._heard >= _SILENCE_SEC
            self._heard = now
            if back:
                self.changed()
        elif not self._hush:
            # In silence there are no more frames to tell when it has been enough.
            self._hush = GLib.timeout_add(int(_SILENCE_SEC * 1000) + 20, self._hushed)

    def _hushed(self):
        self._hush = 0
        self.changed()
        return False

    def cat_changed(self, *_args):
        """A key press only moves the cat; do not rebuild the whole snapshot."""
        if self._closed or self._last is None:
            return
        cat = self._cat_payload()
        if cat != self._last["cat"]:
            self._last["cat"] = cat
            self.center._server.broadcast(Message(op="bar.live", payload={"cat": cat}))

    def paws_changed(self, paws):
        """Which paw strikes and which ones hold a key; never which key."""
        if not self._closed and self._last is not None and config.KEYBOARD_CAT_ENABLED:
            self.center._server.broadcast(Message(op="bar.paws", payload=paws))

    @property
    def hidden(self):
        """Nobody can see the bar: behind a fullscreen window or on a workspace without it."""
        return (self.retract_keep_zone and self.retract >= self.height
                or bool(self.shell.hyprland.monitor_has_fullscreen(self.monitor_name)))

    def _rest(self, hidden):
        if hidden == self._resting:
            return
        self._resting = hidden
        for name in _BAR_ONLY:
            service = getattr(self.shell, name, None)
            if service is not None:
                service.pause(hidden)

    def _mute(self, deaf):
        if deaf != self._deaf:
            self._deaf = deaf
            self.shell.audio_visualizer.pause(deaf)

    def publish(self):
        self._source = 0
        if self._closed:
            return False
        hidden = self.hidden
        orbit = getattr(self.center, "orbit", None)
        watched = orbit is not None and orbit.visible
        music = self.music_plays()
        listens = music and (watched or self._cat_seen())
        # Before the snapshot: coming back, it already carries fresh readings,
        # and all of it travels with the order to slide in.
        self._rest(hidden)
        # The cats of the orbits dance over a fullscreen window too.
        deaf = hidden and not (watched and music)
        self._mute(deaf)
        if listens and not deaf and not self._listening:
            self._heard = time.monotonic()  # the capture needs a moment
        self._listening = listens and not deaf
        orbit_dances = watched and self.music_for_cats()
        last = self._last
        if hidden and last is not None and last["hidden"]:
            payload = last | self._unseen()
        else:
            payload = self.snapshot()
        self.shell.audio_visualizer.request_levels(listens)
        if watched:
            orbit.dance(orbit_dances)
        self._last = payload
        self._sync_cat(payload["cat"]["dance"])  # a new frame travels by itself (cat_changed)
        if last is None or _steady(payload) != _steady(last):
            self.center._server.broadcast(Message(op="bar.state", payload=payload))
            return False
        live = {key: payload[key] for key in _LIVE_SECTIONS if payload[key] != last[key]}
        if live:
            self.center._server.broadcast(Message(op="bar.live", payload=live))
        return False

    def _sync_cat(self, dances):
        cat = self.shell.keyboard_cat
        cat.quieto(self._resting)
        cat.musica(dances)

    def _cat_payload(self):
        cat = self.shell.keyboard_cat
        shortest, longest = cat.minutos_paseo or (0, 0)
        return {"enabled": config.KEYBOARD_CAT_ENABLED, "typing": cat.tecleando, "dance": self._cat_dances(),
                "falls": cat.gato.cae, "floor": 1 if cat.animador.otra or cat.habla else cat.gato.suelo, "tall": cat.gato.alto, "source": cat.cuadro.as_uri() if cat.cuadro else "",
                "layers": cat.patas.as_uri() if cat.patas else "", "clap": cat.palmas, "talk": cat.habla[0].parent.as_uri() if cat.habla else "", "mouths": len(cat.habla), "talk_until": cat.habla_hasta, "lean": cat.gato.inclina, "reach": cat.gato.recorre, "poses": cat.posturas, "whole": cat.gato.enteras, "two_souls": cat.gato.dos_almas,
                "rig": cat.fluido[0].as_uri() if cat.fluido else "", "rig_ms": cat.fluido[1] if cat.fluido else 0,
                "paw": zarpa(cat.gato.carpeta), "ray": rayo(cat.gato.carpeta), "opening": ABRE.get(cat.gato.carpeta.name, ""), "walk": cat.viaje, "walk_pose": cat.pose, "walk_turned": cat.girado,
                "walk_minutes": shortest, "walk_minutes_max": longest}

    def _cat_dances(self):
        """Only with music, and never behind a fullscreen window."""
        return self._cat_seen() and self.music_for_cats()

    def _cat_seen(self):
        return config.KEYBOARD_CAT_ENABLED and not self.shell.hyprland.monitor_has_fullscreen(self.monitor_name)

    def music_for_cats(self):
        """Whether a cat that is in view has something to dance to: here and in the orbits."""
        return self.music_plays() and (not self._listening or time.monotonic() - self._heard < _SILENCE_SEC)

    def music_plays(self):
        """Whether music is said to be playing, even if nothing is heard: enough to listen."""
        if not config.KEYBOARD_CAT_DANCE_ENABLED:
            return False
        shell, now = self.shell, time.monotonic()
        if suena_musica(shell.media_service.snapshot, shell.audio_service.snapshot, shell.hyprland.snapshot):
            self._music_until = now + _MUSIC_GRACE_SEC
        return now < self._music_until

    @staticmethod
    def _widget_scales():
        return widget_scales(config.BAR_WIDGET_SCALE, config.BAR_WIDGET_SCALES_JSON)

    @property
    def height(self):
        return bar_height(config.BAR_HEIGHT, self._widget_scales())

    def _tray_icon(self, item):
        pixbuf = item.icon_pixbuf
        if pixbuf is None:
            return "image://themeIcon/" + (item.icon_name or "application-x-executable")
        cached = self._pixbuf_cache.get(item.address)
        if cached is None or cached[0] != pixbuf:
            ok, data = pixbuf.save_to_bufferv("png", [], [])
            source = "data:image/png;base64," + base64.b64encode(data).decode() if ok else ""
            self._pixbuf_cache[item.address] = (pixbuf, source)
        return self._pixbuf_cache[item.address][1]

    def _unseen(self):
        """All that matters of a hidden bar: its place, its theme and the app dock."""
        found = self.shell.hyprland.snapshot
        workspaces, active = (found.workspaces, found.active_window) if found else ((), _NO_WINDOW)
        return self._place() | {"dock": self._dock_payload(workspaces, active.address)}

    def _place(self):
        return {"hidden": self.hidden, "theme": self.center._theme_payload(), "height": self.height,
                "widget_scales": self._widget_scales(), "top_margin": config.TOP_MARGIN, "retract": self.retract,
                "retract_keep_zone": self.retract_keep_zone, "retract_ms": self.retract_ms}

    def snapshot(self):
        shell = self.shell
        theme = active_theme()
        now = datetime.now()
        media = shell.media_service
        player = media.snapshot.active
        mode = media.display_mode
        active = shell.hyprland.snapshot.active_window if shell.hyprland.snapshot else _NO_WINDOW
        showing_media = player is not None and (is_rustica_player(player) if mode == "player" else media.snapshot.has_media)
        rustica = next((p for p in media.snapshot.players if is_rustica_player(p)), None)
        if mode == "player":
            title = player.title or player.identity if showing_media else "Rustica"
            subtitle = player.artist or player.identity if showing_media else "Sin reproducción"
            icon = "audio-x-generic-symbolic"
        elif showing_media:
            title, subtitle = compact_bar_primary(player), compact_bar_secondary(player)
            icon = "audio-x-generic-symbolic"
        else:
            title, subtitle, icon = window_bar_primary(active), window_bar_secondary(active), active.icon
            if icon.startswith("/"):
                from pathlib import Path
                icon = Path(icon).as_uri()
        workspaces = shell.hyprland.snapshot.workspaces if shell.hyprland.snapshot else ()
        ordered = [ws for block in compose_workspace_blocks(workspaces, config.WORKSPACES_PER_BLOCK) for ws in block.workspaces]
        ordered += [ws for ws in workspaces if ws.is_special or ws.id < 1]
        rows = []
        for ws in ordered:
            label, empty_icon = workspace_presentation(ws.name)
            key = accent_key_for_workspace(ws.name)
            audio = shell.audio_service.snapshot.get_workspace_audio(ws.id)
            special_active = ws.is_special and ws.name in self.shell.hyprland.visible_special_workspace_names
            rows.append({"id": ws.id, "name": ws.name, "label": label, "active": ws.active,
                         "special_active": special_active,
                         "block": (ws.id - 1) // config.WORKSPACES_PER_BLOCK if ws.id > 0 else -1,
                         "accent": resolve_accent_color(key) if key else "",
                         "playing": audio.is_playing, "muted": audio.has_muted,
                         "icons": [{"icon": w.icon or "application-x-executable", "address": w.address,
                                    "focused": w.address == ws.focused_window_address}
                                   for w in ws.windows[:config.WORKSPACE_VISIBLE_ICON_LIMIT]],
                         "more": [{"icon": w.icon or "application-x-executable", "address": w.address}
                                  for w in ws.windows[config.WORKSPACE_VISIBLE_ICON_LIMIT:]],
                         "extra": max(0, len(ws.windows) - config.WORKSPACE_VISIBLE_ICON_LIMIT),
                         "empty_icon": empty_icon})
        network = shell.network_service.snapshot
        bluetooth = shell.bluetooth_service.snapshot
        system_volume = shell.audio_service.snapshot.system_volume
        stats = shell.stats_controller.last
        stat = {"display_mode": str(getattr(config, "STATS_DISPLAY_MODE", "detailed") or "detailed"),
                "show_fan": bool(config.STATS_GPU_FAN_VISIBLE)}
        if stats:
            stat |= {"cpu": _shown(stats.cpu.usage_percent), "temperature": _shown(stats.cpu.temperature_c),
                    "cpu_level": stats.cpu.temperature_level,
                    "cpu_fill": temperature_fill(_shown(stats.cpu.temperature_c)), "memory": _shown(stats.memory.usage_percent),
                    "used": _shown_gib(stats.memory.used_bytes), "gpu_level": stats.gpu.temperature_level,
                    "fan": stats.gpu.fan_spinning, "gpu_tooltip": gpu_tooltip(stats)}
        icon_name = audio_output_icon_name(system_volume)
        tray_items = shell.tray_service.snapshots
        if config.TRAY_STACKED:
            before = list(self._tray_order)
            candidates = reversed(tray_items) if not before else tray_items
            for item in candidates:
                if item.item_id not in self._tray_order:
                    self._tray_order.append(item.item_id)
            if before != self._tray_order:
                try:
                    self._tray_order_path.parent.mkdir(parents=True, exist_ok=True)
                    self._tray_order_path.write_text(json.dumps(self._tray_order))
                except OSError:
                    pass
        tray = [{"id": item.address,
                 "rank": self._tray_order.index(item.item_id) if item.item_id in self._tray_order else -1, "icon": self._tray_icon(item), "tooltip": item.tooltip or item.title,
                 "attention": item.status == "NeedsAttention"} for item in tray_items]
        current_ids = {item.address for item in shell.tray_service.snapshots}
        self._pixbuf_cache = {key: value for key, value in self._pixbuf_cache.items() if key in current_ids}
        return {"enabled": True, **self._place(),
                "monitor": self.monitor_name, "monitor_origin": self.monitor_origin, "animations": bool(config.SHELL_ANIMATIONS_ENABLED and (theme is None or theme.animation.enabled)),
                "opacity": theme.effects.opacity if theme else 1, "starfield": config.STARFIELD_ENABLED, "background": theme.effects.background if theme else "space",
                "radius": theme.shape.radius if theme else 16, "font": shell.settings_manager.get("apariencia.ui_font"),
                "active_width": config.ACTIVE_WINDOW_WIDTH,
                "media": {"title": title, "subtitle": subtitle, "icon": icon, "mode": mode,
                          "artwork": player.artwork_path if showing_media else "", "busy": media.transport_busy,
                          # Music already has the cat dancing to it.
                          "show_spectrum": showing_media and not self._cat_dances(),
                          "playing": bool(player and is_rustica_player(player) and player.status == "playing"),
                          "volume": round(rustica.volume * 100) if rustica else None},
                "workspaces": rows, "mini_cava": config.WORKSPACE_MINI_CAVA_ENABLED,
                "visualizer_style": config.AUDIO_VISUALIZER_STYLE, "spectrum": self._spectrum,
                "cat": self._cat_payload(),
                "downloads": self._downloads_payload(),
                "dock": self._dock_payload(workspaces, active.address),
                "tray": tray, "tray_stacked": bool(config.TRAY_STACKED), "stats": stat,
                "network": network_bar_state(network),
                "bluetooth": {"icon": bluetooth_icon_name(bluetooth), "tooltip": build_bluetooth_tooltip(bluetooth),
                              "state": bluetooth_visual_state(bluetooth) or ""},
                "battery": self._battery_payload(),
                "sound": {"muted": bool(system_volume and system_volume.is_muted), "icon": icon_name or "audio-volume-high-symbolic", "unread": shell.notification_service.unread_count,
                          "paused": shell.notification_service.paused,
                          "volume": round(system_volume.volume * 100) if system_volume else 0},
                "clock": {"time": now.strftime(config.CLOCK_TIME_FORMAT), "date": now.strftime(config.CLOCK_DATE_FORMAT)},
                "weather": self._weather_payload(),
                "tasks": {"count": shell.tasks_service.snapshot.pending_today_count}}

    def _weather_payload(self):
        service = getattr(self.shell, "clima_service", None)
        return service.payload_barra() if service is not None else {"visible": False}

    def _dock_payload(self, workspaces, focused):
        if not config.APP_DOCK_ENABLED:
            return {"enabled": False, "fullscreen": False, "apps": []}
        return {"enabled": True, "top": self.height, "fullscreen": self.shell.hyprland.monitor_has_fullscreen(self.monitor_name),
                "apps": self.dock.apps(workspaces, focused, self.shell.hyprland.workspace_name_on(self.monitor_name) or None)}

    def _downloads_payload(self):
        service = getattr(self.shell, "descargas_service", None)
        if service is None or not config.DOWNLOAD_RING_ENABLED:
            return {"active": False, "percent": None, "progress": 0, "cuts": [], "waiting": False, "tooltip": ""}
        return service.payload

    @staticmethod
    def _battery_payload():
        battery = read_battery() if config.BATTERY_INDICATOR_ENABLED else None
        if battery is None:
            return {"visible": False}
        return {"visible": True, "percent": battery.percent, "icon": battery_icon_name(battery),
                "state": battery_visual_state(battery), "tooltip": build_battery_tooltip(battery)}

    def inspect(self):
        return {"state": self.snapshot(), "ready": self.ready, "geometry": self.geometry,
                "anchors": {key: getattr(widget, "_jugoo_qt_geometry", None) for key, widget in self._anchors.items()},
                "menu": self.menu.snapshot()}

    def set_retract(self, pixels, keep_zone=False, slide_ms=0):
        """Target retract; the QML bar eases to it over ``slide_ms``."""
        retract = max(0, min(self.height, int(pixels)))
        keep_zone = bool(keep_zone)
        if retract == self.retract and keep_zone == self.retract_keep_zone:
            return
        if retract != self.retract:
            # Only a new target picks the slide time: a zone-only update must
            # not retime a slide already running in QML.
            self.retract_ms = max(0, int(slide_ms))
        self.retract = retract
        self.retract_keep_zone = keep_zone
        self.publish()

    def _anchor(self, key):
        """The anchor of a block the bar really has, or None."""
        kind, _, ident = key.partition(":")
        if kind == "workspace":
            snapshot = self.shell.hyprland.snapshot
            known = snapshot is not None and any(str(ws.id) == ident for ws in snapshot.workspaces)
        elif kind == "tray":
            known = any(item.address == ident for item in self.shell.tray_service.snapshots)
        else:
            known = key in _BLOCKS
        return self.shell.bar_anchors[key] if known else None

    def handle(self, payload):
        kind = payload.get("kind")
        if kind in {"menu_close", "menu_open", "menu_activate", "menu_geometry"}:
            return self.menu.event(payload)
        if kind == "layout":
            self.monitor_name = str(payload.get("monitor", ""))
            self.geometry = tuple(payload["geometry"])
            self.monitor_geometry = tuple(payload.get("monitor_rect", self.geometry))
            self.shell.color_service.set_bar_inset(self.geometry[3])
            new = {}
            for key, rect in payload.get("anchors", {}).items():
                widget = self._anchor(key)
                if widget is not None:
                    widget._jugoo_qt_geometry = tuple(rect)
                    new[key] = widget
            for key, widget in self._anchors.items():
                if key not in new:
                    widget._jugoo_qt_geometry = None
                    if key.startswith("tray:"):
                        self.shell.bar_anchors.pop(key, None)
            self._anchors = new
            first, self.ready = not self.ready, True
            if first:
                self._greeted = False
            # While the bar puts itself together the cat greets when it arrives
            # ("cat_arrives"); this is for a bar that comes out whole.
            if not self._greeted and not payload.get("entering"):
                self._greeted = True
                self.shell.keyboard_cat.saludar()
            return {"ok": True}
        if kind == "entrance":
            # Out of sight until its turn: it waits on the first frame of its
            # greeting, so that the resting pose never shows before it.
            self._greeted = False
            self.shell.keyboard_cat.esperar_entrada()
            return None  # nobody waits for an answer
        if kind == "cat_arrives":
            self._greeted = True
            self.shell.keyboard_cat.saludar()
            return None
        if kind == "walk":
            return {"ok": self.shell.keyboard_cat.pasear(payload["distance"])}
        key = str(payload.get("target", ""))
        if kind == "dock":
            snapshot = self.shell.hyprland.snapshot
            address = self.dock.target(snapshot.workspaces, key, self.shell.hyprland.workspace_name_on(self.monitor_name) or None) if snapshot else None
            if address:
                self.bus.emit(WINDOW_FOCUS_REQUESTED, address)
            return {"ok": True}
        widget = self._anchor(key)
        if widget is not None and payload.get("rect"):
            widget._jugoo_qt_geometry = tuple(payload["rect"])
        button = payload.get("button", 1)
        shell = self.shell
        if kind == "reorder":
            ids = {ws.id for ws in shell.hyprland.snapshot.workspaces} if shell.hyprland.snapshot else set()
            source, target = payload.get("source"), payload.get("destination")
            if source in ids and target in ids and source > 0 and target > 0 and source != target:
                self.bus.emit(WORKSPACE_REORDER_REQUESTED, {"source_workspace": source, "target_workspace": target})
            return {"ok": True}
        if kind == "volume":
            shell.audio_service.set_system_volume(float(payload["value"]) / 100.0)
            return {"ok": True}
        if key.startswith("workspace:"):
            if kind == "click" and widget is not None:
                wid = int(key.split(":", 1)[1])
                if button == 3: shell.toggle_workspace_panel(wid)
                else: self.bus.emit(WORKSPACE_REQUESTED, wid)
        elif kind == "click":
            if key == "settings": shell.toggle_settings()
            elif key == "radial":
                if button == 3: shell.pinned_apps_controller.toggle_popup()
                else: shell.toggle_radial_launcher_from_bar()
            elif key == "power":
                if button == 1: shell.toggle_session()
            elif key == "cat": shell.actualizador.lanzar()
            elif key == "cat_pet": shell.keyboard_cat.caricia()
            elif key == "cat_change": shell.keyboard_cat.transformar()
            # Saved as the chosen one: Settings shows it and it is still there after a restart.
            elif key == "cat_reroll": shell.settings_manager.set("barra.keyboard_cat_style", shell.keyboard_cat.rotar())
            elif key == "network":
                if button == 1: shell.control_center_controller.toggle_network_panel()
                elif button == 3: shell.network_service.toggle_ethernet()
            elif key == "bluetooth":
                if button == 1: shell.control_center_controller.toggle_bluetooth_panel()
                elif button == 3: shell.bluetooth_service.toggle_powered()
            elif key == "sound": shell.toggle_notifications()
            elif key == "tasks": shell.control_center_controller.toggle_tasks_panel()
            elif key == "clock":
                if button == 3:
                    rect = payload.get("rect")
                    self.center.crono.toggle(dict(zip(("x", "y", "width", "height"), rect)) if rect else None)
                else: shell.calendar_controller.toggle_popup()
            elif key == "crono":
                # The chip beside the cat: the window comes back out of it.
                rect = payload.get("rect")
                self.center.crono.toggle(dict(zip(("x", "y", "width", "height"), rect)) if rect else None)
            elif key == "weather":
                rect = payload.get("rect")
                shell.control_center_controller.toggle_weather_panel(
                    dict(zip(("x", "y", "width", "height"), rect)) if rect else None)
            elif key == "memory":
                if button == 1: shell.stats_controller.toggle_popup()
            elif key == "media":
                if button in (1, 3):
                    shell.media_controller.open_popup_for_mode(MEDIA_DISPLAY_WINDOW if button == 1 else MEDIA_DISPLAY_PLAYER)
            elif key in {"previous", "play", "next"}:
                {"previous": shell.media_service.previous_track_player,
                 "play": shell.media_service.play_pause_player,
                 "next": shell.media_service.next_track_player}[key]()
            elif key.startswith("tray:"): self.tray_event(key[5:], payload)
        elif kind == "scroll" and key.startswith("tray:"):
            delta = payload.get("delta", 0)
            shell.tray_service.scroll(key[5:], delta, payload.get("orientation", 1))
        return {"ok": True}

    def tray_event(self, address, payload):
        shell = self.shell
        item = next((i for i in shell.tray_service.snapshots if i.address == address), None)
        if item is None:
            return
        button = payload.get("button", 1)
        rect = payload.get("rect", [payload.get("x", 0), payload.get("y", 0), 1, 1])
        x, y = payload.get("x", 0), payload.get("y", 0)
        if button == 3 or button == 1 and item.item_is_menu:
            self.menu.open(item, rect)
        elif button == 2 and item.supports_secondary_activate:
            shell.tray_service.secondary_activate(address, x, y)
        elif button == 1 and not shell.tray_service.activate(address, x, y):
            if item.menu_path:
                self.menu.open(item, rect)
            elif item.supports_context_menu:
                shell.tray_service.context_menu(address, x, y)
