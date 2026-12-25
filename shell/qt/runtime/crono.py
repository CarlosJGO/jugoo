"""Timer and stopwatch: the counting lives here, CronoWindow.qml only draws it.

Both keep counting with the window closed. Time comes from CLOCK_BOOTTIME, so
a suspended laptop does not stop them and changing the date does not move them.
"""

from __future__ import annotations

import math
import time
from typing import Callable

from PyQt6.QtCore import QObject, QProcess, Qt, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

from ...identity import TITLE_QT_CRONO

MAX_SECONDS = 99 * 3600 + 59 * 60 + 59
DEFAULT_SECONDS = 5 * 60
_ALARM_ROUND_MS = 1300
_ALARM_ROUNDS = 25  # about half a minute, then it gives up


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


class CronoApi(QObject):
    """QML singleton of the window (``import Jugoo.Center 1.0``)."""

    modeChanged = pyqtSignal()
    ringingChanged = pyqtSignal()
    alarm = pyqtSignal()  # the countdown ended: show the window

    def __init__(self, *, sounds=None, on_finished: Callable[[int], None] | None = None,
                 now: Callable[[], int] = _boottime_ms, focus: Callable[[], None] = _hyprland_focus,
                 parent=None) -> None:
        super().__init__(parent)
        self._focus = focus
        if sounds is None:
            from ...servicios.audio.chasquido import Sonidos
            sounds = Sonidos()
        self._sounds = sounds
        self._on_finished = on_finished
        self._mode = "timer"
        self._window_visible = False
        self._rounds = 0
        self._counters = {"timer": Contador(down=True, now=now, parent=self),
                          "stopwatch": Contador(down=False, now=now, parent=self)}
        for mode, counter in self._counters.items():
            counter.ticked.connect(lambda mode=mode: self._tick(mode))
        self._counters["timer"].changed.connect(self.stopAlarm)
        self._counters["timer"].finished.connect(self._finish)
        self._bell = QTimer(self)
        self._bell.setInterval(_ALARM_ROUND_MS)
        self._bell.timeout.connect(self._ring)

    @pyqtProperty(QObject, notify=modeChanged)
    def counter(self) -> Contador:
        return self._counters[self._mode]

    @pyqtProperty(str, notify=modeChanged)
    def mode(self) -> str:
        return self._mode

    @mode.setter
    def mode(self, mode: str) -> None:
        if mode in self._counters and mode != self._mode:
            self._counters[self._mode].release()
            self._mode = mode
            self.modeChanged.emit()

    @pyqtProperty(bool, notify=ringingChanged)
    def ringing(self) -> bool:
        return self._rounds > 0

    @pyqtSlot(bool)
    def setWindowVisible(self, visible: bool) -> None:
        self._window_visible = visible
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

    def _finish(self) -> None:
        self.mode = "timer"
        self._rounds = _ALARM_ROUNDS
        self.ringingChanged.emit()
        self._bell.start()
        self._ring()
        self.alarm.emit()
        if self._on_finished is not None:
            self._on_finished(self._counters["timer"].total)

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

    def close(self) -> None:
        self.stopAlarm()
        self._sounds.close()
