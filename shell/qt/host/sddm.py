"""SDDM apply/restore for Settings and ``jugoo action``, with its state for the UI."""

from __future__ import annotations

from typing import Any

from ...servicios.sddm import SddmService
from ...servicios.sddm.effective import active_display_manager
from ..bridge.protocol import Message

_NAMES = {"plasmalogin": "Plasma Login Manager", "gdm": "GDM", "lightdm": "LightDM", "greetd": "greetd", "ly": "Ly"}


class QtSddmActions:
    def __init__(self, host: Any, settings: Any, *, service: SddmService | None = None) -> None:
        self._host = host
        self._settings = settings
        self._service = service or SddmService()
        self._busy = False
        self._result: tuple[bool, str] | None = None

    def state(self) -> dict[str, Any]:
        manager = active_display_manager()
        available = manager in {"", "sddm"}
        status = self._service.status({"sddm.enabled": self._settings.get("sddm.enabled")})
        ok, message = self._result or (True, status.message)
        if not available:
            ok = False
            message = (
                f"Esta PC inicia sesión con {_NAMES.get(manager, manager)}, no con SDDM: "
                "estas opciones no tendrían efecto."
            )
        elif self._busy:
            ok, message = True, "Aplicando… escribe la contraseña de administrador si la pide."
        return {"available": available, "managed": status.managed, "busy": self._busy, "ok": ok, "message": message}

    def run(self, kind: str) -> dict[str, Any]:
        """Start apply/restore off the main thread; ``sddm.changed`` brings the result."""
        if kind == "status" or self._busy:
            return self.state()
        if kind == "apply" and not self.state()["available"]:
            print(f"Jugoo SDDM apply: {self.state()['message']}", flush=True)
            return self.state()
        self._busy = True
        self._result = None
        # The password prompt must not count as a click outside the menu.
        self._host._outside_dismiss_epoch = getattr(self._host, "_outside_dismiss_epoch", 0) + 1
        self._host._native_dialog_open = True

        def on_done(result) -> None:
            self._host._dispatch_main(lambda: self._finish(kind, result))

        if kind == "restore":
            self._service.restore_async(on_done)
        else:
            self._service.apply_async(self._service.settings_snapshot(self._settings.get), on_done)
        return self.state()

    def _finish(self, kind: str, result: Any) -> bool:
        self._busy = False
        self._host._native_dialog_open = False
        self._host._outside_dismiss_epoch += 1
        print(f"Jugoo SDDM {kind}: {result.message}", flush=True)
        done = "Restaurado el tema anterior." if kind == "restore" else "Aplicado: lo verás en el próximo inicio de sesión."
        self._result = (result.ok, done if result.ok else result.message)
        if kind == "restore" and result.ok:
            self._settings.set("sddm.enabled", False)
        self._host._server.broadcast(Message(op="sddm.changed", payload=self.state()))
        return False
