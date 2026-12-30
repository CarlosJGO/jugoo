"""Buscador: cuentas, ajustes (:) y carpetas (/). Sin abrir nada de verdad."""
import json
import os
from pathlib import Path
import threading
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest

from shell.qt.bridge.protocol import BridgeError, Message, encode_message
from shell.qt.bridge.serialize import serialize_settings_catalog
from shell.servicios.busqueda.ajustes import CUBIERTOS, buscar_ajustes
from shell.servicios.busqueda.carpetas import Carpetas
from shell.servicios.busqueda.cuentas import calcular
from shell.servicios.busqueda.gestor_archivos import abrir_carpeta, orden_gestor
from shell.settings.schema import build_settings_catalog

QML = Path(__file__).parents[1] / "qt/qml"


@pytest.fixture(scope="module")
def catalogo():
    catalog = build_settings_catalog()
    return json.loads(json.dumps(serialize_settings_catalog(catalog, {item.key: item.default for item in catalog})))


@pytest.mark.parametrize("texto, resultado", [
    ("2+2", "4"), ("2 + 3 * 4", "14"), ("(2+3)*4", "20"), ("10-4-3", "3"), ("12/4/3", "1"), ("-3+5", "2"), ("4*-2", "-8"),
    ("0.1+0.2", "0.3"), ("0,1+0,2", "0,3"), ("10/4", "2.5"), ("10/3", "3.33333333333"), ("2x3÷4", "1.5"), ("100*100", "10000"),
    ("12*(3+4", "84"), ("5+3*", "8"), ("5+3*(", "8"),  # a medio escribir
    ("1/0", "No se puede dividir entre cero"),
    ("2048", None), ("-5", None), ("3-", None), ("7-zip", None), ("2**3", None), ("5)(", None), ("1.2.3+1", None),
    ("()+1", None), ("", None), ("/2+2", None), ("9" * 200 + "+1", None), ("__import__('os')", None),
])
def test_sums(texto, resultado):
    assert calcular(texto) == resultado


def test_settings_by_name_section_and_page(catalogo):
    names = lambda text: [row["name"] for row in buscar_ajustes(catalogo, text)]
    inicio = buscar_ajustes(catalogo, "inicio")
    sound = next(row for row in inicio if row["name"] == "Sonido de inicio")
    assert sound["id"] == "multimedia\ngeneral.sonido_inicio_sesion"
    assert inicio.index(sound) < 8
    assert names("MÁSCOTA")[0] == "Mascotas" and "Mascota del teclado" in names("MÁSCOTA")
    assert "Mascotas" in names("gato")  # its old name still finds the page
    assert names("bateria avisos") == ["Avisos de batería baja"]
    assert [row["id"][-1] for row in buscar_ajustes(catalogo, "")] == ["\n"] * len(catalogo["categories"])
    assert "atajos\n" in [row["id"] for row in buscar_ajustes(catalogo, "atajos")]  # página sin ajustes propios
    assert not CUBIERTOS & {row["id"].split("\n")[1] for word in "aeiou" for row in buscar_ajustes(catalogo, word)}
    assert names("nada de esto existe") == []


@pytest.fixture
def home(tmp_path):
    for path in (".config/hypr", ".config/jugoo/shell", "Música/Discos", "Proyectos/juego", "Descargas/proyectos viejos",
                 "code/node_modules/juego", ".cache/juego", "raro\nnombre"):
        (tmp_path / path).mkdir(parents=True)
    (tmp_path / "juego.txt").write_text("")
    ready = threading.Event()
    folders = Carpetas(ready.set, home=tmp_path)
    folders.preparar()
    assert ready.wait(20)
    return folders, tmp_path


def _rutas(folders, texto):
    return [row["comment"] for row in folders.buscar(texto)]


def test_folders_by_name_and_path(home):
    folders, root = home
    assert _rutas(folders, ".config")[0] == "~/.config"
    assert folders.buscar(".config")[0]["id"] == str(root / ".config")
    assert _rutas(folders, "musica") == ["~/Música"]
    assert _rutas(folders, "proyectos") == ["~/Proyectos", "~/Descargas/proyectos viejos"]
    assert _rutas(folders, "proy/jue") == ["~/Proyectos/juego"]
    assert _rutas(folders, "juego") == ["~/Proyectos/juego"]  # ni archivos, ni node_modules, ni .cache
    assert _rutas(folders, ".cache/") == ["~/.cache", "~/.cache/juego"]  # pero su ruta sí se puede escribir
    assert _rutas(folders, ".config/") == ["~/.config", "~/.config/hypr", "~/.config/jugoo"]
    assert "~/raro\nnombre" in _rutas(folders, "raro")


def test_folders_stay_inside_home(home):
    folders, _root = home
    for text in ("../", "../..", "proyectos/../../", "/etc/", "no/existe/"):
        assert all(".." not in path and "etc" not in path for path in _rutas(folders, text)), text


def test_typed_path_works_before_the_list_is_ready(tmp_path):
    (tmp_path / ".config/hypr").mkdir(parents=True)
    folders = Carpetas(home=tmp_path)
    assert _rutas(folders, ".config") == ["~/.config"] and _rutas(folders, ".config/hy") == ["~/.config/hypr"]


def test_list_is_reused_for_a_while(home, monkeypatch):
    folders, _root = home
    monkeypatch.setattr(folders, "_listar", Mock(return_value=[]))
    folders.preparar()
    folders._listar.assert_not_called()


# ── SUPER+E ──────────────────────────────────────────────────────────────────
@pytest.fixture
def programas(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name in ("dolphin", "thunar", "lanza"):
        (bin_dir / name).write_text("#!/bin/sh\n")
        (bin_dir / name).chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir))
    hypr = tmp_path / "hypr"
    hypr.mkdir()
    return hypr, bin_dir


def test_file_manager_from_a_lua_config(programas):
    hypr, bin_dir = programas
    (hypr / "vars.lua").write_text('mainMod = "SUPER"\nFILE_MANAGER = "dolphin"\n')
    (hypr / "binds.lua").write_text(f'''
local prefix = "{bin_dir}/lanza " -- comentario
local FILE_MANAGER = ctx.FILE_MANAGER
-- hl.bind(mainMod .. " + E", launch("viejo"))
hl.bind(mainMod .. " + SHIFT + E", launch("otro"))
hl.bind(mainMod .. " + E",      launch(prefix .. FILE_MANAGER, {{ tag = "+x" }}))
''')
    lua_binds = [{"modmask": 64, "key": "E", "dispatcher": "HL.Dispatcher(exec_cmd)", "arg": "30"}]
    assert orden_gestor(binds=lambda: lua_binds, carpeta=hypr) == [f"{bin_dir}/lanza", "dolphin"]
    (hypr / "binds.lua").write_text('hl.bind("SUPER + E", hl.dsp.exec_cmd("thunar"))\n')
    assert orden_gestor(binds=lambda: None, carpeta=hypr) == ["thunar"]


def test_file_manager_from_hyprctl_and_fallback(programas):
    hypr, bin_dir = programas
    bind = {"modmask": 64, "key": "e", "dispatcher": "exec", "arg": "[float] thunar", "submap": ""}
    assert orden_gestor(binds=lambda: [bind | {"modmask": 65, "arg": "dolphin"}, bind], carpeta=hypr) == ["thunar"]
    assert orden_gestor(binds=lambda: [], carpeta=hypr) == ["xdg-open"]
    assert orden_gestor(binds=lambda: [bind | {"arg": "lanza noinstalado"}], carpeta=hypr) == ["xdg-open"]
    (bin_dir / "aidycexplorer").write_text("#!/bin/sh\n")
    (bin_dir / "aidycexplorer").chmod(0o755)
    assert orden_gestor(binds=lambda: [], carpeta=hypr) == ["aidycexplorer"]


def test_open_folder_passes_the_path_as_one_argument(tmp_path):
    folder = tmp_path / "con espacio; $(nada)"
    folder.mkdir()
    popen = Mock()
    assert abrir_carpeta(str(folder), orden=lambda: ["dolphin"], popen=popen) == ""
    assert popen.call_args.args[0] == ["dolphin", str(folder)]
    assert "ya no existe" in abrir_carpeta(str(tmp_path / "no"), popen=popen)
    assert "No pude" in abrir_carpeta(str(folder), orden=lambda: ["x"], popen=Mock(side_effect=OSError("nada")))


def test_protocol_limits():
    encode_message(Message(op="search.open_folder", payload={"path": "/home/x"}))
    encode_message(Message(op="search.copy", payload={"text": "42"}))
    for op, payload in (("search.open_folder", {"path": "relativa"}), ("search.open_folder", {}),
                        ("search.copy", {"text": ""}), ("search.copy", {"text": "9" * 300})):
        with pytest.raises(BridgeError):
            encode_message(Message(op=op, payload=payload))


def _items(item):
    yield item
    for child in item.childItems():
        yield from _items(child)


# ── En el panel ──────────────────────────────────────────────────────────────
def test_panel_searches_and_opens(catalogo, home):
    from PyQt6.QtCore import QPointF, Qt, QUrl
    from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
    from PyQt6.QtTest import QTest
    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.icons_provider import ThemeIconProvider, configure_icon_theme
    from shell.tests.qt_support import gui_application

    folders, root = home
    app = gui_application()
    configure_icon_theme()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(QML))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    engine.loadData(b'''
import QtQuick
import Jugoo.Center 1.0
Window { width: 1032; height: 560; visible: true; color: "#0b0b1a"
    CenterShell { anchors.fill: parent }
}''', QUrl.fromLocalFile(str(QML / "SearchProbe.qml")))
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    requests = []
    apps = {"apps": [{"id": "kitty", "name": "Kitty", "icon": "kitty"}]}

    def request(op, data):
        requests.append((op, data))
        return apps if op == "apps.snapshot" else {"ok": True}
    api._connected, api._safe_request, api._folders = True, request, folders
    api._settings_json = json.dumps(catalogo)
    api.settingsJsonChanged.emit()
    api._visible = True
    api.visibleChanged.emit()
    shots = os.environ.get("JUGOO_SEARCH_SHOTS")

    def rows(text, name=""):
        api.setQuery(text)
        QTest.qWait(200 if shots else 30)
        if shots and name:
            QTest.qWait(300)
            window.grabWindow().save(f"{shots}/{name}.png")
        return [(row.get("kind"), row["name"]) for row in json.loads(api.appsJson)]
    try:
        assert rows("kit") == [(None, "Kitty")]
        requests.clear()
        assert rows("12*(3+4)", "cuenta") == [("sum", "84")]
        assert not requests  # nada de esto pregunta por las aplicaciones
        QTest.keyClick(window, Qt.Key.Key_Return)
        assert ("search.copy", {"text": "84"}) in requests
        assert rows("/.config/hy", "carpeta")[0] == ("folder", "hypr")
        QTest.keyClick(window, Qt.Key.Key_Return)
        assert ("search.open_folder", {"path": str(root / ".config/hypr")}) in requests
        # Las aplicaciones que llegan solas no pisan lo que se está buscando.
        api._handle_push(Message(op="apps.changed", payload=apps))
        assert json.loads(api.appsJson)[0]["kind"] == "folder"
        found = rows(":mascota del teclado", "ajuste")
        assert found[0] == ("setting", "Mascota del teclado")
        QTest.keyClick(window, Qt.Key.Key_Return)
        assert api.view == "settings" and api.category == "gatos"
        QTest.qWait(500)
        lit = next(item for item in _items(window.contentItem()) if item.objectName() == "lit-barra.keyboard_cat_enabled")
        assert lit.property("opacity") == 1
        top = lit.mapToScene(QPointF(0, 0)).y()
        assert 0 < top < window.height() - lit.height()  # a la vista, no más abajo
        if shots:
            window.grabWindow().save(f"{shots}/abierto.png")
        api.setView("search")
        assert rows("kit") == [(None, "Kitty")]
        assert not [w for w in warnings if "not a wayland window" not in w], warnings
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
