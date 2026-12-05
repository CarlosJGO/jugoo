"""Intermediate controller coordinating hover popup, right-click panel, and pointer grace."""

from __future__ import annotations

from typing import Any

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")

from gi.repository import Gdk, GLib, Gtk

from ..eventbus import EventBus
from ..models import AudioSnapshot, WorkspaceAudioState
from ..servicios.audio.audio import AUDIO_CHANGED, AudioService
from ..popup_handle import PopupHandle, PopupOutsideDismiss
from ..widgets.barra.workspace import (
    WORKSPACE_AUDIO_REQUESTED,
    WorkspaceWidget,
)
from ..widgets.espacios_trabajo.workspace_panel import WorkspacePanel


class WorkspaceInteractionController:
    """Right-click opens the workspace audio panel; left-click switches workspaces."""

    def __init__(
        self,
        event_bus: EventBus,
        audio_service: AudioService,
        workspace_widget: WorkspaceWidget,
        shell_window: Gtk.Window,
    ) -> None:
        self._event_bus = event_bus
        self._audio_service = audio_service
        self._workspace_widget = workspace_widget
        self._shell_window = shell_window
        self._shell_press_bound = False

        self._panel_outside_click = PopupOutsideDismiss()

        self._panel = PopupHandle(
            lambda: WorkspacePanel(
                shell_window,
                on_volume_change=self._audio_service.set_stream_volume,
                on_mute_toggle=self._audio_service.toggle_stream_mute,
                on_playback_device_change=self._audio_service.set_playback_sink,
                on_capture_device_change=self._audio_service.set_capture_source,
            )
        )

        self._event_bus.subscribe(WORKSPACE_AUDIO_REQUESTED, self._on_audio_requested)
        self._event_bus.subscribe(AUDIO_CHANGED, self._on_audio_changed)

    def close_workspace_panel(self) -> None:
        self._panel_outside_click.uninstall()
        panel = self._panel.maybe
        if panel is not None:
            panel.close_panel()

    def toggle_workspace_panel(self, workspace_id: int) -> None:
        button = self._workspace_widget.get_button(workspace_id)
        if button is None:
            return
        self._audio_service.refresh()
        snapshot = self._audio_service.snapshot
        audio_state = snapshot.get_workspace_audio(workspace_id)
        self._open_or_toggle_panel(button, workspace_id, audio_state, snapshot)

    def _ensure_shell_press_handler(self) -> None:
        if self._shell_press_bound:
            return
        self._shell_window.connect("button-press-event", self._on_shell_button_press)
        self._shell_press_bound = True

    def _on_shell_button_press(self, _window: Gtk.Widget, event: Gdk.EventButton) -> bool:
        panel = self._panel.maybe
        if panel is None or not panel.get_visible() or event.button not in (1, 3):
            return False
        if panel.pointer_is_inside():
            return False
        self.close_workspace_panel()
        return False

    def _on_audio_requested(self, payload: Any) -> None:
        if not isinstance(payload, dict):
            return

        workspace_id = payload.get("workspace_id")
        button = payload.get("widget")
        if workspace_id is None or button is None:
            return

        self._audio_service.refresh()
        snapshot = self._audio_service.snapshot
        audio_state = snapshot.get_workspace_audio(workspace_id)
        self._open_or_toggle_panel(button, workspace_id, audio_state, snapshot)

    def _open_or_toggle_panel(
        self,
        button: Gtk.Widget,
        workspace_id: int,
        audio_state: WorkspaceAudioState | None = None,
        snapshot: AudioSnapshot | None = None,
    ) -> None:
        panel = self._panel.maybe
        if (
            panel is not None
            and panel.get_visible()
            and panel.workspace_id == workspace_id
        ):
            self.close_workspace_panel()
            return

        self._ensure_shell_press_handler()
        panel = self._panel.get()
        panel.open_for(button, workspace_id, audio_state, snapshot)
        self._panel_outside_click.install(
            panel,
            self._shell_window,
            (button,),
            self.close_workspace_panel,
            self._event_bus,
        )

    def _on_audio_changed(self, snapshot: AudioSnapshot) -> None:
        GLib.idle_add(self._sync_panel_audio, snapshot)

    def _sync_panel_audio(self, snapshot: AudioSnapshot) -> bool:
        panel = self._panel.maybe
        if panel is not None and panel.workspace_id is not None and panel.get_visible():
            audio_state = snapshot.get_workspace_audio(panel.workspace_id)
            panel.sync_audio(audio_state, snapshot)

        return False
