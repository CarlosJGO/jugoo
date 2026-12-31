"""Small windows under a block of the bar, all through one channel (``popup.*``).

Only one is open at a time. Each class says what its window shows (``state``)
and what its buttons do (``on_<kind>``, which returns an error or nothing).
"""
from __future__ import annotations

from calendar import Calendar
from datetime import date
from typing import Any

from ... import config
from ...icons import FALLBACK_ICON
from ...models import snapshot_windows, split_pinned_dock, windows_for_application
from ...servicios.aplicaciones.applications import (
    APP_ACTIVATE_REQUESTED,
    APP_NEW_INSTANCE_REQUESTED,
    APP_PIN_PROMOTE_FROM_OVERFLOW_REQUESTED,
    APP_PIN_REORDER_REQUESTED,
    APP_PIN_SEND_TO_OVERFLOW_REQUESTED,
    APP_PIN_SWAP_REQUESTED,
    APP_PIN_TOGGLE_REQUESTED,
)
from ...servicios.multimedia.media import MEDIA_DISPLAY_PLAYER, is_rustica_player, window_mode_players
from ...servicios.tareas.logic import calendar_day_mark, format_day_label, parse_iso_date
from ...widgets.multimedia.media_format import media_status_label
from ..bridge.protocol import Message
from .panel_geometry import place_control_panel

_MONTH_LABELS = ("", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
                 "Septiembre", "Octubre", "Noviembre", "Diciembre")
_MONTH_GRID = Calendar(firstweekday=0)
_KIB, _MIB, _GIB = 1024, 1024**2, 1024**3


class QtPopup:
    view = ""
    width = 260
    height = 620
    offset = 8

    def __init__(self, host) -> None:
        self.host = host
        self.geometry = None
        self.max_height = None

    @property
    def open(self) -> bool:
        return self.host.showing(self.view)

    def state(self) -> dict[str, Any]:
        raise NotImplementedError

    def snapshot(self) -> dict[str, Any]:
        return dict(self.state(), view=self.view, session=self.host._show_generation,
                    card_geometry=self.geometry, max_height=self.max_height)

    def place(self, anchor):
        placement, self.geometry = place_control_panel(
            self.host, anchor, self.view, preferred_width=self.width,
            preferred_height=self.height, offset=self.offset)
        self.max_height = self.geometry["height"]
        return dict(placement, popup_max_height=self.max_height)

    def changed(self, _payload=None) -> None:
        if self.open:
            self.host._server.broadcast(Message(op="popup.changed", payload=self.snapshot()))

    def handle(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.open or payload.get("session") != self.host._show_generation:
            return {"ok": False, "error": "La ventana ya no está activa"}
        action = getattr(self, "on_" + str(payload.get("kind")), None)
        error = "Acción desconocida" if action is None else action(payload)
        return {"ok": not error, "error": error or ""}


def _format_bytes(value: int | None) -> str:
    if value is None:
        return "--"
    if value < _MIB:
        return f"{value / _KIB:.0f} KB"
    if value < _GIB:
        return f"{value / _MIB:.0f} MB"
    return f"{value / _GIB:.1f} GB"


class QtMemoryPopup(QtPopup):
    """Read-only breakdown of the RAM block; ``StatsController`` feeds it."""

    view = "memory"
    width = 240
    offset = 6

    def __init__(self, host) -> None:
        super().__init__(host)
        self.memory = None
        self.applications: int | None = None

    def state(self) -> dict[str, Any]:
        memory = self.memory
        if memory is None:
            return {"rows": []}
        rows = [("Apps", self.applications), ("Caché", memory.cache_bytes), ("Libre", memory.free_bytes),
                ("Disponible", memory.available_bytes), ("Total", memory.total_bytes)]
        if memory.zram_data_bytes is not None:
            rows += [("ZRAM datos", memory.zram_data_bytes), ("Comprimida", memory.zram_compressed_bytes),
                     ("Física", memory.zram_physical_bytes)]
        return {"rows": [{"label": label, "value": _format_bytes(value)} for label, value in rows]}


class QtClockPopup(QtPopup):
    """Month grid, with the tasks of the chosen day."""

    view = "clock"
    width = 270

    def __init__(self, host, tasks) -> None:
        super().__init__(host)
        self.tasks = tasks
        self._pick(date.today())

    def _pick(self, day: date) -> None:
        self.selected = day
        self.year, self.month = day.year, day.month

    def place(self, anchor):
        self._pick(date.today())
        return super().place(anchor)

    def state(self) -> dict[str, Any]:
        return {
            "heading": f"{_MONTH_LABELS[self.month]} {self.year}",
            "days": self._days(),
            "tasks_heading": f"Tareas · {format_day_label(self.selected)}",
            "tasks": [{"id": item.id, "title": item.title, "notes": item.notes.strip(), "status": item.status,
                       "done": item.status == "completed", "can_toggle": item.status != "missed"}
                      for item in self._day_tasks()],
            "empty": "Sin tareas este día" if self.selected == date.today() else "Sin vencimientos este día",
        }

    def _days(self) -> list[dict[str, Any]]:
        today, records, days = date.today(), self.tasks.records(), []
        for day in _MONTH_GRID.itermonthdates(self.year, self.month):
            in_month = day.month == self.month
            mark = calendar_day_mark(records, day, today=today) if in_month else None
            days.append({"date": day.isoformat(), "day": day.day, "in_month": in_month,
                         "selected": day == self.selected,
                         "mark": "" if mark is None else "overdue" if mark[1] else "tasks"})
        return days

    def _day_tasks(self) -> list:
        items = list(self.tasks.tasks_for_date(self.selected))
        if self.selected == date.today():
            seen = {item.id for item in items}
            items += [item for item in self.tasks.snapshot.tasks
                      if item.status == "overdue" and item.id not in seen]
        return items

    def on_month(self, payload) -> None:
        months = self.year * 12 + self.month - 1 + (1 if payload.get("forward") else -1)
        # The calendar only knows years 1 to 9999, and draws days of the months around.
        if 24 <= months < 9999 * 12:
            self.year, self.month = months // 12, months % 12 + 1
        self.changed()

    def on_day(self, payload) -> str | None:
        day = parse_iso_date(payload.get("date", ""))
        if day is None:
            return "Fecha no válida"
        self._pick(day)
        self.changed()

    def on_toggle(self, payload) -> None:
        self.tasks.toggle(payload.get("id", ""), on_date=self.selected)

    def on_all(self, _payload) -> None:
        self.tasks.request_panel()


class QtPinnedPopup(QtPopup):
    """The pinned applications: open them, sort them, and their menu."""

    view = "pinned"
    offset = config.PINNED_OVERFLOW_OFFSET
    cell = 38  # of PinnedWindow.qml, with its gap

    def __init__(self, host, event_bus, applications, hyprland) -> None:
        super().__init__(host)
        self.bus = event_bus
        self.applications = applications
        self.hyprland = hyprland

    def place(self, anchor):
        columns = min(config.PINNED_APPS_VISIBLE_LIMIT, max(6, len(self.applications.snapshot.pinned_ids)))
        self.width = columns * self.cell + 24
        return super().place(anchor)

    def state(self) -> dict[str, Any]:
        snapshot, desktop = self.applications.snapshot, self.hyprland.snapshot
        windows = snapshot_windows(desktop)
        active = desktop.active_window.address if desktop is not None else ""
        extras = split_pinned_dock(snapshot.pinned_ids, config.PINNED_APPS_VISIBLE_LIMIT)[1]
        apps = []
        for app_id in snapshot.pinned_ids:
            app = snapshot.app_by_id(app_id)
            own = windows_for_application(app, windows) if app is not None else ()
            apps.append({"id": app_id, "name": app.name if app else app_id,
                         "icon": (app.icon if app else "") or FALLBACK_ICON, "extra": app_id in extras,
                         "running": bool(own), "focused": any(window.address == active for window in own)})
        return {"apps": apps, "grid_max": max(48, int(config.PINNED_OVERFLOW_MAX_HEIGHT)),
                "menu_max": max(160, int(config.PINNED_APP_MENU_MAX_HEIGHT))}

    def changed(self, _payload=None) -> None:
        if self.open and not self.applications.snapshot.pinned_ids:
            self.host.hide()
        super().changed()

    def handle(self, payload: dict[str, Any]) -> dict[str, Any]:
        pinned = self.applications.snapshot.pinned_ids
        if any(payload.get(key, "") not in pinned for key in ("id", "other") if key == "id" or key in payload):
            return {"ok": False, "error": "Esa aplicación ya no está fijada"}
        return super().handle(payload)

    # An application that opens needs the keyboard, and this window holds it.
    def on_open(self, payload) -> None:
        self.host.hide()
        self.bus.emit(APP_ACTIVATE_REQUESTED, payload["id"])

    def on_new(self, payload) -> None:
        self.host.hide()
        self.bus.emit(APP_NEW_INSTANCE_REQUESTED, payload["id"])

    def on_unpin(self, payload) -> None:
        self.bus.emit(APP_PIN_TOGGLE_REQUESTED, payload["id"])

    def on_to_extras(self, payload) -> None:
        self.bus.emit(APP_PIN_SEND_TO_OVERFLOW_REQUESTED, payload["id"])

    def on_to_bar(self, payload) -> None:
        self.bus.emit(APP_PIN_PROMOTE_FROM_OVERFLOW_REQUESTED, payload["id"])

    def on_swap(self, payload) -> None:
        self.bus.emit(APP_PIN_SWAP_REQUESTED, {"left_id": payload["id"], "right_id": payload.get("other", "")})

    def on_reorder(self, payload) -> None:
        self.bus.emit(APP_PIN_REORDER_REQUESTED, {"source_id": payload["id"], "target_id": payload.get("other", "")})


class QtAskPopup(QtPopup):
    """What is written to the cat, centered under the bar; ``QtAssistant`` shows the answer."""

    view = "ask"
    width = config.AI_PROMPT_WIDTH
    height = 160
    offset = 0

    def __init__(self, host, on_ask, question=lambda: None) -> None:
        super().__init__(host)
        self.on_ask = on_ask
        self.question = question  # of the cat, without an answer

    def state(self) -> dict[str, Any]:
        return {"ai": bool(config.TASK_WATCHER_AI_ENABLED), "question": self.question()}

    def place(self, _anchor):
        self.height = 380 if self.question() else 160
        rect = getattr(getattr(self.host, "bar", None), "monitor_geometry", None)
        if rect is None:
            from ...window_identity import query_hyprland_monitors
            monitors = query_hyprland_monitors()
            rect = (monitors[0].x, monitors[0].y, monitors[0].width) if monitors else (0, 0, self.width)
        return super().place({"x": int(rect[0] + rect[2] / 2), "y": int(rect[1] + config.AI_PROMPT_TOP_MARGIN),
                              "width": 0, "height": 0})

    def on_send(self, payload) -> str | None:
        error = self.on_ask(payload.get("text", ""), payload.get("id", ""))
        if not error:
            self.host.hide()
        return error


_MPRIS = "org.mpris.MediaPlayer2."
_SOURCE_KINDS = (("Música", ("rustica", "spotify", "rhythmbox")),
                 ("Navegador", ("firefox", "chromium", "chrome", "brave", "librewolf")),
                 ("Vídeo", ("vlc", "mpv", "totem", "celluloid")))


def _source_kind(player) -> str:
    names = f"{player.bus_name} {player.identity}".casefold()
    return next((kind for kind, known in _SOURCE_KINDS if any(name in names for name in known)), "Fuente")


class QtMediaPopup(QtPopup):
    """Rustica's player, or what sounds in the other applications."""

    view = "media"
    width = config.MEDIA_POPUP_WIDTH
    height = config.MEDIA_POPUP_MAX_HEIGHT
    offset = config.MEDIA_POPUP_OFFSET

    def __init__(self, host, service) -> None:
        super().__init__(host)
        self.service = service

    def state(self) -> dict[str, Any]:
        service, player = self.service, self.service.snapshot.active
        rustica = service.display_mode == MEDIA_DISPLAY_PLAYER
        if rustica and player is not None and not is_rustica_player(player):
            player = None
        return {"mode": service.display_mode, "busy": service.transport_busy and player is not None,
                "artwork_size": config.MEDIA_ARTWORK_SIZE,
                "track": self._idle(rustica) if player is None else self._track(player),
                "sources": [] if rustica else self._sources()}

    @staticmethod
    def _idle(rustica: bool) -> dict[str, Any]:
        if rustica:     # play opens it
            return {"title": "Rustica", "artist": "No está en ejecución", "album": "Pulsa play para abrirlo", "can_toggle": True}
        return {"title": "Ninguna fuente activa", "detail": "Elige Automático o una app cuando haya sonido",
                "kind": "Fuente", "status": "Sin audio"}

    @staticmethod
    def _track(player) -> dict[str, Any]:
        artist, album = player.artist.strip(), player.album.strip()
        return {"title": (player.title or player.identity or "Sin título").strip(), "artist": artist, "album": album,
                "detail": " · ".join(part for part in (artist, album) if part) or player.identity,
                "kind": _source_kind(player), "status": media_status_label(player.status), "playing": player.is_playing,
                "artwork": player.artwork_path, "position": player.position_usec, "duration": player.duration_usec,
                "can_seek": player.can_seek, "can_toggle": player.can_play or player.can_pause,
                "previous": player.can_go_previous, "next": player.can_go_next,
                "can_control": player.can_control, "loop": player.loop_status, "volume": player.volume}

    def _sources(self) -> list[dict[str, Any]]:
        players = window_mode_players(self.service.snapshot.players)
        if not players:
            return []
        manual = self.service.manual_player
        chosen = manual if any(player.bus_name == manual for player in players) else ""
        return [{"id": "", "name": "Automático", "detail": "Navegador / vídeo (sin Rustica)", "chosen": not chosen}] + [
            {"id": player.bus_name, "name": player.identity or player.bus_name.removeprefix(_MPRIS),
             "detail": " · ".join(part for part in (player.artist, player.title) if part) or media_status_label(player.status),
             "chosen": player.bus_name == chosen, "playing": player.is_playing} for player in players]

    def on_mode(self, payload) -> None:
        self.service.set_display_mode(payload.get("id", ""))

    def on_source(self, payload) -> None:
        if payload.get("id"):
            self.service.set_active_player(payload["id"])
        else:
            self.service.set_auto_player_selection()

    def on_play(self, _payload) -> None:
        self.service.play_pause()

    def on_previous(self, _payload) -> None:
        self.service.previous_track()

    def on_next(self, _payload) -> None:
        self.service.next_track()

    def on_loop(self, _payload) -> None:
        self.service.cycle_loop()

    def on_volume(self, payload) -> None:
        self.service.set_volume(payload.get("value", 0))

    def on_seek(self, payload) -> None:
        player = self.service.snapshot.active
        if player is not None and player.can_seek and player.duration_usec > 0:
            self.service.seek_to(int(player.duration_usec * payload.get("value", 0)))


class QtWorkspacePopup(QtPopup):
    """What sounds or listens in a workspace; the bar says which before opening it."""

    view = "workspace"
    width = 320
    height = 560
    offset = config.WORKSPACE_POPUP_OFFSET

    def __init__(self, host, audio) -> None:
        super().__init__(host)
        self.audio = audio
        self.workspace_id = 0

    def _streams(self) -> tuple:
        return self.audio.snapshot.get_workspace_audio(self.workspace_id).streams

    def state(self) -> dict[str, Any]:
        snapshot, apps = self.audio.snapshot, {}
        for stream in self._streams():
            app = apps.setdefault(stream.window_address or stream.application_name,
                                  {"name": stream.application_name, "icon": stream.icon or "audio-volume-high", "streams": []})
            title = stream.title if stream.title != stream.application_name else ""
            app["streams"].append({"id": stream.id, "capture": stream.stream_kind == "capture", "title": title,
                                   "volume": stream.volume, "muted": stream.is_muted,
                                   "device": stream.device_id, "device_name": stream.device_name})
        for app in apps.values():
            app["streams"].sort(key=lambda stream: stream["capture"])
        return {"workspace": self.workspace_id, "apps": list(apps.values()),
                "outputs": [{"id": device.id, "name": device.description} for device in snapshot.output_devices],
                "inputs": [{"id": device.id, "name": device.description} for device in snapshot.input_devices]}

    def _stream(self, payload):
        return next((stream for stream in self._streams() if stream.id == payload.get("id")), None)

    def on_volume(self, payload) -> str | None:
        if self._stream(payload) is None:
            return "Eso ya no suena"
        self.audio.set_stream_volume(payload["id"], payload.get("value", 0))

    def on_mute(self, payload) -> str | None:
        if self._stream(payload) is None:
            return "Eso ya no suena"
        self.audio.toggle_stream_mute(payload["id"])

    def on_device(self, payload) -> str | None:
        stream, snapshot = self._stream(payload), self.audio.snapshot
        capture = stream is not None and stream.stream_kind == "capture"
        devices = snapshot.input_devices if capture else snapshot.output_devices
        if stream is None or all(device.id != payload.get("other") for device in devices):
            return "Ese dispositivo ya no está"
        (self.audio.set_capture_source if capture else self.audio.set_playback_sink)(stream.id, payload["other"])
