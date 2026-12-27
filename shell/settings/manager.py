"""Runtime settings: persist, patch shell.config, apply live hooks, emit events."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from gi.repository import GLib

from .. import config as shell_config
from ..eventbus import EventBus
from ..servicios.escritorio.cursores import Cursores
from .layout_model import default_layout_json
from .night_mode import NightModeService, NightModeStatus
from .schema import (
    APPLY_LIVE,
    APPLY_RELOAD,
    APPLY_RESTART,
    CategoryId,
    SettingDef,
    build_settings_catalog,
    settings_for_category,
)
from .store import SettingsStore, default_settings_path

SETTINGS_CHANGED = "settings_changed"
NIGHT_MODE_CHANGED = "night_mode_changed"

ApplyHook = Callable[["SettingsManager", SettingDef, Any], None]


class SettingsManager:
    """Single source of user preferences consumed by the Settings Center UI."""

    def __init__(
        self,
        event_bus: EventBus,
        *,
        path: Path | None = None,
        theme_setter: Callable[[str], bool] | None = None,
        theme_choices: Callable[[], tuple[tuple[str, str], ...]] | None = None,
        font_setter: Callable[[str], bool] | None = None,
        font_choices: Callable[[], tuple[tuple[str, str], ...]] | None = None,
        animation_refresh: Callable[[], bool] | None = None,
    ) -> None:
        catalog = build_settings_catalog()
        # Inject default layout JSON so the key is never empty in a fresh store.
        patched: list[SettingDef] = []
        for item in catalog:
            if item.key == "layout.modules_json" and not item.default:
                patched.append(
                    SettingDef(
                        key=item.key,
                        category=item.category,
                        label=item.label,
                        description=item.description,
                        value_type=item.value_type,
                        default=default_layout_json(),
                        config_attr=item.config_attr,
                        apply=item.apply,
                        minimum=item.minimum,
                        maximum=item.maximum,
                        step=item.step,
                        choices=item.choices,
                        tier=item.tier,
                        section=item.section,
                        unit=item.unit,
                    )
                )
            else:
                patched.append(item)
        self._store = SettingsStore(path or default_settings_path(), catalog=tuple(patched))
        self._event_bus = event_bus
        self._theme_setter = theme_setter
        self._theme_choices = theme_choices
        self._font_setter = font_setter
        self._font_choices = font_choices
        self._animation_refresh = animation_refresh
        self._visualizer_sync: Callable[[], None] | None = None
        self._keyboard_cat_sync: Callable[[], None] | None = None
        self._color_restore: Callable[[], None] | None = None
        self._hooks: dict[str, ApplyHook] = {}
        self._volume_osd_delay_setter: Callable[[int], None] | None = None
        self._night = NightModeService(on_status=self._emit_night_status)
        self._cursors = Cursores()
        self._schedule_source_id = 0
        self._register_builtin_hooks()

    @property
    def store(self) -> SettingsStore:
        return self._store

    @property
    def night_mode(self) -> NightModeService:
        return self._night

    @property
    def path(self) -> Path:
        return self._store.path

    def start(self) -> None:
        self._store.load()
        self._sync_all_config_attrs()
        self._apply_all(initial=True)
        self._restore_desktop_wallpaper()
        self._ensure_schedule_timer()

    def _restore_desktop_wallpaper(self) -> None:
        """Re-apply the saved fixed wallpaper at startup (hyprpaper keeps no state)."""
        import os
        import threading

        path = str(self._store.get("pantalla.desktop_wallpaper_path") or "").strip()
        if not path or not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
            return

        def worker() -> None:
            from ..servicios.escritorio.wallpaper import apply_desktop_wallpaper

            result = apply_desktop_wallpaper(path)
            if not result.get("ok"):
                print(f"Jugoo settings: desktop wallpaper restore failed: {result.get('error')}")

        threading.Thread(target=worker, name="jugoo-wallpaper-restore", daemon=True).start()

    def close(self) -> None:
        if self._schedule_source_id:
            GLib.source_remove(self._schedule_source_id)
            self._schedule_source_id = 0
        self._night.close()

    def catalog(self) -> tuple[SettingDef, ...]:
        return self._store.catalog

    def categories_present(self) -> tuple[CategoryId, ...]:
        seen: list[CategoryId] = []
        for item in self._store.catalog:
            if item.category not in seen:
                seen.append(item.category)
        return tuple(seen)

    def settings_for(self, category: CategoryId) -> tuple[SettingDef, ...]:
        return settings_for_category(category, self._store.catalog)

    def get(self, key: str) -> Any:
        return self._store.get(key)

    def definition(self, key: str) -> SettingDef:
        return self._store.definition(key)

    def choices_for(self, key: str) -> tuple[tuple[str, str], ...]:
        definition = self._store.definition(key)
        if key == "tema.active" and self._theme_choices is not None:
            return self._theme_choices()
        if key == "barra.keyboard_cat_style":
            from ..servicios.teclado.gatos import cat_choices

            return cat_choices()
        if key == "cursores.tema":
            from ..servicios.escritorio.cursores import cursor_choices

            return cursor_choices()
        if key == "apariencia.ui_font" and self._font_choices is not None:
            from ..ui.fonts import SYSTEM_UI_FONT_CHOICE, normalize_ui_font

            choices = self._font_choices()
            current = normalize_ui_font(self._store.get(key))
            if current and current not in {item for item, _label in choices}:
                return choices + ((current, f"{current} (no instalada)"),)
            # Ensure the system sentinel is present even if a custom provider omits it.
            if not any(item == SYSTEM_UI_FONT_CHOICE for item, _label in choices):
                choices = ((SYSTEM_UI_FONT_CHOICE, "Sistema (predeterminada)"),) + choices
            return choices
        return definition.choices

    def set_volume_osd_delay_hook(self, callback: Callable[[int], None]) -> None:
        self._volume_osd_delay_setter = callback

    def set_visualizer_sync_hook(self, callback: Callable[[], None]) -> None:
        self._visualizer_sync = callback

    def set_color_restore_hook(self, callback: Callable[[], None]) -> None:
        self._color_restore = callback

    def restore_color_theme(self) -> bool:
        """Turn adaptive color off and reload the TOML. Already off reloads once."""
        if self.get("color.mode") != "off":
            return self.set("color.mode", "off")
        if self._color_restore is not None:
            self._color_restore()
            return True
        return False

    def set_keyboard_cat_sync_hook(self, callback: Callable[[], None]) -> None:
        self._keyboard_cat_sync = callback

    def veto_cat(self, name: str) -> bool:
        """Hide a bar cat for good; if it was the chosen one, another takes its place."""
        from ..servicios.teclado.gatos import available_cats, vetar

        if not vetar(name):
            return False
        style = "barra.keyboard_cat_style"
        cats = available_cats()
        if self.get(style) not in cats:
            self.set(style, cats[0])
        if self._keyboard_cat_sync is not None:  # the rotation may be showing it
            self._keyboard_cat_sync()
        return True

    def register_hook(self, key: str, hook: ApplyHook) -> None:
        self._hooks[key] = hook

    def set(self, key: str, value: Any, *, persist: bool = True) -> bool:
        changed = self._store.set(key, value)
        if not changed:
            return False
        definition = self._store.definition(key)
        self._patch_config(definition, self._store.get(key))
        self._run_hook(definition, self._store.get(key))
        if persist:
            try:
                self._store.save()
            except OSError as error:
                print(f"Jugoo settings: save failed: {error}")
        self._event_bus.emit(
            SETTINGS_CHANGED,
            {
                "key": key,
                "value": self._store.get(key),
                "apply": definition.apply,
            },
        )
        if key.startswith("modo_noche."):
            self._apply_night_mode()
            self._ensure_schedule_timer()
        return True

    def apply_mode_label(self, mode: str) -> str:
        if mode == APPLY_LIVE:
            return "Se aplica al instante"
        if mode == APPLY_RELOAD:
            return "Requiere recargar Jugoo"
        if mode == APPLY_RESTART:
            return "Requiere reiniciar Jugoo / vigilante"
        return mode

    def _register_builtin_hooks(self) -> None:
        self._hooks["tema.active"] = self._apply_theme
        self._hooks["apariencia.ui_font"] = self._apply_ui_font
        self._hooks["apariencia.animations_enabled"] = self._apply_animations
        self._hooks["apariencia.starfield_enabled"] = self._apply_starfield
        self._hooks["popups.volume_osd_hide_ms"] = self._apply_volume_osd
        self._hooks["widgets.workspace_accent_colors_json"] = self._apply_workspace_accents
        self._hooks["barra.keyboard_cat_enabled"] = self._apply_keyboard_cat
        self._hooks["barra.keyboard_cat_idle_seconds"] = self._apply_keyboard_cat
        self._hooks["barra.keyboard_cat_idle_seconds_max"] = self._apply_keyboard_cat
        self._hooks["barra.keyboard_cat_walk_enabled"] = self._apply_keyboard_cat
        self._hooks["barra.keyboard_cat_walk_minutes"] = self._apply_keyboard_cat
        self._hooks["barra.keyboard_cat_walk_minutes_max"] = self._apply_keyboard_cat
        self._hooks["barra.keyboard_cat_style"] = self._apply_keyboard_cat
        self._hooks["barra.keyboard_cat_rotation"] = self._apply_keyboard_cat
        self._hooks["barra.keyboard_cat_rotation_minutes"] = self._apply_keyboard_cat
        self._hooks["barra.keyboard_cat_rotation_presses"] = self._apply_keyboard_cat
        self._hooks["cursores.tema"] = self._apply_cursor
        self._hooks["cursores.tamano"] = self._apply_cursor
        self._hooks["multimedia.visualizer_enabled"] = self._apply_visualizer
        self._hooks["multimedia.visualizer_style"] = self._apply_visualizer
        self._hooks["ia.watcher_enabled"] = self._apply_task_watcher
        self._hooks["pantalla.lock_timeout_min"] = self._apply_idle_timeouts
        self._hooks["pantalla.suspend_timeout_min"] = self._apply_idle_timeouts
        self._hooks["pantalla.lock_wallpaper_mode"] = self._apply_lock_wallpaper
        self._hooks["pantalla.lock_wallpaper_path"] = self._apply_lock_wallpaper

    def _apply_all(self, *, initial: bool) -> None:
        for definition in self._store.catalog:
            value = self._store.get(definition.key)
            if definition.key.startswith("modo_noche."):
                continue
            if initial and definition.apply != APPLY_LIVE and definition.key != "tema.active":
                # Non-live knobs already patched into config for next consumers.
                continue
            self._run_hook(definition, value)
        self._apply_night_mode()

    def _sync_all_config_attrs(self) -> None:
        for definition in self._store.catalog:
            self._patch_config(definition, self._store.get(definition.key))

    def _patch_config(self, definition: SettingDef, value: Any) -> None:
        if not definition.config_attr:
            return
        setattr(shell_config, definition.config_attr, value)
        if definition.config_attr == "AUDIO_VISUALIZER_FPS":
            fps = max(1, int(value))
            setattr(shell_config, "AUDIO_VISUALIZER_INTERVAL_MS", 1000 // fps)

    def _run_hook(self, definition: SettingDef, value: Any) -> None:
        hook = self._hooks.get(definition.key)
        if hook is not None:
            hook(self, definition, value)

    def _apply_theme(self, _manager: SettingsManager, _definition: SettingDef, value: Any) -> None:
        if self._theme_setter is None:
            return
        name = str(value)
        if not self._theme_setter(name):
            print(f"Jugoo settings: theme {name!r} rejected")

    def _apply_ui_font(
        self, _manager: SettingsManager, _definition: SettingDef, value: Any
    ) -> None:
        if self._font_setter is None:
            return
        from ..ui.fonts import normalize_ui_font

        if not self._font_setter(normalize_ui_font(value)):
            print(f"Jugoo settings: ui font {value!r} rejected")

    def _apply_volume_osd(
        self, _manager: SettingsManager, _definition: SettingDef, value: Any
    ) -> None:
        if self._volume_osd_delay_setter is not None:
            self._volume_osd_delay_setter(int(value))

    def _apply_workspace_accents(
        self, _manager: SettingsManager, _definition: SettingDef, value: Any
    ) -> None:
        from ..ui.workspace_accents import WORKSPACE_ACCENTS_CHANGED, set_current_accent_colors

        set_current_accent_colors(str(value or ""))
        self._event_bus.emit(WORKSPACE_ACCENTS_CHANGED, None)

    def _apply_animations(
        self, _manager: SettingsManager, _definition: SettingDef, _value: Any
    ) -> None:
        if self._animation_refresh is not None:
            self._animation_refresh()

    def _apply_starfield(
        self, _manager: SettingsManager, _definition: SettingDef, _value: Any
    ) -> None:
        # Starfield hosts read STARFIELD_ENABLED on draw/tick; force a redraw pass.
        if self._animation_refresh is not None:
            self._animation_refresh()

    def _apply_keyboard_cat(
        self, _manager: SettingsManager, _definition: SettingDef, _value: Any
    ) -> None:
        if self._keyboard_cat_sync is not None:
            self._keyboard_cat_sync()

    def _apply_cursor(
        self, _manager: SettingsManager, _definition: SettingDef, _value: Any
    ) -> None:
        self._cursors.poner(self.get("cursores.tema"), self.get("cursores.tamano"))

    def _apply_visualizer(
        self, _manager: SettingsManager, _definition: SettingDef, _value: Any
    ) -> None:
        if self._visualizer_sync is not None:
            self._visualizer_sync()

    def _apply_task_watcher(
        self, _manager: SettingsManager, _definition: SettingDef, value: Any
    ) -> None:
        from ..servicios.tareas.vigilancia.sesion import (
            ensure_task_watcher_service,
            stop_task_watcher_service,
        )

        if bool(value):
            ensure_task_watcher_service()
        else:
            stop_task_watcher_service()

    def _apply_idle_timeouts(
        self, _manager: SettingsManager, _definition: SettingDef, _value: Any
    ) -> None:
        from ..servicios.energia.idle import apply_idle_timeouts, timeouts_from_settings

        try:
            apply_idle_timeouts(timeouts_from_settings(self.get))
        except OSError as error:
            print(f"Jugoo settings: hypridle apply failed: {error}", flush=True)

    def _apply_lock_wallpaper(
        self, _manager: SettingsManager, _definition: SettingDef, _value: Any
    ) -> None:
        from ..servicios.energia.lock_wallpaper import (
            apply_lock_wallpaper_setting,
            settings_for_lock,
        )

        mode, path = settings_for_lock(self.get)
        try:
            apply_lock_wallpaper_setting(mode, path)
        except (OSError, ValueError) as error:
            print(f"Jugoo settings: lock wallpaper apply failed: {error}", flush=True)

    def _apply_night_mode(self) -> NightModeStatus:
        return self._night.configure(
            enabled=bool(self._store.get("modo_noche.enabled")),
            temperature=int(self._store.get("modo_noche.temperature")),
            auto_schedule=bool(self._store.get("modo_noche.auto_schedule")),
            start_hour=int(self._store.get("modo_noche.start_hour")),
            end_hour=int(self._store.get("modo_noche.end_hour")),
        )

    def _emit_night_status(self, status: NightModeStatus) -> None:
        self._event_bus.emit(NIGHT_MODE_CHANGED, status)

    def _ensure_schedule_timer(self) -> None:
        auto = bool(self._store.get("modo_noche.auto_schedule")) and bool(
            self._store.get("modo_noche.enabled")
        )
        if auto and not self._schedule_source_id:
            self._schedule_source_id = GLib.timeout_add_seconds(60, self._on_schedule_tick)
        elif not auto and self._schedule_source_id:
            GLib.source_remove(self._schedule_source_id)
            self._schedule_source_id = 0

    def _on_schedule_tick(self) -> bool:
        if not bool(self._store.get("modo_noche.auto_schedule")):
            self._schedule_source_id = 0
            return False
        self._apply_night_mode()
        return True
