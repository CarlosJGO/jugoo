"""Un tema es un archivo con tres colores; un fondo, otro archivo; el selector los enseña solos."""
import json
import os
import sys
from dataclasses import asdict, fields
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest

from shell.ui import escenas
from shell.ui.theme_model import ThemeColors, load_theme, theme_catalog

ROOT = Path(__file__).parents[2]
TRES = '[colors]\nbackground = "#120A06"\nprimary = "#FFB066"\naccent = "#FF5D73"\n'


def write(folder, name, text):
    path = folder / f"{name}.toml"
    path.write_text(text, encoding="utf-8")
    return path


def contrast(a, b):
    from shell.servicios.color.palette import contrast_hex
    return contrast_hex(a, b)


def test_three_colors_are_a_whole_theme(tmp_path):
    theme = load_theme(write(tmp_path, "brasa-lenta", TRES))
    assert theme.name == "Brasa Lenta" and theme.effects.background == "space"
    assert (theme.colors.background, theme.colors.primary, theme.colors.accent) == ("#120A06", "#FFB066", "#FF5D73")
    assert all(len(getattr(theme.colors, field.name)) == 7 for field in fields(ThemeColors))


@pytest.mark.parametrize("background,primary,accent", [
    ("#120A06", "#FFB066", "#FF5D73"), ("#04060E", "#7C8CFF", "#D946EF"),
    ("#0A0612", "#B48CFF", "#FF7AC6"), ("#F4F1EA", "#3B5BDB", "#C2255C"),
])
def test_derived_text_is_readable_on_dark_and_light_themes(tmp_path, background, primary, accent):
    colors = load_theme(write(tmp_path, "t", f'[colors]\nbackground="{background}"\nprimary="{primary}"\naccent="{accent}"\n')).colors
    for surface in (colors.background, colors.surface, colors.surface_alt, colors.surface_hover):
        assert contrast(colors.text, surface) >= 7
        assert contrast(colors.text_muted, surface) >= 4.5
    for role in ("success", "warning", "error", "info"):
        assert contrast(getattr(colors, role), colors.surface) >= 4.5, role


def test_any_value_can_be_fixed_by_hand(tmp_path):
    theme = load_theme(write(tmp_path, "t", TRES + 'text = "#ffffff"\n[shape]\nradius = 0\n[effects]\nbackground = "matrix"\n'))
    assert theme.colors.text == "#FFFFFF" and theme.shape.radius == 0 and theme.effects.background == "matrix"


@pytest.mark.parametrize("text,reason", [
    ('[colors]\nbackground = "#120A06"\nprimary = "#FFB066"\n', "falta colors.accent"),
    (TRES + 'acent = "#FF0000"\n', "colors.acent no existe"),
    (TRES + 'text = "rojo"\n', "colors.text debe ser un color"),
    (TRES + '[effects]\nbackground = "nada"\n', "matrix, space"),
    (TRES + "[shape]\nradius = 90\n", "radius debe estar entre"),
    (TRES + "[forma]\nradius = 9\n", "[forma] no es una sección"),
    ("esto no es toml", "no se puede leer"),
])
def test_a_broken_theme_says_why_and_leaves_the_others_alone(tmp_path, text, reason):
    write(tmp_path, "bueno", TRES)
    write(tmp_path, "malo", text)
    write(tmp_path, "_plantilla", TRES)
    good, bad = theme_catalog(tmp_path)
    assert good.key == "bueno" and good.theme and not good.error
    assert bad.key == "malo" and bad.theme is None and reason in bad.error


def test_the_template_is_a_valid_theme():
    assert load_theme(ROOT / "themes/_plantilla.toml").colors.primary == "#B48CFF"
    assert "_plantilla" not in {entry.key for entry in theme_catalog(ROOT / "themes")}


def test_every_scene_draws_with_any_palette(tmp_path):
    import cairo
    theme = load_theme(write(tmp_path, "t", TRES))
    for name in escenas.nombres():
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 300, 120)
        scene = escenas.crear(name, 300, 120)
        scene.paint(cairo.Context(surface), theme, 0)
        surface.flush()
        assert any(surface.get_data()), name
        scene.release()


def test_a_new_scene_is_one_file(tmp_path, monkeypatch):
    (tmp_path / "liso.py").write_text(
        "from shell.ui.escenas.base import EscenaBase, rgb\n\n"
        "class Escena(EscenaBase):\n"
        "    def paint(self, cr, theme, elapsed_ms):\n"
        "        cr.set_source_rgb(*rgb(theme.colors.primary))\n        cr.paint()\n", encoding="utf-8")
    monkeypatch.setattr(escenas, "__path__", [*escenas.__path__, str(tmp_path)])
    escenas.nombres.cache_clear()
    try:
        theme = load_theme(write(tmp_path, "t", TRES + '[effects]\nbackground = "liso"\n'))
        assert type(escenas.crear(theme.effects.background, 10, 10)).__module__.endswith(".liso")
    finally:
        sys.modules.pop("shell.ui.escenas.liso", None)
        monkeypatch.undo()
        escenas.nombres.cache_clear()


def test_the_picker_shows_each_theme_with_its_own_look_and_saves_the_click(tmp_path, monkeypatch):
    from PyQt6.QtCore import QObject, QPointF, Qt, QUrl
    from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
    from PyQt6.QtTest import QTest
    from shell.qt.bridge.serialize import serialize_settings_catalog
    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    from shell.settings.schema import build_settings_catalog
    from shell.tests.qt_support import gui_application

    folder = tmp_path / "themes"
    folder.mkdir()
    for name in ("space", "matrix"):
        write(folder, name, (ROOT / f"themes/{name}.toml").read_text(encoding="utf-8"))
    write(folder, "brasa", TRES)
    write(folder, "roto", '[colors]\nbackground = "#120A06"\n')
    monkeypatch.setattr("shell.identity.project_root", lambda: tmp_path)

    app = gui_application()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    qml = ROOT / "shell/qt/qml"
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(qml))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    engine.loadData(b'''
import QtQuick
import "settings"
Window { width: 700; height: 620; visible: true; color: "#0a0d18"
    SettingsView { objectName: "view"; anchors.fill: parent; anchors.margins: 12 }
}''', QUrl.fromLocalFile(str(qml / "ThemePickerProbe.qml")))
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    api._connected = True
    sent = []
    api._safe_request = lambda op, data: sent.append((op, data)) or {}
    catalog = build_settings_catalog()
    values = {item.key: item.default for item in catalog} | {"color.mode": "off"}

    def items(root):
        for child in root.childItems():
            yield child
            yield from items(child)

    def push():
        api._settings_json = json.dumps(serialize_settings_catalog(catalog, values))
        api.settingsJsonChanged.emit()
        QTest.qWait(60)

    try:
        push()
        window.findChild(QObject, "view").setProperty("categoryId", "apariencia")
        QTest.qWait(120)
        cards = {i.objectName()[len("theme-choice-"):]: i for i in items(window.contentItem())
                 if i.objectName().startswith("theme-choice-")}
        assert set(cards) == {"space", "matrix", "brasa", "roto"}
        assert cards["space"].property("current") and not cards["brasa"].property("current")
        scene = next(i for i in items(cards["brasa"]) if i.objectName() == "theme-scene")
        assert json.loads(scene.property("themeJson"))["colors"] == asdict(load_theme(folder / "brasa.toml").colors)
        error = next(i for i in items(cards["roto"]) if i.objectName() == "theme-error")
        assert error.isVisible() and "falta colors.primary" in error.property("text")
        if os.environ.get("JUGOO_PAGES_SHOTS"):
            window.grabWindow().save(os.environ["JUGOO_PAGES_SHOTS"] + "/temas.png")

        def click(name):
            card = cards[name]
            QTest.mouseClick(window, Qt.MouseButton.LeftButton, pos=card.mapToScene(QPointF(card.width() / 2, 60)).toPoint())
        click("roto")
        click("space")
        assert not sent
        click("brasa")
        assert sent == [("settings.set", {"key": "tema.active", "value": "brasa"})]
        note = next(i for i in items(window.contentItem()) if i.objectName() == "theme-adaptive-note")
        assert not note.isVisible()
        values["color.mode"] = "wallpaper"
        push()
        assert note.isVisible()
        assert not [w for w in warnings if "not a wayland window" not in w], warnings
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
