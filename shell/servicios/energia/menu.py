"""Presentation metadata shared by the power menu and its host."""
from .power import ACTION_LOCK, ACTION_SUSPEND, ACTION_LOGOUT, ACTION_REBOOT, ACTION_SHUTDOWN

MenuEntry = tuple[str, str, str, bool]

ACTION_RELAUNCH_SHELL = "relaunch_shell"
POWER_CONTROL_CENTER_REQUESTED = "power-control-center-requested"

POWER_MENU_ENTRIES: tuple[MenuEntry, ...] = (
    (ACTION_LOCK, "Bloquear", "system-lock-screen-symbolic", False),
    (ACTION_SUSPEND, "Suspender", "weather-clear-night-symbolic", False),
    (ACTION_RELAUNCH_SHELL, "Reiniciar Jugoo", "view-refresh-symbolic", False),
    (ACTION_LOGOUT, "Cerrar sesión", "system-log-out-symbolic", True),
    (ACTION_REBOOT, "Reiniciar", "system-reboot-symbolic", True),
    (ACTION_SHUTDOWN, "Apagar", "system-shutdown-symbolic", True),
)

POWER_CONFIRM_COPY = {
    ACTION_LOGOUT: ("¿Cerrar sesión?", "Cerrar sesión"),
    ACTION_REBOOT: ("¿Reiniciar el equipo?", "Reiniciar"),
    ACTION_SHUTDOWN: ("¿Apagar el equipo?", "Apagar"),
}

