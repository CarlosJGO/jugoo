"""Cursores: el paquete está completo, elegir uno lo pone y volver a «base» lo deja todo como estaba."""
import io
import json
import os
import zipfile
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from shell.servicios.escritorio import cursores
from shell.servicios.escritorio.cursores import BASE, Cursores, aplicar, available_cursors, cursor_choices, vistas

# Las formas que Hyprland pide por su nombre (cursor-shape-v1).
WAYLAND = """default context-menu help pointer progress wait cell crosshair text vertical-text alias copy move no-drop
not-allowed grab grabbing e-resize n-resize ne-resize nw-resize s-resize se-resize sw-resize w-resize ew-resize ns-resize
nesw-resize nwse-resize col-resize row-resize all-scroll zoom-in zoom-out dnd-ask all-resize""".split()


@pytest.fixture
def equipo(monkeypatch, tmp_path):
    """Un equipo de mentira: carpeta personal propia, Hyprland y las apps apuntan lo que se les pide."""
    estado = {"hypr": [], "gtk": "breeze_cursors", "x11": ""}
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_DIRS", str(tmp_path / "sistema"))
    monkeypatch.setenv("HYPRLAND_INSTANCE_SIGNATURE", "prueba")
    monkeypatch.setenv("DISPLAY", ":99")
    for variable in ("HYPRCURSOR_THEME", "XCURSOR_THEME"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setattr(cursores, "cursor_backup_path", lambda: tmp_path / "datos" / "cursor-anterior.json")
    monkeypatch.setattr(cursores.shutil, "which", lambda nombre: f"/usr/bin/{nombre}")
    monkeypatch.setattr(cursores, "hypr_query", lambda orden, _espera: estado["hypr"].append(orden) or "ok")

    def salida(*orden, entrada=None):
        if orden[:2] == ("gsettings", "get"):
            return f"'{estado['gtk']}'\n"
        if orden[:2] == ("gsettings", "set") and orden[3] == "cursor-theme":
            estado["gtk"] = orden[4]
        if orden == ("xrdb", "-query"):
            return f"Xcursor.theme:\t{estado['x11']}\n" if estado["x11"] else ""
        if orden[0] == "xrdb" and entrada:
            estado["x11"] = entrada.split()[1]
        return ""
    monkeypatch.setattr(cursores, "_salida", salida)
    return estado


@pytest.mark.parametrize("nombre", available_cursors())
def test_cada_cursor_trae_todas_las_formas(nombre):
    carpeta = cursores.cursors_root() / nombre
    assert f"name = jugoo-{nombre}\n" in (carpeta / "manifest.hl").read_text()
    formas = set()
    for archivo in (carpeta / "hyprcursors").glob("*.hlc"):
        paquete = zipfile.ZipFile(io.BytesIO(archivo.read_bytes()))
        meta = paquete.read("meta.hl").decode()
        formas |= {archivo.stem, *(l.split("= ")[1] for l in meta.splitlines() if l.startswith("define_override"))}
        for linea in meta.splitlines():
            if linea.startswith("define_size"):
                assert linea.split("= ")[1].split(", ")[1] in paquete.namelist()
    assert not set(WAYLAND) - formas
    for forma in (*WAYLAND, "left_ptr", "hand2", "xterm", "watch"):
        assert (carpeta / "cursors" / forma).read_bytes()[:4] == b"Xcur"
    assert len(vistas(nombre)) == 4


def test_elegir_un_cursor_y_volver_deja_todo_como_estaba(equipo, tmp_path):
    enlace = tmp_path / ".local/share/icons/jugoo-cuchillo"
    aplicar("cuchillo", 32)
    assert (enlace / "manifest.hl").is_file()
    assert equipo == {"hypr": ["setcursor jugoo-cuchillo 32"], "gtk": "jugoo-cuchillo", "x11": "jugoo-cuchillo"}
    aplicar("cuchillo", 48)  # solo el tamaño: no debe guardar el suyo como el anterior
    aplicar(BASE, 24)
    assert equipo["hypr"][-1] == "setcursor default 24"
    assert (equipo["gtk"], equipo["x11"]) == ("breeze_cursors", "default")
    assert not enlace.is_symlink() and not cursores._hay_restos()


def test_no_borra_carpetas_que_no_sean_sus_enlaces(equipo, tmp_path):
    ajena = tmp_path / ".local/share/icons/jugoo-mio"
    ajena.mkdir(parents=True)
    aplicar("cuchillo", 24)
    aplicar(BASE, 24)
    assert ajena.is_dir()


def test_base_respeta_el_tema_que_el_usuario_ya_tuviera(equipo, tmp_path, monkeypatch):
    assert cursores.tema_base() == "default"
    monkeypatch.setenv("XCURSOR_THEME", "Qogir")
    assert cursores.tema_base() == "Qogir"
    (tmp_path / "sistema/icons/otro").mkdir(parents=True)
    (tmp_path / "sistema/icons/otro/manifest.hl").touch()
    assert cursores.tema_base() == "otro" and vistas(BASE) == []


def test_al_arrancar_sin_tocar_nada_no_toca_hyprland(equipo, monkeypatch):
    pedidos = []
    monkeypatch.setattr(cursores, "aplicar", lambda *pedido: pedidos.append(pedido))

    class Ya:  # el hilo, en el acto
        def __init__(self, target, **_):
            self.start = target
    monkeypatch.setattr(cursores.threading, "Thread", Ya)
    ratón = Cursores()
    ratón.poner(BASE, 24)
    assert pedidos == []
    ratón.poner("cuchillo", 24)
    ratón.poner("cuchillo", 24)
    ratón.poner("borrado", 24)  # ya no existe: el de Hyprland
    assert pedidos == [("cuchillo", 24), (BASE, 24)]


def test_la_pagina_enseña_cada_cursor_y_guarda_el_clic():
    from PyQt6.QtCore import QObject, QPointF, Qt, QUrl
    from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
    from PyQt6.QtTest import QTest
    from shell.qt.bridge.serialize import serialize_settings_catalog
    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    from shell.settings.schema import build_settings_catalog
    from shell.tests.qt_support import gui_application

    qml = Path(__file__).parents[1] / "qt/qml"
    app = gui_application()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(qml))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    engine.loadData(b'''
import QtQuick
import "settings"
Window { width: 640; height: 420; visible: true; color: "#14142a"
    SettingsView { objectName: "view"; anchors.fill: parent }
}''', QUrl.fromLocalFile(str(qml / "CursorProbe.qml")))
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    api._connected = True
    sent = []
    api._safe_request = lambda op, data: sent.append((op, data)) or {}
    catalog = build_settings_catalog()
    payload = serialize_settings_catalog(catalog, {item.key: item.default for item in catalog},
                                         choices_for=lambda key: cursor_choices() if key == "cursores.tema" else None)

    def items(item):
        yield item
        for child in item.childItems():
            yield from items(child)
    try:
        api._settings_json = json.dumps(payload)
        api.settingsJsonChanged.emit()
        window.findChild(QObject, "view").setProperty("categoryId", "cursores")
        QTest.qWait(80)
        cards = {i.objectName()[len("cursor-choice-"):]: i for i in items(window.contentItem())
                 if i.objectName().startswith("cursor-choice-")}
        assert set(cards) == {BASE, *available_cursors()}
        assert cards[BASE].property("current") and not cards["cuchillo"].property("current")
        sprites = [i for i in items(cards["cuchillo"]) if i.objectName() == "cursor-sprite"]
        assert len(sprites) == 4 and all(i.property("paintedHeight") > 0 for i in sprites)
        if os.environ.get("JUGOO_PAGES_SHOTS"):
            window.grabWindow().save(os.environ["JUGOO_PAGES_SHOTS"] + "/cursores.png")
        card = cards["cuchillo"]
        QTest.mouseClick(window, Qt.MouseButton.LeftButton,
                         pos=card.mapToScene(QPointF(card.width() / 2, card.height() / 2)).toPoint())
        assert ("settings.set", {"key": "cursores.tema", "value": "cuchillo"}) in sent
        assert warnings == []
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
