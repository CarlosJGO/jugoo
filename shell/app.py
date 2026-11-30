#!/usr/bin/env python3
"""Process entry point that wires shell services to visual modules."""

from __future__ import annotations

import sys
import threading
import time
from os import environ
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Gio", "2.0")
gi.require_version("GtkLayerShell", "0.1")

from gi.repository import Gdk, Gio, GLib, Gtk, GtkLayerShell

from .actions import dispatch_action
from .config import (
    ACTIVE_THEME,
    HYPRLAND_THEME_EXPORT_PATH,
    PERSISTENT_WORKSPACES,
    TOP_MARGIN,
)
from .controllers.applications import ApplicationsController
from .controllers.ai_prompt import AiPromptController
from .controllers.voice_listen import VoiceListenController
from .controllers.bar_retract import BarRetractController
from .controllers.control_center import ControlCenterController
from .controllers.pickers import PickersController
from .controllers.media import MediaController
from .controllers.phone import PhonePairController
from .controllers.settings import SettingsController
from .controllers.volume_osd import VolumeOsdController
from .controllers.workspace_interaction import WorkspaceInteractionController
from .eventbus import EventBus
from .identity import project_root
from .layout import ShellLayout
from .runtime_paths import settings_path
from .servicios.aplicaciones.applications import ApplicationsService
from .servicios.portapapeles.servicio import ClipboardService
from .servicios.audio.audio import AudioService
from .servicios.audio.audio_visualizer import AudioVisualizerService
from .servicios.escritorio.hyprland import (
    ACTIVE_WINDOW_CHANGED,
    HyprlandService,
    WINDOW_FOCUS_REQUESTED,
    WORKSPACE_CHANGED,
)
from .servicios.escritorio.desktop_icons import DesktopIconsService
from .servicios.movil.kdeconnect import PhoneService
from .servicios.movil.remoto.bridge import RemoteDesktopBridge
from .servicios.movil.remoto.servidor import RemoteControlService
from .servicios.multimedia.media import MediaService
from .servicios.bluetooth.service import BluetoothService
from .servicios.red.network import NetworkService
from .servicios.notificaciones.notifications import (
    NOTIFICATION_RECEIVED,
    NOTIFICATIONS_CHANGED,
    NotificationService,
)
from .servicios.energia.power import PowerService
from .servicios.energia.battery import BatteryService
from .servicios.sistema.system import SystemStatsService
from .servicios.bandeja.tray import SystemTrayService
from .servicios.tareas.briefing import StartupTaskBriefing
from .servicios.tareas.presencia import TaskWatcherBridge
from .servicios.tareas.tasks import TasksService
from .servicios.tareas.vigilancia.sesion import ensure_task_watcher_service
from .servicios.teclado.actividad import KeyboardActivityService
from .settings.manager import SettingsManager
from .widgets.barra.active_window import ActiveWindowWidget
from .widgets.barra.clock import ClockWidget
from .widgets.barra.bluetooth import BluetoothWidget
from .widgets.barra.ethernet import EthernetWidget
from .widgets.barra.battery import BatteryWidget
from .widgets.barra.keyboard_cat import KeyboardCatWidget
from .widgets.barra.notifications import NotificationsWidget
from .widgets.barra.phone import PhoneWidget
from .widgets.barra.pinned_apps import PinnedAppsWidget
from .widgets.barra.power import PowerWidget
from .widgets.barra.settings import SettingsWidget
from .widgets.barra.stats import StatsWidget
from .widgets.barra.tasks import TasksWidget
from .widgets.barra.tray import SystemTrayWidget
from .widgets.barra.volume import VolumeWidget
from .widgets.barra.workspace import WorkspaceWidget
from .widgets.escritorio.layer import DesktopIconsLayer
from .ui.starfield import StarfieldBackground
from .ui.theme import ThemeManager
from .window_identity import APPLICATION_ID, TITLE_BAR, configure_toplevel, init_window_identity

APP_ID = "shell"
_STARTUP_STARTED_AT = time.perf_counter()
_STARTUP_LOG_PATH = Path(
    environ.get("XDG_STATE_HOME", str(Path.home() / ".local" / "state"))
) / "jugoo" / "startup.log"


def _startup_log(event: str) -> None:
    elapsed_ms = (time.perf_counter() - _STARTUP_STARTED_AT) * 1000
    message = f"Jugoo startup: {event} at {elapsed_ms:.1f} ms"
    print(message, flush=True)
    try:
        _STARTUP_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with _STARTUP_LOG_PATH.open("a", encoding="utf-8") as log:
            log.write(message + "\n")
    except OSError as error:
        print(f"Jugoo startup: could not write log: {error}", flush=True)


def _hypr_focused_monitor_geometry() -> tuple[int, int, int, int] | None:
    """Return x,y,w,h of the Hyprland-focused monitor, if hyprctl is available."""
    import json
    import subprocess

    try:
        raw = subprocess.check_output(
            ["hyprctl", "-j", "monitors"],
            text=True,
            timeout=2,
            stderr=subprocess.DEVNULL,
        )
        for item in json.loads(raw):
            if item.get("focused"):
                return (
                    int(item["x"]),
                    int(item["y"]),
                    int(item["width"]),
                    int(item["height"]),
                )
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, json.JSONDecodeError):
        return None
    return None


def _gdk_monitor() -> Gdk.Monitor | None:
    """Prefer the focused / external output; GDK often leaves primary unset on wlroots."""
    display = Gdk.Display.get_default()
    if display is None:
        return None
    count = display.get_n_monitors()
    if count <= 0:
        return None

    focused = _hypr_focused_monitor_geometry()
    if focused is not None:
        fx, fy, fw, fh = focused
        for index in range(count):
            candidate = display.get_monitor(index)
            geometry = candidate.get_geometry()
            if (
                geometry.x == fx
                and geometry.y == fy
                and geometry.width == fw
                and geometry.height == fh
            ):
                return candidate

    # Prefer anything that does not look like the laptop panel.
    for index in range(count):
        candidate = display.get_monitor(index)
        connector = ""
        if hasattr(candidate, "get_connector"):
            connector = candidate.get_connector() or ""
        label = f"{connector} {candidate.get_model() or ''}".lower()
        if any(token in label for token in ("edp", "lvds", "internal")):
            continue
        return candidate

    monitor = display.get_primary_monitor()
    if monitor is None:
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
            corner_setter=self.theme_manager.set_corner_style,
        )
        self.hyprland = HyprlandService(self.event_bus, PERSISTENT_WORKSPACES)
        self.applications = ApplicationsService(self.event_bus)
        self.desktop_icons = DesktopIconsService(
            self.event_bus,
            launch_application=self.applications.launch,
            dispatch_action=lambda name: dispatch_action(name, self),
        )
        self.settings_manager.set_desktop_icons_service(self.desktop_icons)
        self.clipboard_service = ClipboardService(self.event_bus)
        self.audio_service = AudioService(self.event_bus)
        self.system_stats = SystemStatsService()
        self.power_service = PowerService()
        self.battery_service = BatteryService(self.event_bus)
        self.tray_service = SystemTrayService()
        self.notification_service = NotificationService(self.event_bus)
        self.tasks_service = TasksService(self.event_bus)
        self.task_watcher_bridge = TaskWatcherBridge(self.event_bus)
        self._startup_briefing = StartupTaskBriefing(
            tasks_service=self.tasks_service,
            notifications=self.notification_service,
        )
        self.network_service = NetworkService(self.event_bus)
        self.bluetooth_service = BluetoothService(self.event_bus)
        self.phone_service = PhoneService(self.event_bus)
        self.notification_service.set_phone_reply(
            lambda snapshot, message: self.phone_service.send_notification_reply(
                app_name=snapshot.app_name,
                title=snapshot.summary,
                body=snapshot.body,
                message=message,
            )
        )
        self.remote_service = RemoteControlService(self.event_bus)
        self.media_service = MediaService(self.event_bus)
        self.keyboard_activity = KeyboardActivityService(self.event_bus)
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

        self.pinned_apps_widget = PinnedAppsWidget(self.event_bus, self)
        self.layout.left.add(self.pinned_apps_widget)
        self.keyboard_cat_widget = KeyboardCatWidget(self.event_bus, self._bar_host)
        self.layout.left.add(self.keyboard_cat_widget)

        self.ethernet_widget = EthernetWidget(self.event_bus, self.network_service)
        self.bluetooth_widget = BluetoothWidget(self.event_bus, self.bluetooth_service)
        self.battery_widget = BatteryWidget(self.event_bus, self.battery_service)
        self.volume_widget = VolumeWidget(self.event_bus, self.audio_service)
        self.tray_widget = SystemTrayWidget(self.tray_service)
        self.layout.right.add(self.tray_widget)
        self.notifications_widget = NotificationsWidget(
            self.event_bus,
            self.notification_service,
            self,
        )
        self.layout.right.add(self.notifications_widget)
        self.phone_widget = PhoneWidget(self.event_bus, self.phone_service)
        self.layout.right.add(self.phone_widget)
        self.layout.right.add(self.ethernet_widget)
        self.layout.right.add(self.bluetooth_widget)
        self.layout.right.add(self.volume_widget)
        self.layout.right.add(self.battery_widget)
        self.stats_widget = StatsWidget(self.system_stats, self, self.event_bus)
        self.layout.right.add(self.stats_widget)
        self.tasks_widget = TasksWidget(self.event_bus, self.tasks_service, self)
        self.layout.right.add(self.tasks_widget)
        self.clock_widget = ClockWidget(self.event_bus, self.tasks_service)
        self.layout.right.add(self.clock_widget)
        self.settings_widget = SettingsWidget(self.toggle_settings)
        self.layout.right.add(self.settings_widget)
        self.power_widget = PowerWidget(self.power_service, self, self.event_bus)
        self.layout.right.add(self.power_widget)
        self.control_center_controller = ControlCenterController(
            self.event_bus,
            self.network_service,
            self.ethernet_widget,
            self.power_widget,
            self,
            bluetooth_service=self.bluetooth_service,
            bluetooth_widget=self.bluetooth_widget,
            phone_service=self.phone_service,
            phone_widget=self.phone_widget,
            remote_service=self.remote_service,
        )
        self.phone_pair_controller = PhonePairController(
            self.event_bus,
            self.phone_service,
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
        )
        self.ai_prompt_controller = AiPromptController(
            self,
            self.notification_service,
            close_other_overlays=self._close_overlays_for_ai_prompt,
        )
        self.remote_service.bind_bridge(
            RemoteDesktopBridge(
                get_hyprland_snapshot=lambda: self.hyprland.snapshot,
                focus_window=lambda address: self.event_bus.emit(
                    WINDOW_FOCUS_REQUESTED, address
                ),
                list_notifications=lambda: tuple(
                    item
                    for item in self.notification_service.history_snapshots
                    if not item.dismissed
                )[:30],
                dismiss_notification=self.notification_service.dismiss,
                reply_notification=self.notification_service.reply,
                ask_jugoo=self.ai_prompt_controller.ask,
                list_launchables=self._remote_launchables,
                launch_app=self._remote_launch_app,
                run_action=self._remote_run_action,
                get_stats=self._remote_machine_stats,
            )
        )
        self.event_bus.subscribe(
            WORKSPACE_CHANGED,
            lambda _payload: self.remote_service.push_desktop_sync(),
            on_main=False,
        )
        self.event_bus.subscribe(
            ACTIVE_WINDOW_CHANGED,
            lambda _payload: self.remote_service.push_desktop_sync(),
            on_main=False,
        )
        self.event_bus.subscribe(
            NOTIFICATIONS_CHANGED,
            lambda _payload: self.remote_service.push_desktop_sync(),
            on_main=False,
        )
        self.event_bus.subscribe(
            NOTIFICATION_RECEIVED,
            self.remote_service.push_notification,
            on_main=False,
        )
        self.voice_listen_controller = VoiceListenController(
            self,
            self.notification_service,
            launch_application=self.applications.launch,
            event_bus=self.event_bus,
            close_other_overlays=self._close_overlays_for_voice_listen,
        )
        self.settings_controller = SettingsController(
            open_settings=self.applications_controller.open_settings,
            close_center=self.applications_controller.close_control_center,
        )
        self.settings_manager.set_volume_osd_delay_hook(
            self.volume_osd_controller.set_hide_delay_ms
        )
        # Settings and desktop icon persistence are loaded after the first frame.
        # Hooks are already connected, so persisted values still apply completely.

        self.desktop_icons_layer = DesktopIconsLayer(
            application,
            self.event_bus,
            self.desktop_icons,
        )
        self.settings_manager.set_desktop_icons_enabled_hook(
            self.desktop_icons_layer.set_enabled
        )
        self.connect("destroy", self._on_destroy)
        self._startup_phase = 0
        self._startup_queue = (
            ("P1-core", (self._start_settings_and_icons, self.applications.start,
                          self.hyprland.start, self.clipboard_service.start,
                          self.audio_service.start, self.battery_service.start,
                          self.volume_osd_controller.start, self.bar_retract_controller.start,
                          self.keyboard_activity.start)),
            ("P2-services", (self.network_service.start, self.bluetooth_service.start, self.notification_service.start,
                              self.media_service.start, self.phone_service.start,
                              self.remote_service.start, self.audio_visualizer.start,
                              self.tasks_service.start, self.task_watcher_bridge.start)),
            ("P3-background", (self._ensure_task_watcher, self._warm_launcher)),
        )
        self.connect("realize", self._on_startup_realize)
        self.connect("draw", self._on_startup_draw)
        self.show_all()
        _startup_log("P0 window shown")
        GLib.idle_add(self._start_next_phase_item)
        GLib.timeout_add(700, self._startup_briefing.schedule)
        GLib.timeout_add(120, self.pickers_controller.warm)

    def _on_startup_realize(self, *_args) -> None:
        _startup_log("window realized")

    def _on_startup_draw(self, *_args) -> None:
        if getattr(self, "_first_draw_logged", False):
            return
        self._first_draw_logged = True
        _startup_log("TTI candidate: first GTK draw")

    def _start_settings_and_icons(self) -> None:
        # Settings hooks must be live before applying persisted values.
        self.settings_manager.start()
        self.desktop_icons.start()
        enabled = bool(self.settings_manager.get("escritorio.icons_enabled"))
        self.desktop_icons_layer.set_enabled(enabled)
        if enabled:
            self.desktop_icons_layer.show_all()

    def _warm_launcher(self) -> bool:
        self.applications_controller.warm()
        return False

    def _start_next_phase_item(self) -> bool:
        if not getattr(self, "_startup_queue", None):
            return False
        phases = self._startup_queue
        while self._startup_phase < len(phases):
            phase, callbacks = phases[self._startup_phase]
            index = getattr(self, "_startup_item", 0)
            if index == 0:
                _startup_log(f"{phase} started")
            if index < len(callbacks):
                callback = callbacks[index]
                self._startup_item = index + 1
                try:
                    callback()
                except Exception as error:  # noqa: BLE001
                    print(f"Jugoo startup: {phase} task failed: {error}", flush=True)
                return True
            _startup_log(f"{phase} complete")
            self._startup_phase += 1
            self._startup_item = 0
        return False

    # Public API for keybindings or external triggers
    def toggle_workspace_panel(self, workspace_id: int) -> None:
        self.workspace_controller.toggle_workspace_panel(workspace_id)

    def close_workspace_panel(self) -> None:
        self.workspace_controller.close_workspace_panel()

    def close_control_center(self) -> None:
        self.control_center_controller.close_popup()

    def toggle_control_center(self) -> None:
        self.control_center_controller.toggle_full_control_center()

    def toggle_notifications(self) -> None:
        self.notifications_widget.toggle_popup()

    def toggle_session(self) -> None:
        self.power_widget.toggle_menu()

    def lock_session(self) -> None:
        self.power_service.lock()

    def suspend_session(self) -> None:
        # Suspend waits for hyprlock; keep the GTK loop responsive.
        threading.Thread(
            target=self.power_service.suspend,
            daemon=True,
            name="jugoo-suspend",
        ).start()

    def shutdown_session(self) -> None:
        threading.Thread(
            target=self.power_service.shutdown,
            daemon=True,
            name="jugoo-shutdown",
        ).start()

    def reboot_session(self) -> None:
        threading.Thread(
            target=self.power_service.reboot,
            daemon=True,
            name="jugoo-reboot",
        ).start()

    def toggle_phone_panel(self) -> None:
        self.control_center_controller.toggle_phone_panel()

    def toggle_remote_control(self) -> None:
        self.remote_service.set_enabled(not self.remote_service.snapshot.enabled)

    def _remote_machine_stats(self) -> tuple[float | None, float | None]:
        stats = self.system_stats.read()
        return stats.cpu.usage_percent, stats.memory.usage_percent

    def _remote_launchables(self):
        from .actions import remote_launchable_actions
        from .servicios.atajos.user_apps import load_user_app_shortcuts
        from .servicios.movil.remoto.bridge import launchables_payload

        return launchables_payload(
            apps_snapshot=self.applications.snapshot,
            shortcuts=load_user_app_shortcuts(),
            actions=remote_launchable_actions(),
        )

    def _remote_launch_app(self, app_id: str) -> bool:
        try:
            self.applications.launch(app_id)
            return True
        except Exception as error:  # noqa: BLE001
            print(f"shell: remote launch failed: {error}", flush=True)
            return False

    def _remote_run_action(self, name: str) -> bool:
        error = dispatch_action(name, self)
        return error is None

    def toggle_launcher(self) -> None:
        self.ai_prompt_controller.close()
        self.voice_listen_controller.close()
        self.pickers_controller.close_pickers()
        self.applications_controller.toggle_launcher()

    def toggle_app_wheel(self) -> None:
        self.ai_prompt_controller.close()
        self.voice_listen_controller.close()
        self.pickers_controller.close_pickers()
        self.applications_controller.toggle_app_wheel()

    def toggle_ai_prompt(self) -> None:
        self.voice_listen_controller.close()
        self.ai_prompt_controller.toggle()

    def toggle_voice_listen(self) -> None:
        self.ai_prompt_controller.close()
        self.voice_listen_controller.toggle()

    def _close_overlays_for_ai_prompt(self) -> None:
        self.voice_listen_controller.close()
        self.pickers_controller.close_pickers()
        self.applications_controller.close_control_center()
        self.applications_controller.close_launcher()

    def _close_overlays_for_voice_listen(self) -> None:
        self.ai_prompt_controller.close()
        self.pickers_controller.close_pickers()
        self.applications_controller.close_control_center()
        self.applications_controller.close_launcher()

    def toggle_clipboard_picker(self) -> None:
        self.ai_prompt_controller.close()
        self.voice_listen_controller.close()
        self.applications_controller.close_control_center()
        self.pickers_controller.toggle_clipboard()

    def toggle_emoji_picker(self) -> None:
        self.ai_prompt_controller.close()
        self.voice_listen_controller.close()
        self.applications_controller.close_control_center()
        self.pickers_controller.toggle_emoji()

    def toggle_media_popup(self) -> None:
        self.media_controller.toggle_popup()

    def toggle_settings(self) -> None:
        self.ai_prompt_controller.close()
        self.voice_listen_controller.close()
        self.pickers_controller.close_pickers()
        self.settings_controller.toggle()

    def open_tasks_panel(self) -> None:
        self.tasks_service.request_panel()

    def reload_theme(self) -> None:
        self.theme_manager.reload_current()

    def apply_sddm_theme(self) -> None:
        """Kick off SDDM apply off the GTK thread (Polkit must not freeze the shell)."""
        from gi.repository import GLib

        from .servicios.sddm import SddmService

        service = SddmService()

        def on_done(result) -> bool:
            print(f"Jugoo SDDM apply: {result.message}", flush=True)
            return False

        started = service.apply_async(
            service.settings_snapshot(self.settings_manager.get),
            lambda result: GLib.idle_add(on_done, result),
        )
        if started:
            print("Jugoo SDDM: aplicando en segundo plano…", flush=True)
        else:
            print("Jugoo SDDM: operación ya en curso", flush=True)

    def restore_sddm_theme(self) -> None:
        from gi.repository import GLib

        from .servicios.sddm import SddmService

        def on_done(result) -> bool:
            if result.ok:
                self.settings_manager.set("sddm.enabled", False)
            print(f"Jugoo SDDM restore: {result.message}", flush=True)
            return False

        started = SddmService().restore_async(
            lambda result: GLib.idle_add(on_done, result),
        )
        if started:
            print("Jugoo SDDM: restaurando en segundo plano…", flush=True)
        else:
            print("Jugoo SDDM: operación ya en curso", flush=True)

    def _theme_choices(self) -> tuple[tuple[str, str], ...]:
        return tuple(
            (name, name.replace("-", " ").replace("_", " ").title())
            for name in self.theme_manager.available_themes
        )

    def _font_choices(self) -> tuple[tuple[str, str], ...]:
        from .ui.fonts import ui_font_choices

        return ui_font_choices()

    def _ensure_task_watcher(self) -> bool:
        ensure_task_watcher_service()
        return False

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
        monitor = _gdk_monitor()
        if monitor is not None:
            GtkLayerShell.set_monitor(self, monitor)

    def _on_destroy(self, *_args) -> None:
        # No service may enqueue UI work once destruction starts.
        self.theme_manager.close()
        self.settings_manager.close()
        self.event_bus.close()
        self.volume_osd_controller.close()
        self.ai_prompt_controller.close()
        self.bar_retract_controller.close()
        self.audio_service.close()
        self.network_service.close()
        self.bluetooth_service.close()
        self.phone_pair_controller.close()
        self.phone_service.close()
        self.remote_service.close()
        self.battery_service.close()
        self.media_service.close()
        self.audio_visualizer.close()
        self.notification_service.close()
        self._startup_briefing.close()
        self.task_watcher_bridge.close()
        self.tasks_service.close()
        self.settings_controller.close()
        self.pickers_controller.close()
        self.applications_controller.close_launcher()
        self.clipboard_service.close()
        self.applications.close()
        self.desktop_icons.close()
        if getattr(self, "desktop_icons_layer", None) is not None:
            self.desktop_icons_layer.destroy()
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

    def do_activate(self) -> None:
        if self._shell_window is None:
            self._shell_window = ShellApplication(self)

    def do_command_line(self, command_line: Gio.ApplicationCommandLine) -> int:
        from .actions import (
            UNSUPPORTED,
            dispatch_action,
            format_actions_help,
            resolve_actions_from_argv,
        )

        arguments = [str(item) for item in command_line.get_arguments()[1:]]
        if "--list-actions" in arguments or (
            arguments[:1] == ["action"]
            and (len(arguments) == 1 or arguments[1:2] == ["list"])
        ):
            print(format_actions_help())
            return 0

        names = resolve_actions_from_argv(arguments)
        if not names:
            self.activate()
            return 0

        self.activate()
        shell = self._shell_window
        if shell is None:
            print("jugoo: shell window is not ready", file=sys.stderr)
            return 1

        status = 0
        for name in names:
            if name in UNSUPPORTED:
                print(f"jugoo: {UNSUPPORTED[name]}", file=sys.stderr)
                status = 2
                continue
            error = dispatch_action(name, shell)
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

    global _STARTUP_STARTED_AT
    _STARTUP_STARTED_AT = time.perf_counter()
    try:
        _STARTUP_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        _STARTUP_LOG_PATH.write_text("", encoding="utf-8")
    except OSError as error:
        print(f"Jugoo startup: could not initialize log: {error}", flush=True)
    _startup_log("process entry")
    init_window_identity()
    app = ShellGtkApplication()
    raise SystemExit(app.run(sys.argv))
