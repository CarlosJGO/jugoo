"""Right click on the radial block → manager of the pinned applications."""

from __future__ import annotations

from typing import Callable

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")

from gi.repository import Gdk, GLib, Gtk

from ..config import PINNED_APP_ICON_SIZE, PINNED_APPS_VISIBLE_LIMIT
from ..eventbus import EventBus
from ..icons import FALLBACK_ICON
from ..models import (
    ActiveWindow,
    ApplicationsSnapshot,
    DesktopApplication,
    HyprlandSnapshot,
    snapshot_windows,
    split_pinned_dock,
    windows_for_application,
)
from ..popup_handle import PopupHandle, PopupOutsideDismiss
from ..servicios.aplicaciones.applications import (
    APP_ACTIVATE_REQUESTED,
    APP_NEW_INSTANCE_REQUESTED,
    APP_PIN_PROMOTE_FROM_OVERFLOW_REQUESTED,
    APP_PIN_REORDER_REQUESTED,
    APP_PIN_SEND_TO_OVERFLOW_REQUESTED,
    APP_PIN_SWAP_REQUESTED,
    APP_PIN_TOGGLE_REQUESTED,
    APPLICATIONS_CHANGED,
)
from ..servicios.escritorio.hyprland import (
    ACTIVE_WINDOW_CHANGED,
    WINDOW_CLOSED,
    WINDOW_OPENED,
    WORKSPACE_CHANGED,
)
from ..widgets.aplicaciones.context_menu import (
    AppTargetEntry,
    MenuHeader,
    popup_application_menu,
)
from ..widgets.barra.pinned_popup import PinnedAppButton, PinnedAppsOverflowPopup, detach_widget
from ..window_identity import BarAnchor

_PIN_DRAG_THRESHOLD_PX = 8
_PIN_DRAG_EVENT_MASK = (
    Gdk.EventMask.BUTTON_PRESS_MASK
    | Gdk.EventMask.BUTTON_RELEASE_MASK
    | Gdk.EventMask.BUTTON_MOTION_MASK
    | Gdk.EventMask.POINTER_MOTION_MASK
)


def _xy(value: object) -> tuple[int, int] | None:
    if value is None:
        return None
    if isinstance(value, (tuple, list)) and len(value) == 3:
        return int(value[1]), int(value[2])
    if isinstance(value, (tuple, list)) and len(value) == 2:
        return int(value[0]), int(value[1])
    return None


class PinnedAppsController:
    """The buttons only exist, and only follow the desktop, while the popup is open."""

    def __init__(
        self,
        event_bus: EventBus,
        applications: object,
        hyprland: object,
        anchor: BarAnchor,
        shell_window: object,
    ) -> None:
        self._event_bus = event_bus
        self._applications = applications
        self._hyprland = hyprland
        self._anchor = anchor
        self._shell_window = shell_window
        self._snapshot = ApplicationsSnapshot()
        self._buttons: dict[str, PinnedAppButton] = {}
        self._open = False
        self._dragged_app_id: str | None = None
        self._drag_target_id: str | None = None
        self._drag_press_root: tuple[float, float] | None = None
        self._pin_dragging = False
        self._suppress_activate = False
        self._popup = PopupHandle(lambda: PinnedAppsOverflowPopup(shell_window))
        self._outside_click = PopupOutsideDismiss()
        self._subscriptions = (
            (APPLICATIONS_CHANGED, self._on_applications_changed),
            (WORKSPACE_CHANGED, self._on_windows_changed),
            (WINDOW_OPENED, self._on_windows_changed),
            (WINDOW_CLOSED, self._on_windows_changed),
            (ACTIVE_WINDOW_CHANGED, self._on_windows_changed),
        )

    def toggle_popup(self) -> None:
        if self._open:
            self.close_popup()
            return
        self._snapshot = self._applications.snapshot
        if not self._snapshot.pinned_ids:
            return
        popup = self._popup.get()
        self._render()
        popup.open_for(self._anchor)
        self._open = True
        for event, callback in self._subscriptions:
            self._event_bus.subscribe(event, callback)
        self._outside_click.install(popup, self._shell_window, (self._anchor,), self.close_popup)

    def close_popup(self) -> None:
        if not self._open:
            return
        self._open = False
        self._reset_pin_drag()
        for event, callback in self._subscriptions:
            self._event_bus.unsubscribe(event, callback)
        self._outside_click.uninstall()
        popup = self._popup.maybe
        if popup is not None:
            popup.close_popup()

    def _on_applications_changed(self, snapshot: ApplicationsSnapshot) -> None:
        if isinstance(snapshot, ApplicationsSnapshot):
            GLib.idle_add(self._apply_snapshot, snapshot)

    def _on_windows_changed(self, _payload: HyprlandSnapshot | ActiveWindow) -> None:
        GLib.idle_add(self._apply_runtime)

    def _apply_snapshot(self, snapshot: ApplicationsSnapshot) -> bool:
        changed = (self._snapshot.pinned_ids, self._snapshot.pinned_apps()) != (
            snapshot.pinned_ids, snapshot.pinned_apps())
        self._snapshot = snapshot
        if not self._open:
            return False
        if not snapshot.pinned_ids:
            self.close_popup()
        elif changed:
            self._render()
        return False

    def _render(self) -> None:
        for app_id in set(self._buttons) - set(self._snapshot.pinned_ids):
            detach_widget(self._buttons.pop(app_id))
        self._popup.get().host_buttons(tuple(
            self._button_for(self._application_for(app_id)) for app_id in self._snapshot.pinned_ids
        ))
        self._apply_runtime()

    def _application_for(self, app_id: str) -> DesktopApplication:
        return self._snapshot.app_by_id(app_id) or DesktopApplication(
            id=app_id,
            name=app_id,
            icon=FALLBACK_ICON,
        )

    def _button_for(self, application: DesktopApplication) -> PinnedAppButton:
        button = self._buttons.get(application.id)
        if button is None:
            button = PinnedAppButton(
                application,
                on_activate=self._on_activate,
                on_context_menu=self._show_app_menu,
                icon_size=PINNED_APP_ICON_SIZE,
            )
            self._buttons[application.id] = button
            self._configure_pin_drag(button)
        else:
            button.configure(application, PINNED_APP_ICON_SIZE)
        return button

    def _apply_runtime(self) -> bool:
        snapshot = self._hyprland.snapshot
        windows = snapshot_windows(snapshot)
        active = snapshot.active_window.address if snapshot is not None else ""
        for app_id, button in self._buttons.items():
            matches = windows_for_application(self._application_for(app_id), windows)
            button.update_runtime(
                running=bool(matches),
                focused=any(window.address == active for window in matches),
            )
        return False

    def _on_activate(self, app_id: str) -> None:
        if self._suppress_activate:
            return
        self._event_bus.emit(APP_ACTIVATE_REQUESTED, app_id)

    def _show_app_menu(self, app_id: str, event: Gdk.EventButton) -> None:
        visible_ids, overflow_ids, has_overflow = split_pinned_dock(
            self._snapshot.pinned_ids,
            PINNED_APPS_VISIBLE_LIMIT,
        )
        entries: list = [
            ("Nueva instancia", lambda: self._on_new_instance(app_id)),
        ]
        if has_overflow and app_id in visible_ids:
            entries.append(("Enviar a extras", lambda: self._on_send_to_extras(app_id)))
        if app_id in overflow_ids:
            entries.append(("Traer a la barra", lambda: self._on_promote_from_extras(app_id)))
        entries.append(("Desfijar", lambda: self._on_unpin(app_id)))

        others_bar = tuple(item for item in visible_ids if item != app_id)
        others_extras = tuple(item for item in overflow_ids if item != app_id)
        if others_bar or others_extras:
            entries.append(None)
            if others_bar:
                entries.append(MenuHeader("Intercambiar por"))
                for other_id in others_bar:
                    other = self._application_for(other_id)
                    entries.append(
                        AppTargetEntry(
                            name=other.name,
                            icon=other.icon or FALLBACK_ICON,
                            callback=self._make_swap_callback(app_id, other_id),
                        )
                    )
            if others_extras:
                entries.append(MenuHeader("Extras"))
                for other_id in others_extras:
                    other = self._application_for(other_id)
                    entries.append(
                        AppTargetEntry(
                            name=other.name,
                            icon=other.icon or FALLBACK_ICON,
                            callback=self._make_swap_callback(app_id, other_id),
                        )
                    )

        attach = self._buttons.get(app_id)
        owner = self._popup.maybe if self._open else None
        if self._open:
            self._outside_click.suspend()

        def _resume_overflow_dismiss() -> None:
            if self._open:
                self._outside_click.resume()

        popup_application_menu(
            event,
            tuple(entries),
            attach_widget=attach,
            owner_popup=owner,
            on_deactivate=_resume_overflow_dismiss,
        )

    def _make_swap_callback(self, left_id: str, right_id: str) -> Callable[[], None]:
        return lambda: self._on_swap(left_id, right_id)

    def _on_unpin(self, app_id: str) -> None:
        GLib.idle_add(self._emit_unpin, app_id)

    def _emit_unpin(self, app_id: str) -> bool:
        self._event_bus.emit(APP_PIN_TOGGLE_REQUESTED, app_id)
        return False

    def _on_new_instance(self, app_id: str) -> None:
        self._event_bus.emit(APP_NEW_INSTANCE_REQUESTED, app_id)

    def _on_send_to_extras(self, app_id: str) -> None:
        GLib.idle_add(self._emit_send_to_extras, app_id)

    def _emit_send_to_extras(self, app_id: str) -> bool:
        self._event_bus.emit(APP_PIN_SEND_TO_OVERFLOW_REQUESTED, app_id)
        return False

    def _on_promote_from_extras(self, app_id: str) -> None:
        GLib.idle_add(self._emit_promote_from_extras, app_id)

    def _emit_promote_from_extras(self, app_id: str) -> bool:
        self._event_bus.emit(APP_PIN_PROMOTE_FROM_OVERFLOW_REQUESTED, app_id)
        return False

    def _on_swap(self, left_id: str, right_id: str) -> None:
        # Defer so the menu can deactivate before buttons are reparented.
        GLib.idle_add(self._emit_swap, left_id, right_id)

    def _emit_swap(self, left_id: str, right_id: str) -> bool:
        self._event_bus.emit(
            APP_PIN_SWAP_REQUESTED,
            {"left_id": left_id, "right_id": right_id},
        )
        return False

    def _configure_pin_drag(self, button: PinnedAppButton) -> None:
        if getattr(button, "_pin_drag_configured", False):
            return
        button._pin_drag_configured = True
        button.add_events(_PIN_DRAG_EVENT_MASK)
        button.connect("button-press-event", self._on_pin_drag_press)
        button.connect("motion-notify-event", self._on_pin_drag_motion)
        button.connect("button-release-event", self._on_pin_drag_release)

    def _on_pin_drag_press(self, button: Gtk.Widget, event: Gdk.EventButton) -> bool:
        if event.button != 1:
            return False
        app_id = getattr(button, "application_id", "")
        if not isinstance(app_id, str) or not app_id:
            return False
        self._dragged_app_id = app_id
        self._drag_target_id = None
        self._drag_press_root = (float(event.x_root), float(event.y_root))
        self._pin_dragging = False
        return False

    def _on_pin_drag_motion(self, widget: Gtk.Widget, event: Gdk.EventMotion) -> bool:
        if self._dragged_app_id is None or self._drag_press_root is None:
            return False
        if not (event.state & Gdk.ModifierType.BUTTON1_MASK):
            return False
        if not self._pin_dragging:
            delta_x = float(event.x_root) - self._drag_press_root[0]
            delta_y = float(event.y_root) - self._drag_press_root[1]
            if (delta_x * delta_x) + (delta_y * delta_y) < _PIN_DRAG_THRESHOLD_PX ** 2:
                return False
            self._pin_dragging = True
            self._suppress_activate = True
            source_button = self._buttons.get(self._dragged_app_id)
            if source_button is not None:
                source_button.get_style_context().add_class("dragging")
        target_id = self._pin_id_at_widget_point(widget, event.x, event.y)
        self._drag_target_id = target_id
        self._update_drop_target_style(target_id)
        return True

    def _on_pin_drag_release(self, widget: Gtk.Widget, event: Gdk.EventButton) -> bool:
        if event.button != 1:
            return False
        source_id = self._dragged_app_id
        was_dragging = self._pin_dragging
        target_id = self._pin_id_at_widget_point(widget, event.x, event.y)
        if target_id is None:
            target_id = self._drag_target_id
        self._reset_pin_drag()
        if was_dragging and source_id and target_id and target_id != source_id:
            self._event_bus.emit(
                APP_PIN_REORDER_REQUESTED,
                {"source_id": source_id, "target_id": target_id},
            )
            GLib.timeout_add(100, self._clear_suppress_activate)
            return True
        if was_dragging:
            GLib.timeout_add(100, self._clear_suppress_activate)
            return True
        self._suppress_activate = False
        return False

    def _pin_id_at_widget_point(self, widget: Gtk.Widget, x: float, y: float) -> str | None:
        root = widget.get_toplevel()
        pointer = _xy(widget.translate_coordinates(root, int(x), int(y)))
        if pointer is None:
            return None
        pointer_x, pointer_y = pointer
        source_id = self._dragged_app_id
        for app_id, button in self._buttons.items():
            if app_id == source_id or not button.get_mapped():
                continue
            if button.get_toplevel() is not root:
                continue
            origin = _xy(button.translate_coordinates(root, 0, 0))
            if origin is None:
                continue
            button_x, button_y = origin
            allocation = button.get_allocation()
            if (
                button_x <= pointer_x < button_x + allocation.width
                and button_y <= pointer_y < button_y + allocation.height
            ):
                return app_id
        return None

    def _update_drop_target_style(self, target_id: str | None) -> None:
        source_id = self._dragged_app_id
        for app_id, button in self._buttons.items():
            style = button.get_style_context()
            if target_id is not None and app_id == target_id and app_id != source_id:
                style.add_class("drop-target")
            else:
                style.remove_class("drop-target")

    def _reset_pin_drag(self) -> None:
        self._clear_drag_styles()
        self._dragged_app_id = None
        self._drag_target_id = None
        self._drag_press_root = None
        self._pin_dragging = False

    def _clear_suppress_activate(self) -> bool:
        self._suppress_activate = False
        return False

    def _clear_drag_styles(self) -> None:
        for button in self._buttons.values():
            button.get_style_context().remove_class("dragging")
            button.get_style_context().remove_class("drop-target")
