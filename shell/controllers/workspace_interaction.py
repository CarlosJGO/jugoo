"""Right click on a workspace → its audio panel (``QtWorkspacePopup``)."""

from __future__ import annotations

from ..servicios.audio.audio import AudioService


class WorkspaceInteractionController:
    def __init__(self, audio_service: AudioService, shell_window: object) -> None:
        self._audio_service = audio_service
        self._shell_window = shell_window

    def toggle_workspace_panel(self, workspace_id: int) -> None:
        qt = self._shell_window.qt_center
        if qt.showing("workspace"):
            same = qt.workspace.workspace_id == workspace_id
            qt.hide(animate=same)
            if same:
                return
        self._audio_service.refresh()
        qt.workspace.workspace_id = workspace_id
        self._shell_window.control_center_controller.toggle_bar_popup("workspace", f"workspace:{workspace_id}")
