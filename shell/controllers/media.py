"""Media bar block click → the player (``QtMediaPopup``)."""

from __future__ import annotations

from ..servicios.multimedia.media import MediaService


class MediaController:
    def __init__(self, media_service: MediaService, shell_window: object) -> None:
        self._service = media_service
        self._shell_window = shell_window

    def toggle_popup(self) -> None:
        self._shell_window.control_center_controller.toggle_bar_popup("media")

    def open_popup_for_mode(self, mode: str) -> None:
        """Set Ventana/Reproductor; if it is already open it only changes."""
        self._service.set_display_mode(mode)
        if not self._shell_window.qt_center.showing("media"):
            self.toggle_popup()
