"""Run the existing Hyprland close effects for Qt cards without blocking GTK."""
from __future__ import annotations

import subprocess
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from ...identity import qt_compositor_title
from ...ui import disintegrate_hide as effect
from ...ui.shell_motion import MotionHold


class QtCloseEffects:
    def __init__(self, dispatch: Callable) -> None:
        self._dispatch = dispatch
        self._pending: tuple[threading.Event, MotionHold] | None = None

    @property
    def pending(self) -> bool:
        return self._pending is not None

    def cancel(self) -> None:
        pending, self._pending = self._pending, None
        if pending is not None:
            cancelled, motion = pending
            cancelled.set()
            motion.release()

    def start(self, titles: tuple[str, ...], on_ready: Callable[[bool], None], *, card_heights=None, card_rects=None) -> bool:
        from ... import config

        self.cancel()
        if not titles or not config.DISINTEGRATE_CLOSE_ENABLED or not effect._DISINTEGRATE_SCRIPT.is_file():
            return False
        cancelled = threading.Event()
        motion = MotionHold()
        pending = (cancelled, motion)
        self._pending = pending
        motion.hold()

        def capture(title: str) -> bool:
            if cancelled.is_set():
                return False
            rect = (card_rects or {}).get(title) or effect._client_global_rect(qt_compositor_title(title))
            if rect is None or cancelled.is_set():
                return False
            x, y, width, height = rect
            if card_heights and title in card_heights:
                height = min(height, card_heights[title])
            if width < 8 or height < 8:
                return False
            try:
                from ...window_identity import silence_popup_animation

                # The overlay owns exit; do not also play native windowsOut.
                if not card_rects or title not in card_rects:
                    silence_popup_animation(qt_compositor_title(title))
                # overlay-only never closes the application under the pointer.
                subprocess.run(
                    ["python3", str(effect._DISINTEGRATE_SCRIPT), "--overlay-only",
                     "--geometry", f"{x},{y} {width}x{height}"],
                    check=True, timeout=2.5,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                return True
            except (OSError, subprocess.SubprocessError):
                return False

        def finish(success: bool) -> bool:
            if self._pending is pending and not cancelled.is_set():
                self.cancel()
                on_ready(success)
            return False

        def work() -> None:
            try:
                # History and deck are separate cards: capture both concurrently,
                # without including the desktop pixels in the gap between them.
                with ThreadPoolExecutor(max_workers=2) as pool:
                    results = list(pool.map(capture, titles))
                success = all(results)
            except Exception:  # A capture failure must still allow dismissal.
                success = False
            if not cancelled.is_set():
                self._dispatch(lambda: finish(success))

        threading.Thread(target=work, name="jugoo-qt-close", daemon=True).start()
        return True
