"""Local Steam identity for running windows, including Proton's irregular classes."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import re

from ...models import Window, normalize_steam_appid
from .library import steam_root_candidates

_STEAM_CLASS = re.compile(r"^steam_app_(\d+)$", re.IGNORECASE)


def window_appid(window: Window, proc_root: Path = Path('/proc')) -> str:
    match = _STEAM_CLASS.fullmatch(window.app_class.strip())
    if match:
        return normalize_steam_appid(match[1])
    # The client is not the game, even if a launcher gave it a game environment.
    if window.app_class.casefold() in {'steam', 'steamwebhelper'}:
        return ''
    try:
        pid = int(window.pid) if window.pid is not None else None
    except (TypeError, ValueError):
        pid = None
    seen = set()
    for _ in range(8):
        if not pid or pid <= 1 or pid in seen:
            break
        seen.add(pid)
        try:
            # Include start time in the key: a reused PID must never inherit an icon.
            stat = (proc_root / str(pid) / 'stat').read_text().rsplit(')', 1)[1].split()
            appid = _process_appid(str(proc_root), pid, stat[19])
            if appid:
                return appid
            pid = int(stat[1])
        except (OSError, ValueError, IndexError):
            break
    return ''


@lru_cache(maxsize=256)
def _process_appid(proc_root: str, pid: int, started: str) -> str:
    try:
        raw = (Path(proc_root) / str(pid) / 'environ').read_bytes()
    except OSError:
        return ''
    env = dict(part.split(b'=', 1) for part in raw.split(b'\0') if b'=' in part)
    for key in (b'SteamAppId', b'SteamGameId', b'STEAM_COMPAT_APP_ID'):
        appid = normalize_steam_appid(env.get(key, b'').decode('ascii', errors='ignore'))
        if appid:
            return appid
    return ''


def game_icon(appid: str, roots=None, data_home: Path | None = None) -> str:
    """Prefer square local game art; do not download images during state refresh."""
    data_home = data_home or Path.home() / '.local/share'
    for size in ('32x32', '48x48', '64x64', '128x128', '256x256', 'scalable'):
        for suffix in ('png', 'svg', 'ico'):
            icon = data_home / 'icons/hicolor' / size / 'apps' / f'steam_icon_{appid}.{suffix}'
            if icon.is_file():
                return str(icon)
    for root in roots if roots is not None else steam_root_candidates():
        folder = root / 'appcache/librarycache' / appid
        # Steam's 40-character hash JPG is the game's square community icon.
        for icon in sorted(folder.glob('*.jpg')):
            if re.fullmatch(r'[a-fA-F0-9]{40}', icon.stem):
                return str(icon)
        for name in ('icon.png', 'logo.png'):
            icon = folder / name
            if icon.is_file():
                return str(icon)
    return 'applications-games-symbolic'
