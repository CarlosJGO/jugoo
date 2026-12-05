"""Shared placement for control panels anchored to the bar."""


def place_control_panel(host, anchor, title, *, preferred_width=460, preferred_height=620, offset=None):
    from ...window_identity import compute_popup_top_left, monitor_containing_point
    from ...config import CONTROL_CENTER_POPUP_OFFSET

    offset = CONTROL_CENTER_POPUP_OFFSET if offset is None else offset
    anchor = anchor or {}
    cx = int(anchor.get("x", 0)) + int(anchor.get("width", 0)) // 2
    bottom = int(anchor.get("y", 0)) + int(anchor.get("height", 0))
    monitor = monitor_containing_point(cx, bottom)
    width = max(240, min(preferred_width, monitor.width - 24)) if monitor else preferred_width
    # A bar can still be returning from fullscreen retraction. Its button's
    # current bottom is transient; reserve the full bar height on that output.
    bar = getattr(host, "bar", None)
    bar_rect = getattr(bar, "geometry", None)
    bar_monitor = getattr(bar, "monitor_geometry", None)
    floor_top = None
    if bar_rect and bar_monitor and bar_monitor[0] <= cx < bar_monitor[0] + bar_monitor[2]:
        floor_top = bar_monitor[1] + bar_rect[3] + offset
    top = max(bottom + offset, floor_top or bottom + offset)
    available_height = monitor.y + monitor.height - max(top, monitor.y + 12) - 12 if monitor else preferred_height
    height = max(160, min(preferred_height, available_height))
    x, y = compute_popup_top_left(button_center_x=cx, button_bottom=bottom,
        popup_width=width, popup_height=height, offset=offset, monitor=monitor, floor_top=floor_top)
    geometry = dict(x=x, y=y, width=width, height=height)
    return dict(anchor, popup_x=x, popup_y=y, popup_width=width,
                popup_height=height), geometry


def resize_control_panel(host, payload):
    """Track the real layer surface height; QML owns its native resize."""
    view = payload["view"]
    if (not host.is_visible or host.current_view != view
            or payload["session"] != host._show_generation):
        return {"ok": False}
    panel = getattr(host, view)
    if not panel.geometry:
        return {"ok": False}
    height = max(100, min(payload["height"], panel.max_height))
    panel.geometry["height"] = height
    return {"ok": True, "height": height}
