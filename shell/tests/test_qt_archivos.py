"""El selector de archivos en Qt: qué enseña, cómo se elige y a quién se lo dice."""
import json
import os
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QPointF, Qt, QUrl
from PyQt6.QtGui import QImage
from PyQt6.QtTest import QTest

from shell.qt.bridge.protocol import BridgeError, Message, decode_line, encode_message
from shell.qt.host.controller import QtCenterHost
from shell.qt.runtime import archivos
from shell.qt.runtime.api import CenterApi
from shell.tests.qt_support import esperar
from shell.tests.test_qt_popups import _buscar
from shell.tests.test_qt_weather import _engine


@pytest.fixture
def carpeta(tmp_path):
    raiz = tmp_path / "Fondos #1"
    (raiz / "Viajes").mkdir(parents=True)
    (raiz / ".oculta").mkdir()
    for nombre, color in (("azul.png", 0x3050C0), ("Rojo 100%.PNG", 0xC03030)):
        imagen = QImage(320, 200, QImage.Format.Format_RGB32)
        imagen.fill(color)
        imagen.save(str(raiz / nombre), "PNG")
    (raiz / "rota.jpg").write_text("no soy una foto")
    (raiz / "nota.txt").write_text("hola")
    (raiz / "Viajes" / "playa.png").write_bytes((raiz / "azul.png").read_bytes())
    return raiz


def _nombres(lista):
    return [entrada["name"] for entrada in lista["entries"]]


def test_a_folder_lists_folders_first_and_only_what_was_asked(carpeta):
    assert _nombres(archivos.list_folder(str(carpeta), "image")) == ["Viajes", "azul.png", "Rojo 100%.PNG", "rota.jpg"]
    assert _nombres(archivos.list_folder(str(carpeta), "audio")) == ["Viajes"]
    assert _nombres(archivos.list_folder(str(carpeta), "", True)) == [".oculta", "Viajes", "azul.png", "nota.txt", "Rojo 100%.PNG", "rota.jpg"]
    rojo = archivos.list_folder(str(carpeta), "image")["entries"][2]
    assert QUrl(rojo["url"]).toLocalFile() == rojo["path"] == str(carpeta / "Rojo 100%.PNG")
    assert archivos.list_folder(str(carpeta / "nota.txt"), "image")["file"]
    assert archivos.list_folder(str(carpeta / "nada"))["error"]


def test_a_name_that_is_not_text_does_not_break_the_folder(carpeta):
    with open(os.fsencode(carpeta) + b"/mal\xff.png", "wb"):
        pass
    json.dumps(archivos.list_folder(str(carpeta), "image")).encode()
    assert len(archivos.list_folder(str(carpeta), "image")["entries"]) == 4


def test_places_exist_and_include_the_drives(tmp_path):
    (tmp_path / "USB").mkdir()
    lugares = archivos.places(tmp_path)
    assert lugares[0]["name"] == "Inicio" and lugares[-1] == {"path": str(tmp_path / "USB"), "name": "USB", "icon": "drive-removable-media"}
    assert all(os.path.isdir(lugar["path"]) for lugar in lugares)


def test_the_host_saves_the_image_and_says_how_to_run_a_file(carpeta):
    host = QtCenterHost.__new__(QtCenterHost)
    host._settings = Mock()
    host._native_dialog_open, host._outside_dismiss_epoch = False, 0

    def pide(op, **datos):
        return host._handle(decode_line(encode_message(Message(op=op, payload=datos))))
    foto = str(carpeta / "azul.png")
    assert pide("settings.pick_image", key="pantalla.desktop_wallpaper_path", path=foto)["path"] == foto
    host._settings.set.assert_called_once_with("pantalla.desktop_wallpaper_path", foto)
    assert not pide("settings.pick_image", key="pantalla.desktop_wallpaper_path", path=foto + "x")["ok"]
    host._settings.set.assert_called_once()
    assert pide("settings.pick_file", path=str(carpeta / "nota.txt"))["command"]
    pide("chooser.open", open=True)
    assert host._native_dialog_open
    for malo in ("azul.png", "", None, "/" + "a" * 5000):
        with pytest.raises(BridgeError):
            encode_message(Message(op="settings.pick_file", payload={"path": malo}))


@pytest.fixture
def selector(carpeta, tmp_path):
    from shell.qt.runtime.icons_provider import ThemeIconProvider, configure_icon_theme
    from shell.tests.qt_support import gui_application
    app = gui_application()
    configure_icon_theme("breeze")
    api, pedidos = CenterApi(), []
    api._safe_request = lambda op, payload: pedidos.append((op, payload)) or {"ok": True}
    engine, avisos, root = _engine(api, tmp_path)
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    engine.load(QUrl.fromLocalFile(str(root / "FilePicker.qml")))
    assert engine.rootObjects(), avisos
    win = engine.rootObjects()[-1]

    def pregunta(clase="image"):
        win.setProperty("last", {clase: str(carpeta)})
        hecho = engine.evaluate("(function() { var f = function(path) { f.path = path }; return f })()")
        api.chooseFile("Elegir fondo", clase, hecho)
        assert esperar(lambda: win.property("t") == 1, 2000)
        return lambda: hecho.property("path").toString() if hecho.hasProperty("path") else None

    def foto(nombre):
        if ruta := os.environ.get("JUGOO_CAPTURAS"):
            QTest.qWait(200)
            win.grabWindow().save(f"{ruta}/{nombre}.png")
    yield SimpleNamespace(win=win, api=api, engine=engine, avisos=avisos, qml=root, pedidos=pedidos, pregunta=pregunta, foto=foto,
                          pieza=lambda nombre: QTest.qWait(60) or _buscar(win.contentItem(), nombre),
                          tecla=lambda tecla, *mas: QTest.keyClick(win, tecla, *mas),
                          escribe=lambda texto: [QTest.keyClick(win, letra) for letra in texto])
    # Las vistas previas de Configuración no saben abrir rutas con «#».
    malos = [aviso for aviso in avisos if "rota.jpg" not in aviso and "Editor.qml" not in aviso]
    assert not malos, malos
    engine.deleteLater()
    api.deleteLater()
    app.processEvents()


def test_choosing_with_the_keyboard(selector, carpeta):
    v = selector
    elegido = v.pregunta()
    assert v.win.isVisible() and v.pedidos == [("chooser.open", {"open": True})]
    v.foto("archivos-imagenes")
    v.escribe("rojo")
    assert v.pieza("files-grid").property("count") == 1
    v.tecla(Qt.Key.Key_Return)
    assert elegido() == str(carpeta / "Rojo 100%.PNG") and v.pedidos[-1] == ("chooser.open", {"open": False})
    assert esperar(lambda: not v.win.isVisible(), 2000)

    elegido = v.pregunta()
    v.tecla(Qt.Key.Key_Return)  # la primera es una carpeta: entra
    assert v.pieza("files-playa.png") and elegido() is None
    v.tecla(Qt.Key.Key_Backspace)  # y vuelve, con ella señalada
    assert v.pieza("files-Viajes") and v.pieza("files-grid").property("currentIndex") == 0
    v.tecla(Qt.Key.Key_Right)
    assert v.pieza("files-grid").property("currentIndex") == 1
    v.tecla(Qt.Key.Key_Escape)
    assert esperar(lambda: not v.win.isVisible(), 2000) and elegido() is None


def test_a_typed_path_goes_there_or_says_why_not(selector, carpeta):
    v = selector
    elegido = v.pregunta("")
    v.foto("archivos-lista")
    v.escribe("/no/existe")
    v.tecla(Qt.Key.Key_Return)
    assert v.pieza("files-wrong").property("text") and v.win.isVisible()
    v.pieza("files-entry").setProperty("text", str(carpeta / "nota.txt"))
    v.tecla(Qt.Key.Key_Return)
    assert elegido() == str(carpeta / "nota.txt")


def test_choosing_with_the_mouse(selector, carpeta):
    v = selector

    def toca(nombre, doble=False):
        punto = v.pieza(nombre).mapToScene(QPointF(10, 10)).toPoint()
        (QTest.mouseDClick if doble else QTest.mouseClick)(v.win, Qt.MouseButton.LeftButton, pos=punto)
    elegido = v.pregunta()
    toca("files-every")
    assert v.pieza("files-nota.txt")
    toca("files-every")
    assert v.pieza("files-nota.txt") is None
    toca("files-azul.png")
    assert elegido() is None  # un clic solo la señala
    toca("files-open")
    assert elegido() == str(carpeta / "azul.png")
    assert esperar(lambda: not v.win.isVisible(), 2000)
    elegido = v.pregunta()
    toca("files-Viajes")
    toca("files-playa.png")
    toca("files-playa.png", doble=True)
    assert elegido() == str(carpeta / "Viajes" / "playa.png")


def test_it_leaves_with_the_window_that_asked(selector):
    v = selector
    v.api._handle_push(Message(op="show", payload={"view": "settings"}))
    elegido = v.pregunta()
    v.api._handle_push(Message(op="hide", payload={}))
    assert esperar(lambda: not v.win.isVisible(), 2000) and elegido() is None


def test_opening_the_menu_does_not_show_it(selector):
    """Transparente, a pantalla completa y con el teclado: dejaba el escritorio paralizado."""
    from shell.qt.runtime.app import title_windows
    v = selector
    title_windows([v.win])
    for vista in ("search", "settings"):
        v.api._handle_push(Message(op="show", payload={"view": vista}))
        assert not v.win.isVisible()
        v.api._handle_push(Message(op="hide", payload={}))


@pytest.mark.parametrize("editor, propiedades, boton, clase, guardado", [
    ("DesktopWallpaperEditor", "", "Elegir imagen", "image", "pantalla.desktop_wallpaper_path"),
    ("WallpaperEditor", 'pathKey: "pantalla.lock_wallpaper_path"; modeKey: "modo"; values: ({modo: "fixed"})', "…", "image", "pantalla.lock_wallpaper_path"),
    ("ImagePathEditor", 'definition: ({key: "general.prueba"})', "Elegir imagen…", "image", "general.prueba"),
    ("SoundPathEditor", 'definition: ({key: "multimedia.startup_sound_path"})', "Elegir sonido…", "audio", "multimedia.startup_sound_path"),
    ("StartupAppsEditor", "", "Añadir archivo", "", "general.aplicaciones_inicio_json"),
    ("ShortcutSettings", "", "Archivo", "", None),
])
def test_the_button_of_each_editor_receives_the_file(selector, carpeta, editor, propiedades, boton, clase, guardado):
    """Desde el QML: PyQt presta la función solo durante la llamada y no llegaba nada."""
    v = selector
    (carpeta / "tema.ogg").write_bytes(b"")
    guardados = {}
    host = QtCenterHost.__new__(QtCenterHost)
    host._settings = Mock(set=lambda clave, valor: guardados.update({clave: valor}) or True)
    host._native_dialog_open, host._outside_dismiss_epoch = False, 0

    def pide(op, datos):
        mensaje = decode_line(encode_message(Message(op=op, payload=datos)))
        if op.startswith(("settings.pick", "chooser")):
            return host._handle(mensaje)
        if op == "settings.set":
            guardados[datos["key"]] = datos["value"]
        return {"ok": True}
    v.api._safe_request = pide
    v.engine.loadData(f'''import QtQuick
import "settings"
Window {{ width: 700; height: 700; visible: true; {editor} {{ objectName: "editor"; width: 680; {propiedades} }} }}'''.encode(),
                      QUrl.fromLocalFile(str(v.qml / "Prueba.qml")))
    ventana = v.engine.rootObjects()[-1]

    def todos(item):
        yield item
        for hijo in item.childItems():
            yield from todos(hijo)
    pulsa = next(i for i in todos(ventana.contentItem()) if i.property("text") == boton and i.inherits("QQuickAbstractButton"))
    v.win.setProperty("last", {clase: str(carpeta)})
    pulsa.clicked.emit()
    assert esperar(lambda: v.win.property("t") == 1, 2000)
    v.engine.collectGarbage()
    v.escribe({"image": "azul", "audio": "tema", "": "nota"}[clase])
    v.tecla(Qt.Key.Key_Return)
    nombre = {"image": "azul.png", "audio": "tema.ogg", "": "nota.txt"}[clase]
    if guardado:
        assert nombre in str(guardados[guardado])
    else:
        assert nombre in _buscar(ventana.contentItem(), "editor").property("command")
    assert not host._native_dialog_open
    ventana.close()
