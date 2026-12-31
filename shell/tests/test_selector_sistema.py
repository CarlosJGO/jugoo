"""El selector de archivos de todo el sistema: lo que pide una app por D-Bus y lo que se le contesta."""
import json
import os
import subprocess
import sys

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtTest import QTest

from shell.qt.bridge.protocol import BridgeError, Message, encode_message
from shell.qt.host.selector import _free_paths, _payload
from shell.qt.runtime import archivos
from shell.tests.qt_support import esperar
from shell.tests.test_qt_archivos import _nombres, carpeta, selector  # noqa: F401 - fixtures

IMAGENES, TODO = ("Imágenes", [(1, "image/*")]), ("Todo", [(0, "*")])


def test_what_the_portal_asks():
    pide = _payload(3, "SaveFile", "Guardar", {
        "current_name": "a.png", "current_folder": list("/tmp/Año\0".encode()), "accept_label": "_Save",
        "filters": [IMAGENES, TODO], "current_filter": TODO})
    assert (pide["mode"], pide["folder"], pide["name"], pide["accept"], pide["filter"]) == ("save", "/tmp/Año", "a.png", "Save", 1)
    assert _payload(1, "SaveFile", "", {"current_file": b"/tmp/b.txt\0"})["folder"] == "/tmp"
    assert _payload(1, "OpenFile", "", {"directory": True, "multiple": True})["mode"] == "folder"
    assert _payload(1, "SaveFiles", "", {"files": [b"a\0"]})["mode"] == "folder"
    assert _payload(1, "OpenFile", "", {"current_filter": IMAGENES})["filters"] == [IMAGENES]


def test_several_files_never_replace_any(tmp_path):
    (tmp_path / "a.txt").touch()
    assert [os.path.basename(ruta) for ruta in _free_paths(str(tmp_path), ["a.txt", "a.txt", "../b"])] == ["a (1).txt", "a (2).txt", "b"]


def test_the_filter_of_an_app(carpeta):
    def con(*patrones):
        return _nombres(archivos.list_folder(str(carpeta), "open", False, list(patrones)))
    assert con((1, "image/*")) == con((0, "*.[pP][nN][gG]"), (0, "*.jpg")) == ["Viajes", "azul.png", "Rojo 100%.PNG", "rota.jpg"]
    assert con((1, "text/plain")) == ["Viajes", "nota.txt"]
    assert con() == ["Viajes"]
    assert len(con((1, "application/octet-stream"))) == 5


def test_where_a_file_would_be_saved(carpeta):
    def en(nombre):
        return archivos.save_target(str(carpeta), nombre)
    assert en("nueva.png") == {"path": str(carpeta / "nueva.png"), "exists": False}
    assert en("nota.txt")["exists"] and en("Viajes/../nota.txt")["path"] == str(carpeta / "nota.txt")
    assert en("Viajes") == {"folder": str(carpeta / "Viajes")}
    assert en(" ")["error"] and en("nada/a.png")["error"] and en("ñ" * 200)["error"]
    assert archivos.make_folder(str(carpeta), "Viajes")["error"] and archivos.make_folder(str(carpeta), "a/b")["error"]


def test_the_answer_only_takes_absolute_paths():
    encode_message(Message(op="chooser.done", payload={"id": 1, "paths": ["/a"], "filter": 0}))
    for malo in ({"paths": ["a"]}, {"paths": "/a"}, {"id": "1"}, {"filter": -1}):
        with pytest.raises(BridgeError):
            encode_message(Message(op="chooser.done", payload={"id": 1, "paths": ["/a"], "filter": 0} | malo))


@pytest.fixture
def app(selector, carpeta):  # noqa: F811
    v = selector

    def pide(metodo="OpenFile", **opciones):
        pide.id = getattr(pide, "id", 0) + 1
        opciones.setdefault("current_folder", os.fsencode(carpeta))
        v.api._handle_push(Message(op="chooser.changed", payload=json.loads(json.dumps(_payload(pide.id, metodo, "Zen", opciones)))))
        assert esperar(lambda: v.win.property("t") == 1, 2000)

    def respuesta():
        hechas = [datos for op, datos in v.pedidos if op == "chooser.done"]
        return hechas[-1]["paths"] if hechas and hechas[-1]["id"] == pide.id else None

    def toca(nombre, teclas=Qt.KeyboardModifier.NoModifier):
        QTest.mouseClick(v.win, Qt.MouseButton.LeftButton, teclas, v.pieza(nombre).mapToScene(QPointF(10, 10)).toPoint())
    v.pide, v.respuesta, v.toca = pide, respuesta, toca
    return v


def test_saving_with_the_proposed_name(app, carpeta):
    app.pide("SaveFile", current_name="foto.png", filters=[IMAGENES])
    app.foto("guardar")
    assert app.pieza("files-entry").property("selectedText") == "foto"
    app.escribe("otra")
    app.tecla(Qt.Key.Key_Return)
    assert app.respuesta() == [str(carpeta / "otra.png")]


def test_enter_answers_without_pointing_at_anything(app, carpeta):
    for metodo, opciones, esperado in (("SaveFile", {"current_name": "foto.png"}, carpeta / "foto.png"),
                                       ("OpenFile", {"directory": True}, carpeta)):
        app.pide(metodo, **opciones)
        QTest.qWait(80)
        assert app.pieza("files-grid").property("currentIndex") == -1
        app.tecla(Qt.Key.Key_Return)
        assert app.respuesta() == [str(esperado)]


def test_saving_over_a_file_is_asked_first(app, carpeta):
    app.pide("SaveFile", current_name="nueva.txt")
    app.toca("files-nota.txt")
    app.tecla(Qt.Key.Key_Return)
    app.foto("reemplazar")
    assert app.respuesta() is None and app.pieza("files-open").property("text") == "Reemplazar"
    app.escribe("x")  # con otro nombre ya no hay nada que reemplazar
    assert app.pieza("files-open").property("text") == "Guardar"
    app.toca("files-nota.txt")
    app.toca("files-open")
    assert app.respuesta() is None
    app.toca("files-open")
    assert app.respuesta() == [str(carpeta / "nota.txt")]


def test_saving_in_a_new_folder_keeps_the_name(app, carpeta):
    app.pide("SaveFile", current_name="foto.png")
    app.toca("files-new-folder")
    app.escribe("Mias")
    app.tecla(Qt.Key.Key_Return)
    assert (carpeta / "Mias").is_dir() and app.respuesta() is None
    app.tecla(Qt.Key.Key_Return)
    assert app.respuesta() == [str(carpeta / "Mias" / "foto.png")]
    app.pide("SaveFile", current_name="foto.png")  # y también escribiendo la ruta de una
    app.pieza("files-entry").setProperty("text", str(carpeta / "Viajes"))
    app.tecla(Qt.Key.Key_Return)
    assert app.respuesta() is None and app.pieza("files-entry").property("text") == "foto.png"
    app.tecla(Qt.Key.Key_Return)
    assert app.respuesta() == [str(carpeta / "Viajes" / "foto.png")]


def test_choosing_several(app, carpeta):
    control, mayus = Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.ShiftModifier
    app.pide(multiple=True)
    app.toca("files-azul.png")
    app.toca("files-rota.jpg", control)
    app.foto("varios")
    assert app.pieza("files-open").property("text") == "Abrir 2"
    app.tecla(Qt.Key.Key_Return)
    assert app.respuesta() == [str(carpeta / "azul.png"), str(carpeta / "rota.jpg")]
    app.pide(multiple=True)
    app.toca("files-azul.png")
    app.toca("files-Rojo 100%.PNG", mayus)
    app.toca("files-open")
    assert app.respuesta() == [str(carpeta / nombre) for nombre in ("azul.png", "nota.txt", "Rojo 100%.PNG")]
    app.pide(multiple=True)
    app.toca("files-azul.png")
    app.tecla(Qt.Key.Key_Down)
    app.tecla(Qt.Key.Key_Return)
    assert app.respuesta() == [str(carpeta / "nota.txt")]


def test_choosing_a_folder(app, carpeta):
    app.pide(directory=True)
    app.foto("carpeta")
    assert app.pieza("files-nota.txt") is None
    app.toca("files-Viajes")
    app.tecla(Qt.Key.Key_Return)
    assert app.respuesta() == [str(carpeta / "Viajes")]


def test_changing_the_filter(app):
    app.pide(filters=[IMAGENES, TODO])
    assert app.pieza("files-nota.txt") is None
    app.toca("files-filter")
    QTest.qWait(300)
    app.foto("filtros")
    app.tecla(Qt.Key.Key_Down)
    app.tecla(Qt.Key.Key_Down)
    app.tecla(Qt.Key.Key_Return)
    assert app.pieza("files-nota.txt")
    assert esperar(lambda: app.pieza("files-entry").property("activeFocus"), 2000)
    app.tecla(Qt.Key.Key_Escape)
    assert app.respuesta() == []


def test_the_app_stops_asking_or_another_one_was_waiting(app, carpeta):
    app.pide()
    app.api._handle_push(Message(op="show", payload={"view": "search"}))
    app.api._handle_push(Message(op="hide", payload={}))
    assert app.win.property("open")  # abrir el menú no se lo lleva
    app.api._handle_push(Message(op="chooser.changed", payload={}))
    assert esperar(lambda: not app.win.isVisible(), 2000)
    app.pide()
    app.tecla(Qt.Key.Key_Escape)
    app.pide("SaveFile", current_name="a.txt", current_folder=b"/no/existe\0")
    assert app.win.isVisible() and app.win.property("saving") and not app.pieza("files-wrong").property("text").startswith("No ")


_CONVERSACION = '''
import sys
from types import SimpleNamespace
from gi.repository import Gio, GLib
from shell.qt.host.selector import BUS_NAME, OBJECT_PATH, QtSelector

vistos, loop = [], GLib.MainLoop()
host = SimpleNamespace(start_if_needed=lambda: None, _server=SimpleNamespace(broadcast=lambda m: vistos.append(dict(m.payload))))
selector = QtSelector(host)
selector.start()
bus, respuestas = Gio.bus_get_sync(Gio.BusType.SESSION), {}
def pide(metodo, n, **opciones):
    bus.call(BUS_NAME, OBJECT_PATH, "org.freedesktop.impl.portal.FileChooser", metodo,
             GLib.Variant("(osssa{sv})", (f"/pedido/{n}", "zen", "", "Guardar", opciones)), None, 0, -1, None,
             lambda b, r: respuestas.__setitem__(n, b.call_finish(r).unpack()))
def espera(que):
    GLib.timeout_add(5000, lambda: sys.exit("no llega"))
    while not que(): GLib.MainContext.default().iteration(True)
espera(lambda: bus.call_sync("org.freedesktop.DBus", "/", "org.freedesktop.DBus", "NameHasOwner", GLib.Variant("(s)", (BUS_NAME,)), None, 0, -1, None).unpack()[0])
filtro = GLib.Variant("a(sa(us))", [("Todo", [(0, "*")])])
pide("SaveFile", 1, current_name=GLib.Variant("s", "a ñ.png"), filters=filtro)
pide("OpenFile", 2)
pide("OpenFile", 3)
espera(lambda: len(selector._asked) == 3)
assert [v["id"] for v in vistos] == [1] and vistos[0]["name"] == "a ñ.png"
assert not selector.handle({"id": 2, "paths": ["/x"], "filter": 0})["ok"]
assert selector.handle({"id": 1, "paths": ["/tmp/a ñ.png"], "filter": 0})["ok"]
espera(lambda: 1 in respuestas)
assert respuestas[1] == (0, {"uris": ["file:///tmp/a%20%C3%B1.png"], "choices": [], "current_filter": ("Todo", [(0, "*")])}), respuestas
assert vistos[-1]["id"] == 2
bus.call(BUS_NAME, "/pedido/3", "org.freedesktop.impl.portal.Request", "Close", None, None, 0, -1, None, None)
espera(lambda: 3 in respuestas)
assert respuestas[3] == (1, {}) and vistos[-1]["id"] == 2
selector.handle({"id": 2, "paths": [], "filter": 0})
espera(lambda: 2 in respuestas)
assert respuestas[2] == (1, {}) and vistos[-1] == {}
'''


def test_the_conversation_over_dbus():
    """En un bus aparte: el de la sesión ya tiene el selector de quien prueba."""
    hecho = subprocess.run(["dbus-run-session", "--", sys.executable, "-c", _CONVERSACION], capture_output=True, text=True, timeout=30)
    assert hecho.returncode == 0, hecho.stderr
