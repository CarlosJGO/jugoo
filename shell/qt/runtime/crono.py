"""Timer, stopwatch and alarms: the counting lives here, CronoWindow.qml only draws it.

Timer and stopwatch keep counting with the window closed. Their time comes from
CLOCK_BOOTTIME, so a suspended laptop does not stop them and changing the date
does not move them. Alarms are the opposite: they follow the wall clock.
"""

from __future__ import annotations

import json
import math
import os
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable

from PyQt6.QtCore import QObject, QProcess, Qt, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

from ...identity import TITLE_QT_CRONO

MAX_SECONDS = 99 * 3600 + 59 * 60 + 59
DEFAULT_SECONDS = 5 * 60
_ALARM_ROUND_MS = 1300
_ALARM_ROUNDS = 25  # about half a minute, then it gives up
SNOOZE_MINUTES = 5
# An alarm missed while the laptop slept still rings if it is this recent.
_ALARM_GRACE = timedelta(minutes=30)


def _boottime_ms() -> int:
    return time.clock_gettime_ns(time.CLOCK_BOOTTIME) // 1_000_000


def hyprctl(*arguments: str) -> None:
    """Without waiting for it."""
    process = QProcess()
    process.setProgram("hyprctl")
    process.setArguments(list(arguments))
    process.setStandardOutputFile(QProcess.nullDevice())
    process.startDetached()


def _hyprland_focus() -> None:
    # Hyprland matches the whole title, which ends with the application's name.
    hyprctl("dispatch", f'hl.dsp.focus({{ window = "title:^{TITLE_QT_CRONO}.*$" }})')


class Contador(QObject):
    """Counts down from ``total`` or up from zero, one signal per second."""

    changed = pyqtSignal()
    ticked = pyqtSignal()
    finished = pyqtSignal()

    def __init__(self, *, down: bool, now: Callable[[], int] = _boottime_ms, parent=None) -> None:
        super().__init__(parent)
        self._down, self._now = down, now
        self._total = DEFAULT_SECONDS * 1000 if down else 0
        self._base = self._total  # value when it last started or stopped
        self._since: int | None = None
        self._held = False  # stopped only while the user changes the time
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._advance)
        self._shown = self._whole(self._base)

    # ── value ──
    def _value(self) -> int:
        if self._since is None:
            return self._base
        elapsed = self._now() - self._since
        return max(0, self._base - elapsed) if self._down else min(MAX_SECONDS * 1000, self._base + elapsed)

    def _whole(self, value: int) -> int:
        # A countdown shows 5:00 during its whole first second.
        return math.ceil(value / 1000) if self._down else value // 1000

    @pyqtProperty(int, notify=changed)
    def seconds(self) -> int:
        return self._shown

    @pyqtProperty(int, notify=changed)
    def hundredths(self) -> int:
        return self._value() % 1000 // 10

    @pyqtProperty(int, notify=changed)
    def total(self) -> int:
        return self._total // 1000

    @pyqtProperty(bool, notify=changed)
    def running(self) -> bool:
        return self._since is not None or self._held

    @pyqtProperty(bool, notify=changed)
    def pristine(self) -> bool:
        """Nothing to reset."""
        return not self.running and self._base == self._total

    # ── control ──
    def _freeze(self) -> None:
        self._base = self._value()
        self._since = None
        self._timer.stop()

    def _resume(self) -> None:
        self._since = self._now()
        self._schedule()

    def _schedule(self) -> None:
        value = self._value()
        wait = value - (self._shown - 1) * 1000 if self._down else (self._shown + 1) * 1000 - value
        self._timer.start(max(1, wait))

    def _advance(self) -> None:
        value = self._value()
        second = self._whole(value)
        if second != self._shown:
            self._shown = second
            if value == 0 and self._down:
                self._freeze()
            self.changed.emit()
            self.ticked.emit()
            if value == 0 and self._down:
                self.finished.emit()
                return
        if self._since is not None:
            self._schedule()

    @pyqtSlot()
    def toggle(self) -> None:
        self.release()
        if self._since is not None:
            self._freeze()
            # A countdown stopped inside a second keeps showing that second.
            self._shown = self._whole(self._base)
        else:
            if self._down and self._base == 0:
                if self._total == 0:
                    return
                self._base = self._total  # it had ended: the same time again
                self._shown = self._whole(self._base)
            self._resume()
        self.changed.emit()

    @pyqtSlot()
    def reset(self) -> None:
        self._held = False
        self._since = None
        self._timer.stop()
        self._base = self._total
        self._shown = self._whole(self._base)
        self.changed.emit()

    # ── editing ──
    @pyqtSlot()
    def hold(self) -> None:
        if self._since is not None:
            self._freeze()
            self._held = True

    @pyqtSlot()
    def release(self) -> None:
        if not self._held:
            return
        self._held = False
        if self._base > 0 or not self._down:
            self._resume()
        self.changed.emit()

    @pyqtSlot(int, int)
    def setPart(self, part: int, value: int) -> None:
        """Change hours (0), minutes (1) or seconds (2) and leave the others."""
        parts = [self._shown // 3600, self._shown // 60 % 60, self._shown % 60]
        parts[part] = max(0, min(99 if part == 0 else 59, value))
        self._shown = parts[0] * 3600 + parts[1] * 60 + parts[2]
        self._base = self._shown * 1000
        if self._down:
            self._total = self._base
        if self._since is not None:
            self._resume()
        self.changed.emit()


def alarms_path() -> Path:
    data = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return Path(data) / "jugoo" / "alarmas.json"


def _clock_text(hour: int, minute: int) -> str:
    return f"{hour:02d}:{minute:02d}"


class Alarmas(QObject):
    """Alarms at a time of day: once, or every day. Saved in ``alarmas.json``.

    There is no timer at all while no alarm is on. With one on, a timer wakes at
    each minute boundary, and after a suspend it rings what it missed recently.
    """

    changed = pyqtSignal()
    draftChanged = pyqtSignal()
    due = pyqtSignal(str)  # "07:30"

    def __init__(self, *, path: Path | None = None, wall: Callable[[], datetime] = datetime.now,
                 parent=None) -> None:
        super().__init__(parent)
        self._path = path if path is not None else alarms_path()
        self._wall = wall
        self._items: list[dict[str, Any]] = self._load()
        # Only times after this ring: an alarm made for this same minute waits a day.
        now = wall()
        self._since = {item["id"]: now for item in self._items}
        self._snoozed: datetime | None = None
        self._draft = [7, 0]
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.check)
        self._arm()

    # ── file ──
    def _load(self) -> list[dict[str, Any]]:
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        items = []
        for raw in data.get("alarmas", []) if isinstance(data, dict) else []:
            try:
                hour, minute = int(raw["hora"]), int(raw["minuto"])
            except (KeyError, TypeError, ValueError):
                continue
            if 0 <= hour < 24 and 0 <= minute < 60:
                items.append({"id": str(raw.get("id") or uuid.uuid4().hex[:8]), "hour": hour, "minute": minute,
                              "on": bool(raw.get("activa", True)), "repeat": bool(raw.get("repetir", False))})
        return sorted(items, key=lambda item: (item["hour"], item["minute"]))

    def _save(self) -> None:
        data = {"alarmas": [{"id": item["id"], "hora": item["hour"], "minuto": item["minute"],
                             "activa": item["on"], "repetir": item["repeat"]} for item in self._items]}
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self._path.with_suffix(".tmp")
            temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            temporary.replace(self._path)
        except OSError as error:
            print(f"crono: no se pudieron guardar las alarmas: {error}", flush=True)

    def _changed(self) -> None:
        self._items.sort(key=lambda item: (item["hour"], item["minute"]))
        self._save()
        self._arm()
        self.changed.emit()

    def _find(self, alarm_id: str) -> dict[str, Any] | None:
        return next((item for item in self._items if item["id"] == alarm_id), None)

    # ── for QML ──
    @pyqtProperty("QVariantList", notify=changed)
    def items(self) -> list[dict[str, Any]]:
        return [dict(item, text=_clock_text(item["hour"], item["minute"])) for item in self._items]

    @pyqtProperty(str, notify=changed)
    def nextText(self) -> str:
        """The next alarm to ring, "" when none is on."""
        upcoming = self._upcoming()
        return upcoming[1] if upcoming else ""

    @pyqtProperty(int, notify=draftChanged)
    def draftHour(self) -> int:
        return self._draft[0]

    @pyqtProperty(int, notify=draftChanged)
    def draftMinute(self) -> int:
        return self._draft[1]

    @pyqtSlot(int, int)
    def setDraft(self, part: int, value: int) -> None:
        """Hours (0) or minutes (1) of the alarm about to be added."""
        if part in (0, 1):
            self._draft[part] = max(0, min(23 if part == 0 else 59, value))
            self.draftChanged.emit()

    @pyqtSlot(result=str)
    def add(self) -> str:
        hour, minute = self._draft
        same = next((item for item in self._items if (item["hour"], item["minute"]) == (hour, minute)), None)
        if same is not None:  # the same time twice is one alarm: switch it on
            if not same["on"]:
                self.setOn(same["id"], True)
            return same["id"]
        alarm_id = uuid.uuid4().hex[:8]
        self._items.append({"id": alarm_id, "hour": hour, "minute": minute, "on": True, "repeat": False})
        self._since[alarm_id] = self._wall()
        self._changed()
        return alarm_id

    @pyqtSlot(str, bool)
    def setOn(self, alarm_id: str, on: bool) -> None:
        item = self._find(alarm_id)
        if item is not None and item["on"] != on:
            item["on"] = on
            self._since[alarm_id] = self._wall()
            self._changed()

    @pyqtSlot(str, bool)
    def setRepeat(self, alarm_id: str, repeat: bool) -> None:
        item = self._find(alarm_id)
        if item is not None and item["repeat"] != repeat:
            item["repeat"] = repeat
            self._changed()

    @pyqtSlot(str)
    def remove(self, alarm_id: str) -> None:
        item = self._find(alarm_id)
        if item is not None:
            self._items.remove(item)
            self._since.pop(alarm_id, None)
            self._changed()

    def snooze(self, minutes: int = SNOOZE_MINUTES) -> None:
        self._snoozed = self._wall().replace(second=0, microsecond=0) + timedelta(minutes=minutes)
        self._arm()

    # ── ringing ──
    def _upcoming(self) -> tuple[datetime, str] | None:
        now = self._wall()
        times = []
        for item in self._items:
            if not item["on"]:
                continue
            at = now.replace(hour=item["hour"], minute=item["minute"], second=0, microsecond=0)
            if at <= now:
                at += timedelta(days=1)
            times.append((at, _clock_text(item["hour"], item["minute"])))
        if self._snoozed is not None and self._snoozed > now:
            times.append((self._snoozed, _clock_text(self._snoozed.hour, self._snoozed.minute)))
        return min(times) if times else None

    def _arm(self) -> None:
        if not any(item["on"] for item in self._items) and self._snoozed is None:
            self._timer.stop()
            return
        now = self._wall()
        # The next minute boundary, a little after it.
        wait = (60 - now.second) * 1000 - now.microsecond // 1000 + 50
        self._timer.start(max(50, min(60_050, wait)))

    @pyqtSlot()
    def check(self) -> None:
        now = self._wall()
        rang, missed = None, False
        for item in self._items:
            if not item["on"]:
                continue
            at = now.replace(hour=item["hour"], minute=item["minute"], second=0, microsecond=0)
            if at > now:
                at -= timedelta(days=1)
            if at <= self._since.get(item["id"], now):
                continue
            self._since[item["id"]] = now
            if not item["repeat"]:
                item["on"] = False
            # Slept through it long ago: a one-off alarm is spent, but it is too late to ring.
            if now - at <= _ALARM_GRACE:
                rang = rang or _clock_text(item["hour"], item["minute"])
            else:
                missed = True
        if self._snoozed is not None and self._snoozed <= now:
            if now - self._snoozed <= _ALARM_GRACE:
                rang = rang or _clock_text(self._snoozed.hour, self._snoozed.minute)
            self._snoozed = None
        if rang is not None or missed:
            self._changed()
        else:
            self._arm()
        if rang is not None:
            self.due.emit(rang)

    def close(self) -> None:
        self._timer.stop()


class CronoApi(QObject):
    """QML singleton of the window (``import Jugoo.Center 1.0``)."""

    modeChanged = pyqtSignal()
    ringingChanged = pyqtSignal()
    windowVisibleChanged = pyqtSignal()
    alarm = pyqtSignal()  # the countdown ended or an alarm is due: show the window

    MODES = ("timer", "stopwatch", "alarm")

    def __init__(self, *, sounds=None, on_finished: Callable[[int], None] | None = None,
                 on_alarm: Callable[[str], None] | None = None, alarms: Alarmas | None = None,
                 now: Callable[[], int] = _boottime_ms, focus: Callable[[], None] = _hyprland_focus,
                 parent=None) -> None:
        super().__init__(parent)
        self._focus = focus
        if sounds is None:
            from ...servicios.audio.chasquido import Sonidos
            sounds = Sonidos()
        self._sounds = sounds
        self._on_finished = on_finished
        self._on_alarm = on_alarm
        self._mode = "timer"
        self._window_visible = False
        self._rounds = 0
        self._ringing_for = ""  # "timer", or the time of the alarm that rings
        self._counters = {"timer": Contador(down=True, now=now, parent=self),
                          "stopwatch": Contador(down=False, now=now, parent=self)}
        for mode, counter in self._counters.items():
            counter.ticked.connect(lambda mode=mode: self._tick(mode))
        self._counters["timer"].changed.connect(self._timer_changed)
        self._counters["timer"].finished.connect(self._finish)
        self._alarms = alarms if alarms is not None else Alarmas(parent=self)
        self._alarms.due.connect(self._alarm_due)
        self._bell = QTimer(self)
        self._bell.setInterval(_ALARM_ROUND_MS)
        self._bell.timeout.connect(self._ring)

    @pyqtProperty(QObject, notify=modeChanged)
    def counter(self) -> Contador:
        # The alarms have no counter: the timer stands in so bindings never see null.
        return self._counters.get(self._mode, self._counters["timer"])

    @pyqtProperty(QObject, constant=True)
    def timer(self) -> Contador:
        return self._counters["timer"]

    @pyqtProperty(QObject, constant=True)
    def stopwatch(self) -> Contador:
        return self._counters["stopwatch"]

    @pyqtProperty(QObject, constant=True)
    def alarms(self) -> Alarmas:
        return self._alarms

    @pyqtProperty(str, notify=modeChanged)
    def mode(self) -> str:
        return self._mode

    @mode.setter
    def mode(self, mode: str) -> None:
        if mode in self.MODES and mode != self._mode:
            if self._mode in self._counters:
                self._counters[self._mode].release()
            self._mode = mode
            self.modeChanged.emit()

    @pyqtProperty(bool, notify=ringingChanged)
    def ringing(self) -> bool:
        return self._rounds > 0

    @pyqtProperty(str, notify=ringingChanged)
    def ringingAlarm(self) -> str:
        """Time of the alarm that rings ("07:30"); "" for the timer or silence."""
        return self._ringing_for if self._rounds > 0 and self._ringing_for != "timer" else ""

    @pyqtProperty(bool, notify=windowVisibleChanged)
    def windowVisible(self) -> bool:
        return self._window_visible

    @pyqtSlot(bool)
    def setWindowVisible(self, visible: bool) -> None:
        if visible != self._window_visible:
            self._window_visible = visible
            self.windowVisibleChanged.emit()
        if not visible:
            self.stopAlarm()

    @pyqtSlot()
    def takeFocus(self) -> None:
        self._focus()

    @pyqtSlot()
    def detent(self) -> None:
        self._sounds.detent()

    def _tick(self, mode: str) -> None:
        # Only the clock on screen is heard: closed, it counts in silence.
        if self._window_visible and mode == self._mode:
            self._sounds.click(self._counters[mode].seconds)

    def _start_ringing(self, mode: str, what: str) -> None:
        self.mode = mode
        self._ringing_for = what
        self._rounds = _ALARM_ROUNDS
        self.ringingChanged.emit()
        self._bell.start()
        self._ring()
        self.alarm.emit()

    def _finish(self) -> None:
        self._start_ringing("timer", "timer")
        if self._on_finished is not None:
            self._on_finished(self._counters["timer"].total)

    def _alarm_due(self, text: str) -> None:
        self._start_ringing("alarm", text)
        if self._on_alarm is not None:
            self._on_alarm(text)

    def _timer_changed(self) -> None:
        # Touching the timer silences its own bell, not an alarm's.
        if self._ringing_for == "timer":
            self.stopAlarm()

    def _ring(self) -> None:
        self._sounds.bell()
        self._rounds -= 1
        if self._rounds <= 0:
            self._bell.stop()
            self.ringingChanged.emit()

    @pyqtSlot()
    def stopAlarm(self) -> None:
        if self._rounds > 0:
            self._rounds = 0
            self._bell.stop()
            self.ringingChanged.emit()

    @pyqtSlot()
    def snooze(self) -> None:
        """The alarm that rings comes back in five minutes."""
        if self.ringingAlarm:
            self._alarms.snooze()
        self.stopAlarm()

    def close(self) -> None:
        self.stopAlarm()
        self._alarms.close()
        self._sounds.close()
