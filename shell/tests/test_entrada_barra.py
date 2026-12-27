"""La barra se arma por piezas al aparecer y después no queda nada de la animación."""
import os
from pathlib import Path
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QObject, QUrl
from PyQt6.QtQml import QQmlApplicationEngine, QQmlProperty, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest

from shell.qt.bridge.protocol import Message
from shell.qt.runtime.api import CenterApi
from shell.tests.qt_support import gui_application
from shell.tests.test_qt_bar import bar  # noqa: F401  (fixture)

QML = Path(__file__).resolve().parents[1] / "qt" / "qml"
ESTADO = {
    "enabled": True, "animations": True, "height": 52, "media": {"title": "Terminal", "subtitle": "~", "icon": "utilities-terminal"},
    "cat": {"enabled": True, "source": (QML.parents[1] / "assets/cat/keyboard/morado/idle/1.svg").as_uri()}, "downloads": {},
    "clock": {"time": "10:30", "date": "mié 23 dic"}, "tasks": {"count": 2, "status": "alive"},
    "stats": {"display_mode": "detailed", "cpu": 20, "temperature": 50, "memory": 40, "used": 4 * 1024**3},
    "tray": [{"id": "a", "rank": 0, "icon": "image://themeIcon/mail-unread", "tooltip": "", "attention": False}],
    "sound": {"icon": "audio-speakers-symbolic"}, "network": {"icon": "network-wired-symbolic", "state": "connected"},
    "bluetooth": {"icon": "bluetooth-active-symbolic", "state": "connected"}, "battery": {"visible": True, "percent": 80},
    "workspaces": [{"id": n, "name": str(n), "label": str(n), "active": n == 1, "icons": [], "accent": "", "empty_icon": ""} for n in (1, 2, 3)],
}


@pytest.fixture
def barra():
    from shell.qt.runtime.icons_provider import ThemeIconProvider, configure_icon_theme
    from shell.qt.runtime.layer_shell import configure_layer_shell
    app = gui_application()
    configure_icon_theme()
    api = CenterApi()
    api._connected = True
    api._safe_request = Mock(return_value={"ok": True})
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", api)
    engine = QQmlApplicationEngine()
    assert configure_layer_shell(engine)
    engine.addImportPath(str(QML))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    avisos = []
    engine.warnings.connect(lambda items: avisos.extend(item.toString() for item in items))
    engine.load(QUrl.fromLocalFile(str(QML / "BarWindow.qml")))
    assert engine.rootObjects(), avisos
    win = engine.rootObjects()[0]
    yield win, api
    assert not avisos, avisos
    engine.deleteLater()
    api.deleteLater()
    app.processEvents()


def _publicar(api, **cambios):
    api._handle_push(Message(op="bar.state", payload=dict(ESTADO, **cambios)))


def _bloques(win):
    """Los ScaledWidget de la barra, que son las piezas, y el gato, que va en su capa y no en su hueco."""
    pendientes, bloques = [win.contentItem()], []
    while pendientes:
        item = pendientes.pop()
        if "ScaledWidget" in item.metaObject().className():
            bloques.append(item)
        else:
            pendientes += item.childItems()
    hueco = win.findChild(QObject, "bar-cat-slot").parentItem().parentItem()
    return [b for b in bloques if b is not hueco] + [win.findChild(QObject, "bar-cat-holder")]


def _entradas(api):
    return [call.args[1]["entering"] for call in api._safe_request.call_args_list
            if call.args[0] == "bar.event" and call.args[1]["kind"] == "layout"]


def test_cae_vacia_se_arma_y_queda_como_siempre(barra):
    win, api = barra
    cargador = win.findChild(QObject, "bar-entrance")
    assert not cargador.property("active")
    _publicar(api)
    win.setWidth(1366)
    bloques = _bloques(win)
    assert cargador.property("active") and len(bloques) == 11
    assert win.property("topOffset") <= -50 and all(b.opacity() == 0 for b in bloques)
    carpeta = os.environ.get("JUGOO_CAPTURAS")
    for cuadro in range(60):
        QTest.qWait(80)
        if carpeta and cargador.property("active"):
            win.grabWindow().save(f"{carpeta}/barra-{cuadro:02}.png")
        if cuadro == 10:
            assert win.property("topOffset") == 0 and any(b.opacity() == 0 for b in bloques)
        if not cargador.property("active"):
            break
    assert not cargador.property("active") and cargador.property("item") is None
    QTest.qWait(60)
    assert win.property("topOffset") == 0
    assert all(b.opacity() == 1 and b.z() == 0 for b in bloques)
    assert all(QQmlProperty(b, "transform").read().count() == 0 for b in bloques)
    entradas = _entradas(api)
    assert entradas[0] is True and entradas[-1] is False
    _publicar(api, clock={"time": "10:31", "date": "mié 23 dic"})
    assert not cargador.property("active")  # un cambio normal no la repite


def test_si_la_barra_se_va_a_medias_no_deja_piezas_perdidas(barra):
    win, api = barra
    _publicar(api)
    QTest.qWait(900)
    _publicar(api, enabled=False)
    bloques = _bloques(win)
    assert not win.findChild(QObject, "bar-entrance").property("active")
    assert all(b.opacity() == 1 for b in bloques) and win.property("topOffset") == 0


@pytest.mark.parametrize("cambios", [{"animations": False}, {"retract": 52}])
def test_sin_animaciones_o_tapada_aparece_entera(barra, cambios):
    win, api = barra
    _publicar(api, **cambios)
    assert not win.findChild(QObject, "bar-entrance").property("active")
    assert all(b.opacity() == 1 for b in _bloques(win))


def test_el_gato_saluda_cuando_ya_esta_en_su_sitio(bar):  # noqa: F811
    aviso = dict(kind="layout", monitor="eDP-1", geometry=[0, 0, 1366, 52], anchors={})
    bar.handle(dict(aviso, entering=True))
    bar.shell.keyboard_cat.saludar.assert_not_called()
    bar.handle(dict(aviso, entering=False))
    bar.handle(dict(aviso, entering=False))
    bar.shell.keyboard_cat.saludar.assert_called_once()
