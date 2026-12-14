"""Login-session helpers (things that happen once per user session)."""

from __future__ import annotations

import time

from ...runtime_paths import xdg_runtime_dir


def claim_session(name: str) -> bool:
    """True only the first time ``name`` is claimed in this login session.

    The marker lives in ``$XDG_RUNTIME_DIR/jugoo``, which is cleared on
    logout/reboot, so restarting the shell does not repeat session actions.
    """
    marker = xdg_runtime_dir() / f"sesion-{name}"
    try:
        marker.parent.mkdir(parents=True, exist_ok=True)
        with marker.open("x", encoding="utf-8") as handle:
            handle.write(str(time.time()))
    except OSError:
        return False
    return True
