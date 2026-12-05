"""Hypridle timeouts driven by Jugoo settings.

Writes ``~/.config/hypr/hypridle.conf`` and restarts ``hypridle``. Timeout ``never``
omits the matching listener. DPMS sits between lock and suspend when both exist.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

NEVER = "never"

DEFAULT_LOCK_MINUTES = "5"
DEFAULT_SUSPEND_MINUTES = "30"

TIMEOUT_CHOICES: tuple[tuple[str, str], ...] = (
    (NEVER, "Nunca"),
    ("1", "1 min"),
    ("2", "2 min"),
    ("5", "5 min"),
    ("10", "10 min"),
    ("15", "15 min"),
    ("30", "30 min"),
    ("45", "45 min"),
    ("60", "60 min"),
)


@dataclass(frozen=True)
class IdleTimeouts:
    lock_minutes: str = DEFAULT_LOCK_MINUTES
    suspend_minutes: str = DEFAULT_SUSPEND_MINUTES


def parse_timeout_minutes(raw: object) -> int | None:
    """Return minutes as int, or ``None`` for never / invalid."""
    text = str(raw or "").strip().lower()
    if not text or text == NEVER:
        return None
    try:
        value = int(text)
    except ValueError:
        return None
    return value if value > 0 else None


def default_hypr_dir() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "hypr"


def hypridle_conf_path(hypr_dir: Path | None = None) -> Path:
    return (hypr_dir or default_hypr_dir()) / "hypridle.conf"


def resolve_lock_command(jugoo_bin: str | None = None) -> str:
    """Command used by hypridle / PowerService to open the lock screen."""
    binary = jugoo_bin or shutil.which("jugoo") or str(Path.home() / ".local" / "bin" / "jugoo")
    return f"pidof hyprlock || {binary} --hyprlock"


def render_hypridle_conf(
    timeouts: IdleTimeouts,
    *,
    lock_cmd: str | None = None,
) -> str:
    """Pure renderer for hypridle.conf from timeout settings."""
    lock_cmd = lock_cmd or resolve_lock_command()
    lock_s = _minutes_to_seconds(timeouts.lock_minutes)
    suspend_s = _minutes_to_seconds(timeouts.suspend_minutes)

    lines = [
        "general {",
        f"    lock_cmd = {lock_cmd}",
        "    before_sleep_cmd = loginctl lock-session",
        "    after_sleep_cmd = hyprctl dispatch dpms on",
        "}",
        "",
    ]

    if lock_s is not None:
        lines.extend(
            [
                "listener {",
                f"    timeout = {lock_s}",
                f"    on-timeout = {lock_cmd}",
                "}",
                "",
            ]
        )

    dpms_s = _dpms_seconds(lock_s, suspend_s)
    if dpms_s is not None:
        lines.extend(
            [
                "listener {",
                f"    timeout = {dpms_s}",
                "    on-timeout = hyprctl dispatch dpms off",
                "    on-resume = hyprctl dispatch dpms on",
                "}",
                "",
            ]
        )

    if suspend_s is not None:
        lines.extend(
            [
                "listener {",
                f"    timeout = {suspend_s}",
                "    on-timeout = systemctl suspend",
                "}",
                "",
            ]
        )

    return "\n".join(lines).rstrip() + "\n"


def apply_idle_timeouts(
    timeouts: IdleTimeouts,
    *,
    hypr_dir: Path | None = None,
    lock_cmd: str | None = None,
    restart: bool = True,
    runner: Callable[[list[str]], None] | None = None,
) -> Path:
    """Write hypridle.conf and restart only when the file content changes."""
    path = hypridle_conf_path(hypr_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    rendered = render_hypridle_conf(timeouts, lock_cmd=lock_cmd)
    previous = ""
    if path.is_file():
        try:
            previous = path.read_text(encoding="utf-8")
        except OSError:
            previous = ""
    if previous == rendered:
        return path
    path.write_text(rendered, encoding="utf-8")
    if restart:
        _restart_hypridle(runner=runner)
    return path


def timeouts_from_settings(get_value: Callable[[str], object]) -> IdleTimeouts:
    return IdleTimeouts(
        lock_minutes=str(get_value("pantalla.lock_timeout_min") or DEFAULT_LOCK_MINUTES),
        suspend_minutes=str(
            get_value("pantalla.suspend_timeout_min") or DEFAULT_SUSPEND_MINUTES
        ),
    )


def _minutes_to_seconds(raw: object) -> int | None:
    minutes = parse_timeout_minutes(raw)
    return None if minutes is None else minutes * 60


def _dpms_seconds(lock_s: int | None, suspend_s: int | None) -> int | None:
    """Dim the display between lock and suspend when there is room."""
    if lock_s is None:
        return None
    candidate = lock_s * 3
    if suspend_s is not None:
        if suspend_s <= lock_s:
            return None
        # Keep a minute of headroom before suspend when possible.
        upper = max(lock_s + 60, suspend_s - 60)
        candidate = min(candidate, upper)
        if candidate <= lock_s:
            return None
    return candidate


def _restart_hypridle(*, runner: Callable[[list[str]], None] | None = None) -> None:
    execute = runner or _default_runner
    # Stop quietly; start detached so apply does not block the UI thread long.
    try:
        execute(["pkill", "-x", "hypridle"])
    except Exception:  # noqa: BLE001 — absence is fine
        pass
    binary = shutil.which("hypridle")
    if binary is None:
        return
    execute(["sh", "-c", f"exec '{binary}' >/dev/null 2>&1 &"])


def _default_runner(command: list[str]) -> None:
    subprocess.run(
        command,
        check=False,
        capture_output=True,
        timeout=3.0,
    )
