"""Apply laptop lid behavior through systemd-logind and PolicyKit."""

from __future__ import annotations

import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from ...identity import project_root
from ..sddm.service import _default_pkexec, _parse_helper_json

SYSTEM_HELPER = Path("/usr/lib/jugoo/jugoo-lid-helper")
SYSTEM_POLICY = Path("/usr/share/polkit-1/actions/com.jugoo.lid.policy")
DROPIN = Path("/etc/systemd/logind.conf.d/90-jugoo-lid.conf")
_operation_lock = threading.Lock()


@dataclass(frozen=True)
class LidActionResult:
    ok: bool
    message: str


class LidActionService:
    def __init__(self) -> None:
        root = project_root()
        self._helper_source = root / "shell" / "helpers" / "jugoo-lid-helper"
        self._policy_source = root / "packaging" / "polkit" / "com.jugoo.lid.policy"

    def status(self) -> LidActionResult:
        try:
            text = DROPIN.read_text(encoding="utf-8")
        except FileNotFoundError:
            return LidActionResult(False, "No hay una acción de tapa aplicada al sistema todavía.")
        for line in text.splitlines():
            if line.startswith("HandleLidSwitch="):
                action = line.partition("=")[2].strip()
                return LidActionResult(
                    True,
                    f"Acción configurada: {action}. Reinicia el equipo para activarla.",
                )
        return LidActionResult(False, "El archivo de configuración de la tapa no es válido.")

    def apply_async(
        self,
        action: str,
        on_done: Callable[[LidActionResult], None],
    ) -> bool:
        if not _operation_lock.acquire(blocking=False):
            on_done(LidActionResult(False, "Ya hay un cambio de energía en curso."))
            return False

        def runner() -> None:
            try:
                result = self.apply(action)
            except Exception as error:  # noqa: BLE001
                result = LidActionResult(False, str(error))
            finally:
                _operation_lock.release()
            on_done(result)

        threading.Thread(target=runner, name="jugoo-lid-action", daemon=True).start()
        return True

    def apply(self, action: str) -> LidActionResult:
        allowed = {"suspend", "hibernate", "poweroff", "ignore"}
        if action not in allowed:
            return LidActionResult(False, "Acción de tapa no permitida.")
        self._ensure_helper()
        result = _default_pkexec([str(SYSTEM_HELPER), "apply", action])
        payload = _parse_helper_json(result.stdout)
        if payload:
            return LidActionResult(
                bool(payload.get("ok", result.returncode == 0)),
                str(payload.get("message") or ""),
            )
        detail = (result.stderr or result.stdout or "").strip()
        return LidActionResult(
            False,
            detail or "Polkit denegó la operación o se canceló la autenticación.",
        )

    def _ensure_helper(self) -> None:
        if SYSTEM_HELPER.is_file() and SYSTEM_POLICY.is_file():
            return
        if not self._helper_source.is_file() or not self._policy_source.is_file():
            raise FileNotFoundError("Faltan el helper de tapa o la política Polkit de Jugoo.")
        result = _default_pkexec(
            [
                str(self._helper_source),
                "install-helper",
                str(self._helper_source),
                str(self._policy_source),
            ]
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip()
            raise RuntimeError(detail or "No se pudo instalar el helper de tapa de Jugoo.")
