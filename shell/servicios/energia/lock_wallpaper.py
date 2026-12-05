"""Lock-screen wallpaper selection for hyprlock.

Modes:
- ``random``: pick from ``~/.cache/hyprlock/wallpapers.txt`` (same pool as before)
- ``fixed``: use the configured image path

``run_hyprlock`` writes a temp config with the chosen path and execs hyprlock.
"""

from __future__ import annotations

import os
import random
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Callable

MODE_RANDOM = "random"
MODE_FIXED = "fixed"

WALLPAPER_MODES: tuple[tuple[str, str], ...] = (
    (MODE_RANDOM, "Aleatorio"),
    (MODE_FIXED, "Imagen específica"),
)

_PATH_LINE = re.compile(r"^(\s*path\s*=\s*).*$")


def default_hypr_dir() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "hypr"


def wallpapers_list_path() -> Path:
    cache = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    return cache / "hyprlock" / "wallpapers.txt"


def hyprlock_conf_path(hypr_dir: Path | None = None) -> Path:
    return (hypr_dir or default_hypr_dir()) / "hyprlock.conf"


def read_wallpaper_pool(list_path: Path | None = None) -> tuple[Path, ...]:
    path = list_path or wallpapers_list_path()
    if not path.is_file():
        return ()
    items: list[Path] = []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return ()
    for line in text.splitlines():
        candidate = line.strip()
        if not candidate or candidate.startswith("#"):
            continue
        file_path = Path(candidate)
        if file_path.is_file():
            items.append(file_path)
    return tuple(items)


def pick_random_wallpaper(
    pool: tuple[Path, ...] | None = None,
    *,
    rng: random.Random | None = None,
) -> Path | None:
    items = pool if pool is not None else read_wallpaper_pool()
    if not items:
        return None
    chooser = rng.choice if rng is not None else random.choice
    return chooser(items)


def preview_wallpaper_path(
    mode: str,
    fixed_path: str,
    *,
    pool: tuple[Path, ...] | None = None,
) -> Path | None:
    """Path shown in settings preview. Random uses a stable first pool entry."""
    if str(mode).strip().lower() == MODE_FIXED:
        candidate = Path(str(fixed_path or "").strip())
        return candidate if candidate.is_file() else None
    items = pool if pool is not None else read_wallpaper_pool()
    if not items:
        return None
    return items[0]


def resolve_lock_wallpaper(
    mode: str,
    fixed_path: str,
    *,
    pool: tuple[Path, ...] | None = None,
    rng: random.Random | None = None,
    fallback: Path | None = None,
) -> Path | None:
    """Wallpaper used when locking the session."""
    if str(mode).strip().lower() == MODE_FIXED:
        candidate = Path(str(fixed_path or "").strip())
        if candidate.is_file():
            return candidate
        # Fall through to pool / fallback if the fixed file vanished.
    picked = pick_random_wallpaper(pool, rng=rng)
    if picked is not None:
        return picked
    if fallback is not None and fallback.is_file():
        return fallback
    return None


def replace_hyprlock_background_path(text: str, wallpaper: Path) -> str:
    """Replace the first ``path =`` assignment in a hyprlock config body."""
    replaced = False
    lines: list[str] = []
    for line in text.splitlines(keepends=True):
        match = _PATH_LINE.match(line.rstrip("\n"))
        if match and not replaced:
            newline = "\n" if line.endswith("\n") else ""
            lines.append(f"{match.group(1)}{wallpaper}{newline}")
            replaced = True
        else:
            lines.append(line)
    if not replaced:
        raise ValueError("hyprlock config has no background path line")
    return "".join(lines)


def write_temp_hyprlock_config(
    wallpaper: Path,
    *,
    base_config: Path | None = None,
    destination: Path | None = None,
) -> Path:
    base = base_config or hyprlock_conf_path()
    text = base.read_text(encoding="utf-8")
    rendered = replace_hyprlock_background_path(text, wallpaper)
    if destination is None:
        handle, name = tempfile.mkstemp(prefix="hyprlock-jugoo-", suffix=".conf")
        os.close(handle)
        destination = Path(name)
    destination.write_text(rendered, encoding="utf-8")
    return destination


def persist_fixed_hyprlock_path(
    wallpaper: Path,
    *,
    base_config: Path | None = None,
) -> Path:
    """Update the on-disk hyprlock.conf background when mode is fixed."""
    base = base_config or hyprlock_conf_path()
    text = base.read_text(encoding="utf-8")
    base.write_text(replace_hyprlock_background_path(text, wallpaper), encoding="utf-8")
    return base


def run_hyprlock(
    *,
    mode: str = MODE_RANDOM,
    fixed_path: str = "",
    base_config: Path | None = None,
    pool: tuple[Path, ...] | None = None,
    rng: random.Random | None = None,
    hyprlock_bin: str | None = None,
    executor: Callable[[list[str]], int] | None = None,
) -> int:
    """Resolve wallpaper, write temp config, run hyprlock (blocking)."""
    wallpaper = resolve_lock_wallpaper(
        mode,
        fixed_path,
        pool=pool,
        rng=rng,
        fallback=_fallback_from_config(base_config),
    )
    if wallpaper is None:
        print("jugoo --hyprlock: no wallpaper available", flush=True)
        return 1

    binary = hyprlock_bin or shutil.which("hyprlock")
    if binary is None:
        print("jugoo --hyprlock: hyprlock not found", flush=True)
        return 1

    temp_config: Path | None = None
    try:
        temp_config = write_temp_hyprlock_config(wallpaper, base_config=base_config)
        command = [binary, "-c", str(temp_config)]
        if executor is not None:
            return int(executor(command))
        completed = subprocess.run(command, check=False)
        return int(completed.returncode)
    finally:
        if temp_config is not None:
            try:
                temp_config.unlink(missing_ok=True)
            except OSError:
                pass


def settings_for_lock(get_value: Callable[[str], object]) -> tuple[str, str]:
    mode = str(get_value("pantalla.lock_wallpaper_mode") or MODE_RANDOM)
    path = str(get_value("pantalla.lock_wallpaper_path") or "")
    return mode, path


def apply_lock_wallpaper_setting(
    mode: str,
    fixed_path: str,
    *,
    base_config: Path | None = None,
) -> Path | None:
    """When fixed, persist the path into hyprlock.conf for tools that read it."""
    if str(mode).strip().lower() != MODE_FIXED:
        return None
    wallpaper = Path(str(fixed_path or "").strip())
    if not wallpaper.is_file():
        return None
    return persist_fixed_hyprlock_path(wallpaper, base_config=base_config)


def _fallback_from_config(base_config: Path | None) -> Path | None:
    path = base_config or hyprlock_conf_path()
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    for line in text.splitlines():
        match = _PATH_LINE.match(line)
        if match:
            candidate = Path(line.split("=", 1)[1].strip())
            return candidate if candidate.is_file() else None
    return None
