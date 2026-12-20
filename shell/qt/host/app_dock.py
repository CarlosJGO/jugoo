"""Barrita de apps abiertas (borde izquierdo): un icono por app.

Solo prepara datos para ``qt/qml/AppDockWindow.qml`` y decide qué ventana
enfoca cada clic. Viaja en ``bar.state`` y ``bar.live`` (``dock``), que ya se publica
al abrir, cerrar o cambiar de ventana.
"""

from __future__ import annotations

from typing import Any, Iterable

_OWN_CLASSES = {"com.jugoo.shell", "jugoo"}


class AppDock:
    def __init__(self) -> None:
        self._order: list[str] = []  # los iconos no cambian de sitio al moverse las ventanas
        self._recent: list[str] = []  # ventanas, la última enfocada primero
        self._focused = ""

    def _groups(self, workspaces: Iterable[Any]) -> dict[str, list[Any]]:
        groups: dict[str, list[Any]] = {}
        for workspace in workspaces:
            for window in workspace.windows:
                key = window.app_class.casefold() or window.address
                if window.address and key not in _OWN_CLASSES:
                    groups.setdefault(key, []).append(window)
        return groups

    def _track(self, groups: dict[str, list[Any]], focused: str) -> None:
        self._order = [key for key in self._order if key in groups]
        self._order += [key for key in groups if key not in self._order]
        alive = {window.address for windows in groups.values() for window in windows}
        self._focused = focused if focused in alive else ""
        if self._focused:
            self._recent = [self._focused, *(a for a in self._recent if a != self._focused)]
        self._recent = [address for address in self._recent if address in alive]

    def apps(self, workspaces: Iterable[Any], focused: str) -> list[dict[str, Any]]:
        groups = self._groups(workspaces)
        self._track(groups, focused)
        rows = []
        for key in self._order:
            windows = groups[key]
            first = windows[0]
            name = first.application_name or first.app_class or first.title or "Aplicación"
            titles = [window.title for window in windows if window.title and window.title != name]
            rows.append({
                "key": key,
                "name": name,
                "icon": first.icon or "application-x-executable",
                "count": len(windows),
                "focused": any(window.address == self._focused for window in windows),
                "tooltip": "\n".join([name, *titles[:6]]),
            })
        return rows

    def target(self, workspaces: Iterable[Any], key: str) -> str | None:
        """Ventana a enfocar: la última usada o, si la app ya tiene el foco, la siguiente."""
        addresses = [window.address for window in self._groups(workspaces).get(key, ())]
        if not addresses:
            return None
        if self._focused in addresses:
            return addresses[(addresses.index(self._focused) + 1) % len(addresses)]
        return next((address for address in self._recent if address in addresses), addresses[0])
