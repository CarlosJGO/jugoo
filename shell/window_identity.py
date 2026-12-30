"""Where Jugoo's windows go in Hyprland, and what they are called there."""

from __future__ import annotations

import json
import os
import socket
import subprocess
from dataclasses import dataclass

import gi

gi.require_version("GLib", "2.0")

from gi.repository import GLib

from . import config as shell_config
from .hypr_socket import hypr_query
from .identity import APPLICATION_NAME, WAYLAND_APP_ID

_popup_move_sources: dict[str, list[int]] = {}
_popup_move_tokens: dict[str, object] = {}


@dataclass(frozen=True)
class MonitorRect:
    x: int
    y: int
    width: int
    height: int
    focused: bool = False
    name: str = ""

    def contains(self, x: int, y: int) -> bool:
        return self.x <= x < self.x + self.width and self.y <= y < self.y + self.height


@dataclass(frozen=True)
class AnchorButtonGeometry:
    left: int
    top: int
    width: int
    height: int
    center_x: int
    bottom: int


def init_window_identity() -> None:
    """``python3 -m shell`` would otherwise call itself ``__main__.py``."""
    GLib.set_prgname(WAYLAND_APP_ID)
    GLib.set_application_name(APPLICATION_NAME)


def is_wayland_session() -> bool:
    return bool(os.environ.get("WAYLAND_DISPLAY"))


class BarAnchor:
    """A block of the bar, drawn by Qt: popups only need where it is.

    ``_jugoo_qt_geometry`` is the global (x, y, width, height) that QML
    reports, or None while the bar is not on screen.
    """

    __slots__ = ("_jugoo_qt_geometry",)

    def __init__(self) -> None:
        self._jugoo_qt_geometry: tuple[int, int, int, int] | None = None


def anchor_button_geometry(anchor: BarAnchor) -> AnchorButtonGeometry | None:
    """Global geometry of the bar block used as a popup anchor."""
    rect = anchor._jugoo_qt_geometry
    if rect is None:
        return None
    left, top, width, height = rect
    return AnchorButtonGeometry(left, top, width, height, left + width // 2, top + height)


def compute_popup_top_left(
    *,
    button_center_x: int,
    button_bottom: int,
    popup_width: int,
    popup_height: int,
    offset: int,
    fixed_top: int | None = None,
    monitor: MonitorRect | None = None,
    margin: int | None = None,
    floor_top: int | None = None,
) -> tuple[int, int]:
    """Top-left popup coordinates: centered on the anchor, top below the button."""
    edge = shell_config.POPUP_EDGE_MARGIN if margin is None else margin
    popup_left = button_center_x - popup_width // 2
    popup_top = fixed_top if fixed_top is not None else button_bottom + offset
    if floor_top is not None:
        popup_top = max(popup_top, int(floor_top))

    if monitor is not None:
        mon_left = monitor.x
        mon_top = monitor.y
        mon_right = monitor.x + monitor.width
        mon_bottom = monitor.y + monitor.height

        popup_left = max(
            mon_left + edge,
            min(popup_left, mon_right - popup_width - edge),
        )
        # Never slide the window up to fit a taller size: that overlaps the bar.
        # Popups grow downward; content that does not fit scrolls.
        popup_top = max(mon_top + edge, popup_top)

    return int(popup_left), int(popup_top)


def monitor_containing_point(x: int, y: int) -> MonitorRect | None:
    """Return the Hyprland monitor that contains ``(x, y)``."""
    monitors = query_hyprland_monitors()
    return next((monitor for monitor in monitors if monitor.contains(x, y)), monitors[0] if monitors else None)


def query_hyprland_monitors() -> tuple[MonitorRect, ...]:
    """Read monitor geometry from Hyprland."""
    try:
        return monitors_from_hyprland_payload(json.loads(hypr_query("j/monitors", timeout=1.0)))
    except (OSError, ValueError):
        return ()


def client_rect(title: str) -> tuple[int, int, int, int] | None:
    """Global rectangle of the window with exactly that title."""
    try:
        clients = json.loads(hypr_query("j/clients", timeout=1.0))
        return next(((*map(int, client["at"]), *map(int, client["size"])) for client in clients if client["title"] == title), None)
    except (OSError, ValueError, KeyError, TypeError):
        return None


def monitors_from_hyprland_payload(payload: object) -> tuple[MonitorRect, ...]:
    """Monitors in layout pixels, as windows and pointer are given: Hyprland tells the mode, unscaled and unturned."""
    if not isinstance(payload, list):
        return ()

    monitors: list[MonitorRect] = []
    for entry in payload:
        if not isinstance(entry, dict):
            continue
        try:
            size = [round(int(entry[side]) / (float(entry.get("scale") or 1))) for side in ("width", "height")]
            width, height = reversed(size) if int(entry.get("transform") or 0) % 2 else size
            monitors.append(
                MonitorRect(
                    x=int(entry["x"]),
                    y=int(entry["y"]),
                    width=width,
                    height=height,
                    focused=entry.get("focused") is True,
                    name=str(entry.get("name") or ""),
                )
            )
        except (KeyError, TypeError, ValueError):
            continue
    return tuple(monitors)


def popup_box_lua(
    title: str,
    x: int,
    y: int,
    width: int,
    height: int,
    *,
    exact_title: bool = True,
) -> str:
    """One Hyprland turn: no compositor animation, then the box."""
    window = _title_selector(title, exact=exact_title)
    return (
        f'hl.dispatch(hl.dsp.window.set_prop({{ window = {window}, prop = "no_anim", value = "1" }})) '
        f"hl.dispatch(hl.dsp.window.resize({{ window = {window}, x = {int(width)}, y = {int(height)}, relative = false }})) "
        f"hl.dispatch(hl.dsp.window.move({{ window = {window}, x = {int(x)}, y = {int(y)}, relative = false }}))"
    )


def place_popup_box(
    title: str,
    x: int,
    y: int,
    width: int,
    height: int,
    *,
    exact_title: bool = True,
) -> None:
    """Move and resize a popup in one compositor turn, without windowsMove."""
    if not is_wayland_session():
        return
    _hyprland_eval_fast(
        popup_box_lua(
            title, x, y, width, height, exact_title=exact_title
        )
    )


def _client_address_by_title_prefix(prefix: str) -> str | None:
    """Resolve a mapped Hyprland client address whose title starts with ``prefix``."""
    try:
        result = subprocess.run(
            ["hyprctl", "-j", "clients"],
            check=False,
            capture_output=True,
            text=True,
            timeout=1.0,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0 or not result.stdout.strip():
        return None
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, list):
        return None
    for entry in payload:
        if not isinstance(entry, dict):
            continue
        title = str(entry.get("title") or "")
        if title == prefix or title.startswith(prefix + " ") or title.startswith(
            prefix + " —"
        ):
            address = str(entry.get("address") or "")
            if address:
                return address
    return None


def place_window_by_title_prefix(
    title_prefix: str,
    x: int,
    y: int,
    width: int,
    height: int,
) -> bool:
    """Move/resize via client address — reliable for Qt titles with display suffix."""
    address = _client_address_by_title_prefix(title_prefix)
    if not address:
        # Fall back to title prefix selector (no end anchor).
        place_popup_box(
            title_prefix, x, y, width, height, exact_title=False
        )
        return False
    safe = "address:" + address.replace("\\", "\\\\").replace('"', '\\"')
    lua = (
        f'hl.dispatch(hl.dsp.window.set_prop({{ window = "{safe}", prop = "no_anim", value = "1" }})) '
        f'hl.dispatch(hl.dsp.window.resize({{ window = "{safe}", x = {int(width)}, y = {int(height)}, relative = false }})) '
        f'hl.dispatch(hl.dsp.window.move({{ window = "{safe}", x = {int(x)}, y = {int(y)}, relative = false }}))'
    )
    _hyprland_eval_fast(lua)
    # Also hit the classic dispatcher in case Lua window handles differ.
    subprocess.run(
        [
            "hyprctl",
            "dispatch",
            "resizewindowpixel",
            f"exact {int(width)} {int(height)},address:{address}",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=1.0,
    )
    subprocess.run(
        [
            "hyprctl",
            "dispatch",
            "movewindowpixel",
            f"exact {int(x)} {int(y)},address:{address}",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=1.0,
    )
    return True


def schedule_hyprland_popup_box(
    title: str,
    x: int,
    y: int,
    width: int,
    height: int,
    *,
    exact_title: bool = True,
    preserve_entry: bool = False,
) -> None:
    """Retry place_popup_box until the window has mapped."""
    cancel_hyprland_popup_move(title)
    token = object()
    _popup_move_tokens[title] = token
    sources: list[int] = []
    _popup_move_sources[title] = sources

    def dispatch() -> None:
        if _popup_move_tokens.get(title) is not token:
            return
        try:
            if not exact_title:
                place_window_by_title_prefix(
                    title, int(x), int(y), int(width), int(height)
                )
            else:
                place_popup_box(
                    title,
                    int(x),
                    int(y),
                    int(width),
                    int(height),
                    exact_title=True,
                )
        except (OSError, subprocess.SubprocessError):
            pass

    def move_once() -> bool:
        dispatch()
        return False

    # Spawn rules already place Qt cards before map. A repair during windowsIn
    # would set no_anim and cut off that entrance; wait for it to finish.
    delays = (1000,) if preserve_entry else (50, 120, 200, 350, 550, 800)
    if not preserve_entry:
        move_once()
    for delay_ms in delays:
        def retry(delay: int = delay_ms) -> bool:
            move_once()
            if delay == delays[-1]:
                _popup_move_sources.pop(title, None)
            return False

        sources.append(GLib.timeout_add(delay_ms, retry))


def cancel_hyprland_popup_move(title: str) -> None:
    """Discard retries and queued moves when a popup closes or changes position."""
    _popup_move_tokens.pop(title, None)
    for source_id in _popup_move_sources.pop(title, ()):
        source = GLib.MainContext.default().find_source_by_id(source_id)
        if source is not None:
            source.destroy()


def _title_selector(title: str, *, exact: bool = True) -> str:
    safe_title = title.replace("\\", "\\\\").replace('"', '\\"')
    if exact:
        return f'"title:^{safe_title}$"'
    # Qt/Wayland may append " — AppDisplayName"; prefix still matches.
    return f'"title:^{safe_title}"'


def _hyprland_eval_fast(lua: str) -> None:
    """Several dispatches in one request: Hyprland runs them in the same loop
    turn, so no frame shows a state in between.
    """
    if _hyprland_socket_request("eval " + lua):
        return
    subprocess.run(
        ["hyprctl", "eval", lua],
        check=False,
        capture_output=True,
        text=True,
        timeout=1.0,
    )


def hyprland_cursor_position() -> tuple[int, int] | None:
    """Global pointer position in layout coordinates, from Hyprland.

    Wayland gives a client no global pointer position, and crossing events
    between two of its windows get lost in Hyprland's border-grab strip.
    """
    reply = _hyprland_socket_query("j/cursorpos")
    if not reply:
        return None
    try:
        payload = json.loads(reply)
        return int(payload["x"]), int(payload["y"])
    except (ValueError, KeyError, TypeError):
        return None


def _hyprland_socket_query(command: str) -> str | None:
    try:
        return hypr_query(command, timeout=0.05)
    except OSError:
        return None


def _hyprland_socket_request(command: str) -> bool:
    signature = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", "")
    runtime = os.environ.get("XDG_RUNTIME_DIR", "")
    if not (signature and runtime):
        return False
    path = os.path.join(runtime, "hypr", signature, ".socket.sock")
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(0.05)
            client.connect(path)
            client.sendall(command.encode())
            client.shutdown(socket.SHUT_WR)
            try:
                while client.recv(4096):
                    pass
            except TimeoutError:
                pass
        return True
    except OSError:
        return False
