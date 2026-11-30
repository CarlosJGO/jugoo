"""PC activity for the phone: window titles plus CPU, without a screen share."""

from __future__ import annotations

import subprocess
import time
from collections import deque
from typing import Any, Callable

MAX_EVENTS = 16
MAX_PROCS = 8
MAX_WATCH = 8
BUSY_CPU = 8.0
QUIET_CPU = 2.0
ADVANCED_WINDOW_S = 25.0
QUIET_AFTER_S = 90.0

# (label, hints matched against window class, title and process name)
WATCHED = (
    ("Cursor", ("cursor",)),
    ("ChatGPT", ("chatgpt", "openai")),
    ("Navegador", ("firefox", "chrome", "chromium", "brave", "librewolf")),
    ("VS Code", ("code", "vscode", "codium")),
)

STATE_LABELS = {
    "avanzo": "Avanzó",
    "trabajando": "Trabajando",
    "quieto": "Quieto",
    "espera": "En espera",
}


def read_process_table() -> str:
    try:
        result = subprocess.run(
            ["ps", "-axo", "pcpu,comm", "--no-headers", "--sort=-pcpu"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    if result.returncode != 0:
        return ""
    return result.stdout


def parse_processes(raw: str, *, limit: int = MAX_PROCS) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line in raw.splitlines():
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        try:
            cpu = float(parts[0])
        except ValueError:
            continue
        name = parts[1].strip()
        if not name or cpu < 0.5:
            continue
        rows.append({"n": name[:40], "cpu": round(cpu, 1)})
        if len(rows) >= limit:
            break
    return rows


def cpu_for_hints(raw: str, hints: tuple[str, ...]) -> float:
    total = 0.0
    for line in raw.splitlines():
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        name = parts[1].casefold()
        if not any(hint in name for hint in hints):
            continue
        try:
            total += float(parts[0])
        except ValueError:
            continue
    return total


def watch_kind(app_class: str, title: str, name: str) -> tuple[str, tuple[str, ...]] | None:
    haystack = f"{app_class} {title} {name}".casefold()
    for label, hints in WATCHED:
        if any(hint in haystack for hint in hints):
            return label, hints
    return None


def classify_state(*, cpu: float | None, title_age_s: float, changed_recently: bool) -> str:
    if changed_recently:
        return "avanzo"
    if cpu is not None and cpu >= BUSY_CPU:
        return "trabajando"
    if title_age_s >= QUIET_AFTER_S and (cpu is None or cpu < QUIET_CPU):
        return "quieto"
    return "espera"


class ActivityTracker:
    """Remembers window titles so the phone can see progress, not just a snapshot."""

    def __init__(self, *, clock: Callable[[], float] = time.time) -> None:
        self._clock = clock
        self._titles: dict[str, tuple[str, float]] = {}
        self._events: deque[dict[str, Any]] = deque(maxlen=MAX_EVENTS)

    def update(
        self,
        windows: list[dict[str, Any]],
        *,
        processes: str,
        cpu: float | None,
        ram: float | None,
    ) -> dict[str, Any]:
        now = self._clock()
        seen: set[str] = set()
        watch: list[dict[str, Any]] = []
        focus: dict[str, Any] | None = None
        for window in windows:
            address = str(window.get("a") or "")
            title = str(window.get("t") or "")
            name = str(window.get("n") or "App")
            app_class = str(window.get("c") or "")
            if not address:
                continue
            seen.add(address)
            previous = self._titles.get(address)
            title_changed = previous is not None and previous[0] != title
            if previous is None or title_changed:
                self._titles[address] = (title, now)
            if title_changed and previous is not None:
                self._events.appendleft(
                    {
                        "ts": now,
                        "n": name[:40],
                        "t": title[:120],
                        "was": previous[0][:120],
                    }
                )
            stored_title, changed_at = self._titles[address]
            age = max(0.0, now - changed_at)
            kind = watch_kind(app_class, stored_title, name)
            if kind is None:
                continue
            label, hints = kind
            if label == "ChatGPT":
                hints = hints + ("firefox", "chrome", "chromium", "brave", "librewolf")
            app_cpu = cpu_for_hints(processes, hints)
            state = classify_state(
                cpu=app_cpu,
                title_age_s=age,
                changed_recently=title_changed,
            )
            item = {
                "n": label,
                "app": name[:40],
                "t": stored_title[:120],
                "cpu": round(app_cpu, 1),
                "state": state,
                "label": STATE_LABELS[state],
                "f": bool(window.get("f")),
            }
            watch.append(item)
            if item["f"] and focus is None:
                focus = item
        for address in list(self._titles):
            if address not in seen:
                del self._titles[address]
        watch.sort(key=lambda item: (not item["f"], item["n"].casefold()))
        return {
            "t": "activity",
            "cpu": None if cpu is None else round(cpu, 1),
            "ram": None if ram is None else round(ram, 1),
            "focus": focus,
            "watch": watch[:MAX_WATCH],
            "events": list(self._events),
            "procs": parse_processes(processes),
        }
