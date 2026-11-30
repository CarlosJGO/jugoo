"""Toggle voice listen sessions and dispatch matched commands."""

from __future__ import annotations

import threading
from typing import Any, Callable

from gi.repository import GLib

from ..actions import dispatch_action
from ..servicios.voz.session import VoiceSessionResult, run_voice_session
from ..widgets.ia.voice_listen_overlay import VoiceListenOverlay

VOICE_LISTEN_STATUS = "voice_listen_status"


class VoiceListenController:
    """Owns the under-bar listening chip and background capture/STT."""

    def __init__(
        self,
        shell_window,
        notifications: Any,
        *,
        launch_application: Callable[[str], None] | None = None,
        event_bus: Any | None = None,
        close_other_overlays: Callable[[], None] | None = None,
        seconds: float = 4.0,
    ) -> None:
        self._shell = shell_window
        self._notifications = notifications
        self._launch_application = launch_application
        self._event_bus = event_bus
        self._close_other_overlays = close_other_overlays
        self._seconds = float(seconds)
        self._busy = False
        self._cancel = False
        self._overlay = VoiceListenOverlay(
            shell_window,
            on_cancel=self._request_cancel,
        )

    def toggle(self) -> None:
        if self._busy:
            self._request_cancel()
            return
        self.start()

    def start(self) -> None:
        if self._busy:
            return
        if self._close_other_overlays is not None:
            try:
                self._close_other_overlays()
            except Exception as error:  # noqa: BLE001
                print(f"shell: voice listen close others: {error}", flush=True)
        self._cancel = False
        self._busy = True
        self._overlay.open_listening()
        self._emit_status("listening")
        thread = threading.Thread(
            target=self._run_session,
            name="jugoo-voice-listen",
            daemon=True,
        )
        thread.start()

    def close(self) -> None:
        self._request_cancel()
        self._overlay.close_overlay()

    def _request_cancel(self) -> None:
        self._cancel = True

    def _run_session(self) -> None:
        try:
            result = run_voice_session(
                seconds=self._seconds,
                cancel_check=lambda: self._cancel,
                on_status=lambda status: GLib.idle_add(self._on_status, status),
            )
        except Exception as error:  # noqa: BLE001
            result = VoiceSessionResult(ok=False, error=f"Error de voz: {error}")
        GLib.idle_add(self._on_result, result)

    def _on_status(self, status: str) -> bool:
        try:
            self._overlay.set_status(status)
        except Exception:
            pass
        self._emit_status(status)
        return False

    def _on_result(self, result: VoiceSessionResult) -> bool:
        self._overlay.close_overlay()
        self._busy = False
        self._emit_status("idle")
        if result.cancelled:
            return False
        if not result.ok or result.match is None:
            self._notify(
                body=result.error or "No pude completar el comando de voz.",
                meta="Voz",
                source="fallback",
            )
            return False
        matched = result.match
        command = matched.command
        try:
            self._execute(command.kind, command.target)
        except Exception as error:  # noqa: BLE001
            self._notify(
                body=f"Falló al ejecutar «{command.confirm}»: {error}",
                meta="Voz",
                source="fallback",
            )
            return False
        heard = result.transcript or matched.phrase
        self._notify(
            body=f"{command.confirm}.",
            meta=f"Voz · {heard}",
            source="ai",
        )
        return False

    def _execute(self, kind: str, target: str) -> None:
        if kind == "app":
            if self._launch_application is None:
                raise RuntimeError("No hay lanzador de aplicaciones.")
            self._launch_application(target)
            return
        if kind == "action":
            error = dispatch_action(target, self._shell)
            if error:
                raise RuntimeError(error)
            return
        raise RuntimeError(f"Tipo de comando desconocido: {kind}")

    def _notify(self, *, body: str, meta: str, source: str) -> None:
        poster = getattr(self._notifications, "post_assistant", None)
        if poster is None:
            return
        try:
            poster(
                body=body,
                meta=meta,
                source=source,
                expire_timeout_ms=8_000,
            )
        except Exception as error:  # noqa: BLE001
            print(f"shell: voice notify failed: {error}", flush=True)

    def _emit_status(self, status: str) -> None:
        if self._event_bus is None:
            return
        try:
            self._event_bus.emit(VOICE_LISTEN_STATUS, status)
        except Exception:
            pass
