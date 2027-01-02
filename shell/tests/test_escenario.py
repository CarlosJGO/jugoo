"""Cada ventana sale de su icono de la barra a su manera, y al cerrar vuelve a serlo."""
import json
import math
import os
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import Q_ARG, Q_RETURN_ARG, QMetaObject, QPoint, QPointF, QObject, Qt, QUrl
from PyQt6.QtQml import QJSValue, QQmlApplicationEngine, QQmlProperty, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest

from shell.qt.bridge.protocol import Message
from shell.qt.runtime.api import CenterApi
from shell.servicios.teclado.gatos import ABRE, cats_root
from shell.tests.qt_support import esperar, gui_application
from shell.tests.test_entrada_barra import ESTADO, QML
from shell.widgets.aplicaciones.radial_layout import radial_layout

VENTANAS = ("BarWindow", "StageWindow", "NotificationsWindow", "PowerWindow", "TasksWindow", "WeatherWindow", "ClockWindow", "MemoryWindow", "PinnedWindow", "AskWindow", "MediaWindow", "WorkspaceWindow",
            "NetworkWindow", "BluetoothWindow", "RadialLauncherWindow", "Main",
            "ClipboardWindow", "EmojiWindow", "SteamWindow", "NotesWindow", "TrayMenuWindow", "NotificationToastWindow",
            "VolumeOsdWindow", "AppDockWindow", "MonitorConfirmWindow", "FloatingNotes", "SpaceWindow", "CapsuleWindow")


@pytest.fixture
def jugoo():
    from shell.qt.runtime.icons_provider import ThemeIconProvider, configure_icon_theme
    from shell.qt.runtime.layer_shell import configure_layer_shell
    app = gui_application()
    configure_icon_theme()
    api = CenterApi()
    api._connected = True
    api._safe_request = Mock(return_value={"ok": True})
    api._client = Mock(connected=True, request=Mock(return_value={"ok": True}))  # nunca el Jugoo de verdad
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", api)
    engine = QQmlApplicationEngine()
    assert configure_layer_shell(engine)
    engine.addImportPath(str(QML))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    avisos = []
    engine.warnings.connect(lambda items: avisos.extend(item.toString() for item in items))
    for nombre in VENTANAS:
        engine.load(QUrl.fromLocalFile(str(QML / f"{nombre}.qml")))
    assert len(engine.rootObjects()) == len(VENTANAS), avisos
    yield SimpleNamespace(api=api, **{n: w for n, w in zip(VENTANAS, engine.rootObjects())})
    assert not avisos, avisos
    engine.deleteLater()
    api.deleteLater()
    app.processEvents()


def _barra(jugoo, **cambios):
    """La barra ya entera, sin su propia entrada."""
    estado = dict(ESTADO, weather={"visible": True, "temp": "21°", "icon": "weather-clear-symbolic"}, **cambios)
    jugoo.api._handle_push(Message(op="bar.state", payload=dict(estado, animations=False)))
    jugoo.BarWindow.setWidth(800)
    jugoo.api._handle_push(Message(op="bar.state", payload=estado))
    QTest.qWait(120)
    # The cat comes just after, on its own layer. Without a compositor, a window
    # that shows takes the keyboard from the one the test opens next.
    gato = jugoo.BarWindow.findChild(QObject, "jugoo-qt-bar-cat")
    assert esperar(lambda: gato.isVisible() == bool(estado.get("cat", {}).get("enabled")), 1000)


def _todos(item):
    yield item
    for hijo in item.childItems():
        yield from _todos(hijo)


def _icono(jugoo, nombre):
    if nombre == "workspace":  # el del escritorio por el que se pregunta
        jugoo.api._handle_push(Message(op="popup.changed", payload={"view": "workspace", "session": 1, "workspace": 3, "apps": []}))
        return next(c for c in _todos(jugoo.BarWindow.contentItem()) if isinstance(c.property("ws"), QJSValue) and c.property("ws").toVariant().get("id") == 3)
    pendientes = [jugoo.BarWindow.contentItem()]
    while (item := pendientes.pop()).objectName() not in ("bar-button:" + nombre, "bar-" + nombre):
        pendientes += item.childItems()
    return item.property("actor")


def _abrir(jugoo, vista, x=420):
    jugoo.api._handle_push(Message(op="show", payload={"view": vista, "anchor": {
        "x": 700, "y": 5, "width": 26, "height": 40, "popup_x": x, "popup_y": 62, "popup_width": 320, "popup_height": 540}}))


def _capturar(ventana, nombre):
    if carpeta := os.environ.get("JUGOO_CAPTURAS"):
        ventana.grabWindow().save(f"{carpeta}/{nombre}.png")


def _cerrar(jugoo, **extra):
    jugoo.api._handle_push(Message(op="hide", payload=extra))


PANELES = [("notifications", "NotificationsWindow", "sound"), ("network", "NetworkWindow", "network"),
           ("bluetooth", "BluetoothWindow", "bluetooth"), ("tasks", "TasksWindow", "tasks"),
           ("weather", "WeatherWindow", "weather"), ("clock", "ClockWindow", "clock"), ("memory", "MemoryWindow", "memory"),
           ("pinned", "PinnedWindow", "radial"), ("media", "MediaWindow", "media"), ("workspace", "WorkspaceWindow", "workspace"),
           ("power", "PowerWindow", "power"), ("settings", "Main", "settings")]
FUERA = {"sound", "bluetooth", "tasks", "weather", "settings"}  # su icono es la ventana mientras está abierta


def _limpio(salida):
    """Al panel no le queda nada prestado."""
    panel = salida.property("panel")
    return (not salida.property("busy") and QQmlProperty(panel, "transform").read().count() == 0
            and not QQmlProperty(panel, "layer.enabled").read())


@pytest.mark.parametrize("vista,ventana,icono", PANELES)
def test_la_ventana_sale_de_su_icono_y_al_cerrar_vuelve_a_serlo(jugoo, vista, ventana, icono):
    _barra(jugoo)
    actor, win, escena = _icono(jugoo, icono), getattr(jugoo, ventana), jugoo.StageWindow
    salida = win.findChild(QObject, "emerge")
    _abrir(jugoo, vista)
    # La ventana ya existe (el teclado es suyo), todavía sin nada que ver.
    assert win.isVisible() and salida.property("busy") and salida.property("t") == 0
    assert esperar(lambda: salida.property("t") > 0, 1500) and escena.isVisible()
    assert actor.scale() == (0 if icono in FUERA else 1)
    for cuadro in range(14):
        _capturar(escena, f"{vista}-escena-{cuadro:02}")
        _capturar(win, f"{vista}-ventana-{cuadro:02}")
        QTest.qWait(14)
    assert esperar(lambda: not escena.isVisible() and _limpio(salida), 3000)
    assert win.isVisible() and actor.scale() == (0 if icono in FUERA else 1)
    _cerrar(jugoo)
    assert win.isVisible() and salida.property("leaving")
    for cuadro in range(10):
        _capturar(escena, f"{vista}-vuelta-escena-{cuadro:02}")
        _capturar(win, f"{vista}-vuelta-ventana-{cuadro:02}")
        QTest.qWait(14)
    assert esperar(lambda: not win.isVisible(), 3000)
    assert actor.scale() == 1 and _limpio(salida) and not escena.isVisible()


def test_la_foto_del_icono_sigue_viva_al_cerrar(jugoo):
    """Qt 6.8 destruye la captura tras el aviso: la ventana se quedaba abierta, vacía y borrosa."""
    _barra(jugoo)
    salida = jugoo.Main.findChild(QObject, "emerge")
    _abrir(jugoo, "settings")
    assert esperar(lambda: _limpio(salida), 3000)
    jugoo.BarWindow.releaseResources()  # vacía la caché de imágenes que nadie usa
    QTest.qWait(50)
    _cerrar(jugoo)
    fotos, pendientes = [], [jugoo.StageWindow.contentItem()]
    while pendientes:
        item = pendientes.pop()
        pendientes += item.childItems()
        fuente = item.property("source")
        if isinstance(fuente, QUrl) and fuente.scheme() == "itemgrabber":
            fotos.append(item.implicitWidth())
    assert fotos and all(ancho > 0 for ancho in fotos)
    assert esperar(lambda: not jugoo.Main.isVisible(), 3000)


SIN_ICONO = [("search", "Main"), ("clipboard", "ClipboardWindow"), ("emoji", "EmojiWindow"), ("steam", "SteamWindow"), ("notes", "NotesWindow"), ("ask", "AskWindow")]


@pytest.mark.parametrize("vista,ventana", SIN_ICONO)
def test_las_que_no_tienen_icono_tambien_van_y_vuelven(jugoo, vista, ventana):
    _barra(jugoo)
    win = getattr(jugoo, ventana)
    salida = win.findChild(QObject, "emerge")
    _abrir(jugoo, vista)
    assert win.isVisible() and salida.property("busy") and salida.property("target") == vista
    assert not jugoo.StageWindow.isVisible()
    # La primera vez la ventana aún no tiene tamaño: el acto lo lee del panel, no lo copia.
    acto, panel = salida.property("act"), salida.property("panel")
    assert esperar(lambda: acto.property("pw") == panel.width() > 100, 1000)
    if vista == "steam":
        assert acto.property("columns") * acto.property("rows") < 150
    for cuadro in range(14):
        _capturar(win, f"{vista}-{cuadro:02}")
        QTest.qWait(20)
    assert esperar(lambda: _limpio(salida), 3000) and win.isVisible()
    _cerrar(jugoo)
    assert win.isVisible() and salida.property("leaving")
    assert esperar(lambda: not win.isVisible(), 3000) and _limpio(salida)
    _abrir(jugoo, vista)
    QTest.qWait(80)
    _cerrar(jugoo, immediate=True)  # al elegir algo para pegar no hay despedida
    assert not win.isVisible() and _limpio(salida)


def test_los_emojis_solo_crean_los_que_se_ven_y_siguen_al_desplazarse(jugoo):
    _barra(jugoo)
    win = jugoo.EmojiWindow
    _abrir(jugoo, "emoji")
    todos = [{"glyph": chr(0x1F300 + n), "name": str(n)} for n in range(1900)]
    QTest.qWait(700)  # al abrirse carga los suyos: ninguno
    win.setProperty("visibleModel", todos)
    QTest.qWait(100)
    rejilla = win.findChild(QObject, "emojiGrid")
    campo, columnas, alto = rejilla.parentItem(), win.property("columns"), rejilla.property("cellHeight")

    def casillas():
        return {i.property("index"): i for i in rejilla.property("contentItem").childItems() if i.property("index") is not None and i.isVisible()}
    assert 0 < len(casillas()) < 400
    assert campo.height() == -(-1900 // columnas) * alto
    for indice in (0, 700, 1899, 350):
        win.setProperty("selectedIndex", indice)
        win.metaObject().invokeMethod(win, "ensureSelectedVisible")
        QTest.qWait(40)
        casilla = casillas()[indice]
        assert casilla.mapToItem(campo, QPointF(0, 0)).y() == indice // columnas * alto
        arriba = casilla.mapToItem(win.contentItem(), QPointF(0, 0)).y()
        assert 0 < arriba < win.height() - alto + 1
    win.setProperty("visibleModel", todos[:3])  # al filtrar
    win.setProperty("selectedIndex", 0)
    QTest.qWait(40)
    assert set(casillas()) == {0, 1, 2} and casillas()[0].mapToItem(campo, QPointF(0, 0)).y() == 0


def test_las_reglas_de_hyprland_casan_con_el_titulo_entero():
    """Qt añade « — Jugoo Qt Center» y Hyprland compara el título completo."""
    import re
    reglas = (Path(__file__).parents[2] / "packaging/hyprland/jugoo_windowrules.lua").read_text()
    for nombre, titulo in (("CLIPBOARD", "Clipboard"), ("EMOJI", "Emoji"), ("NOTIFICATIONS", "Notifications")):
        patron = re.search(rf'"SHELL-QT-{nombre}", "([^"]+)"', reglas)[1]
        assert re.fullmatch(patron, f"Jugoo Qt {titulo} — Jugoo Qt Center")
    nacen_sin_desenfoque = re.search(r'"SHELL-QT-EMERGE",\n\s*match = \{ title = "([^"]+)"', reglas)[1]
    for titulo in ("Center", "Clipboard — Jugoo Qt Center", "Emoji — Jugoo Qt Center", "Notification Toast Slot 0 — Jugoo Qt Center"):
        assert re.fullmatch(nacen_sin_desenfoque, f"Jugoo Qt {titulo}")


def test_la_busqueda_y_configuracion_comparten_ventana_pero_no_acto(jugoo):
    _barra(jugoo)
    salida, engranaje = jugoo.Main.findChild(QObject, "emerge"), _icono(jugoo, "settings")
    _abrir(jugoo, "settings")
    assert salida.property("target") == "settings" and esperar(lambda: _limpio(salida), 3000)
    lugar = salida.property("place").toVariant()
    pantalla = jugoo.BarWindow.screen().size()
    # El engranaje rueda por el borde de la ventana, no por la barra.
    assert lugar["window"]["x"] == round((pantalla.width() - 1060) / 2)
    assert lugar["window"]["y"] >= round((pantalla.height() - 588) / 2)
    _cerrar(jugoo)
    QTest.qWait(40)
    _abrir(jugoo, "search")  # a mitad de la vuelta
    assert salida.property("target") == "search" and engranaje.scale() == 1
    assert esperar(lambda: _limpio(salida), 3000) and jugoo.Main.isVisible()


def test_el_menu_de_bandeja_baja_como_una_persiana_y_sube_con_sus_filas(jugoo):
    _barra(jugoo)
    win = jugoo.TrayMenuWindow
    salida = win.findChild(QObject, "emerge")
    fila = {"id": 1, "label": "Salir", "separator": False, "enabled": True, "toggle": "", "checked": False, "icon": "", "submenu": False, "children": []}
    menu = {"visible": True, "address": "a", "anchor": [300, 5, 24, 40], "bar_bottom": 52, "generation": 1, "items": [fila, dict(fila, id=2)]}
    jugoo.api._handle_push(Message(op="bar.menu", payload=menu))
    assert win.isVisible() and salida.property("target") == "tray"
    assert esperar(lambda: _limpio(salida), 3000)
    jugoo.api._handle_push(Message(op="bar.menu", payload={"visible": False}))
    assert win.isVisible() and salida.property("leaving") and win.property("items").toVariant()
    assert esperar(lambda: not win.isVisible(), 3000)


@pytest.mark.parametrize("susurro", [False, True])
def test_un_aviso_llega_como_carta_y_se_va(jugoo, susurro):
    from shell.tests.qt_support import gui_application
    avisos = lambda: [w for w in gui_application().topLevelWindows() if w.objectName().startswith("jugoo-qt-notification-toast-") and w.isVisible()]
    datos = {"card_height": 36 if susurro else 96, "width": 340, "whisper": susurro}
    jugoo.api._handle_push(Message(op="notifications.toasts", payload=dict(datos, items=[{"id": 1, "slot": 0, "summary": "Hola", "body": "Qué tal", "app_name": "Correo"}])))
    [carta] = avisos()
    escena = carta.findChild(QObject, "letter")
    assert escena.property("busy")
    for cuadro in range(12):
        _capturar(carta, f"aviso-{int(susurro)}-{cuadro:02}")
        QTest.qWait(24)
    assert esperar(lambda: not escena.property("busy"), 3000)
    assert escena.property("card").opacity() == 1 and QQmlProperty(escena.property("card"), "transform").read().count() == 0
    jugoo.api._handle_push(Message(op="notifications.toasts", payload=dict(datos, items=[])))
    assert avisos() and escena.property("leaving")
    for cuadro in range(12):
        _capturar(carta, f"aviso-{int(susurro)}-vuelta-{cuadro:02}")
        QTest.qWait(24)
    assert esperar(lambda: not avisos(), 3000)


@pytest.mark.parametrize("cielo", ["clear-night", "showers", "snow", "storm", "fog"])
def test_el_clima_sale_como_este_el_cielo(jugoo, cielo):
    _barra(jugoo)
    jugoo.api._handle_push(Message(op="bar.state", payload=dict(
        ESTADO, weather={"visible": True, "temp": "9°", "icon": f"weather-{cielo}-symbolic"})))
    QTest.qWait(60)
    salida = jugoo.WeatherWindow.findChild(QObject, "emerge")
    _abrir(jugoo, "weather")
    assert esperar(lambda: salida.property("t") > 0, 1500)
    for cuadro in range(12):
        _capturar(jugoo.WeatherWindow, f"cielo-{cielo}-{cuadro:02}")
        QTest.qWait(14)
    assert esperar(lambda: _limpio(salida), 3000)


def test_la_red_se_vuelve_antena_mientras_esta_abierta(jugoo):
    _barra(jugoo)
    boton = _icono(jugoo, "network").parentItem()
    _abrir(jugoo, "network")
    assert esperar(lambda: boton.property("disguise") == "jugoo-antenna-symbolic", 1500)
    QTest.qWait(900)
    assert boton.property("disguise") and (Path(QML).parents[1] / "assets/icons/jugoo-antenna-symbolic.svg").is_file()
    _cerrar(jugoo)
    assert esperar(lambda: not jugoo.NetworkWindow.isVisible(), 3000) and boton.property("disguise") == ""


def test_cerrar_a_medias_da_la_vuelta_y_reabrir_tambien(jugoo):
    _barra(jugoo)
    salida, actor = jugoo.TasksWindow.findChild(QObject, "emerge"), _icono(jugoo, "tasks")
    _abrir(jugoo, "tasks")
    assert esperar(lambda: salida.property("t") > 0.3, 1500)
    _cerrar(jugoo)
    assert salida.property("leaving") and jugoo.TasksWindow.isVisible()
    QTest.qWait(40)
    _abrir(jugoo, "tasks")
    assert not salida.property("leaving")
    assert esperar(lambda: _limpio(salida), 3000) and jugoo.TasksWindow.isVisible()
    _cerrar(jugoo)
    assert esperar(lambda: not jugoo.TasksWindow.isVisible(), 3000) and actor.scale() == 1


def test_pasar_de_una_a_otra_no_pierde_ningun_icono(jugoo):
    _barra(jugoo)
    for vista, _ventana, _icono_ in PANELES[:6]:
        _abrir(jugoo, vista)
        QTest.qWait(130)
    assert not any(getattr(jugoo, v).isVisible() for _, v, _i in PANELES[:5])
    _cerrar(jugoo, immediate=True)
    assert esperar(lambda: not jugoo.StageWindow.isVisible(), 3000)
    assert all(_icono(jugoo, i).scale() == 1 for _, _v, i in PANELES)


def test_la_ventana_se_abre_aunque_el_icono_no_llegue(jugoo):
    _barra(jugoo)
    jugoo.StageWindow.setProperty("seen", True)
    _abrir(jugoo, "power")
    jugoo.StageWindow.setProperty("seen", True)  # como si nunca llegara a pintarse
    salida = jugoo.PowerWindow.findChild(QObject, "emerge")
    assert esperar(lambda: _limpio(salida), 3000) and salida.property("t") == 1
    assert esperar(lambda: not jugoo.StageWindow.isVisible(), 3000)  # y la capa no se queda puesta


@pytest.mark.parametrize("cambios", [{"retract": 52}, {"theme": {"animation": {"enabled": False, "duration": 160}}}])
def test_sin_barra_o_sin_animaciones_nada_espera(jugoo, cambios):
    _barra(jugoo, **cambios)
    _abrir(jugoo, "power")
    salida = jugoo.PowerWindow.findChild(QObject, "emerge")
    assert not salida.property("busy") and salida.property("t") == 1 and not jugoo.StageWindow.isVisible()
    _cerrar(jugoo)
    assert not salida.property("leaving") and esperar(lambda: not jugoo.PowerWindow.isVisible(), 2000)
    if "theme" in cambios:
        jugoo.api._handle_push(Message(op="theme.changed", payload={"animation": {"enabled": True, "duration": 160}}))


def _capturar_varias(ventana, nombre, cuadros=12):
    for cuadro in range(cuadros):
        _capturar(ventana, f"{nombre}-{cuadro:02}")
        QTest.qWait(18)


def _prestado(solo):
    tarjeta = solo.property("card")
    return (solo.property("busy") or QQmlProperty(tarjeta, "layer.enabled").read()
            or QQmlProperty(tarjeta, "transform").read().count() or tarjeta.opacity() != 1)


@pytest.mark.parametrize("clase", ["volume", "brightness"])
def test_el_volumen_sube_como_un_ecualizador_y_el_brillo_como_un_sol(jugoo, clase):
    win = jugoo.VolumeOsdWindow
    medidor = win.findChild(QObject, "meter")

    def nivel(visible, percent, **extra):
        jugoo.api._handle_push(Message(op="volume.osd", payload=dict(visible=visible, percent=percent, kind=clase, muted=False, device="Altavoces", animations=True, **extra)))
    nivel(True, 60)
    assert win.isVisible() and medidor.property("busy") and medidor.property("sun") == (clase == "brightness")
    _capturar_varias(win, f"osd-{clase}")
    assert esperar(lambda: not _prestado(medidor), 2000)
    nivel(True, 65)
    assert not medidor.property("busy")  # otro toque de volumen no lo repite
    nivel(False, 65)
    assert win.isVisible() and medidor.property("leaving")
    QTest.qWait(60)
    a_medias = medidor.property("t")
    nivel(True, 70)  # se vuelve a tocar mientras se iba: sigue desde ahí
    assert medidor.property("t") >= a_medias - 0.2 and not medidor.property("leaving")
    assert esperar(lambda: not _prestado(medidor), 2000)
    nivel(False, 70)
    _capturar_varias(win, f"osd-{clase}-vuelta")
    assert esperar(lambda: not win.isVisible(), 2000)


def test_el_muelle_de_apps_pone_antes_las_tablas_de_junto_al_raton(jugoo):
    win = jugoo.AppDockWindow
    apps = [{"key": k, "name": k, "icon": k, "count": 1, "focused": False, "tooltip": k} for k in ("folder", "firefox", "kitty", "steam", "obs")]
    jugoo.api._apply_dock({"dock": {"enabled": True, "top": 55, "fullscreen": False, "apps": apps}})
    muelle, panel = win.findChild(QObject, "pier"), win.findChild(QObject, "dock-panel")
    assert win.isVisible() and not panel.isVisible()
    win.setProperty("opened", True)
    assert esperar(panel.isVisible, 1000) and muelle.property("planks") == len(apps)
    muelle.setProperty("from", 0)
    tramo = lambda y: muelle.metaObject().invokeMethod(muelle, "own", Q_RETURN_ARG("QVariant"), Q_ARG("QVariant", y))
    if muelle.property("busy"):
        assert tramo(0) > tramo(panel.height())
    _capturar_varias(win, "muelle", 10)
    assert esperar(lambda: not _prestado(muelle), 2000) and win.property("progress") == 1
    win.setProperty("opened", False)
    _capturar_varias(win, "muelle-vuelta", 8)
    assert esperar(lambda: not panel.isVisible(), 2000)


@pytest.mark.parametrize("mantener", [False, True])
def test_quitar_un_monitor_es_desenchufarlo(jugoo, mantener):
    win = jugoo.MonitorConfirmWindow
    cable = win.findChild(QObject, "cable")
    jugoo.api._safe_request = Mock(return_value={"ok": True, "token": "t", "name": "HDMI-A-1", "seconds": 15})
    jugoo.api.disableMonitor("HDMI-A-1")
    assert esperar(win.isVisible, 2000) and cable.property("busy")
    _capturar_varias(win, "enchufe", 26)
    assert esperar(lambda: not _prestado(cable), 2000)
    win.metaObject().invokeMethod(win, "resolve", Q_ARG("QVariant", mantener))
    assert cable.property("leaving") and cable.property("falls") == mantener
    _capturar_varias(win, f"enchufe-{'fuera' if mantener else 'vuelve'}", 20)
    assert esperar(lambda: not win.isVisible(), 2000)


@pytest.mark.parametrize("texto", ["", "Comprar pan"])
def test_una_nota_suelta_se_clava_y_vacia_acaba_en_una_bola(jugoo, texto):
    from shell.servicios.notas.service import STYLE
    from shell.tests.qt_support import gui_application
    notas = lambda: [w for w in gui_application().topLevelWindows() if w.objectName().startswith("jugoo-qt-quick-note-") and w.isVisible()]
    nota = {"id": "ab12", "title": "", "text": texto, "ephemeral": not texto, "group": "", "color": "",
            "style": dict(STYLE, paper="#fff3b0")}
    empujar = lambda sueltas: jugoo.api._handle_push(Message(op="notes.changed", payload={"notes": [nota], "session": 1, "detached": sueltas}))
    empujar([{"note": nota, "token": "x", "x": 20, "y": 80}])
    [win] = notas()
    clavo = win.findChild(QObject, "nail")
    assert clavo.property("busy") and win.findChild(QObject, "floating-note-editor").property("focus")
    _capturar_varias(win, "nota", 22)
    assert esperar(lambda: not _prestado(clavo), 2000)
    empujar([])
    assert notas() and clavo.property("leaving") and clavo.property("balled") == (not texto)
    _capturar_varias(win, "nota-cae" if texto else "nota-bola", 5)
    assert esperar(lambda: not notas(), 2000)


def _radial(jugoo, sesion, visible, **extra):
    ancho, alto = jugoo.BarWindow.screen().size().width(), jugoo.BarWindow.screen().size().height()
    jugoo.api._handle_push(Message(op="radial.state", payload=dict(
        session=sesion, visible=visible, duration=190, monitor=dict(x=0, y=0, width=ancho, height=alto),
        layout=asdict(radial_layout(8, ancho, alto)),
        apps=[dict(id=f"app-{n}", name=f"App {n}", icon="utilities-terminal") for n in range(8)], **extra)))


def _avisos_radial(jugoo):
    return [c.args[1]["visible"] for c in jugoo.api._safe_request.call_args_list
            if c.args[0] == "radial.event" and c.args[1]["kind"] == "finished"]


def test_el_cohete_despega_llega_al_menu_y_vuelve(jugoo):
    _barra(jugoo)
    win, cohete = jugoo.RadialLauncherWindow, _icono(jugoo, "radial")
    _radial(jugoo, 1, True)
    assert win.isVisible() and win.property("opening")  # responde desde el principio
    assert esperar(lambda: cohete.scale() == 0, 1000)
    for cuadro in range(26):
        _capturar(win, f"radial-{cuadro:02}")
        QTest.qWait(12)
    assert esperar(lambda: _avisos_radial(jugoo) == [True], 1000)
    assert win.property("flown") == 1 and win.property("progress") == 1 and cohete.scale() == 0
    _radial(jugoo, 1, False)
    for cuadro in range(12):
        _capturar(win, f"radial-vuelta-{cuadro:02}")
        QTest.qWait(12)
    assert esperar(lambda: not win.isVisible(), 1000)
    assert _avisos_radial(jugoo) == [True, False] and cohete.scale() == 1


def test_el_cohete_aguanta_abrir_y_cerrar_deprisa(jugoo):
    _barra(jugoo)
    win, cohete = jugoo.RadialLauncherWindow, _icono(jugoo, "radial")
    _radial(jugoo, 1, True)
    QTest.qWait(80)
    _radial(jugoo, 1, False)
    QTest.qWait(30)
    _radial(jugoo, 2, True)  # reabierto mientras volvía
    assert esperar(lambda: win.property("progress") == 1 and win.property("flown") == 1, 2000)
    _radial(jugoo, 2, False, immediate=True)
    assert not win.isVisible() and cohete.scale() == 1


def _disparos(jugoo):
    return [c.args[1]["id"] for c in jugoo.api._safe_request.call_args_list
            if c.args[0] == "radial.event" and c.args[1]["kind"] == "activate"]


def _abrir_radial(jugoo, sesion=1, frenar=True):
    """Abierto del todo, con los sonidos apuntados en vez de oídos."""
    jugoo.api._revolver = Mock()
    _radial(jugoo, sesion, True)
    win = jugoo.RadialLauncherWindow
    sonidos = jugoo.api._revolver.play
    assert esperar(lambda: win.property("progress") == 1, 2000)
    assert win.property("entry") < 0 or not frenar  # ya responde, y el tambor aún gira con su sonido
    assert not frenar or esperar(lambda: win.property("entry") == 0, 1000)
    assert [c.args[0] for c in sonidos.call_args_list] == ["arm", "spin"]
    sonidos.reset_mock()
    return win, lambda: [c.args[0] for c in sonidos.call_args_list]


def test_el_tambor_gira_hasta_poner_la_app_a_la_derecha(jugoo):
    _barra(jugoo)
    win, sonidos = _abrir_radial(jugoo)
    ocho = 2 * math.pi / 8
    antes = win.property("spin")
    QTest.keyClick(win, Qt.Key.Key_Down)
    assert win.property("selected") == 1
    assert esperar(lambda: win.property("turn") == win.property("aimed"), 1000)
    assert win.property("spin") == pytest.approx(antes - ocho)
    assert sonidos() == ["change"]  # uno por app, cuando encaja
    # Tecla mantenida: sigue girando hacia el mismo lado, también al pasar por la última.
    for _ in range(9):
        QTest.keyClick(win, Qt.Key.Key_Down)
        QTest.qWait(15)
    assert esperar(lambda: win.property("turn") == win.property("aimed"), 1000)
    assert win.property("selected") == 2 and win.property("spin") == pytest.approx(antes - 10 * ocho)
    assert _disparos(jugoo) == [] and win.property("aim") == 0


def test_apuntar_no_gira_y_pulsar_otra_lleva_el_canon_hasta_ella(jugoo):
    _barra(jugoo)
    win, sonidos = _abrir_radial(jugoo)
    centro = win.property("geometry").toVariant()
    x, y = centro["center_x"], centro["center_y"]
    abajo = QPoint(round(x), round(y + 55))  # la tercera, a dos recámaras de la elegida
    QTest.mouseMove(win, abajo)
    assert win.property("pointed") == 2 and win.property("selected") == 0 and sonidos() == []
    quieto = win.property("spin")
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=abajo)
    assert win.property("selected") == 2 and _disparos(jugoo) == []  # primero gira el cañón
    QTest.keyClick(win, Qt.Key.Key_Down)  # con el gatillo apretado ya no se cambia
    assert win.property("selected") == 2
    assert esperar(lambda: _disparos(jugoo) == ["app-2"], 1000)
    assert sonidos()[-2:] == ["change", "shot"] and win.property("fired")
    assert win.property("aim") == pytest.approx(math.pi / 2, abs=0.02)
    assert win.property("spin") == pytest.approx(quieto, abs=0.02)  # la app no se movió
    _radial(jugoo, 1, False)
    for cuadro in range(12):
        _capturar(win, f"disparo-{cuadro:02}")
        QTest.qWait(12)
    assert esperar(lambda: not win.isVisible(), 1000)
    assert sonidos().count("shot") == 1 and _icono(jugoo, "radial").scale() == 1
    win, sonidos = _abrir_radial(jugoo, 2)  # recargado, y donde se quedó
    assert not win.property("fired") and win.property("selected") == 2


@pytest.mark.parametrize("frenar", [True, False])
def test_enter_dispara_la_elegida_hacia_el_cursor(jugoo, frenar):
    _barra(jugoo)
    win, sonidos = _abrir_radial(jugoo, frenar=frenar)  # también antes de que el tambor pare
    centro = win.property("geometry").toVariant()
    QTest.mouseMove(win, QPoint(round(centro["center_x"] - 200), round(centro["center_y"] - 200)))
    QTest.keyClick(win, Qt.Key.Key_Return)
    assert esperar(lambda: _disparos(jugoo) == ["app-0"], 1000)
    assert sonidos()[-1] == "shot" and win.property("aim") == pytest.approx(-3 * math.pi / 4, abs=0.02)
    assert math.cos(win.property("spin") - math.pi / 2 - win.property("aim")) == pytest.approx(1)


def test_escape_mientras_gira_no_dispara(jugoo):
    _barra(jugoo)
    win, sonidos = _abrir_radial(jugoo)
    centro = win.property("geometry").toVariant()
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=QPoint(round(centro["center_x"] - 55), round(centro["center_y"])))
    QTest.keyClick(win, Qt.Key.Key_Escape)
    QTest.qWait(500)
    assert _disparos(jugoo) == [] and "shot" not in sonidos()


def test_scratch_se_abre_de_un_zarpazo_y_se_cose_al_cerrar(jugoo):
    zarpa = QML.parents[1] / "assets/cat/keyboard/demonio_negro/zarpazo/1.svg"
    _barra(jugoo, cat={"enabled": True, "source": "", "paw": zarpa.as_uri()})
    capa, garra = jugoo.SpaceWindow, jugoo.SpaceWindow.findChild(QObject, "claw")
    assert garra.property("paw").toLocalFile() == str(zarpa)
    cambia = jugoo.api.spaceChanged.emit
    cambia("minimizados", "", True)
    assert not capa.isVisible()  # ese no es suyo
    for abre in (True, False):
        cambia("scratch", "", abre)
        assert capa.isVisible() and esperar(lambda: garra.property("busy"), 1000)
        assert garra.property("leaving") is not abre
        QTest.qWait(120)
        _capturar(capa, f"zarpazo-{'abre' if abre else 'cierra'}")
        assert esperar(lambda: not capa.isVisible(), 3000) and not garra.property("busy")
    # Dos veces seguidas: se da la vuelta donde iba, sin empezar otra vez.
    cambia("scratch", "", True)
    assert esperar(lambda: garra.property("t") > 0.3 and garra.property("busy"), 1000)
    cambia("scratch", "", False)
    assert garra.property("leaving") and 0.3 < garra.property("t") < 1
    assert esperar(lambda: not capa.isVisible(), 3000)


def test_quien_tiene_rayo_abre_scratch_disparando(jugoo):
    zarpa = QML.parents[1] / "assets/cat/keyboard/demonio_negro/zarpazo/1.svg"
    _barra(jugoo, cat={"enabled": True, "source": "", "paw": zarpa.as_uri(), "ray": "#4FC3FF"})
    capa, garra = jugoo.SpaceWindow, jugoo.SpaceWindow.findChild(QObject, "claw")
    assert garra.property("shoots") and garra.property("ms") > 300
    for abre in (True, False):
        jugoo.api.spaceChanged.emit("scratch", "", abre)
        assert esperar(lambda: garra.property("busy"), 1000) and not garra.property("drawn")
        QTest.qWait(200)
        _capturar(capa, f"rayo-{'abre' if abre else 'cierra'}")
        assert esperar(lambda: not capa.isVisible(), 3000) and not garra.property("busy")


def test_cada_apertura_es_de_alguna_mascota():
    archivos = {p.stem for p in (QML / "stage/openings").glob("*.qml")} - {"Opening"}
    assert archivos == set(ABRE.values())
    assert all((cats_root() / gato).is_dir() for gato in ABRE)


@pytest.mark.parametrize("apertura", sorted(set(ABRE.values())))
def test_sin_garras_lo_tapa_todo_y_al_irse_no_deja_nada(jugoo, apertura):
    _barra(jugoo, cat={"enabled": True, "source": "", "opening": apertura})
    capa, acto = jugoo.SpaceWindow, jugoo.SpaceWindow.findChild(QObject, "claw")
    capa.resize(1280, 720)

    def en(t, nombre):
        acto.setProperty("t", t)
        foto = capa.grabWindow()
        if carpeta := os.environ.get("JUGOO_CAPTURAS"):
            foto.save(f"{carpeta}/{apertura}-{nombre}-{round(t * 100):03}.png")
        ancho, alto = foto.width(), foto.height()
        return [foto.pixelColor(x * (ancho - 1) // 24, y * (alto - 1) // 14) for x in range(25) for y in range(15)]

    for abre in (True, False):
        jugoo.api.spaceChanged.emit("scratch", "", abre)
        assert esperar(lambda: acto.property("busy"), 1000) and not acto.property("drawn")
        for t in (.1, .2, .3, .4, .5) if os.environ.get("JUGOO_CAPTURAS") else ():
            en(t, "abre" if abre else "cierra")
        if abre:  # cuando Hyprland ya lo enseña, no queda ni un hueco
            assert {c.name() for c in en(.625, "abre")} == {"#07070b"}
        assert esperar(lambda: not capa.isVisible() and not acto.property("busy"), 3000)


def test_sin_animaciones_scratch_no_espera_a_nadie(jugoo):
    avisos = []
    jugoo.api.spacesReady.connect(avisos.append)
    _barra(jugoo)
    for acto, espacio in (("claw", "scratch"), ("invaders", "gaming"), ("chord", "Musica")):
        jugoo.SpaceWindow.findChild(QObject, acto).setProperty("still", True)
        jugoo.api.spaceChanged.emit(espacio, "", True)
        assert not jugoo.SpaceWindow.isVisible()
    assert avisos == [False]


@pytest.mark.parametrize("espacio, acto", [("gaming", "invaders"), ("Musica", "chord")])
def test_gaming_y_musica_lo_tapan_todo_mientras_hyprland_cambia(jugoo, espacio, acto):
    _barra(jugoo)
    capa, manada = jugoo.SpaceWindow, jugoo.SpaceWindow.findChild(QObject, acto)
    oscuro = []  # cuándo puede cambiar Hyprland: todo tapado, una sola vez
    jugoo.api.spaceDark.connect(lambda: oscuro.append((manada.property("out"), manada.property("t"))))
    cambia = jugoo.api.spaceChanged.emit
    for entra in (True, False):
        cambia(espacio, "", entra)
        assert capa.isVisible() and esperar(lambda: manada.property("busy"), 1000)
        assert manada.property("out") is not entra
        for cuadro in range(4):
            QTest.qWait(60)
            _capturar(capa, f"{espacio}-{'entra' if entra else 'sale'}-{cuadro}")
        assert esperar(lambda: not capa.isVisible(), 3000)
        assert len(oscuro) == 1 and oscuro[0][0] is not entra
        cuando = oscuro.pop()[1]
        assert cuando >= manada.property("full") if entra else manada.property("shut") <= 1 - cuando < 0.6
    # Si vuelve antes de estar tapado (gaming sin juegos), da la vuelta.
    cambia(espacio, "", True)
    assert esperar(lambda: manada.property("t") > 0.05 and manada.property("busy"), 1000)
    cambia(espacio, "", False)
    assert manada.property("leaving") and not manada.property("out")
    assert esperar(lambda: not capa.isVisible(), 3000)
    # De un espacio con animación a otro: manda el último.
    cambia(espacio, "", True)
    QTest.qWait(60)
    cambia("scratch", "", True)
    garra = capa.findChild(QObject, "claw")
    assert esperar(lambda: garra.property("busy"), 1000) and not manada.property("busy")
    assert esperar(lambda: not capa.isVisible(), 3000)


def test_qml_no_se_queda_con_la_pantalla(jugoo):
    """Lo que devuelve un slot es de QML, y su limpieza de memoria borraría la pantalla de Qt."""
    from PyQt6.QtGui import QGuiApplication
    from PyQt6.QtQml import QQmlEngine, qmlEngine
    _barra(jugoo)
    jugoo.api.spaceChanged.emit("scratch", "", True)
    assert esperar(lambda: not jugoo.SpaceWindow.isVisible(), 3000)
    assert (QQmlEngine.objectOwnership(QGuiApplication.primaryScreen())
            == QQmlEngine.ObjectOwnership.CppOwnership)
    qmlEngine(jugoo.SpaceWindow).collectGarbage()
    QTest.qWait(50)
    assert QGuiApplication.screens() and jugoo.SpaceWindow.screen().size().width() > 0


def _capsulas(jugoo, *movimientos):
    pantalla = jugoo.BarWindow.screen()
    esquina = pantalla.geometry()
    sitio = lambda r: r and [r[0] + esquina.x(), r[1] + esquina.y(), *r[2:]]
    jugoo.api.capsulesMoved.emit(pantalla.name(), json.dumps(
        [{"address": a, "from": sitio(de), "to": sitio(a_donde)} for a, de, a_donde in movimientos]))


def _bola(jugoo, direccion):
    return next((i for i in jugoo.CapsuleWindow.contentItem().childItems()
                 if i.objectName() == "capsule:" + direccion), None)


def test_las_minimizadas_viajan_en_capsulas(jugoo):
    _barra(jugoo)
    capa, abiertas = jugoo.CapsuleWindow, []
    jugoo.api.capsuleOpened.connect(abiertas.append)
    # Se va a la barra: nadie tiene que enseñar nada.
    _capsulas(jugoo, ("0xa1", [0, 40, 400, 300], None))
    assert capa.isVisible() and _bola(jugoo, "0xa1").property("held") == 1
    assert esperar(lambda: not capa.isVisible(), 2500) and not abiertas
    # Se abre el espacio: cada una avisa al abrirse, y la capa se va cuando acaban todas.
    _capsulas(jugoo, ("0xa1", None, [0, 40, 400, 300]), ("0xa2", None, [400, 40, 400, 300]))
    assert esperar(lambda: len(abiertas) == 2, 2500) and sorted(abiertas) == ["0xa1", "0xa2"]
    assert esperar(lambda: not capa.isVisible(), 2500) and capa.property("count") == 0


def test_varias_capsulas_que_acaban_a_la_vez_no_dejan_la_capa(jugoo):
    _barra(jugoo)
    _capsulas(jugoo, ("0xa1", [0, 40, 400, 300], None), ("0xa2", [400, 40, 400, 300], None))
    assert esperar(lambda: _bola(jugoo, "0xa2").property("busy"), 1000)
    for direccion in ("0xa1", "0xa2"):
        QMetaObject.invokeMethod(_bola(jugoo, direccion), "end")
    QTest.qWait(30)
    assert not jugoo.CapsuleWindow.isVisible()


def test_una_capsula_se_da_la_vuelta_en_el_aire(jugoo):
    _barra(jugoo)
    _capsulas(jugoo, ("0xa1", [0, 400, 400, 300], None))
    assert esperar(lambda: 0.2 < _bola(jugoo, "0xa1").property("f") < 0.9, 1500)
    antes = _bola(jugoo, "0xa1").property("cy")
    _capsulas(jugoo, ("0xa1", None, [0, 400, 400, 300]))
    assert jugoo.CapsuleWindow.property("count") == 1
    assert abs(_bola(jugoo, "0xa1").property("cy") - antes) < 60
    assert esperar(lambda: not jugoo.CapsuleWindow.isVisible(), 2500)
