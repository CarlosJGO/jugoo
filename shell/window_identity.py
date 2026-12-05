"""Stable GTK/Wayland window identity for shell toplevels."""

from __future__ import annotations

import json
import os
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Callable

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")

from gi.repository import Gdk, GLib, Gtk

from . import config as shell_config
from .identity import (
    APPLICATION_ID,
    APPLICATION_NAME,
    TITLE_APP_LAUNCHER,
    TITLE_BAR,
    TITLE_CLOCK_CALENDAR,
    TITLE_BLUETOOTH_PANEL,
    TITLE_CONTROL_CENTER,
    TITLE_MEDIA_POPUP,
    TITLE_MEMORY_POPUP,
    TITLE_NETWORK_PANEL,
    TITLE_NOTIFICATION_TOAST,
    TITLE_NOTIFICATIONS,
    TITLE_PINNED_OVERFLOW,
    TITLE_POWER_CONFIRM,
    TITLE_POWER_MENU,
    TITLE_TASKS,
    TITLE_VOLUME_OSD,
    TITLE_WORKSPACE_AUDIO,
    TITLE_WORKSPACE_PANEL,
    WAYLAND_APP_ID,
)

PROGRAM_CLASS = WAYLAND_APP_ID
HYPR_WINDOW_CLASS = WAYLAND_APP_ID

_popup_move_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="jugoo-popup-move")
_popup_move_sources: dict[str, list[int]] = {}
_popup_move_tokens: dict[str, object] = {}

# Interactive popups that keep keyboard focus on purpose:
# - Control Center / Network: WiFi password entry
# - Media popup: player combo + seek
# - Workspace audio / panel: volume sliders and device selectors
# - Notifications / Power: buttons and confirmation dialogs
# - App launcher / clipboard / emoji pickers: search entry and keyboard navigation
# - Tasks: title/notes entry when adding a task
# OSD windows must never take focus or keyboard (see configure_osd_window).


@dataclass(frozen=True)
class MonitorRect:
    x: int
    y: int
    width: int
    height: int
    focused: bool = False


@dataclass(frozen=True)
class AnchorButtonGeometry:
    left: int
    top: int
    width: int
    height: int
    center_x: int
    bottom: int


def init_window_identity() -> None:
    """Call once before creating any GTK windows.

    Wayland app_id comes from Gtk.Application's id when the window is attached,
    and from ``g_get_prgname()`` otherwise. ``python3 -m shell`` would otherwise
    expose class ``__main__.py``.
    """
    GLib.set_prgname(WAYLAND_APP_ID)
    GLib.set_application_name(APPLICATION_NAME)
    Gdk.set_program_class(WAYLAND_APP_ID)


def is_wayland_session() -> bool:
    return Gdk.Display.get_default().__class__.__name__ == "GdkWaylandDisplay"


def configure_toplevel(
    window: Gtk.Window,
    *,
    title: str,
    application: Gtk.Application | None = None,
) -> None:
    """Set Hyprland-visible metadata for a shell toplevel."""
    window.set_title(title)
    app = application if application is not None else Gtk.Application.get_default()
    if app is not None:
        window.set_application(app)


def register_shell_popup(window: Gtk.Window, parent: Gtk.Window) -> None:
    """Attach popup windows to the same Gtk.Application as the bar."""
    application = parent.get_application()
    if application is not None:
        window.set_application(application)


def configure_interactive_popup(window: Gtk.Window) -> None:
    """GTK defaults for interactive shell popups (may accept keyboard focus)."""
    window.set_decorated(False)
    window.set_resizable(False)
    window.set_skip_taskbar_hint(True)
    window.set_skip_pager_hint(True)
    window.set_accept_focus(True)
    window.set_focus_on_map(True)
    window.set_keep_above(True)
    window.set_type_hint(Gdk.WindowTypeHint.UTILITY)
    window.add_events(
        Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK
    )


def configure_osd_window(window: Gtk.Window) -> None:
    """GTK defaults for informational OSD: never steal focus or keyboard."""
    window.set_decorated(False)
    window.set_resizable(False)
    window.set_skip_taskbar_hint(True)
    window.set_skip_pager_hint(True)
    window.set_accept_focus(False)
    window.set_can_focus(False)
    window.set_focus_on_map(False)
    window.set_keep_above(True)
    window.set_type_hint(Gdk.WindowTypeHint.NOTIFICATION)
    try:
        window.set_urgency_hint(False)
    except Exception:
        pass


def configure_passive_popup(window: Gtk.Window) -> None:
    """GTK defaults for clickable popups that must never take keyboard focus."""
    window.set_decorated(False)
    window.set_resizable(False)
    window.set_skip_taskbar_hint(True)
    window.set_skip_pager_hint(True)
    window.set_accept_focus(False)
    window.set_can_focus(False)
    window.set_focus_on_map(False)
    window.set_keep_above(True)
    window.set_type_hint(Gdk.WindowTypeHint.NOTIFICATION)


def shell_window_bottom(anchor: Gtk.Widget) -> int | None:
    """Bottom edge of the bar window that contains ``anchor``.

    The shell window is only as tall as the bar. A popup whose top is above
    this edge is covered by the bar.
    """
    qt_rect = getattr(anchor, "_jugoo_qt_geometry", None)
    if qt_rect is not None:
        return int(qt_rect[1] + qt_rect[3])
    toplevel = anchor.get_toplevel()
    if not isinstance(toplevel, Gtk.Window) or not toplevel.get_realized():
        return None
    gdk_window = toplevel.get_window()
    if gdk_window is None:
        return None
    origin = gdk_window.get_origin()
    if len(origin) == 3:
        _ok, _root_x, root_y = origin
    else:
        _root_x, root_y = origin
    return int(root_y) + max(1, int(toplevel.get_allocated_height()))


def anchor_button_geometry(anchor: Gtk.Widget) -> AnchorButtonGeometry | None:
    """Root/screen geometry for a bar button used as a popup anchor."""
    qt_rect = getattr(anchor, "_jugoo_qt_geometry", None)
    if qt_rect is not None:
        left, top, width, height = qt_rect
        return AnchorButtonGeometry(left, top, width, height, left + width // 2, top + height)
    toplevel = anchor.get_toplevel()
    if not toplevel.get_realized():
        return None

    toplevel_window = toplevel.get_window()
    if toplevel_window is None:
        return None

    translated = anchor.translate_coordinates(toplevel, 0, 0)
    if translated is None:
        return None

    anchor_x, anchor_y = translated
    origin = toplevel_window.get_origin()
    if len(origin) == 3:
        _, root_x, root_y = origin
    else:
        root_x, root_y = origin

    allocation = anchor.get_allocation()
    left = int(root_x + anchor_x)
    top = int(root_y + anchor_y)
    width = int(allocation.width)
    height = int(allocation.height)
    return AnchorButtonGeometry(
        left=left,
        top=top,
        width=width,
        height=height,
        center_x=left + width // 2,
        bottom=top + height,
    )


def popup_window_size(window: Gtk.Window) -> tuple[int, int]:
    """Best-effort popup size after GTK layout."""
    allocation = window.get_allocation()
    width = int(allocation.width)
    height = int(allocation.height)
    if width <= 1:
        width = int(window.get_preferred_width()[0])
    if height <= 1:
        height = int(window.get_preferred_height()[1])
    return max(width, 1), max(height, 1)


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
    for monitor in monitors:
        if (
            monitor.x <= x < monitor.x + monitor.width
            and monitor.y <= y < monitor.y + monitor.height
        ):
            return monitor
    return monitors[0] if monitors else None


def query_hyprland_monitors() -> tuple[MonitorRect, ...]:
    """Read monitor geometry from Hyprland."""
    try:
        result = subprocess.run(
            ["hyprctl", "-j", "monitors"],
            check=False,
            capture_output=True,
            text=True,
            timeout=1.0,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ()

    if result.returncode != 0 or not result.stdout.strip():
        return ()

    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        return ()

    return monitors_from_hyprland_payload(payload)


def monitors_from_hyprland_payload(payload: object) -> tuple[MonitorRect, ...]:
    """Parse Hyprland monitor geometry, including the focused-output marker."""
    if not isinstance(payload, list):
        return ()

    monitors: list[MonitorRect] = []
    for entry in payload:
        if not isinstance(entry, dict):
            continue
        try:
            monitors.append(
                MonitorRect(
                    x=int(entry["x"]),
                    y=int(entry["y"]),
                    width=int(entry["width"]),
                    height=int(entry["height"]),
                    focused=entry.get("focused") is True,
                )
            )
        except (KeyError, TypeError, ValueError):
            continue
    return tuple(monitors)


def position_popup_below_anchor(
    window: Gtk.Window,
    anchor: Gtk.Widget,
    *,
    title: str,
    offset: int,
    fixed_top: int | None = None,
    margin: int | None = None,
    extra_y_offset: int = 0,
) -> int | None:
    """Position a popup from anchor geometry and popup size; return the top edge used."""
    geometry = anchor_button_geometry(anchor)
    if geometry is None:
        return None

    popup_width, popup_height = popup_window_size(window)
    monitor = monitor_containing_point(geometry.center_x, geometry.bottom)
    popup_left, popup_top = compute_popup_top_left(
        button_center_x=geometry.center_x,
        button_bottom=geometry.bottom,
        popup_width=popup_width,
        popup_height=popup_height,
        offset=offset + extra_y_offset,
        fixed_top=(fixed_top + extra_y_offset) if fixed_top is not None else None,
        monitor=monitor,
        margin=margin,
        floor_top=shell_window_bottom(anchor),
    )
    reposition_popup(window, title=title, x=popup_left, y=popup_top)
    return popup_top


def apply_popup_position(window: Gtk.Window, *, title: str, x: int, y: int) -> None:
    """Position a popup; on Wayland toplevels GTK move is ignored by the compositor."""
    reposition_popup(window, title=title, x=x, y=y)


def reposition_popup(window: Gtk.Window, *, title: str, x: int, y: int) -> None:
    window.move(int(x), int(y))
    if is_wayland_session():
        schedule_hyprland_popup_move(title, int(x), int(y))


def reposition_popup_live(window: Gtk.Window, *, title: str, x: int, y: int) -> None:
    """Per-frame move during animation: one compositor call, no retry storm."""
    window.move(int(x), int(y))
    if is_wayland_session():
        _hyprland_move_popup_fast(title, int(x), int(y))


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
    """Retry place_popup_box until the Qt/GTK client has mapped."""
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
        # Run on the GTK main loop thread: Gdk/Hyprland helpers are not
        # thread-safe, and address lookup must see the freshly mapped client.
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


def silence_popup_animation(title: str) -> None:
    """Stop Hyprland windowsIn/Out/Move on this popup for the next compositor turns."""
    if not title or not is_wayland_session():
        return
    window = _title_selector(title)
    _hyprland_eval_fast(
        f'hl.dispatch(hl.dsp.window.set_prop({{ window = {window}, prop = "no_anim", value = "1" }}))'
    )


def schedule_hyprland_popup_move(title: str, x: int, y: int) -> None:
    """Move a floating shell popup through Hyprland after map.

    The first dispatch often runs before the client exists. Later repeats of
    the same point are what place the notification group beside its parent.
    """

    cancel_hyprland_popup_move(title)
    token = object()
    _popup_move_tokens[title] = token
    sources: list[int] = []
    _popup_move_sources[title] = sources

    def dispatch() -> None:
        # The single worker preserves ordering. Replaced requests never reach IPC.
        if _popup_move_tokens.get(title) is not token:
            return
        try:
            _hyprland_move_popup(title, x, y)
        except (OSError, subprocess.SubprocessError):
            pass

    def move_once() -> bool:
        _popup_move_executor.submit(dispatch)
        return False

    move_once()
    for delay_ms in (50, 100, 150):
        def retry(delay: int = delay_ms) -> bool:
            move_once()
            if delay == 150:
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


def _hyprland_move_expression(title: str, x: int, y: int) -> str:
    safe_title = title.replace("\\", "\\\\").replace('"', '\\"')
    return (
        f'hl.dsp.window.move({{ window = "title:^{safe_title}$", '
        f"x = {x}, y = {y}, relative = false }})"
    )


def _hyprland_move_popup(title: str, x: int, y: int) -> None:
    expression = _hyprland_move_expression(title, x, y)
    subprocess.run(
        ["hyprctl", "dispatch", expression],
        check=False,
        capture_output=True,
        text=True,
        timeout=1.0,
    )


def _hyprland_move_popup_fast(title: str, x: int, y: int) -> None:
    """Move without spawning hyprctl, so a growing window can be re-pinned every frame."""
    _hyprland_dispatch_fast(_hyprland_move_expression(title, x, y))


def move_window_under(
    title: str, x: int, y: int, *, above_title: str, animate: bool = False
) -> None:
    """Move ``title`` and keep it right under ``above_title``.

    Hyprland raises a floating window it moves, and ``alter_zorder`` with
    ``bottom`` sinks it under every window of the workspace. Raising this one
    and then ``above_title`` in the same Lua chunk leaves no frame between.

    ``animate`` lets Hyprland slide it with ``windowsMove``; otherwise it
    jumps. The ``no_anim`` prop is left as set: putting it back in the same
    chunk would land before the move starts and undo it.
    """
    if not is_wayland_session():
        return
    window = _title_selector(title)
    above = _title_selector(above_title)
    no_anim = "0" if animate else "1"
    _hyprland_eval_fast(
        f'hl.dispatch(hl.dsp.window.set_prop({{ window = {window}, prop = "no_anim", value = "{no_anim}" }})) '
        f"hl.dispatch({_hyprland_move_expression(title, int(x), int(y))}) "
        f'hl.dispatch(hl.dsp.window.alter_zorder({{ window = {window}, mode = "top" }})) '
        f'hl.dispatch(hl.dsp.window.alter_zorder({{ window = {above}, mode = "top" }}))'
    )


def force_window_opaque(title: str) -> None:
    """Paint the window at full opacity, active or not.

    The rule string ``"1.0 override"`` still leaves the theme's ~0.96, and a
    window kept behind this one would show through.
    """
    if not is_wayland_session():
        return
    window = _title_selector(title)
    _hyprland_eval_fast(
        " ".join(
            f"hl.dispatch(hl.dsp.window.set_prop({{ window = {window}, "
            f'prop = "{prop}", value = "1" }}))'
            for prop in ("opacity_override", "opacity_inactive_override", "opacity")
        )
    )


def _title_selector(title: str, *, exact: bool = True) -> str:
    safe_title = title.replace("\\", "\\\\").replace('"', '\\"')
    if exact:
        return f'"title:^{safe_title}$"'
    # Qt/Wayland may append " — AppDisplayName"; prefix still matches.
    return f'"title:^{safe_title}"'


def _hyprland_dispatch_fast(expression: str) -> None:
    """Blocking dispatch over the Hyprland socket: it lands before GTK commits
    the frame that triggered it.
    """
    if _hyprland_socket_request("dispatch " + expression):
        return
    subprocess.run(
        ["hyprctl", "dispatch", expression],
        check=False,
        capture_output=True,
        text=True,
        timeout=1.0,
    )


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
    signature = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", "")
    runtime = os.environ.get("XDG_RUNTIME_DIR", "")
    if not (signature and runtime):
        return None
    path = os.path.join(runtime, "hypr", signature, ".socket.sock")
    chunks: list[bytes] = []
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(0.05)
            client.connect(path)
            client.sendall(command.encode())
            client.shutdown(socket.SHUT_WR)
            while True:
                chunk = client.recv(4096)
                if not chunk:
                    break
                chunks.append(chunk)
    except OSError:
        return None
    return b"".join(chunks).decode(errors="replace")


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


def schedule_popup_position(callback: Callable[[], bool | None]) -> None:
    """Run positioning after map and retry once the compositor finishes placement."""

    def run_once() -> bool:
        callback()
        return False

    GLib.idle_add(run_once)
    GLib.timeout_add(50, run_once)
    GLib.timeout_add(150, run_once)
