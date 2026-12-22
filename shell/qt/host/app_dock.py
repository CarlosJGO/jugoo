"""Barrita de apps abiertas (borde izquierdo): un icono por app.

Solo prepara datos para ``qt/qml/AppDockWindow.qml`` y decide qué ventana
enfoca cada clic. Viaja en ``bar.state`` y ``bar.live`` (``dock``), que ya se publica
al abrir, cerrar o cambiar de ventana.

Las ventanas del espacio que se está mirando ya están a la vista y no salen,
salvo que haya una maximizada o en pantalla completa: entonces salen las demás
de ese espacio (la que lo tapa, no). Sin nada que mostrar, la barrita no existe.
"""

from __future__ import annotations

from typing import Any, Iterable

_OWN_CLASSES = {"com.jugoo.shell", "jugoo"}


class AppDock:
    def __init__(self) -> None:
        self._order: list[str] = []  # los iconos no cambian de sitio al moverse las ventanas
        self._recent: list[str] = []  # ventanas, la última enfocada primero
        self._focused = ""

    @staticmethod
    def _hidden(workspaces: Iterable[Any], current: str | None) -> set[str]:
        """Ventanas que no salen: las del espacio a la vista, o solo las que lo tapan."""
        for workspace in workspaces:
            if (workspace.name == current) if current else workspace.active:
                covering = {w.address for w in workspace.windows if getattr(w, "fullscreen", 0)}
                return covering or {w.address for w in workspace.windows}
        return set()

    def _groups(self, workspaces: Iterable[Any], hidden: set[str] = frozenset()) -> dict[str, list[Any]]:
        groups: dict[str, list[Any]] = {}
        for workspace in workspaces:
            for window in workspace.windows:
                if window.address in hidden:
                    continue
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

    def apps(self, workspaces: Iterable[Any], focused: str, current: str | None = None) -> list[dict[str, Any]]:
        """``current``: nombre del espacio a la vista en el monitor de la barra (None = el activo)."""
        workspaces = tuple(workspaces)
        self._track(self._groups(workspaces), focused)
        groups = self._groups(workspaces, self._hidden(workspaces, current))
        rows = []
        for key in self._order:
            windows = groups.get(key)
            if not windows:
                continue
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

    def target(self, workspaces: Iterable[Any], key: str, current: str | None = None) -> str | None:
        """Ventana a enfocar (de las que salen): la última usada o, si la app ya tiene el foco, la siguiente."""
        workspaces = tuple(workspaces)
        addresses = [window.address for window in self._groups(workspaces, self._hidden(workspaces, current)).get(key, ())]
        if not addresses:
            return None
        if self._focused in addresses:
            return addresses[(addresses.index(self._focused) + 1) % len(addresses)]
        return next((address for address in self._recent if address in addresses), addresses[0])
