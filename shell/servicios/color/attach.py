"""Construct the adaptive-color service for the shell.

The service starts off. Settings apply ``color.mode`` after the widgets exist,
so the first capture already knows the bar height.
"""

from __future__ import annotations

import threading
from typing import Any

from ...eventbus import EventBus
from ...ui.shell_motion import bind_shell_motion, unbind_shell_motion
from ...ui.theme import ThemeColors
from .apply import push_hypr_borders
from .service import AdaptiveColorService


def attach_color_service(
    event_bus: EventBus,
    theme_manager: Any,
    **kwargs: Any,
) -> AdaptiveColorService:
    """Subscribe, seed the loaded theme, and paint through ``ThemeManager``.

    ``kwargs`` are the test seams of ``AdaptiveColorService`` (source, clock,
    spawn). The shell calls this with none of them.
    """
    push_borders = kwargs.pop("push_borders", _push_runtime_borders)
    service = AdaptiveColorService(
        event_bus,
        apply_colors=theme_manager.apply_runtime_colors,
        push_borders=push_borders,
        restore=theme_manager.reload_current,
        **kwargs,
    )
    bind_shell_motion(service.note_motion)
    service.start()
    theme = theme_manager.theme
    if theme is not None:
        service.set_base_theme(theme)
    return service


def detach_color_service(service: AdaptiveColorService) -> None:
    """Drop the motion binding and close. Does not restore the theme."""
    unbind_shell_motion(service.note_motion)
    service.close()


def _push_runtime_borders(colors: ThemeColors) -> None:
    """Hyprland keywords off the main thread. A failure leaves the CSS in place."""

    def run() -> None:
        if not push_hypr_borders(colors):
            print("Jugoo color: border keyword failed", flush=True)

    threading.Thread(target=run, name="jugoo-color-border", daemon=True).start()
