"""Settings store persistence and schema sanity checks."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from shell.settings.layout_model import DEFAULT_LAYOUT, parse_layout
from shell.settings.schema import CATEGORY_META, EDITOR_ONLY_CATEGORIES, CategoryId, build_settings_catalog, settings_by_key
from shell.settings.store import SettingsStore


class SettingsStoreTests(unittest.TestCase):
    def test_round_trip_persists_overrides_only(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "settings.json"
            store = SettingsStore(path)
            store.load()
            self.assertTrue(store.set("modo_noche.enabled", True))
            self.assertTrue(store.set("modo_noche.temperature", 3200))
            store.save()

            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(payload["version"], 1)
            self.assertEqual(payload["values"]["modo_noche.temperature"], 3200)
            self.assertNotIn("widgets.clock_time_format", payload["values"])

            reloaded = SettingsStore(path)
            reloaded.load()
            self.assertTrue(reloaded.get("modo_noche.enabled"))
            self.assertEqual(reloaded.get("modo_noche.temperature"), 3200)

    def test_rejects_out_of_range_with_clamp(self) -> None:
        store = SettingsStore(Path("/tmp/jugoo-settings-unused.json"))
        store.set("modo_noche.temperature", 9000)
        self.assertEqual(store.get("modo_noche.temperature"), 6500)

    def test_catalog_has_unique_keys(self) -> None:
        catalog = build_settings_catalog()
        keys = [item.key for item in catalog]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(
            {item.category for item in catalog} | set(EDITOR_ONLY_CATEGORIES), set(CATEGORY_META)
        )
        self.assertIn("tema.active", settings_by_key())
        self.assertIn("pantalla.lock_timeout_min", settings_by_key())
        self.assertIn("notificaciones.grouping_mode", settings_by_key())
        self.assertIn("notificaciones.grouping_exceptions", settings_by_key())

    def test_each_section_is_contiguous_and_lives_in_one_page(self) -> None:
        runs: list[tuple[CategoryId, str]] = []
        for item in build_settings_catalog():
            place = (item.category, item.section)
            if not runs or runs[-1] != place:
                runs.append(place)
        sections = [section for _category, section in runs]
        self.assertEqual(len(sections), len(set(sections)))

    def test_notification_sound_settings_are_exposed_in_layer_menu(self) -> None:
        catalog = build_settings_catalog()
        by_key = settings_by_key(catalog)
        sound_settings = {
            item.key
            for item in catalog
            if item.category is CategoryId.MULTIMEDIA and item.section == "Sonido de notificaciones"
        }

        self.assertEqual(
            sound_settings,
            {
                "notificaciones.sound_enabled",
                "multimedia.notification_sound_path",
                "notificaciones.sound_max_executions_per_window",
                "notificaciones.sound_window_seconds",
                "notificaciones.sound_block_duration_seconds",
            },
        )
        self.assertEqual(
            by_key["notificaciones.sound_max_executions_per_window"].minimum,
            1,
        )
        self.assertEqual(by_key["notificaciones.sound_window_seconds"].unit, "s")
        self.assertEqual(
            by_key["notificaciones.sound_block_duration_seconds"].unit,
            "s",
        )

    def test_color_preferences_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "settings.json"
            store = SettingsStore(path)
            store.load()
            self.assertEqual(store.get("color.mode"), "wallpaper")
            self.assertEqual(store.get("color.chroma"), 85)
            self.assertEqual(store.get("color.interval_s"), "2")
            self.assertTrue(store.set("color.mode", "off"))
            self.assertTrue(store.set("color.chroma", 40))
            self.assertTrue(store.set("color.interval_s", "8"))
            store.save()

            reloaded = SettingsStore(path)
            reloaded.load()
            self.assertEqual(reloaded.get("color.mode"), "off")
            self.assertEqual(reloaded.get("color.chroma"), 40)
            self.assertEqual(reloaded.get("color.interval_s"), "8")

    def test_layout_defaults_include_settings_slot(self) -> None:
        ids = {slot.id for slot in DEFAULT_LAYOUT}
        self.assertIn("settings", ids)
        self.assertEqual(parse_layout(""), DEFAULT_LAYOUT)

    def test_parse_layout_drops_legacy_focus_hints(self) -> None:
        raw = json.dumps(
            [
                {
                    "id": "clock",
                    "region": "right",
                    "order": 5,
                    "visible": True,
                    "focus": {
                        "preferred_regions": ["top", "bottom"],
                        "priority": 9,
                    },
                }
            ]
        )
        slots = parse_layout(raw)
        self.assertEqual(len(slots), 1)
        self.assertEqual(slots[0].id, "clock")
        self.assertNotIn("focus", slots[0].to_dict())


if __name__ == "__main__":
    unittest.main()
