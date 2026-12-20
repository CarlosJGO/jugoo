"""The SDDM login screen itself, with SDDM's context objects mocked."""
import configparser
import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import cairo
import pytest
from PyQt6.QtCore import QAbstractListModel, QObject, QPoint, Qt, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtQuick import QQuickView
from PyQt6.QtTest import QTest

from shell.identity import project_root
from shell.servicios.sddm.assets import render_avatar
from shell.servicios.sddm.service import SddmService
from shell.tests.qt_support import gui_application
from shell.ui.theme import load_theme


def _picture(path: Path, width=300, height=200):
    """Left half red, right half blue."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    context = cairo.Context(surface)
    for x, color in ((0, (1, 0, 0)), (width / 2, (0, 0, 1))):
        context.set_source_rgb(*color)
        context.rectangle(x, 0, width / 2, height)
        context.fill()
    surface.write_to_png(str(path))


def _pixel(path: Path, x: int, y: int):
    surface = cairo.ImageSurface.create_from_png(str(path))
    offset = y * surface.get_stride() + x * 4
    return tuple(bytes(surface.get_data()[offset:offset + 4]))  # BGRA


def test_avatar_is_a_circle_with_the_chosen_framing(tmp_path):
    _picture(tmp_path / "in.png")
    render_avatar(tmp_path / "in.png", json.dumps({"x": 0, "y": 0.5, "zoom": 2}), tmp_path / "left.png", size=64)
    render_avatar(tmp_path / "in.png", "no json", tmp_path / "centre.png", size=64)
    assert _pixel(tmp_path / "left.png", 0, 0)[3] == 0
    assert _pixel(tmp_path / "left.png", 60, 32) == (0, 0, 255, 255)
    assert _pixel(tmp_path / "centre.png", 4, 32)[2] == 255 and _pixel(tmp_path / "centre.png", 60, 32)[0] == 255


def _staging(tmp_path, **extra):
    service = SddmService(staging_root=tmp_path / "stage",
                          theme_provider=lambda: load_theme(project_root() / "themes/space.toml"))
    return service.build_staging({"sddm.enabled": True, **extra})


def _conf(staging):
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    parser.read(staging / "theme.conf")
    return dict(parser["General"])


def test_staging_takes_avatar_and_falls_back_to_the_desktop_wallpaper(tmp_path):
    _picture(tmp_path / "yo.png")
    _picture(tmp_path / "fondo.png")
    staging = _staging(tmp_path, **{"general.avatar_path": str(tmp_path / "yo.png"),
                                    "pantalla.desktop_wallpaper_path": str(tmp_path / "fondo.png"),
                                    "widgets.clock_time_format": "%I:%M %p"})
    conf = _conf(staging)
    assert (staging / conf["avatar"]).is_file() and (staging / conf["background"]).is_file()
    assert conf["clock12h"] == "true" and (staging / "icons/power.svg").is_file()


def test_unreadable_avatar_does_not_block_the_theme(tmp_path):
    (tmp_path / "yo.png").write_bytes(b"nope")
    assert _conf(_staging(tmp_path, **{"general.avatar_path": str(tmp_path / "yo.png")}))["avatar"] == ""


class _Sddm(QObject):
    loginFailed = pyqtSignal()
    loginSucceeded = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.logins = []

    @pyqtSlot(str, str, int)
    def login(self, *args):
        self.logins.append(args)


class _Users(QObject):
    def __init__(self, last):
        super().__init__()
        self._last = last

    @pyqtProperty(str, constant=True)
    def lastUser(self):
        return self._last


class _Sessions(QAbstractListModel):
    rows = (("Hyprland (uwsm-managed)", "hyprland-uwsm.desktop"), ("Hyprland", "hyprland.desktop"),
            ("Plasma (Wayland)", "plasma.desktop"))

    def roleNames(self):
        return {257: b"name", 258: b"file"}

    def rowCount(self, _parent=None):
        return len(self.rows)

    def data(self, index, role=0):
        return self.rows[index.row()][role - 257] if role in (257, 258) else None

    @pyqtProperty(int, constant=True)
    def lastIndex(self):
        return 0


@pytest.mark.parametrize("last_user, session", [("", 1), ("ana", 0)])
def test_login_screen(tmp_path, last_user, session):
    app = gui_application()
    _picture(tmp_path / "yo.png")
    staging = Path(os.environ.get("JUGOO_SDDM_STAGE") or _staging(tmp_path, **{"general.avatar_path": str(tmp_path / "yo.png")}))
    conf = _conf(staging)
    view = QQuickView()
    warnings = []
    view.engine().warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    objects = {"sddm": _Sddm(), "userModel": _Users(last_user), "sessionModel": _Sessions(), "config": conf}
    for name, value in objects.items():
        view.rootContext().setContextProperty(name, value)
    view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
    view.resize(1366, 768)
    view.setSource(QUrl.fromLocalFile(str(staging / "Main.qml")))
    view.show()
    root = view.rootObject()
    find = lambda name: root.findChild(QObject, name)
    sddm = objects["sddm"]
    try:
        assert root is not None, [e.toString() for e in view.errors()]
        user = last_user or conf["defaultUser"]
        assert find("username").property("text") == user
        for _ in range(60):
            if find("avatar").property("pictured") == (user == conf["defaultUser"]):
                break
            QTest.qWait(50)
        assert find("avatar").property("pictured") == (user == conf["defaultUser"])
        assert find("session").property("currentIndex") == session
        QTest.qWait(700)  # entrance animation
        shot = os.environ.get("JUGOO_SDDM_SHOT")
        if shot and not last_user:
            view.grabWindow().save(shot + ".png")
        find("password").setProperty("text", "secreta")
        QTest.keyClick(view, Qt.Key.Key_Return)
        QTest.keyClick(view, Qt.Key.Key_Return)
        assert sddm.logins == [(user, "secreta", session)]  # once while busy
        sddm.loginFailed.emit()
        assert find("message").property("text") == "Contraseña incorrecta"
        assert find("password").property("text") == "" and not root.property("busy")
        if shot and not last_user:
            find("password").setProperty("text", "abc")
            QTest.mouseClick(view, Qt.MouseButton.LeftButton, pos=QPoint(60, 768 - 45))
            QTest.qWait(400)
            view.grabWindow().save(shot + "-error.png")
        assert not warnings
    finally:
        view.hide()
        view.deleteLater()
        app.processEvents()
