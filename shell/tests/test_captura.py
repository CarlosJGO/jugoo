"""Capturas: recorte y guardado, quién se lleva el cuadro, y elegir la zona con el ratón."""
import json
import os
from pathlib import Path
from types import SimpleNamespace as NS

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest

from shell.actions import dispatch_action
from shell.qt.bridge.protocol import BridgeError, validate_message
from shell.qt.host import captura as host_captura
from shell.servicios.pantalla import captura

W, H = 400, 300


def _ppm(width=W, height=H):
    return b"P6\n%d %d\n255\n" % (width, height) + bytes(
        value for y in range(height) for x in range(width) for value in (x % 256, y % 256, 7))


def _cuadro(ruta):
    ruta.write_bytes(_ppm())
    return captura.Cuadro("eDP-1", ruta, *captura.leer_ppm(_ppm()))


def _abrir(datos):
    from PyQt6.QtGui import QImage
    imagen = QImage()
    assert imagen.loadFromData(datos)
    return imagen


# ---- servicio

@pytest.mark.parametrize("rapido", [False, True])
def test_crops_exactly_the_area(tmp_path, rapido):
    imagen = _abrir(captura.png(_cuadro(tmp_path / "a.ppm"), (30, 40, 50, 20), rapido=rapido))
    assert (imagen.width(), imagen.height()) == (50, 20)
    primero, ultimo = imagen.pixelColor(0, 0), imagen.pixelColor(49, 19)
    assert (primero.red(), primero.green()) == (30, 40)
    assert (ultimo.red(), ultimo.green()) == (79, 59)


def test_area_is_kept_inside_the_frame(tmp_path):
    cuadro = _cuadro(tmp_path / "a.ppm")
    assert captura.ajustar(cuadro, (390, 290, 50, 50)) == (390, 290, 10, 10)
    assert captura.ajustar(cuadro, None) == (0, 0, W, H)
    with pytest.raises(captura.CapturaError):
        captura.ajustar(cuadro, (W, 0, 10, 10))


@pytest.mark.parametrize("datos", [b"", b"P6\n", b"PNG", _ppm()[:-1], b"P6\n0 0\n255\n"])
def test_broken_frames_are_refused(datos):
    with pytest.raises(captura.CapturaError):
        captura.leer_ppm(datos)


def test_two_in_the_same_second_do_not_overwrite(tmp_path):
    rutas = [captura.guardar(texto, tmp_path / "Capturas", ahora=0) for texto in (b"uno", b"dos")]
    assert rutas[0] != rutas[1] and [ruta.read_bytes() for ruta in rutas] == [b"uno", b"dos"]


def test_an_unwritable_folder_says_so(tmp_path):
    (tmp_path / "Capturas").write_text("")
    with pytest.raises(captura.CapturaError, match="No se pudo guardar"):
        captura.guardar(b"x", tmp_path / "Capturas")


def test_missing_grim_says_so(tmp_path, monkeypatch):
    monkeypatch.setattr(captura, "pantalla_enfocada", lambda: "eDP-1")
    monkeypatch.setattr(captura, "xdg_runtime_dir", lambda: tmp_path)

    def correr(*_args, **_kwargs):
        raise FileNotFoundError
    with pytest.raises(captura.CapturaError, match="Falta grim"):
        captura.tomar(1, correr=correr)


# ---- host

@pytest.fixture
def host(tmp_path, monkeypatch):
    enviado, avisos, copiado, trabajos = [], [], [], []
    monkeypatch.setattr(captura, "limpiar", lambda: None)
    monkeypatch.setattr(captura, "tomar", lambda numero: _cuadro(tmp_path / f"{numero}.ppm"))
    monkeypatch.setattr(captura, "carpeta_capturas", lambda: tmp_path / "Capturas")
    monkeypatch.setattr(host_captura, "copy_image_bytes", lambda datos: copiado.append(datos) or True)
    centro = NS(_server=NS(client_count=1, broadcast=lambda m: enviado.append(m.as_dict())),
                _dispatch_main=lambda f: f(), start_if_needed=lambda: None)
    shot = host_captura.QtCaptura(centro, lambda **aviso: avisos.append(aviso), run=trabajos.append)

    def correr():
        while trabajos:
            trabajos.pop(0)()
    return NS(shot=shot, sent=enviado, notes=avisos, copied=copiado, run=correr, server=centro._server,
              saved=lambda: sorted((tmp_path / "Capturas").glob("*.png")),
              frames=lambda: list(tmp_path.glob("*.ppm")))


def test_region_waits_for_the_user_and_copies_only_that(host):
    host.shot.region()
    host.shot.region()              # pressed twice: one frame
    host.run()
    assert len(host.sent) == 1 and host.shot.visible
    validate_message(host.sent[0])
    estado = host.sent[0]["payload"]
    assert estado["visible"] and estado["screen"] == "eDP-1" and not host.copied and not host.saved()
    accion = {"session": estado["session"], "kind": "copy", "rect": [10, 10, 20, 30]}
    assert host.shot.handle(accion)["ok"] and not host.shot.handle(accion)["ok"]
    host.run()
    imagen = _abrir(host.copied[0])
    assert (imagen.width(), imagen.height()) == (20, 30)
    assert not host.saved() and not host.notes and not host.frames()


def test_save_writes_the_file_and_tells_where(host):
    host.shot.region(); host.run()
    host.shot.handle({"session": 1, "kind": "save", "rect": [0, 0, 5, 5]})
    host.run()
    assert len(host.saved()) == 1 and not host.copied
    assert host.notes[0]["summary"] == "Captura guardada" and host.notes[0]["image_path"] == str(host.saved()[0])


def test_leaving_keeps_nothing(host):
    host.shot.region(); host.run()
    host.shot.handle({"session": 1, "kind": "close"})
    host.run()
    assert not host.frames() and not host.saved() and not host.copied and not host.shot.visible


@pytest.mark.parametrize("cuando", ["sola", "mientras se toma", "ya eligiendo", "desde la ventana"])
def test_full_saves_and_copies_the_whole_screen_once(host, cuando):
    if cuando != "sola":
        host.shot.region()
    if cuando in {"ya eligiendo", "desde la ventana"}:
        host.run()
    if cuando == "desde la ventana":
        host.shot.handle({"session": 1, "kind": "full"})
    else:
        host.shot.full()
    host.run()
    imagen = _abrir(host.copied[0])
    assert (imagen.width(), imagen.height()) == (W, H)
    assert len(host.copied) == len(host.saved()) == 1 and not host.frames() and not host.shot.visible
    assert host.sent[-1]["payload"]["shutter"] and not host.sent[-1]["payload"]["visible"]


def test_full_works_without_the_interface(host):
    host.server.client_count = 0
    host.shot.full(); host.run()
    assert len(host.saved()) == 1
    host.shot.region(); host.run()
    assert not host.shot.visible and host.notes[-1]["summary"] == "No se pudo hacer la captura"


def test_a_failure_is_told_and_the_next_one_works(host, monkeypatch):
    bueno = captura.tomar

    def malo(_numero):
        raise captura.CapturaError("grim no pudo")
    monkeypatch.setattr(captura, "tomar", malo)
    host.shot.full(); host.run()
    assert host.notes[-1]["body"] == "grim no pudo"
    monkeypatch.setattr(captura, "tomar", bueno)
    host.shot.region(); host.run()
    assert host.shot.visible        # and not a whole one left over from before


def test_a_restarted_interface_does_not_block_it(host):
    host.shot.region(); host.run()
    host.shot.reset()
    assert not host.frames()
    host.shot.region(); host.run()
    assert host.shot.visible


def test_protocol_and_actions():
    ok = {"session": 1, "kind": "save", "rect": [0, 0, 1, 1]}
    validate_message({"op": "shot.event", "payload": ok})
    for malo in ({**ok, "rect": [0, 0, 0, 1]}, {**ok, "rect": [0, 0, 1.5, 1]}, {**ok, "kind": "rm"},
                 {"session": 1, "kind": "copy"}, {**ok, "session": "1"}):
        with pytest.raises(BridgeError):
            validate_message({"op": "shot.event", "payload": malo})
    llamadas = []
    shell = NS(screenshot=lambda: llamadas.append("zona"), screenshot_full=lambda: llamadas.append("todo"))
    assert dispatch_action("screenshot", shell) is None and dispatch_action("screenshot-full", shell) is None
    assert llamadas == ["zona", "todo"]


# ---- ventana

@pytest.fixture
def ventana(tmp_path):
    from PyQt6.QtCore import QUrl
    from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance

    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.layer_shell import configure_layer_shell
    from shell.tests.qt_support import gui_application

    qml = Path(__file__).parents[1] / "qt/qml"
    app = gui_application()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(qml))
    if not configure_layer_shell(engine):
        pytest.skip("sin layer-shell-qt")
    warnings, requests = [], []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    api._connected = True
    api._safe_request = lambda op, data: requests.append((op, data)) or {"ok": True}
    engine.load(QUrl.fromLocalFile(str(qml / "CapturaWindow.qml")))
    assert engine.rootObjects(), warnings
    window = engine.rootObjects()[0]

    def abrir(factor=1):
        from PyQt6.QtTest import QTest
        pantalla = app.primaryScreen().geometry()
        ancho, alto = pantalla.width(), pantalla.height()
        (tmp_path / "f.ppm").write_bytes(_ppm(ancho * factor, alto * factor))
        api.shotChanged.emit(json.dumps({"session": 1, "visible": True, "screen": "",
                                         "image": (tmp_path / "f.ppm").as_uri()}))
        QTest.qWait(250)
        assert window.isVisible() and window.property("choosing")
    try:
        yield NS(window=window, api=api, requests=requests, open=abrir)
        assert not [w for w in warnings if "not a wayland window" not in w], warnings
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()


def _arrastrar(window, desde, hasta):
    from PyQt6.QtCore import QPoint, Qt
    from PyQt6.QtTest import QTest
    QTest.mousePress(window, Qt.MouseButton.LeftButton, pos=QPoint(*desde))
    medio = [(a + b) // 2 for a, b in zip(desde, hasta)]
    QTest.mouseMove(window, QPoint(*medio)); QTest.mouseMove(window, QPoint(*hasta))
    QTest.mouseRelease(window, Qt.MouseButton.LeftButton, pos=QPoint(*hasta))


def _zona(window):
    area = window.property("area")
    return [round(v) for v in (area.x(), area.y(), area.width(), area.height())]


def _tecla(window, tecla, mod=None):
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    QTest.keyClick(window, tecla, mod or Qt.KeyboardModifier.NoModifier)


def test_the_area_can_be_drawn_resized_moved_and_redrawn(ventana):
    ventana.open()
    w = ventana.window
    _arrastrar(w, (100, 100), (300, 250))
    assert _zona(w) == [100, 100, 200, 150] and not ventana.requests  # nothing is taken yet
    _arrastrar(w, (300, 250), (340, 270))       # corner
    assert _zona(w) == [100, 100, 240, 170]
    _arrastrar(w, (100, 185), (80, 400))        # side: only its own direction
    assert _zona(w) == [80, 100, 260, 170]
    _arrastrar(w, (200, 180), (230, 190))       # inside: it moves
    assert _zona(w) == [110, 110, 260, 170]
    _arrastrar(w, (200, 180), (-900, -900))     # and does not leave the screen
    assert _zona(w) == [0, 0, 260, 170]
    _arrastrar(w, (260, 170), (260, 170))       # a click changes nothing
    _arrastrar(w, (500, 400), (500, 400))
    assert _zona(w) == [0, 0, 260, 170]
    _arrastrar(w, (500, 400), (420, 300))       # outside: another one, backwards
    assert _zona(w) == [420, 300, 80, 100]


def test_a_side_dragged_past_the_other_turns_the_area_over(ventana):
    ventana.open()
    w = ventana.window
    _arrastrar(w, (200, 100), (300, 200))
    _arrastrar(w, (200, 150), (350, 150))
    assert _zona(w) == [300, 100, 50, 100]
    _arrastrar(w, (350, 150), (360, 150))       # its right side is still its right side
    assert _zona(w) == [300, 100, 60, 100]


@pytest.mark.parametrize("tecla,kind", [("Key_C", "copy"), ("Key_S", "save")])
def test_ctrl_keys_take_the_area_in_real_pixels(ventana, tecla, kind):
    from PyQt6.QtCore import Qt
    from shell.tests.qt_support import esperar
    ventana.open(factor=2)
    ctrl = Qt.KeyboardModifier.ControlModifier
    _arrastrar(ventana.window, (100, 100), (300, 250))
    _tecla(ventana.window, getattr(Qt.Key, tecla))
    assert not ventana.requests             # the letter alone does nothing
    _tecla(ventana.window, getattr(Qt.Key, tecla), ctrl)
    _tecla(ventana.window, getattr(Qt.Key, tecla), ctrl)
    assert ventana.requests == [("shot.event", {"session": 1, "kind": kind, "rect": [200, 200, 400, 300]})]
    assert esperar(lambda: not ventana.window.isVisible())


def test_with_nothing_chosen_ctrl_c_copies_it_all_and_ctrl_s_waits(ventana):
    from PyQt6.QtCore import Qt
    from shell.tests.qt_support import esperar
    ventana.open(factor=2)
    ctrl, w = Qt.KeyboardModifier.ControlModifier, ventana.window
    _tecla(w, Qt.Key.Key_S, ctrl)
    assert not ventana.requests and w.property("choosing")
    _tecla(w, Qt.Key.Key_C, ctrl)
    assert ventana.requests == [("shot.event", {"session": 1, "kind": "copy",
                                                "rect": [0, 0, 2 * w.width(), 2 * w.height()]})]
    assert esperar(lambda: not w.isVisible())


def test_arrows_nudge_and_shift_resizes(ventana):
    from PyQt6.QtCore import Qt
    ventana.open()
    _arrastrar(ventana.window, (100, 100), (200, 200))
    _tecla(ventana.window, Qt.Key.Key_Right)
    _tecla(ventana.window, Qt.Key.Key_Up)
    _tecla(ventana.window, Qt.Key.Key_Down, Qt.KeyboardModifier.ShiftModifier)
    assert _zona(ventana.window) == [101, 99, 100, 101]


def test_escape_leaves_and_space_takes_it_all(ventana):
    from PyQt6.QtCore import Qt
    from shell.tests.qt_support import esperar
    ventana.open()
    _tecla(ventana.window, Qt.Key.Key_Space)
    assert ventana.requests.pop() == ("shot.event", {"session": 1, "kind": "full"})
    _tecla(ventana.window, Qt.Key.Key_Escape)
    assert ventana.requests.pop() == ("shot.event", {"session": 1, "kind": "close"})
    assert esperar(lambda: not ventana.window.isVisible())


def test_the_whole_screen_only_shows_the_shutter(ventana):
    from PyQt6.QtCore import Qt
    from shell.tests.qt_support import esperar
    ventana.api.shotChanged.emit('{"session":2,"visible":false,"shutter":true,"screen":""}')
    w = ventana.window
    assert w.isVisible() and not w.property("choosing")
    assert w.flags() & Qt.WindowType.WindowTransparentForInput
    assert esperar(lambda: not w.isVisible())
    assert not ventana.requests
