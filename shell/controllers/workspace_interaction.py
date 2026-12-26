"""Right click on a workspace → its audio panel."""

from __future__ import annotations

from typing import Mapping

import gi

gi.require_version("GLib", "2.0")

from gi.repository import GLib

from ..eventbus import EventBus
from ..models import AudioSnapshot, WorkspaceAudioState
from ..servicios.audio.audio import AUDIO_CHANGED, AudioService
from ..popup_handle import PopupHandle, PopupOutsideDismiss
from ..widgets.espacios_trabajo.workspace_panel import WorkspacePanel
from ..window_identity import BarAnchor


class WorkspaceInteractionController:
    """Right-click opens the workspace audio panel; left-click switches workspaces."""

    def __init__(
        self,
        event_bus: EventBus,
        audio_service: AudioService,
        anchors: Mapping[str, BarAnchor],
        shell_window: object,
    ) -> None:
        self._event_bus = event_bus
        self._audio_service = audio_service
        self._anchors = anchors
        self._shell_window = shell_window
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

        self._event_bus.subscribe(AUDIO_CHANGED, self._on_audio_changed)

    def close_workspace_panel(self) -> None:
        self._panel_outside_click.uninstall()
        panel = self._panel.maybe
        if panel is not None:
            panel.close_panel()

    def toggle_workspace_panel(self, workspace_id: int) -> None:
        button = self._anchors[f"workspace:{workspace_id}"]
        self._audio_service.refresh()
        snapshot = self._audio_service.snapshot
        audio_state = snapshot.get_workspace_audio(workspace_id)
        self._open_or_toggle_panel(button, workspace_id, audio_state, snapshot)

    def _open_or_toggle_panel(
        self,
        button: BarAnchor,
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
