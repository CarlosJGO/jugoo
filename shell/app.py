#!/usr/bin/env python3
"""Process entry point that wires shell services to visual modules."""

from __future__ import annotations

import os
import signal
import sys
from collections import defaultdict
from pathlib import Path

import gi

gi.require_version("Gio", "2.0")

from gi.repository import Gio, GLib

from .config import (
    ACTIVE_THEME,
    HYPRLAND_THEME_EXPORT_PATH,
    PERSISTENT_WORKSPACES,
)
from .controllers.applications import ApplicationsController
from .controllers.ai_prompt import AiPromptController
from .controllers.bar_retract import BarRetractController
from .controllers.calendar import CalendarController
from .controllers.control_center import ControlCenterController
from .controllers.pickers import PickersController
from .controllers.media import MediaController
from .controllers.notifications import NotificationsController
from .controllers.pinned_apps import PinnedAppsController
from .controllers.power import PowerController
from .controllers.settings import SettingsController
from .controllers.stats import StatsController
from .controllers.steam import SteamController
from .controllers.tasks import TasksController
from .controllers.volume_osd import VolumeOsdController
from .controllers.workspace_interaction import WorkspaceInteractionController
from .desktop_install import remove_task_watcher_service
from .eventbus import EventBus
from .identity import APPLICATION_ID, project_root
from .runtime_relaunch import collect_inherited_children
from .runtime_paths import settings_path
from .servicios.aplicaciones.applications import APPLICATIONS_CHANGED, ApplicationsService
from .servicios.steam.launch import SteamGameLauncher
from .servicios.steam.service import SteamGamesService
from .servicios.portapapeles.servicio import ClipboardService
from .servicios.audio.audio import AUDIO_CHANGED, AudioService
from .servicios.audio.audio_visualizer import AudioVisualizerService
from .servicios.bluetooth.bluetooth import BluetoothService
from .servicios.clima import EVENTO as CLIMA_CHANGED, ServicioClima
from .servicios.teclado.gato import GatoTeclado
from .servicios.descargas import DescargasService
from .servicios.color.attach import attach_color_service, detach_color_service
from .servicios.sesion.aplicaciones_inicio import launch_startup_apps_once
from .servicios.sesion.sonido_inicio import play_login_sound_once
from .servicios.color.modes import color_mode, parse_manual_colors
from .servicios.escritorio.hyprland import (
    HYPRLAND_GONE,
    ACTIVE_WINDOW_CHANGED,
    WINDOW_CLOSED,
    WINDOW_FOCUS_REQUESTED,
    WINDOW_OPENED,
    WORKSPACE_CHANGED,
    HyprlandService,
)
from .servicios.multimedia.media import MEDIA_CHANGED, MEDIA_DISPLAY_MODE_CHANGED, MediaService
from .servicios.agenda.servicio import Agenda
from .servicios.busqueda.archivos import Archivos
from .servicios.hilo.lecciones import Lecciones
from .servicios.hilo.servicio import Hilo
from .servicios.libreta.servicio import Libreta
from .servicios.memoria.conocerte import Conocerte
from .servicios.memoria.servicio import Memoria
from .servicios.recordatorios.servicio import Recordatorios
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
from .servicios.busqueda.cuentas import Cuentas
from .servicios.charla.relevo import Relevo
from .servicios.charla.servicio import Charla
from .servicios.saludo.servicio import Saludo
from .servicios.sistema.mascota import EstadoMascota
from .servicios.tareas.briefing import StartupTaskBriefing
from .servicios.tareas.aidyc_service import AIDYC_SETTING_KEYS, AIDYC_TASKS_CHANGED, AidycTasksService
from .servicios.tareas.tasks import TASKS_CHANGED, TasksService
from .servicios.tareas.mascota import TareasMascota
from .servicios.teclado.actividad import KeyboardActivityService
from .servicios.teclado.permiso import AvisoPermiso
from .settings.manager import SettingsManager
from .ui.theme import ThemeManager
from .window_identity import (
    BarAnchor,
    hyprland_cursor_position,
    init_window_identity,
    query_hyprland_monitors,
)


class ShellApplication:
    """Wires services to controllers. It draws nothing: the bar and most windows are Qt."""

    def __init__(self) -> None:
        self.event_bus = EventBus(dispatch_on_main=True)
        root = project_root()
        self.theme_manager = ThemeManager(
            self.event_bus,
            themes_dir=root / "themes",
            active_name=ACTIVE_THEME,
            hypr_export_path=Path(HYPRLAND_THEME_EXPORT_PATH).expanduser(),
        )
        self.settings_manager = SettingsManager(
            self.event_bus,
            path=settings_path(),
            theme_setter=self.theme_manager.set_theme,
            theme_choices=self._theme_choices,
            font_choices=self._font_choices,
            animation_refresh=self.theme_manager.refresh_animation_gate,
        )
        self.hyprland = HyprlandService(self.event_bus, PERSISTENT_WORKSPACES)
        # The end of the session: a Jugoo left behind would answer for the next one.
        self.event_bus.subscribe(HYPRLAND_GONE, lambda _payload: os.kill(os.getpid(), signal.SIGTERM))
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
        self._startup_briefing = StartupTaskBriefing(
            tasks_service=self.tasks_service,
            notifications=self.notification_service,
        )
        self.network_service = NetworkService(self.event_bus)
        self.bluetooth_service = BluetoothService(self.event_bus)
        self.media_service = MediaService(self.event_bus)
        self.keyboard_activity = KeyboardActivityService(self.event_bus)
        self.aviso_teclado = AvisoPermiso(self.event_bus, self._notify_keyboard)
        self.descargas_service = DescargasService(self.event_bus)
        # Weather: a GLib minute check; HTTP only every 30 min, in a short thread.
        self.clima_service = ServicioClima(self.event_bus, self.settings_manager.get)
        self.audio_visualizer = AudioVisualizerService(
            self.event_bus,
            self.media_service,
            self.audio_service,
            self.theme_manager,
        )

        self.theme_manager.start()
        # The TOML stays loaded as the base. color.mode, from settings, decides
        # whether a palette replaces its colors. Off restores that theme once.
        self.color_service = attach_color_service(self.event_bus, self.theme_manager)
        # Where each block of the Qt bar is; the popups open below them.
        self.bar_anchors: defaultdict[str, BarAnchor] = defaultdict(BarAnchor)
        anchors = self.bar_anchors

        self.keyboard_cat = GatoTeclado(self.event_bus, self.hyprland.is_locked)

        self.notifications_controller = NotificationsController(
            self.event_bus,
            self.notification_service,
            anchors["sound"],
            self,
        )
        self.stats_controller = StatsController(self.system_stats, self)
        self.tasks_controller = TasksController(self.event_bus, self)
        self.calendar_controller = CalendarController(self)
        self.pinned_apps_controller = PinnedAppsController(self.applications, self)
        self.power_controller = PowerController(self.power_service, self)
        self.control_center_controller = ControlCenterController(anchors, self)

        self.workspace_controller = WorkspaceInteractionController(self.audio_service, self)

        self.media_controller = MediaController(self.media_service, self)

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
        self.recordatorios = Recordatorios(
            self.event_bus, self.notification_service,
            a_la_vista=self.notifications_controller.assistant.showing, bloqueada=self.hyprland.is_locked,
        )
        self.tareas_mascota = TareasMascota(
            self.event_bus, self.tasks_service, self.aidyc_tasks, self.notification_service,
            hablando=lambda: self.notifications_controller.assistant.speaking, bloqueada=self.hyprland.is_locked,
        )
        self.saludo = Saludo(
            self.notification_service, tareas=self.tareas_mascota.de_hoy, recordatorio=self.recordatorios.proximo,
            clima=self.clima_service, hablando=lambda: self.notifications_controller.assistant.speaking,
            bloqueada=self.hyprland.is_locked,
        )
        self.memoria = Memoria(
            self.event_bus, self.notification_service, recordar=self.recordatorios.pedir,
            hablando=lambda: self.notifications_controller.assistant.speaking, bloqueada=self.hyprland.is_locked,
        )
        self.libreta = Libreta(self.event_bus, self.notification_service)
        self.conocerte = Conocerte(self.event_bus, self.memoria, decir=lambda tema: self.charla.responder(tema))
        self.lecciones = Lecciones(self.event_bus, self.notification_service)
        self.charla = Charla(
            self.event_bus, self.notification_service, nivel=lambda: str(self.settings_manager.get("ia.charla")),
            hablando=lambda: self.notifications_controller.assistant.speaking, bloqueada=self.hyprland.is_locked,
            escritorio=lambda: self.hyprland.snapshot, clima=self.clima_service, saludar=self.saludo.saludar,
            # Un lector propio: el uso del procesador es la media desde su última lectura.
            equipo=SystemStatsService().read, red=lambda: self.network_service.snapshot, nombres=lambda: self.keyboard_cat.nombres,
            saberes=lambda ahora: {**self.libreta.temas(ahora), **self.conocerte.temas(ahora)},
        )
        self.estado_mascota = EstadoMascota(
            self.notification_service, leer=SystemStatsService().read, apps=self.charla.apps, red=lambda: self.network_service.snapshot,
            capturar=lambda zona: self.screenshot() if zona else self.screenshot_full(),
        )
        self.relevo = Relevo(
            self.keyboard_cat, decir=self.charla.responder,
            elegir=lambda nombre: self.settings_manager.set("barra.keyboard_cat_style", nombre),
        )
        self.archivos = Archivos(self.event_bus, self.notification_service, self.applications)
        self.hilo = Hilo(self.event_bus, self.notification_service, corregibles=(self.recordatorios, self.tareas_mascota))
        self.ai_prompt_controller = AiPromptController(
            self,
            self.notification_service,
            close_other_overlays=self._close_overlays_for_ai_prompt,
            reminders=self.recordatorios,
            files=self.archivos,
            tasks=self.tareas_mascota,
            greeting=self.saludo,
            assistant=self.notifications_controller.assistant,
            sums=Cuentas(self.notification_service),
            talk=self.charla,
            relay=self.relevo,
            names=lambda: self.keyboard_cat.nombres,
            thread=self.hilo,
            lessons=self.lecciones,
            know=self.conocerte,
            machine=self.estado_mascota,
            notebook=self.libreta,
            history=self.charla.historia,
            memory=self.memoria,
            agenda=Agenda(self.notification_service, recordatorios=self.recordatorios, tareas=self.tareas_mascota.de_dia,
                          memoria=self.memoria, clima=self.clima_service),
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
            on_power_action=self.power_controller.execute,
            clipboard=self.clipboard_service,
            on_clipboard_select=self.pickers_controller.select_clipboard_entry,
            on_clipboard_prepare=self.pickers_controller.prepare_clipboard_open,
            on_emoji_select=self.pickers_controller.select_emoji,
            on_emoji_prepare=self.pickers_controller.prepare_emoji_open,
            emoji_catalog=self.pickers_controller.emoji_catalog,
            emoji_recent=self.pickers_controller.emoji_recent,
            notifications=self.notification_service,
            toast_manager=self.notifications_controller.toast_manager,
            on_notification_activate=self.notifications_controller.open_app,
            on_notification_app_blocked=self.notifications_controller.toast_manager.clear_for_app,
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
        self.battery_alerts = AvisosBateria(
            self.notification_service.post, self.notification_service.dismiss, decir=self.charla.avisar)
        from .qt.host.tasks import QtTasksPanel
        self.qt_center.tasks = QtTasksPanel(
            self.qt_center, self.tasks_service, self.aidyc_tasks, self.settings_manager.get
        )
        for event in (TASKS_CHANGED, AIDYC_TASKS_CHANGED):
            self.event_bus.subscribe(event, self._on_tasks_panel_data_changed)
        from .qt.host.popups import (QtAskPopup, QtClockPopup, QtMediaPopup, QtMemoryPopup, QtPinnedPopup,
                                     QtWorkspacePopup)
        self.qt_center.ask = QtAskPopup(self.qt_center, self.ai_prompt_controller.ask,
                                        self.notifications_controller.assistant.question)
        self.qt_center.assistant = self.notifications_controller.assistant
        self.qt_center.memory = self.stats_controller.popup = QtMemoryPopup(self.qt_center)
        self.qt_center.clock = QtClockPopup(self.qt_center, self.tasks_service)
        self.event_bus.subscribe(TASKS_CHANGED, self.qt_center.clock.changed)
        self.qt_center.pinned = QtPinnedPopup(self.qt_center, self.event_bus, self.applications, self.hyprland)
        for event in (APPLICATIONS_CHANGED, WORKSPACE_CHANGED, WINDOW_OPENED, WINDOW_CLOSED, ACTIVE_WINDOW_CHANGED):
            self.event_bus.subscribe(event, self.qt_center.pinned.changed)
        self.qt_center.workspace = QtWorkspacePopup(self.qt_center, self.audio_service)
        self.event_bus.subscribe(AUDIO_CHANGED, self.qt_center.workspace.changed)
        self.qt_center.media = QtMediaPopup(self.qt_center, self.media_service)
        for event in (MEDIA_CHANGED, MEDIA_DISPLAY_MODE_CHANGED):
            self.event_bus.subscribe(event, self.qt_center.media.changed)
        from .qt.host.weather import QtWeatherPanel
        self.qt_center.weather = QtWeatherPanel(
            self.qt_center, self.clima_service,
            open_settings=lambda: self.qt_center.show(view="settings", category="barra"),
        )
        self.event_bus.subscribe(CLIMA_CHANGED, self.qt_center.weather.changed)
        from .qt.host.crono import QtCronoWindow
        self.qt_center.crono = QtCronoWindow(
            self.qt_center, self.notification_service.post, self.charla.avisar)
        from .qt.host.captura import QtCaptura
        self.qt_center.shot = QtCaptura(self.qt_center, self.notification_service.post)
        from .qt.host.selector import QtSelector
        self.qt_center.chooser = QtSelector(self.qt_center)
        from .qt.host.orbita import QtOrbita
        self.qt_center.orbit = QtOrbita(self.qt_center, self.event_bus, self.hyprland)
        from .qt.host.bar import QtBarHost
        self.qt_bar = QtBarHost(self, self.qt_center, next(iter(query_hyprland_monitors()), None))
        self.qt_center.bar = self.qt_bar
        self.tray_service.set_listener(self._on_tray_changed)
        self.tray_service.start()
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
        self.settings_manager.register_hook("ia.watcher_enabled", self.tareas_mascota.ajustar)
        self.settings_manager.register_hook("ia.charla", self.charla.ajustar)
        self.settings_manager.set_color_restore_hook(self.color_service.restore_base_theme)
        # Load persisted overrides after live hooks exist so first apply is complete.
        self.settings_manager.start()
        self.qt_center.start()
        self.qt_center.chooser.start()
        self.qt_bar.start()
        self._sync_keyboard_cat()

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
        self.recordatorios.start()
        self.archivos.start()
        self.memoria.start()
        self.libreta.start()
        self.conocerte.start()
        self.lecciones.start()
        self.hilo.start()
        self.aviso_teclado.start(self.keyboard_activity.status)
        self.tasks_service.start()
        self.tareas_mascota.start()
        self.charla.start()
        GLib.idle_add(remove_task_watcher_service)
        self.clima_service.start()
        # The local AI writes a summary; without it, the cat says hello by rules.
        briefing = bool(self.settings_manager.get("ia.startup_briefing") and self.settings_manager.get("ia.enabled"))
        if briefing:
            GLib.timeout_add(700, self._startup_briefing.schedule)
        self.saludo.start(bool(self.settings_manager.get("ia.saludo")) and not briefing)
        play_login_sound_once(
            bool(self.settings_manager.get("general.sonido_inicio_sesion")),
            self.settings_manager.get("multimedia.startup_sound_path"),
        )
        GLib.timeout_add(2500, self._launch_startup_apps)
        GLib.timeout_add(3000, self._sync_aidyc_tasks_at_startup)
        GLib.timeout_add(120, self.pickers_controller.warm)

    def _on_tray_changed(self, items: tuple) -> None:
        self.qt_bar.menu.sync(items)
        self.qt_bar.changed()

    def _sync_aidyc_tasks_at_startup(self) -> bool:
        self.aidyc_tasks.sync()
        return False

    def _on_aidyc_setting_changed(self, _manager, _definition, _value) -> None:
        self.aidyc_tasks.invalidate()
        GLib.idle_add(self._on_tasks_panel_data_changed)

    def _on_tasks_panel_data_changed(self, _payload=None) -> None:
        panel = getattr(self.qt_center, "tasks", None)
        if panel is not None:
            panel.changed()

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

    def close_control_center(self) -> None:
        self.control_center_controller.close_popup()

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
        self.notifications_controller.toggle_popup()

    def dismiss_popups_outside(self) -> None:
        """Hyprland mouse-release hook: close popups if the pointer is outside."""
        self.qt_center.dismiss_outside()
        self.qt_center.crono.dismiss_outside()
        self.qt_bar.menu.dismiss_outside()

    def toggle_session(self) -> None:
        self.control_center_controller.toggle_power_panel()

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

    def screenshot(self) -> None:
        self.qt_center.shot.region()

    def screenshot_full(self) -> None:
        self.qt_center.shot.full()

    def toggle_orbit(self) -> None:
        if not self.qt_center.orbit.visible:
            self._close_overlays_for_steam()
            self.steam_controller.close_panel()
            self.qt_center.hide()
        self.qt_center.orbit.toggle()

    def toggle_radial_launcher(self) -> None:
        self._toggle_radial_launcher(at_cursor=False)

    def toggle_radial_launcher_at_cursor(self) -> None:
        self._toggle_radial_launcher(at_cursor=True)

    def toggle_radial_launcher_from_bar(self) -> None:
        bar = getattr(self, "qt_bar", None)
        point = None
        if bar is not None and bar.ready and bar.geometry:
            x, y, width, _height = bar.geometry
            point = (x + width // 2, y + bar.retract)
        self._toggle_radial_launcher(at_cursor=False, point=point)

    def _toggle_radial_launcher(self, *, at_cursor: bool, point: tuple[int, int] | None = None) -> None:
        """On the monitor of ``point``, or of the pointer and next to it, or else on the focused one."""
        if self.applications_controller.radial_launcher_visible:
            self.applications_controller.close_radial_launcher()
            return

        self.ai_prompt_controller.close()
        self.pickers_controller.close_pickers()
        self.steam_controller.close_panel()
        self.control_center_controller.close_popup()
        self.settings_controller.close()

        monitors = query_hyprland_monitors()
        cursor = hyprland_cursor_position() if at_cursor else None
        point = cursor or point
        monitor = next((item for item in monitors if point and item.contains(*point)), None)
        origin = (cursor[0] - monitor.x, cursor[1] - monitor.y) if cursor and monitor else None
        if at_cursor and origin is None:
            print("shell: radial launcher: pointer position unavailable; "
                  "opening at the focused monitor center", flush=True)
        monitor = monitor or next((item for item in monitors if item.focused), None) or next(iter(monitors), None)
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
        rect = next(iter(query_hyprland_monitors()), None)
        if rect is not None:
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

    def _notify_keyboard(self, summary: str, body: str) -> None:
        self.notification_service.post(
            app_name="Jugoo", summary=summary, body=body, app_icon="input-keyboard")

    def _notify_update(self, summary: str, body: str) -> None:
        self.notification_service.post(
            app_name="Jugoo", summary=summary, body=body, app_icon="system-software-update")

    def _focus_process(self, pid: int) -> None:
        snapshot = self.hyprland.snapshot
        for workspace in snapshot.workspaces if snapshot else ():
            for window in workspace.windows:
                if window.pid == pid:
                    self.event_bus.emit(WINDOW_FOCUS_REQUESTED, window.address)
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
        """Runs off the main thread (Polkit must not freeze the shell)."""
        self.qt_center.sddm.run("apply")

    def restore_sddm_theme(self) -> None:
        self.qt_center.sddm.run("restore")

    def _theme_choices(self) -> tuple[tuple[str, str], ...]:
        return tuple((entry.key, entry.theme.name) for entry in self.theme_manager.catalog() if entry.theme)

    def _font_choices(self) -> tuple[tuple[str, str], ...]:
        from .ui.fonts import ui_font_choices

        return ui_font_choices()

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

    def close(self) -> None:
        # No service may enqueue UI work once destruction starts.
        # Color closes first: it still needs the theme manager's restore path
        # only while alive, and it must drop THEME_CHANGED before the theme goes.
        self.tray_service.set_listener(None)
        self.tray_service.close()
        self.notifications_controller.close()
        self.stats_controller.close()
        self.tasks_controller.close()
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
        self.recordatorios.close()
        self.archivos.close()
        self.memoria.close()
        self.libreta.close()
        self.conocerte.close()
        self.lecciones.close()
        self.estado_mascota.close()
        self.hilo.close()
        self.tareas_mascota.close()
        self.saludo.close()
        self.charla.close()
        self.relevo.close()
        self.bluetooth_service.close()
        self.descargas_service.close()
        self.clima_service.close()
        self.keyboard_cat.cerrar()
        self.aviso_teclado.close()
        self.media_service.close()
        self.audio_visualizer.close()
        self.notification_service.close()
        self._startup_briefing.close()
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


class JugooApplication(Gio.Application):
    """Owns the GLib main loop and keeps ShellApplication alive for GApplication."""

    def __init__(self) -> None:
        super().__init__(
            application_id=APPLICATION_ID,
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        self._shell_window: ShellApplication | None = None

    def do_startup(self) -> None:
        Gio.Application.do_startup(self)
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

    def do_shutdown(self) -> None:
        if self._shell_window is not None:
            self._shell_window.close()
        Gio.Application.do_shutdown(self)

    def do_activate(self) -> None:
        if self._shell_window is None:
            # It has no windows: without this it would quit.
            self.hold()
            self._shell_window = ShellApplication()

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
    if "--list-actions" in sys.argv[1:] or (
        sys.argv[1:2] == ["action"]
        and (len(sys.argv) == 2 or sys.argv[2:3] == ["list"])
    ):
        # Allow listing without bringing up the full shell / claiming the bus.
        from .actions import format_actions_help

        print(format_actions_help())
        raise SystemExit(0)

    # SDDM Polkit must run in this process (not forwarded to the running one),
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
    app = JugooApplication()
    raise SystemExit(app.run(sys.argv))
