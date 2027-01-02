"""Órbitas: reparto del espacio, qué se le pide a Hyprland, y soles y planetas con el ratón."""
import itertools
import json
import math
import os
from pathlib import Path
from types import SimpleNamespace as NS

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest

from shell.actions import dispatch_action
from shell.eventbus import EventBus
from shell.qt.bridge.protocol import BridgeError, validate_message
from shell.qt.host import orbita
from shell.servicios.escritorio.hyprland import HyprlandService
from shell.servicios.pantalla import captura
from shell.servicios.pantalla.difuminado import difuminar
from shell.ui.orbita_layout import PLANETA_MINIMO, repartir

NOMBRES = ("1", "2", "3", "gaming", "Musica", "special:minimizados")


def _ventana(numero, app="kitty", titulo=None):
    return NS(address=f"0x{numero:x}", app_class=app, application_name=app.title(), icon=app,
              title=titulo or f"título {numero}")


def _espacios(*cuantas, activo=1):
    numeros = itertools.count(1)
    return tuple(
        NS(id=i + 1 if nombre.isdigit() else -100 - i, name=nombre, is_special=nombre.startswith("special:"),
           active=i + 1 == activo, focused_window_address=None,
           windows=tuple(_ventana(next(numeros)) for _ in range(cuantas[i] if i < len(cuantas) else 0)))
        for i, nombre in enumerate(NOMBRES))


# ---- reparto

@pytest.mark.parametrize("ancho,alto", [(1366, 724), (1920, 1036), (768, 1322)])
@pytest.mark.parametrize("planetas", [
    [0] * 7, [1], [1, 0, 3, 0, 2, 0, 0], [30, 1, 1, 0, 0, 0, 0], [60, 3, 3, 3], [5] * 15, [2, 14, 1, 0, 1, 30, 0]])
def test_every_system_fits_without_touching_another(planetas, ancho, alto):
    sistemas = repartir(planetas, ancho, alto)
    assert [sum(n for _r, n in s.anillos) for s in sistemas] == planetas
    for s in sistemas:
        assert s.radio <= s.x <= ancho - s.radio and s.radio <= s.y <= alto - s.radio
        assert s.planeta >= PLANETA_MINIMO          # siempre se puede agarrar
        for radio, cuantos in s.anillos:            # ni se tocan dos de la misma órbita
            assert cuantos == 1 or 2 * radio * math.sin(math.pi / cuantos) > s.planeta
        for (dentro, _), (fuera, _) in itertools.pairwise(s.anillos):
            assert fuera - dentro > s.planeta
    for a, b in itertools.combinations(sistemas, 2):
        assert math.hypot(a.x - b.x, a.y - b.y) >= a.radio + b.radio


def test_more_planets_get_more_room_but_never_the_whole_screen():
    pocos, muchos, vacio, *_ = repartir([2, 40, 0, 1, 1], 1366, 724)
    assert muchos.radio > pocos.radio > vacio.radio
    assert muchos.planeta < pocos.planeta           # se compacta
    assert 2 * muchos.radio < 0.4 * 1366


@pytest.mark.parametrize("tope,planetas,esperado", [
    (0, 5, [5]), (5, 5, [5]), (4, 5, [2, 3]), (3, 5, [2, 3]), (8, 8, [8]), (12, 12, [12]), (3, 9, [3, 3, 3]), (8, 1, [1])])
def test_the_limit_per_orbit_is_respected(tope, planetas, esperado):
    uno, *resto = repartir([planetas, 1, 0, 2], 1366, 724, por_orbita=tope)
    assert [n for _r, n in uno.anillos] == esperado
    for radio, cuantos in uno.anillos:
        assert cuantos == 1 or 2 * radio * math.sin(math.pi / cuantos) > uno.planeta
    for a, b in itertools.combinations([uno, *resto], 2):
        assert math.hypot(a.x - b.x, a.y - b.y) >= a.radio + b.radio


def test_a_limit_that_would_leave_nothing_to_grab_gives_way():
    assert repartir([60, 3, 3], 1366, 724, por_orbita=3) == repartir([60, 3, 3], 1366, 724)


def test_the_setting_reaches_the_view(monkeypatch):
    from shell import config
    from shell.settings.schema import build_settings_catalog
    (ajuste,) = [d for d in build_settings_catalog() if d.key == "widgets.orbit_ring_limit"]
    assert ajuste.default == "0" and hasattr(config, ajuste.config_attr)
    for valor, orbitas in (("0", 1), ("3", 2)):
        monkeypatch.setattr(config, ajuste.config_attr, valor)
        assert len(orbita.cielo(_espacios(5), 1366, 768)["suns"][0]["rings"]) == orbitas


def test_nothing_to_place():
    assert repartir([], 1366, 768) == ()


# ---- qué se ve

def test_each_workspace_is_a_sun_with_its_number_or_its_logo():
    cielo = orbita.cielo(_espacios(1, 2), 1366, 768)
    assert [s["name"] for s in cielo["suns"]] == list(NOMBRES)
    assert [bool(s["icon"]) for s in cielo["suns"]] == [False] * 3 + [True] * 3
    assert [p["sun"] for p in cielo["planets"]] == [1, 2, 2]
    assert [s["active"] for s in cielo["suns"]].count(True) == 1


def test_windows_of_the_same_app_are_told_apart_by_title():
    espacios = _espacios(2)
    espacios[1].windows = (_ventana(9, "firefox"), _ventana(10, "com.jugoo.Shell"))
    planetas = orbita.cielo(espacios, 1366, 768)["planets"]
    assert [p["label"] for p in planetas] == ["título 1", "título 2", "Firefox"]    # y Jugoo no sale


def test_backdrop_is_small_and_blurred(tmp_path):
    ancho, alto = 640, 400
    rgb = b"".join(bytes([255 * (x >= ancho // 2)] * 3) for _y in range(alto) for x in range(ancho))
    ruta = difuminar(captura.Cuadro("x", tmp_path / "a", ancho, alto, rgb), tmp_path / "b.ppm")
    w, h, datos = captura.leer_ppm(ruta.read_bytes())
    fila = [datos[x * 3] for x in range(w)]
    assert w < ancho and abs(w / h - ancho / alto) < 0.05
    assert fila[0] == 0 and fila[-1] == 255 and fila == sorted(fila)
    assert len({v for v in fila if 0 < v < 255}) >= 6       # el borde ya no es un borde


# ---- host

@pytest.fixture
def host(tmp_path, monkeypatch):
    enviado, pedido, trabajos = [], [], []
    monkeypatch.setattr(orbita, "xdg_runtime_dir", lambda: tmp_path)
    monkeypatch.setattr(orbita, "pantalla", lambda: {"name": "eDP-1", "width": 1366, "height": 768})
    rgb = bytes(64 * 48 * 3)

    def tomar(numero, *, prefijo):
        ruta = tmp_path / f"{prefijo}{numero}.ppm"
        ruta.write_bytes(b"x")
        return captura.Cuadro("eDP-1", ruta, 64, 48, rgb)
    monkeypatch.setattr(captura, "tomar", tomar)
    bus = EventBus()
    for evento in ("workspace_requested", "window_focus_requested", "window_move_requested"):
        bus.subscribe(evento, lambda dato, evento=evento: pedido.append((evento, dato)))
    hypr = NS(snapshot=NS(workspaces=_espacios(1, 2)), active_workspace_id=1)
    centro = NS(_server=NS(client_count=1, broadcast=lambda m: enviado.append(m.as_dict())),
                _dispatch_main=lambda f: f(), start_if_needed=lambda: None)
    vista = orbita.QtOrbita(centro, bus, hypr, run=trabajos.append)

    def correr():
        while trabajos:
            trabajos.pop(0)()

    def abrir():
        vista.toggle(); correr()
    return NS(view=vista, sent=enviado, asked=pedido, bus=bus, hypr=hypr, run=correr, open=abrir,
              server=centro._server, files=lambda: list(tmp_path.glob("*.ppm")))


def test_opens_once_and_the_same_key_closes_it(host):
    host.view.toggle(); host.view.toggle(); host.run()
    assert len(host.sent) == 1 and host.view.visible
    validate_message(host.sent[0])
    estado = host.sent[0]["payload"]
    assert estado["screen"] == "eDP-1" and len(estado["suns"]) == 6 and len(host.files()) == 1
    assert len(estado["cats"]) >= 3 and {"layers", "lean", "reach", "poses", "idle", "steps", "rig"} == set(estado["cats"][0])
    host.view.toggle()
    assert not host.view.visible and host.sent[-1]["payload"]["visible"] is False and not host.files()


def test_it_says_whether_the_cats_dance_and_when_that_changes(host):
    host.view._host.bar = NS(music_for_cats=lambda: True, changed=lambda: host.asked.append("pulso"))
    host.open()
    assert host.sent[-1]["payload"]["dance"] is True and host.asked == ["pulso"]
    host.view.dance(True)
    assert len(host.sent) == 1
    host.view.dance(False)
    estado = host.sent[-1]["payload"]
    assert estado["dance"] is False and estado["visible"] and len(estado["suns"]) == 6
    host.view.close()
    host.view.dance(True)
    assert host.sent[-1]["payload"]["visible"] is False


def test_without_a_picture_it_opens_anyway(host, monkeypatch):
    def falla(*_args, **_kwargs):
        raise captura.CapturaError("Falta grim")
    monkeypatch.setattr(captura, "tomar", falla)
    host.open()
    assert host.view.visible and host.sent[0]["payload"]["image"] == ""


def test_without_hyprland_or_interface_nothing_opens(host, monkeypatch):
    monkeypatch.setattr(orbita, "pantalla", lambda: None)
    host.open()
    assert not host.view.visible and not host.sent
    host.server.client_count = 0
    host.open()
    assert not host.view.visible


def test_a_sun_focuses_its_workspace_and_a_planet_its_window(host):
    host.open()
    assert host.view.handle({"session": 1, "kind": "workspace", "id": -103})["ok"]
    assert not host.view.handle({"session": 1, "kind": "workspace", "id": 1})["ok"]      # ya cerrada
    host.open()
    assert host.view.handle({"session": 2, "kind": "window", "address": "0x2"})["ok"]
    assert host.asked == [("workspace_requested", -103), ("window_focus_requested", "0x2")]


def test_dropping_a_planet_moves_the_window_and_stays_open(host):
    host.open()
    assert host.view.handle({"session": 1, "kind": "move", "address": "0x1", "id": -105})["ok"]
    assert host.asked == [("window_move_requested", {"address": "0x1", "workspace": "special:minimizados"})]
    assert host.view.visible
    host.hypr.snapshot = NS(workspaces=_espacios(0, 3))
    host.bus.emit("workspace_changed", host.hypr.snapshot)
    host.bus.emit("workspace_changed", host.hypr.snapshot)      # sin cambios: no se repite
    assert len(host.sent) == 2 and [p["sun"] for p in host.sent[1]["payload"]["planets"]] == [2, 2, 2]


@pytest.mark.parametrize("accion", [
    {"session": 9, "kind": "close"}, {"session": 1, "kind": "workspace", "id": 77},
    {"session": 1, "kind": "move", "address": "0x1", "id": 77}, {"session": 1, "kind": "move", "address": "0xbad", "id": 1},
    {"session": 1, "kind": "window", "address": "0xbad"}])
def test_what_is_not_there_is_refused(host, accion):
    host.open()
    assert not host.view.handle(accion)["ok"]
    assert not host.asked and host.view.visible


def test_going_elsewhere_with_the_keyboard_closes_it(host):
    host.open()
    host.hypr.active_workspace_id = 3
    host.bus.emit("workspace_changed", host.hypr.snapshot)
    assert not host.view.visible


@pytest.mark.parametrize("nombre,destino", [("3", "3"), ("Musica", "name:Musica"), ("special:scratch", "special:scratch")])
def test_hyprland_gets_the_right_kind_of_workspace(monkeypatch, nombre, destino):
    bus, ordenes = EventBus(), []
    servicio = HyprlandService(bus, None)
    monkeypatch.setattr(servicio, "_dispatch_lua", ordenes.append)
    bus.emit("window_move_requested", {"address": "0x1", "workspace": nombre})
    bus.emit("window_move_requested", {"address": "0x1"})
    for hilo in tuple(servicio._command_threads):
        hilo.join(2)
    assert ordenes == [f'hl.dsp.window.move({{window="address:0x1", workspace="{destino}", follow=false}})']


@pytest.mark.parametrize("numero,nombre,foco", [(2, "2", "2"), (-104, "Musica", '"name:Musica"')])
def test_an_open_special_does_not_stay_on_top(monkeypatch, numero, nombre, foco):
    servicio, ordenes = HyprlandService(EventBus(), None), []
    monkeypatch.setattr(servicio, "_dispatch_lua", ordenes.append)
    monkeypatch.setattr(servicio, "get_visible_special_workspace_names", lambda: ("special:scratch",))
    servicio._dispatch_workspace(numero, nombre, False)
    assert ordenes == ['hl.dsp.workspace.toggle_special("scratch")', f"hl.dsp.focus({{ workspace = {foco} }})"]


def test_protocol_and_action():
    for bueno in ({"kind": "close"}, {"kind": "workspace", "id": -5}, {"kind": "window", "address": "0x1"},
                  {"kind": "move", "id": 2, "address": "0x1"}):
        validate_message({"op": "orbit.event", "payload": {"session": 1, **bueno}})
    for malo in ({"kind": "rm"}, {"kind": "workspace", "id": "2"}, {"kind": "window", "address": ""},
                 {"kind": "move", "id": 2}, {"kind": "move", "address": "0x1"}):
        with pytest.raises(BridgeError):
            validate_message({"op": "orbit.event", "payload": {"session": 1, **malo}})
    llamadas = []
    assert dispatch_action("orbit", NS(toggle_orbit=lambda: llamadas.append(1))) is None and llamadas == [1]


# ---- ventana

@pytest.fixture
def ventana():
    from PyQt6.QtCore import QUrl
    from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
    from PyQt6.QtTest import QTest

    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.astros import Astros
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    from shell.qt.runtime.layer_shell import configure_layer_shell
    from shell.tests.qt_support import gui_application

    qml = Path(__file__).parents[1] / "qt/qml"
    app = gui_application()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(qml))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    engine.addImageProvider("astro", Astros())
    if not configure_layer_shell(engine):
        pytest.skip("sin layer-shell-qt")
    warnings, requests = [], []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    api._connected = True
    api._safe_request = lambda op, data: requests.append((op, data)) or {"ok": True}
    engine.load(QUrl.fromLocalFile(str(qml / "OrbitWindow.qml")))
    assert engine.rootObjects(), warnings
    window = engine.rootObjects()[0]
    pantalla = app.primaryScreen().geometry()

    def enviar(*cuantas, session=1, **extra):
        cielo = orbita.cielo(_espacios(*cuantas), pantalla.width(), pantalla.height())
        api.orbitChanged.emit(json.dumps({"session": session, "visible": True, **cielo, **extra}))

    def abrir(*cuantas, session=1, **extra):
        from shell.tests.qt_support import esperar
        enviar(*cuantas, session=session, screen="x", image="", **extra)
        assert esperar(lambda: window.property("settled"))
        QTest.qWait(300)

    def astro(nombre):
        from PyQt6.QtQuick import QQuickItem
        return window.findChild(QQuickItem, nombre) or next(
            hijo for hijo in _todos(window.contentItem()) if hijo.objectName() == nombre)
    try:
        yield NS(window=window, api=api, requests=requests, open=abrir, send=enviar, find=astro)
        assert not [w for w in warnings if "not a wayland window" not in w], warnings
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()


def _todos(item):
    for hijo in item.childItems():
        yield hijo
        yield from _todos(hijo)


def _en(astro):
    from PyQt6.QtCore import QPoint
    return QPoint(round(astro.x()), round(astro.y()))


def _arrastrar(window, astro, hasta):
    from PyQt6.QtCore import QPoint, Qt
    from PyQt6.QtTest import QTest
    QTest.mouseMove(window, _en(astro))
    QTest.mousePress(window, Qt.MouseButton.LeftButton, pos=_en(astro))
    QTest.mouseMove(window, _en(astro) + QPoint(12, 0)); QTest.mouseMove(window, hasta)
    QTest.mouseRelease(window, Qt.MouseButton.LeftButton, pos=hasta)


def test_planets_go_around_their_sun_and_wait_for_the_pointer(ventana):
    from PyQt6.QtTest import QTest
    ventana.open(2)
    sol, planeta = ventana.find("sun:1"), ventana.find("planet:0x1")
    antes, radio = _en(planeta), math.dist((sol.x(), sol.y()), (planeta.x(), planeta.y()))
    QTest.qWait(700)
    assert _en(planeta) != antes
    assert math.dist((sol.x(), sol.y()), (planeta.x(), planeta.y())) == pytest.approx(radio, abs=0.5)
    QTest.mouseMove(ventana.window, _en(planeta))
    QTest.qWait(900)
    quieto = (planeta.x(), planeta.y())
    QTest.qWait(300)
    assert math.dist(quieto, (planeta.x(), planeta.y())) < 0.5


def test_clicking_a_sun_goes_there(ventana):
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    from shell.tests.qt_support import esperar
    ventana.open(1, 1)
    QTest.mouseClick(ventana.window, Qt.MouseButton.LeftButton, pos=_en(ventana.find("sun:Musica")))
    assert ventana.requests == [("orbit.event", {"session": 1, "kind": "workspace", "id": -104})]
    assert esperar(lambda: not ventana.window.isVisible())


def test_clicking_a_planet_goes_to_its_window(ventana):
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    ventana.open(1, 1)
    QTest.mouseClick(ventana.window, Qt.MouseButton.LeftButton, pos=_en(ventana.find("planet:0x2")))
    assert ventana.requests == [("orbit.event", {"session": 1, "kind": "window", "address": "0x2"})]


def test_a_planet_dropped_on_another_sun_moves_there(ventana):
    from PyQt6.QtTest import QTest
    ventana.open(1, 0)
    planeta, destino = ventana.find("planet:0x1"), ventana.find("sun:2")
    _arrastrar(ventana.window, planeta, _en(destino))
    assert ventana.requests == [("orbit.event", {"session": 1, "kind": "move", "id": 2, "address": "0x1"})]
    assert _en(planeta) == _en(destino)             # espera a Hyprland donde se soltó
    ventana.send(0, 1)
    QTest.qWait(700)
    assert ventana.window.isVisible() and planeta.property("star") == destino
    assert math.dist((planeta.x(), planeta.y()), (destino.x(), destino.y())) > 30


@pytest.mark.parametrize("donde", ["su propio sol", "el vacío", "Hyprland no quiso"])
def test_otherwise_it_goes_back_to_its_orbit(ventana, donde):
    from PyQt6.QtCore import QPoint
    from PyQt6.QtTest import QTest
    ventana.open(1, 0)
    planeta, sol = ventana.find("planet:0x1"), ventana.find("sun:1")
    hasta = {"su propio sol": _en(sol), "el vacío": QPoint(2, 2), "Hyprland no quiso": _en(ventana.find("sun:3"))}[donde]
    _arrastrar(ventana.window, planeta, hasta)
    assert len(ventana.requests) == (donde == "Hyprland no quiso")
    QTest.qWait(2200 if ventana.requests else 700)
    radio = math.dist((planeta.x(), planeta.y()), (sol.x(), sol.y()))
    assert radio == pytest.approx(planeta.property("reach"), abs=1)


def test_windows_that_open_and_close_come_and_go(ventana):
    from PyQt6.QtTest import QTest
    ventana.open(1)
    ventana.send(2)
    QTest.qWait(700)
    assert ventana.find("planet:0x2").property("born") == 1
    ventana.send(0)
    assert not [i for i in _todos(ventana.window.contentItem()) if i.objectName().startswith("planet:")]


def test_escape_leaves_and_it_opens_again(ventana):
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    from shell.tests.qt_support import esperar
    ventana.open(1)
    QTest.keyClick(ventana.window, Qt.Key.Key_Escape)
    assert ventana.requests == [("orbit.event", {"session": 1, "kind": "close"})]
    assert esperar(lambda: not ventana.window.isVisible())
    ventana.open(2, session=2)
    assert ventana.window.isVisible() and ventana.find("planet:0x2").property("born") == 1


def test_a_click_does_not_wait_for_the_big_bang(ventana):
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    ventana.send(1, screen="x", image="")
    QTest.qWait(330)
    assert not ventana.window.property("settled")
    QTest.mouseClick(ventana.window, Qt.MouseButton.LeftButton, pos=_en(ventana.find("sun:2")))
    assert ventana.requests == [("orbit.event", {"session": 1, "kind": "workspace", "id": 2})]


# ---- los gatos del fondo

def _gatos(ventana):
    return [h for h in _todos(ventana.window.contentItem()) if h.objectName().startswith("orbit-cat-")]


def _pasar(ventana, segundos):
    """Adelanta el fondo sin esperar, dejando que se carguen los que llegan."""
    from PyQt6.QtCore import QMetaObject, Q_ARG
    from shell.tests.qt_support import esperar
    for _ in range(round(segundos / 0.25)):
        QMetaObject.invokeMethod(ventana.find("orbit-cats"), "step", Q_ARG("QVariant", 0.25))
        assert esperar(lambda: all(g.property("ready") for g in _gatos(ventana)))


def test_the_cats_that_can_type_and_are_not_vetoed(monkeypatch):
    from shell.servicios.teclado import gatos
    todos = gatos.tecleadores()
    # Sin patas sueltas no se puede teclear en el aire.
    con_patas = {(gatos.cats_root() / g / "patas").as_uri() for g in gatos.available_cats()
                 if (gatos.cats_root() / g / "patas").is_dir()}
    assert len(todos) == len(con_patas) and {g["layers"] for g in todos} == con_patas
    monkeypatch.setattr(gatos, "_vetados", lambda: frozenset({gatos.cat_label("morado")}))
    assert {g["layers"] for g in todos} - {g["layers"] for g in gatos.tecleadores()} == {
        (gatos.cats_root() / "morado" / "patas").as_uri()}


def test_there_are_always_three_different_cats(ventana):
    from shell.servicios.teclado.gatos import tecleadores
    ventana.open(2, cats=tecleadores())
    ancho, alto = ventana.window.width(), ventana.window.height()
    assert all(0 < g.x() < ancho and 0 < g.y() < alto for g in _gatos(ventana))     # nacen a la vista
    vistos, relevos = set(), 0
    antes = [g.property("named") for g in _gatos(ventana)]
    for _ in range(90):
        _pasar(ventana, 2)
        ahora = [g.property("named") for g in _gatos(ventana)]
        assert len(ahora) == len(set(ahora)) == 3
        relevos += sum(a != b for a, b in zip(antes, ahora))
        vistos.update(ahora)
        antes = ahora
    assert relevos >= 6 and len(vistos) > 5


def test_a_cat_that_leaves_is_soon_another_one_in_view(ventana):
    from shell.servicios.teclado.gatos import tecleadores
    ventana.open(1, cats=tecleadores())
    ancho, alto = ventana.window.width(), ventana.window.height()
    gato = _gatos(ventana)[0]
    quien = gato.property("named")
    gato.setProperty("toX", -2 * gato.property("beyond")); gato.setProperty("dirX", -1.0); gato.setProperty("dirY", 0.0)
    _pasar(ventana, 0.25)
    assert gato.property("named") != quien
    assert not (0 < gato.x() < ancho and 0 < gato.y() < alto)       # entra desde fuera
    _pasar(ventana, 1.5)
    assert 0 < gato.x() < ancho and 0 < gato.y() < alto


def test_the_cats_type_without_anybody_touching_the_keyboard(ventana):
    from PyQt6.QtTest import QTest
    from shell.servicios.teclado.gatos import tecleadores
    ventana.open(1, cats=tecleadores())
    patas = [next(h for h in _todos(g) if h.property("leftUp") is not None) for g in _gatos(ventana)]
    alturas = [[(QTest.qWait(30), p.property("leftUp"), p.property("rightUp"))[1:] for _ in range(50)] for p in patas]
    for de_uno in alturas:
        for lado in zip(*de_uno):
            assert min(lado) < 0.3 and max(lado) > 0.7


def _artistas(ventana):
    return [h for h in _todos(ventana.window.contentItem()) if h.objectName() == "orbit-performer"]


@pytest.mark.parametrize("cuales", ["piezas", "cuadros"])
def test_with_music_they_dance_and_then_type_again(ventana, cuales):
    import time
    from PyQt6.QtTest import QTest
    from shell.qt.bridge.protocol import Message
    from shell.servicios.teclado.gatos import tecleadores
    from shell.tests.qt_support import esperar

    golpe = time.time() * 1000

    def suena():
        ventana.api._handle_push(Message(op="bar.spectrum", payload={
            "visible": False, "bars": [], "levels": [0.6] * 8, "beat": [golpe, 500]}))
    gatos = [g | {"rig": g["rig"] if cuales == "piezas" else ""} for g in tecleadores() if g["rig"]]
    suena()
    ventana.open(1, cats=gatos, dance=False)
    assert esperar(lambda: all(a.property("typing") for a in _artistas(ventana)))
    ventana.send(1, dance=True)
    assert esperar(lambda: all(g.property("dancing") for g in _gatos(ventana)))
    vistos, giros = set(), set()
    for _ in range(40):
        suena()
        QTest.qWait(30)
        for a in _artistas(ventana):
            assert not a.property("typing") and not a.property("layered")
            assert a.property("rigged") == (cuales == "piezas")
            vistos.add(a.property("source").toString()); giros.add(round(a.property("danceAngle")))
    assert min(giros) < -4 and max(giros) > 4       # a un lado y al otro
    assert len(vistos) == 3 if cuales == "piezas" else len(vistos) > 6
    _pasar(ventana, 40)                             # los relevos también bailan
    assert esperar(lambda: all(g.property("dancing") for g in _gatos(ventana)))
    ventana.send(1, dance=False)
    assert esperar(lambda: all(a.property("typing") and a.property("layered") and not a.property("danceAngle")
                               for a in _artistas(ventana)))


def test_opened_with_music_they_are_already_dancing(ventana):
    from shell.servicios.teclado.gatos import tecleadores
    from shell.tests.qt_support import esperar
    ventana.open(1, cats=tecleadores(), dance=True)
    assert len(_gatos(ventana)) == 3 and esperar(lambda: all(g.property("dancing") for g in _gatos(ventana)))


@pytest.mark.parametrize("cuantos", [0, 1, 2, 3])
def test_with_few_cats_none_is_repeated(ventana, cuantos):
    from shell.servicios.teclado.gatos import tecleadores
    ventana.open(1, cats=tecleadores()[:cuantos])
    _pasar(ventana, 60)
    assert len({g.property("named") for g in _gatos(ventana)}) == len(_gatos(ventana)) == cuantos


def test_the_cats_go_with_the_view(ventana):
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    from shell.servicios.teclado.gatos import tecleadores
    from shell.tests.qt_support import esperar
    ventana.open(1, cats=tecleadores())
    QTest.keyClick(ventana.window, Qt.Key.Key_Escape)
    assert esperar(lambda: not ventana.window.isVisible())
    assert esperar(lambda: not _gatos(ventana))
