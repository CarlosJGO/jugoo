#!/usr/bin/env python3
"""Process entry point that wires shell services to visual modules."""

from __future__ import annotations

import os
import signal
import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Gio", "2.0")
gi.require_version("GtkLayerShell", "0.1")

from gi.repository import Gdk, Gio, GLib, Gtk, GtkLayerShell

from .config import (
    ACTIVE_THEME,
    HYPRLAND_THEME_EXPORT_PATH,
    PERSISTENT_WORKSPACES,
    TOP_MARGIN,
)
from .controllers.applications import ApplicationsController
from .controllers.ai_prompt import AiPromptController
from .controllers.bar_retract import BarRetractController
from .controllers.control_center import ControlCenterController
from .controllers.pickers import PickersController
from .controllers.media import MediaController
from .controllers.settings import SettingsController
from .controllers.steam import SteamController
from .controllers.volume_osd import VolumeOsdController
from .controllers.workspace_interaction import WorkspaceInteractionController
from .eventbus import EventBus
from .identity import project_root
from .layout import ShellLayout
from .runtime_relaunch import collect_inherited_children
from .runtime_paths import settings_path
from .servicios.aplicaciones.applications import ApplicationsService
from .servicios.steam.launch import SteamGameLauncher
from .servicios.steam.service import SteamGamesService
from .servicios.portapapeles.servicio import ClipboardService
from .servicios.audio.audio import AudioService
from .servicios.audio.audio_visualizer import AudioVisualizerService
from .servicios.bluetooth.bluetooth import BluetoothService
from .servicios.clima import ServicioClima
from .servicios.teclado.gato import GatoTeclado
from .servicios.descargas import DescargasService
from .servicios.color.attach import attach_color_service, detach_color_service
from .servicios.sesion.aplicaciones_inicio import launch_startup_apps_once
from .servicios.sesion.sonido_inicio import play_login_sound_once
from .servicios.color.modes import color_mode, parse_manual_colors
from .servicios.escritorio.hyprland import HyprlandService
from .servicios.multimedia.media import MediaService
from .servicios.red.network import NetworkService
from .servicios.notificaciones.notifications import NotificationService
from .servicios.energia.automatico import PerfilAutomatico
from .servicios.energia.avisos import AvisosBateria
from .servicios.energia.perfil import PerfilesEnergia
from .servicios.energia.power import PowerService
from .servicios.pantalla.brillo import VigilanteBrillo
from .servicios.sistema.actualizar import Actualizador
from .servicios.sistema.system import SystemStatsService
from .servicios.bandeja.tray import SystemTrayService
from .servicios.tareas.briefing import StartupTaskBriefing
from .servicios.tareas.presencia import TaskWatcherBridge
from .servicios.tareas.aidyc_service import AIDYC_SETTING_KEYS, AIDYC_TASKS_CHANGED, AidycTasksService
from .servicios.tareas.tasks import TASKS_CHANGED, TasksService
from .servicios.tareas.vigilancia.sesion import (
    ensure_task_watcher_service,
    stop_task_watcher_service,
)
from .servicios.teclado.actividad import KeyboardActivityService
from .settings.manager import SettingsManager
from .widgets.barra.active_window import ActiveWindowWidget
from .widgets.barra.bluetooth import BluetoothWidget
from .widgets.barra.clock import ClockWidget
from .widgets.barra.ethernet import EthernetWidget
from .widgets.barra.wifi import WifiWidget
from .widgets.barra.notifications import NotificationsWidget
from .widgets.barra.pinned_apps import PinnedAppsWidget
from .widgets.barra.power import PowerWidget
from .widgets.barra.settings import SettingsWidget
from .widgets.barra.stats import StatsWidget
from .widgets.barra.tasks import TasksWidget
from .widgets.barra.tray import SystemTrayWidget
from .widgets.barra.workspace import WorkspaceWidget
from .ui import ShellModuleGroup
from .ui.starfield import StarfieldBackground
from .ui.theme import ThemeManager
from .window_identity import (
    APPLICATION_ID,
    TITLE_BAR,
    configure_toplevel,
    hyprland_cursor_position,
    init_window_identity,
    query_hyprland_monitors,
)

APP_ID = "shell"


def _gdk_monitor() -> Gdk.Monitor | None:
    """GDK often leaves the only output unmarked as primary on wlroots."""
    display = Gdk.Display.get_default()
    if display is None:
        return None
    monitor = display.get_primary_monitor()
    if monitor is None and display.get_n_monitors() > 0:
        monitor = display.get_monitor(0)
    return monitor


class ShellApplication(Gtk.Window):
    """Mounts modules and coordinates state updates without putting IPC in a widget."""

    def __init__(self, application: Gtk.Application) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_application(application)
        self.event_bus = EventBus(dispatch_on_main=True)
        root = project_root()
        self.theme_manager = ThemeManager(
            self.event_bus,
            themes_dir=root / "themes",
            structural_css_path=Path(__file__).with_name("style.css"),
            active_name=ACTIVE_THEME,
            hypr_export_path=Path(HYPRLAND_THEME_EXPORT_PATH).expanduser(),
        )
        self.settings_manager = SettingsManager(
            self.event_bus,
            path=settings_path(),
            theme_setter=self.theme_manager.set_theme,
            theme_choices=self._theme_choices,
            font_setter=self.theme_manager.set_ui_font,
            font_choices=self._font_choices,
            animation_refresh=self.theme_manager.refresh_animation_gate,
        )
        self.hyprland = HyprlandService(self.event_bus, PERSISTENT_WORKSPACES)
        self.applications = ApplicationsService(self.event_bus)
        self.steam_games = SteamGamesService(self.event_bus)
        self.steam_launcher = SteamGameLauncher(self.event_bus)
        self.clipboard_service = ClipboardService(self.event_bus)
        self.audio_service = AudioService(self.event_bus)
        self.system_stats = SystemStatsService()
        self.power_service = PowerService()
        self.tray_service = SystemTrayService()
        self.notification_service = NotificationService(self.event_bus)
        self.tasks_service = TasksService(self.event_bus)
        # Only syncs at startup / login / Sync; never blocks the UI thread.
        self.aidyc_tasks = AidycTasksService(self.event_bus, self.settings_manager.get)
        self.task_watcher_bridge = TaskWatcherBridge(self.event_bus)
        self._startup_briefing = StartupTaskBriefing(
            tasks_service=self.tasks_service,
            notifications=self.notification_service,
        )
        self.network_service = NetworkService(self.event_bus)
        self.bluetooth_service = BluetoothService(self.event_bus)
        self.media_service = MediaService(self.event_bus)
        self.keyboard_activity = KeyboardActivityService(self.event_bus)
        self.descargas_service = DescargasService(self.event_bus)
        # Weather: a GLib minute check; HTTP only every 30 min, in a short thread.
        self.clima_service = ServicioClima(self.event_bus, self.settings_manager.get)
        self.audio_visualizer = AudioVisualizerService(
            self.event_bus,
            self.media_service,
            self.audio_service,
            self.theme_manager,
        )

        self.set_name(APP_ID)
        configure_toplevel(self, title=TITLE_BAR)
        self.set_decorated(False)
        # Layer-shell surfaces anchored to LEFT+RIGHT must remain resizable:
        # with resizable=False GTK rejects the compositor-assigned width and
        # falls back to the natural size, leaving the bar short of the edges.
        self.set_resizable(True)
        self._configure_layer_shell()
        self.theme_manager.start()
        # The TOML stays loaded as the base. color.mode, from settings, decides
        # whether a palette replaces its colors. Off restores that theme once.
        self.color_service = attach_color_service(self.event_bus, self.theme_manager)
        self.connect("size-allocate", self._on_bar_allocated)

        self.layout = ShellLayout()
        monitor = _gdk_monitor()
        if monitor is not None:
            self.layout.set_size_request(monitor.get_geometry().width, -1)

        # Starfield paints the void; layout modules sit as its child above the stars.
        self._bar_host = StarfieldBackground(
            self.event_bus,
            corner_radius=0.0,
            draw_rim=True,
        )
        self._bar_host.get_style_context().add_class("shell-bar-host")
        self._bar_host.set_hexpand(True)
        self._bar_host.set_halign(Gtk.Align.FILL)
        self._bar_host.add(self.layout)

        self._overlay = Gtk.Overlay()
        self._overlay.set_hexpand(True)
        self._overlay.set_halign(Gtk.Align.FILL)
        if monitor is not None:
            self._overlay.set_size_request(monitor.get_geometry().width, -1)
        self._overlay.add(self._bar_host)
        self.add(self._overlay)
        if monitor is not None:
            self.set_size_request(monitor.get_geometry().width, -1)

        self.workspace_widget = WorkspaceWidget(self.event_bus)
        self.layout.center.add(self.workspace_widget)

        self.active_window_widget = ActiveWindowWidget(self.event_bus, self.media_service)
        self.layout.left.set_halign(Gtk.Align.START)
        self.layout.left.add(self.active_window_widget)

        self.pinned_apps_widget = PinnedAppsWidget(
            self.event_bus,
            self,
            on_radial_launcher=self.toggle_radial_launcher_from_bar,
        )
        self.layout.left.add(self.pinned_apps_widget)
        self.keyboard_cat = GatoTeclado(self.event_bus, self.hyprland.is_locked)

        self.ethernet_widget = EthernetWidget(self.event_bus, self.network_service)
        self.wifi_widget = WifiWidget(self.event_bus, self.network_service)
        self.bluetooth_widget = BluetoothWidget(self.event_bus, self.bluetooth_service)
        self.tray_widget = SystemTrayWidget(self.tray_service)
        self.layout.right.add(self.tray_widget)
        self.notifications_widget = NotificationsWidget(
            self.event_bus,
            self.notification_service,
            self,
            self.audio_service,
        )
        self.status_cluster = ShellModuleGroup(
            "status-cluster",
            self.notifications_widget,
            self.ethernet_widget,
            self.wifi_widget,
            self.bluetooth_widget,
        )
        self.layout.right.add(self.status_cluster)
        self.stats_widget = StatsWidget(self.system_stats, self, self.event_bus)
        self.layout.right.add(self.stats_widget)
        self.tasks_widget = TasksWidget(self.event_bus, self.tasks_service, self)
        self.clock_widget = ClockWidget(self.event_bus, self.tasks_service)
        self.datetime_cluster = ShellModuleGroup(
            "datetime-cluster",
            self.tasks_widget,
            self.clock_widget,
        )
        self.layout.right.add(self.datetime_cluster)
        self.settings_widget = SettingsWidget(self.toggle_settings)
        self.layout.right.add(self.settings_widget)
        self.power_widget = PowerWidget(self.power_service, self, self.event_bus)
        self.layout.right.add(self.power_widget)
        self.control_center_controller = ControlCenterController(
            self.event_bus,
            self.network_service,
            self.bluetooth_service,
            self.ethernet_widget,
            self.bluetooth_widget,
            self.power_widget,
            self,
        )

        self.workspace_controller = WorkspaceInteractionController(
            self.event_bus,
            self.audio_service,
            self.workspace_widget,
            self,
        )

        self.media_controller = MediaController(
            self.event_bus,
            self.media_service,
            self.active_window_widget,
            self,
        )

        self.volume_osd_controller = VolumeOsdController(
            self.event_bus,
            self.audio_service,
            self,
        )

        self.brightness_watcher = VigilanteBrillo(self.volume_osd_controller.show_brightness)

        self.bar_retract_controller = BarRetractController(
            self.event_bus,
            self.hyprland,
            self,
        )

        self.applications_controller = ApplicationsController(
            self.event_bus,
            self.applications,
            self.hyprland,
            self,
            self.settings_manager,
            system_stats=self.system_stats,
        )
        self.pickers_controller = PickersController(
            self.event_bus,
            self.clipboard_service,
            self,
            close_launcher=self.applications_controller.close_launcher,
            hyprland=self.hyprland,
            close_qt_center=self._hide_qt_center,
        )
        self.steam_controller = SteamController(
            self.event_bus,
            self.steam_games,
            self,
            close_other_overlays=self._close_overlays_for_steam,
            notify=self._notify_steam,
        )
        self.ai_prompt_controller = AiPromptController(
            self,
            self.notification_service,
            close_other_overlays=self._close_overlays_for_ai_prompt,
        )
        self.settings_controller = SettingsController(
            open_settings=self._open_settings_destination,
            close_center=self._close_central_menu,
        )
        from .qt.host import QtCenterHost

        self.qt_center = QtCenterHost(
            self.event_bus,
            self.applications,
            self.settings_manager,
            network=self.network_service,
            bluetooth=self.bluetooth_service,
            on_power_action=self.power_widget._execute_action,
            clipboard=self.clipboard_service,
            on_clipboard_select=self.pickers_controller.select_clipboard_entry,
            on_clipboard_prepare=self.pickers_controller.prepare_clipboard_open,
            on_emoji_select=self.pickers_controller.select_emoji,
            on_emoji_prepare=self.pickers_controller.prepare_emoji_open,
            emoji_catalog=self.pickers_controller.emoji_catalog,
            emoji_recent=self.pickers_controller.emoji_recent,
            notifications=self.notification_service,
            toast_manager=self.notifications_widget._toast_manager,
            on_notification_activate=self.notifications_widget.activate_notification,
            on_notification_app_blocked=self.notifications_widget.clear_toasts_for_app,
            enabled=True,
            theme_colors=self._qt_theme_colors,
        )
        self.steam_controller.bind_qt_host(self.qt_center)
        power_panel = self.qt_center.power
        self.power_profiles = PerfilesEnergia(on_change=lambda: GLib.idle_add(power_panel.refresh))
        power_panel.profiles = self.power_profiles
        power_panel.notify = self._notify_power
        self.power_auto = PerfilAutomatico(
            self.event_bus, self.power_profiles, self.hyprland, self.settings_manager.set,
            on_change=lambda: GLib.idle_add(power_panel.refresh),
        )
        power_panel.auto = self.power_auto
        self.actualizador = Actualizador(self._focus_process, self._notify_update)
        # Crea lo que falte en ~/.config/hypr y abre instalar.sh si falta un paquete.
        from .autorreparar import revisar_en_segundo_plano
        revisar_en_segundo_plano(lambda: self.settings_manager.get("juegos.funciones") is not False)
        self.battery_alerts = AvisosBateria(self.notification_service.post, self.notification_service.dismiss)
        from .qt.host.tasks import QtTasksPanel
        self.qt_center.tasks = QtTasksPanel(
            self.qt_center, self.tasks_service, self.aidyc_tasks, self.settings_manager.get
        )
        for event in (TASKS_CHANGED, AIDYC_TASKS_CHANGED):
            self.event_bus.subscribe(event, self._on_tasks_panel_data_changed)
        from .qt.host.weather import QtWeatherPanel
        self.qt_center.weather = QtWeatherPanel(
            self.qt_center, self.clima_service,
            open_settings=lambda: self.qt_center.show(view="settings", category="barra"),
        )
        self.event_bus.subscribe("clima_changed", self.qt_center.weather.changed)
        from .qt.host.crono import QtCronoWindow
        self.qt_center.crono = QtCronoWindow(self.qt_center, self.notification_service.post)
        from .qt.host.bar import QtBarHost
        self.qt_bar = QtBarHost(self, self.qt_center)
        self.qt_center.bar = self.qt_bar
        self.settings_manager.set_volume_osd_delay_hook(
            self.volume_osd_controller.set_hide_delay_ms
        )
        self.settings_manager.set_visualizer_sync_hook(self._sync_audio_visualizer)
        self.settings_manager.set_keyboard_cat_sync_hook(self._sync_keyboard_cat)
        self.settings_manager.register_hook("color.monitor", self._apply_color_monitor)
        self.settings_manager.register_hook("color.manual", self._apply_color_manual)
        self.settings_manager.register_hook("color.chroma", self._apply_color_chroma)
        self.settings_manager.register_hook("color.interval_s", self._apply_color_interval)
        self.settings_manager.register_hook("color.mode", self._apply_color_mode)
        # Last lid action known to be applied (to revert if pkexec is cancelled).
        self._lid_applied = str(self.settings_manager.get("pantalla.lid_action"))
        self._lid_reverting = False
        self.settings_manager.register_hook("pantalla.lid_action", self._apply_lid_action)
        self.settings_manager.register_hook("barra.download_ring_enabled", self._sync_descargas)
        for key in AIDYC_SETTING_KEYS:
            self.settings_manager.register_hook(key, self._on_aidyc_setting_changed)
        self.settings_manager.set_color_restore_hook(self.color_service.restore_base_theme)
        # Load persisted overrides after live hooks exist so first apply is complete.
        self.settings_manager.start()
        self.qt_center.start()
        self.qt_bar.start()
        self._sync_keyboard_cat()

        self.connect("destroy", self._on_destroy)

        self.applications.start()
        self.steam_games.start()
        self.steam_launcher.start()
        self.steam_controller.start()
        self.power_profiles.start()
        self.power_auto.start()
        self.battery_alerts.start()
        self.clipboard_service.start()
        self.hyprland.start()
        self.audio_service.start()
        self.volume_osd_controller.start()
        self.brightness_watcher.start()
        self.bar_retract_controller.start()
        self.network_service.start()
        self.bluetooth_service.start()
        self.media_service.start()
        self._sync_audio_visualizer()
        self._sync_descargas()
        self.notification_service.start()
        self.tasks_service.start()
        self.task_watcher_bridge.start()
        GLib.idle_add(self._ensure_task_watcher)
        GLib.timeout_add(700, self._startup_briefing.schedule)
        self.clima_service.start()
        play_login_sound_once(
            bool(self.settings_manager.get("general.sonido_inicio_sesion")),
            self.settings_manager.get("multimedia.startup_sound_path"),
        )
        GLib.timeout_add(2500, self._launch_startup_apps)
        GLib.timeout_add(3000, self._sync_aidyc_tasks_at_startup)
        # The GTK window still owns the legacy modules used as popup anchors
        # and service presenters, but Qt is the only desktop bar. Mapping this
        # layer surface even briefly creates a visible stale bar on startup.
        self.hide()
        GLib.timeout_add(120, self.pickers_controller.warm)

    def _sync_aidyc_tasks_at_startup(self) -> bool:
        self.aidyc_tasks.sync()
        return False

    def _on_aidyc_setting_changed(self, _manager, _definition, _value) -> None:
        self.aidyc_tasks.invalidate()
        self._on_tasks_panel_data_changed()

    def _on_tasks_panel_data_changed(self, _payload=None) -> None:
        panel = getattr(self.qt_center, "tasks", None)
        if panel is not None:
            GLib.idle_add(lambda: panel.changed() and False)

    def _launch_startup_apps(self) -> bool:
        launch_startup_apps_once(
            self.settings_manager.get("general.aplicaciones_inicio_json"),
            self.applications,
            self.applications.run_command,
        )
        return False

    # Public API for keybindings or external triggers
    def toggle_workspace_panel(self, workspace_id: int) -> None:
        self.workspace_controller.toggle_workspace_panel(workspace_id)

    def close_workspace_panel(self) -> None:
        self.workspace_controller.close_workspace_panel()

    def close_control_center(self) -> None:
        self.control_center_controller.close_popup()

    def toggle_control_center(self) -> None:
        self.steam_controller.close_panel()
        self.applications_controller.close_launcher()
        self.control_center_controller.toggle_full_control_center()

    def toggle_bluetooth_panel(self) -> None:
        self.control_center_controller.toggle_bluetooth_panel()

    def bluetooth_toggle(self) -> None:
        self.bluetooth_service.toggle_powered()

    def bluetooth_scan(self) -> None:
        self.bluetooth_service.start_discovery()

    def bluetooth_connect(self, address: str) -> None:
        self.bluetooth_service.connect_device(address)

    def bluetooth_disconnect(self, address: str) -> None:
        self.bluetooth_service.disconnect_device(address)

    def bluetooth_pair(self, address: str) -> None:
        self.bluetooth_service.pair_device(address)

    def bluetooth_remove(self, address: str) -> None:
        self.bluetooth_service.remove_device(address)

    def toggle_notifications(self) -> None:
        self.notifications_widget.toggle_popup()

    def dismiss_popups_outside(self) -> None:
        """Hyprland mouse-release hook: close popups if the pointer is outside."""
        from .popup_handle import dismiss_open_popups_if_pointer_outside

        dismiss_open_popups_if_pointer_outside()
        self.qt_center.dismiss_outside()
        self.qt_bar.menu.dismiss_outside()

    def toggle_session(self) -> None:
        self.power_widget.toggle_menu()

    def toggle_launcher(self) -> None:
        if self.qt_center.showing("search"):
            self.qt_center.hide()
            return
        self.ai_prompt_controller.close()
        self.pickers_controller.close_pickers()
        self.steam_controller.close_panel()
        self.control_center_controller.close_popup()
        self.qt_center.toggle(view="search")

    def toggle_qt_center(self) -> None:
        """Alias for the Qt central menu (kept for existing keybinds/actions)."""
        self.toggle_launcher()

    def _open_settings_destination(self, category) -> None:
        self.ai_prompt_controller.close()
        self.pickers_controller.close_pickers()
        self.steam_controller.close_panel()
        self.applications_controller.close_launcher()
        self.qt_center.show(view="settings", category=getattr(category, "value", str(category)))

    def _close_central_menu(self) -> None:
        self.qt_center.hide()
        self.applications_controller.close_control_center()

    def toggle_radial_launcher(self) -> None:
        self._toggle_radial_launcher(at_cursor=False)

    def toggle_radial_launcher_at_cursor(self) -> None:
        self._toggle_radial_launcher(at_cursor=True)

    def toggle_radial_launcher_from_bar(self) -> None:
        display = Gdk.Display.get_default()
        monitor = None
        if display is not None and self.get_window() is not None:
            monitor = display.get_monitor_at_window(self.get_window())
        bar = getattr(self, "qt_bar", None)
        if bar is not None and bar.ready and bar.geometry and display is not None:
            x, y, width, _height = bar.geometry
            monitor = display.get_monitor_at_point(x + width // 2, y + bar.retract)
        if monitor is None:
            monitor = _gdk_monitor()
        if monitor is None:
            print("shell: radial launcher: bar monitor is unavailable", flush=True)
            return
        self._toggle_radial_launcher(at_cursor=False, monitor=monitor)

    def _toggle_radial_launcher(
        self,
        *,
        at_cursor: bool,
        monitor: Gdk.Monitor | None = None,
    ) -> None:
        if self.applications_controller.radial_launcher_visible:
            self.applications_controller.close_radial_launcher()
            return

        self.ai_prompt_controller.close()
        self.pickers_controller.close_pickers()
        self.steam_controller.close_panel()
        self.control_center_controller.close_popup()
        self.settings_controller.close()

        display = Gdk.Display.get_default()
        if display is None:
            print("shell: radial launcher: no GDK display is available", flush=True)
            return

        cursor = hyprland_cursor_position() if at_cursor else None
        origin = None
        if monitor is None and cursor is not None:
            monitor = display.get_monitor_at_point(*cursor)
            if monitor is not None:
                geometry = monitor.get_geometry()
                origin = (cursor[0] - geometry.x, cursor[1] - geometry.y)
            else:
                print(
                    "shell: radial launcher: pointer did not match a GDK monitor; "
                    "opening centered on the focused monitor",
                    flush=True,
                )
        elif at_cursor:
            print(
                "shell: radial launcher: pointer position unavailable; "
                "opening at the focused monitor center",
                flush=True,
            )

        if monitor is None:
            focused = next(
                (item for item in query_hyprland_monitors() if item.focused),
                None,
            )
            if focused is not None:
                monitor = display.get_monitor_at_point(
                    focused.x + focused.width // 2,
                    focused.y + focused.height // 2,
                )
            if monitor is None:
                print(
                    "shell: radial launcher: focused monitor unavailable; "
                    "falling back to the GDK primary monitor",
                    flush=True,
                )
            if monitor is None:
                monitor = _gdk_monitor()

        if monitor is None:
            print("shell: radial launcher: no monitor is available", flush=True)
            return
        self.applications_controller.toggle_radial_launcher(monitor, origin=origin)

    def toggle_ai_prompt(self) -> None:
        self.ai_prompt_controller.toggle()

    def _close_overlays_for_ai_prompt(self) -> None:
        self.pickers_controller.close_pickers()
        self.steam_controller.close_panel()
        self.applications_controller.close_control_center()
        self.applications_controller.close_launcher()

    def new_quick_note(self) -> None:
        self._close_overlays_for_steam()
        self.steam_controller.close_panel()
        monitor = _gdk_monitor()
        if monitor is not None:
            rect = monitor.get_geometry()
            x = rect.x + max(0, (rect.width - 340) // 2)
            y = rect.y + max(55, (rect.height - 380) // 2)
        else:
            x, y = 100, 100
        self.qt_center.notes.new_quick_note(x, y)

    def toggle_notes(self) -> None:
        if self.qt_center.current_view == "notes" and self.qt_center.is_visible:
            self.qt_center.hide()
            return
        self._close_overlays_for_steam()
        self.steam_controller.close_panel()
        self.qt_center.show(view="notes")

    def toggle_steam_games(self) -> None:
        self.steam_controller.toggle()

    def _notify_steam(self, summary: str, body: str) -> None:
        self.notification_service.post(
            app_name="Jugoo",
            summary=summary,
            body=body,
            app_icon="com.jugoo.Shell",
        )

    def _notify_power(self, summary: str, body: str) -> None:
        self.notification_service.post(
            app_name="Jugoo", summary=summary, body=body, app_icon="preferences-system-power")

    def _notify_update(self, summary: str, body: str) -> None:
        self.notification_service.post(
            app_name="Jugoo", summary=summary, body=body, app_icon="system-software-update")

    def _focus_process(self, pid: int) -> None:
        snapshot = self.hyprland.snapshot
        for workspace in snapshot.workspaces if snapshot else ():
            for window in workspace.windows:
                if window.pid == pid:
                    self.event_bus.emit("window_focus_requested", window.address)
                    return

    def _close_overlays_for_steam(self) -> None:
        self.ai_prompt_controller.close()
        self.pickers_controller.close_pickers()
        self.applications_controller.close_control_center()
        self.applications_controller.close_launcher()
        self.control_center_controller.close_popup()

    def toggle_clipboard_picker(self) -> None:
        self.ai_prompt_controller.close()
        self.steam_controller.close_panel()
        self.applications_controller.close_control_center()
        self.applications_controller.close_launcher()
        self.qt_center.toggle(view="clipboard")

    def toggle_emoji_picker(self) -> None:
        self.ai_prompt_controller.close()
        self.steam_controller.close_panel()
        self.applications_controller.close_control_center()
        self.applications_controller.close_launcher()
        self.qt_center.toggle(view="emoji")

    def _hide_qt_center(self) -> None:
        qt = getattr(self, "qt_center", None)
        if qt is not None:
            qt.hide()

    def toggle_media_popup(self) -> None:
        self.media_controller.toggle_popup()

    def toggle_settings(self) -> None:
        # Before closing the rest, which would hide it and make this open it again.
        if self.qt_center.showing("settings"):
            self.qt_center.hide()
            return
        self.ai_prompt_controller.close()
        self.pickers_controller.close_pickers()
        self.steam_controller.close_panel()
        self.applications_controller.close_launcher()
        self.qt_center.toggle(view="settings", category="general")

    def _qt_theme_colors(self) -> dict[str, str]:
        from dataclasses import fields

        from .ui.theme import active_theme

        current = active_theme()
        if current is None:
            return {}
        return {field.name: getattr(current.colors, field.name) for field in fields(current.colors)}

    def open_tasks_panel(self) -> None:
        self.tasks_service.request_panel()

    def reload_theme(self) -> None:
        self.theme_manager.reload_current()

    def apply_sddm_theme(self) -> None:
        """Runs off the GTK thread (Polkit must not freeze the shell)."""
        self.qt_center.sddm.run("apply")

    def restore_sddm_theme(self) -> None:
        self.qt_center.sddm.run("restore")

    def _theme_choices(self) -> tuple[tuple[str, str], ...]:
        return tuple((entry.key, entry.theme.name) for entry in self.theme_manager.catalog() if entry.theme)

    def _font_choices(self) -> tuple[tuple[str, str], ...]:
        from .ui.fonts import ui_font_choices

        return ui_font_choices()

    def _ensure_task_watcher(self) -> bool:
        from . import config as shell_config

        if shell_config.TASK_WATCHER_ENABLED:
            ensure_task_watcher_service()
        else:
            stop_task_watcher_service()
        return False

    def _sync_audio_visualizer(self) -> None:
        # Turned off, it stops by itself unless the dancing cat needs levels.
        self.audio_visualizer.start()

    def _sync_descargas(self, *_args) -> None:
        from . import config as shell_config

        if shell_config.DOWNLOAD_RING_ENABLED:
            self.descargas_service.start()
        else:
            self.descargas_service.close()

    def _sync_keyboard_cat(self) -> None:
        from . import config as shell_config

        enabled = bool(shell_config.KEYBOARD_CAT_ENABLED)
        cat = self.keyboard_cat
        cat.set_style(shell_config.KEYBOARD_CAT_STYLE)
        cat.configure_rotation(
            shell_config.KEYBOARD_CAT_ROTATION if enabled else "off",
            shell_config.KEYBOARD_CAT_ROTATION_MINUTES,
            shell_config.KEYBOARD_CAT_ROTATION_PRESSES,
        )
        cat.activar(enabled)
        if enabled:
            self.keyboard_activity.start()
        else:
            self.keyboard_activity.close()

    def _configure_layer_shell(self) -> None:
        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_namespace(self, APP_ID)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.TOP)
        for edge in (
            GtkLayerShell.Edge.TOP,
            GtkLayerShell.Edge.LEFT,
            GtkLayerShell.Edge.RIGHT,
        ):
            GtkLayerShell.set_anchor(self, edge, True)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, TOP_MARGIN)
        GtkLayerShell.auto_exclusive_zone_enable(self)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.NONE)

    def _apply_color_monitor(self, _manager: object, _definition: object, value: object) -> None:
        self.color_service.set_monitor(str(value or ""))

    def _apply_color_manual(self, _manager: object, _definition: object, value: object) -> None:
        self.color_service.set_manual_colors(parse_manual_colors(str(value or "")))

    def _apply_lid_action(self, manager: object, _definition: object, value: object) -> None:
        """Write the lid action to logind (pkexec); revert the setting if it fails."""
        from .servicios.energia import lid

        if self._lid_reverting:
            return
        # Settings re-run live hooks at every start: only a real change may
        # ask for root (pkexec) and notify. Same as logind → nothing to do.
        if str(value) == lid.current_action():
            self._lid_applied = str(value)
            return
        SETTING_KEY, LidActionService = lid.SETTING_KEY, lid.LidActionService
        previous = self._lid_applied

        def on_done(result) -> bool:
            self.notification_service.post(
                app_name="Jugoo",
                app_icon="preferences-system-power",
                summary="Tapa del portátil" if result.ok else "No se cambió la acción de la tapa",
                body=result.message,
            )
            if result.ok:
                self._lid_applied = str(value)
            else:
                self._lid_reverting = True
                try:
                    self.settings_manager.set(SETTING_KEY, previous)
                finally:
                    self._lid_reverting = False
            return False

        LidActionService().apply_async(str(value), lambda result: GLib.idle_add(on_done, result))

    def _apply_color_mode(self, _manager: object, _definition: object, value: object) -> None:
        self.color_service.set_mode(color_mode(value))

    def _apply_color_chroma(self, _manager: object, _definition: object, value: object) -> None:
        self.color_service.set_chroma(int(value))

    def _apply_color_interval(self, _manager: object, _definition: object, value: object) -> None:
        try:
            seconds = int(value)
        except (TypeError, ValueError):
            seconds = 2
        self.color_service.set_sample_interval(seconds)

    def _on_bar_allocated(self, _widget: Gtk.Widget, allocation: Gdk.Rectangle) -> None:
        self.color_service.set_bar_inset(int(allocation.height))

    def stop_watcher_processes(self) -> None:
        """Stop the children that would outlive this process (relaunch, SIGTERM).

        ``pactl subscribe``, ``wl-paste --watch`` and ``pw-cat`` survive it as
        orphans. This is not the whole ``_on_destroy`` on purpose: that also
        turns night mode off, and the screen would flash on every relaunch.
        """
        for service in (self.audio_visualizer, self.audio_service, self.clipboard_service):
            try:
                service.close()
            except Exception as error:
                print(f"shell: {type(service).__name__} did not close: {error}")

    def _on_destroy(self, *_args) -> None:
        # No service may enqueue UI work once destruction starts.
        # Color closes first: it still needs the theme manager's restore path
        # only while alive, and it must drop THEME_CHANGED before the theme goes.
        self.qt_bar.close()
        detach_color_service(self.color_service)
        self.theme_manager.close()
        self.settings_manager.close()
        self.event_bus.close()
        self.brightness_watcher.close()
        self.volume_osd_controller.close()
        self.ai_prompt_controller.close()
        self.bar_retract_controller.close()
        self.audio_service.close()
        self.network_service.close()
        self.power_auto.close()
        self.battery_alerts.close()
        self.bluetooth_service.close()
        self.descargas_service.close()
        self.clima_service.close()
        self.keyboard_cat.cerrar()
        self.media_service.close()
        self.audio_visualizer.close()
        self.notification_service.close()
        self._startup_briefing.close()
        self.task_watcher_bridge.close()
        self.tasks_service.close()
        self.settings_controller.close()
        self.qt_center.close()
        self.pickers_controller.close()
        self.steam_controller.close()
        self.applications_controller.close()
        self.clipboard_service.close()
        self.applications.close()
        self.steam_launcher.close()
        self.steam_games.close()
        self.keyboard_activity.close()
        self.hyprland.close()


class ShellGtkApplication(Gtk.Application):
    """Owns the GTK main loop and keeps ShellApplication alive for GApplication."""

    def __init__(self) -> None:
        super().__init__(
            application_id=APPLICATION_ID,
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        self._shell_window: ShellApplication | None = None

    def do_startup(self) -> None:
        Gtk.Application.do_startup(self)
        GLib.unix_signal_add(GLib.PRIORITY_HIGH, signal.SIGTERM, self._on_sigterm)
        from .actions import ACTIONS

        for action in ACTIONS:
            gio_action = Gio.SimpleAction.new(action.name, None)
            gio_action.connect("activate", self._on_named_action, action.name)
            self.add_action(gio_action)
            # Legacy action ids used by older callers (task watcher, scripts).
            for flag in action.legacy_flags:
                legacy_name = flag.lstrip("-")
                if legacy_name == action.name:
                    continue
                legacy = Gio.SimpleAction.new(legacy_name, None)
                legacy.connect("activate", self._on_named_action, action.name)
                self.add_action(legacy)

    def _on_sigterm(self) -> bool:
        """Leave no orphans, then die from the signal as if it was not handled."""
        if self._shell_window is not None:
            self._shell_window.stop_watcher_processes()
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        os.kill(os.getpid(), signal.SIGTERM)
        return False

    def do_activate(self) -> None:
        if self._shell_window is None:
            self._shell_window = ShellApplication(self)

    def do_command_line(self, command_line: Gio.ApplicationCommandLine) -> int:
        from .actions import (
            UNSUPPORTED,
            dispatch_invocation,
            format_actions_help,
            resolve_action_calls,
        )

        arguments = [str(item) for item in command_line.get_arguments()[1:]]
        if "--list-actions" in arguments or (
            arguments[:1] == ["action"]
            and (len(arguments) == 1 or arguments[1:2] == ["list"])
        ):
            print(format_actions_help())
            return 0

        calls = resolve_action_calls(arguments)
        if not calls:
            self.activate()
            return 0

        self.activate()
        shell = self._shell_window
        if shell is None:
            print("jugoo: shell window is not ready", file=sys.stderr)
            return 1

        status = 0
        for call in calls:
            if call.name in UNSUPPORTED:
                print(f"jugoo: {UNSUPPORTED[call.name]}", file=sys.stderr)
                status = 2
                continue
            error = dispatch_invocation(call, shell)
            if error:
                print(f"jugoo: {error}", file=sys.stderr)
                status = 2
        return status

    def _on_named_action(self, _action: Gio.SimpleAction, _param, name: str) -> None:
        from .actions import UNSUPPORTED, dispatch_action

        self.activate()
        shell = self._shell_window
        if shell is None:
            return
        if name in UNSUPPORTED:
            print(f"jugoo: {UNSUPPORTED[name]}", file=sys.stderr)
            return
        error = dispatch_action(name, shell)
        if error:
            print(f"jugoo: {error}", file=sys.stderr)


def main() -> None:
    if "--install" in sys.argv[1:]:
        from .desktop_install import install_identity

        raise SystemExit(install_identity())
    if "--uninstall" in sys.argv[1:]:
        from .desktop_install import uninstall_identity

        raise SystemExit(uninstall_identity())
    if "--task-watcher" in sys.argv[1:]:
        from .servicios.tareas.vigilancia import run_task_watcher

        raise SystemExit(run_task_watcher())
    if "--list-actions" in sys.argv[1:] or (
        sys.argv[1:2] == ["action"]
        and (len(sys.argv) == 2 or sys.argv[2:3] == ["list"])
    ):
        # Allow listing without bringing up the full shell / claiming the bus.
        from .actions import format_actions_help

        print(format_actions_help())
        raise SystemExit(0)

    # SDDM Polkit must run in this process (not forwarded to the GTK primary),
    # otherwise the shell freezes and the CLI hangs waiting for it.
    # Compare argv[2] as a str — sys.argv[2:3] is a list and never equals a tuple.
    if len(sys.argv) >= 3 and sys.argv[1] == "action" and sys.argv[2] in {
        "sddm-apply",
        "sddm-restore",
    }:
        from .servicios.sddm.cli import run_sddm_cli

        raise SystemExit(run_sddm_cli(sys.argv[2]))

    collect_inherited_children()
    init_window_identity()
    app = ShellGtkApplication()
    raise SystemExit(app.run(sys.argv))
