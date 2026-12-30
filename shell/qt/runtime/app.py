"""Qt GuiApplication entry for the central menu / clipboard / emoji process."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from PyQt6.QtCore import QUrl, Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance

from ...identity import (
    APPLICATION_NAME,
    TITLE_QT_CENTER,
    TITLE_QT_CLIPBOARD,
    TITLE_QT_EMOJI,
    TITLE_QT_NOTIFICATIONS,
    TITLE_QT_NOTIFICATION_DECK,
    TITLE_QT_NOTIFICATION_TOAST,
    TITLE_QT_VOLUME_OSD,
    TITLE_QT_RADIAL,
    TITLE_QT_NETWORK,
    TITLE_QT_BLUETOOTH,
    TITLE_QT_POWER,
    TITLE_QT_TASKS,
    TITLE_QT_WEATHER,
    TITLE_QT_CRONO,
)
from .. import qml_dir
from ..bridge.protocol import POPUP_VIEWS
from ..host.process import clear_pid, write_pid
from .api import CenterApi


def title_windows(roots) -> None:
    # Reinforce titles for Hyprland window rules (Wayland app_id alone is not enough).
    from PyQt6.QtQuick import QQuickWindow

    for obj in roots:
        if not isinstance(obj, QQuickWindow):
            continue
        title = obj.title() or ""
        name = obj.objectName() or ""
        if name == "jugoo-qt-floating-notes":
            obj.setTitle("Jugoo Qt Floating Notes")
        elif name == "jugoo-qt-app-dock":
            obj.setTitle("Jugoo Qt App Dock")
        elif name == "jugoo-qt-monitor-confirm":
            obj.setTitle("Jugoo Qt Monitor Confirm")
        elif name == "jugoo-qt-notes":
            obj.setTitle("Jugoo Qt Notes")
        elif name == "jugoo-qt-steam":
            obj.setTitle("Jugoo Qt Steam")
        elif name == "jugoo-qt-power":
            obj.setTitle(TITLE_QT_POWER)
        elif name == "jugoo-qt-tasks":
            obj.setTitle(TITLE_QT_TASKS)
        elif name == "jugoo-qt-weather":
            obj.setTitle(TITLE_QT_WEATHER)
        elif name.removeprefix("jugoo-qt-") in POPUP_VIEWS:
            pass  # titled by their own QML
        elif name == "jugoo-qt-crono":
            obj.setTitle(TITLE_QT_CRONO)
        elif name == "jugoo-qt-bluetooth":
            obj.setTitle(TITLE_QT_BLUETOOTH)
        elif name == "jugoo-qt-network":
            obj.setTitle(TITLE_QT_NETWORK)
        elif name == "jugoo-qt-tray-menu":
            obj.setTitle("Jugoo Qt Tray Menu")
        elif name == "jugoo-qt-stage":
            obj.setTitle("Jugoo Qt Stage")
        elif name == "jugoo-qt-space":
            obj.setTitle("Jugoo Qt Space")
        elif name == "jugoo-qt-capsules":
            obj.setTitle("Jugoo Qt Capsules")
        elif name == "jugoo-qt-bar":
            obj.setTitle("Jugoo Qt Bar")
        elif name == "jugoo-qt-captura":
            obj.setTitle("Jugoo Qt Captura")
        elif name == "jugoo-qt-orbit":
            obj.setTitle("Jugoo Qt Orbit")
        elif name == "jugoo-qt-radial":
            obj.setTitle(TITLE_QT_RADIAL)
        elif name == "jugoo-qt-volume-osd":
            obj.setTitle(TITLE_QT_VOLUME_OSD)
        elif name == "jugoo-qt-clipboard" or "Clipboard" in title:
            obj.setObjectName("jugoo-qt-clipboard")
            obj.setTitle(TITLE_QT_CLIPBOARD)
        elif name == "jugoo-qt-emoji" or "Emoji" in title:
            obj.setObjectName("jugoo-qt-emoji")
            obj.setTitle(TITLE_QT_EMOJI)
        elif name == "jugoo-qt-notification-toast":
            obj.setTitle(TITLE_QT_NOTIFICATION_TOAST)
        elif name == "jugoo-qt-notification-deck" or "Notification Deck" in title:
            obj.setObjectName("jugoo-qt-notification-deck")
            obj.setTitle(TITLE_QT_NOTIFICATION_DECK)
        elif name == "jugoo-qt-notifications" or "Notifications" in title:
            obj.setObjectName("jugoo-qt-notifications")
            obj.setTitle(TITLE_QT_NOTIFICATIONS)
        elif name == "jugoo-qt-center":
            obj.setTitle(TITLE_QT_CENTER)


def run_qt_center(argv: list[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv)
    os.environ.setdefault("QT_QPA_PLATFORM", "wayland")
    # Fractional scaling / crisp text on Hyprland.
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    QGuiApplication.setApplicationName(APPLICATION_NAME)
    QGuiApplication.setDesktopFileName("com.jugoo.Shell")
    app = QGuiApplication(args)
    app.setApplicationDisplayName(TITLE_QT_CENTER)
    # Hide must not quit: the host reuses this singleton for the next open.
    app.setQuitOnLastWindowClosed(False)

    write_pid(os.getpid())
    api = CenterApi()
    # Singleton reaches nested QML modules (import "apps") reliably; context
    # properties alone often resolve to null inside those compilation units.
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", api)
    from .crono import CronoApi
    crono = CronoApi(on_finished=lambda seconds: api._safe_request("crono.finished", {"seconds": seconds}),
                     on_alarm=lambda text: api._safe_request("crono.finished", {"alarm": text}))
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CronoApi", crono)
    api.set_crono(crono)
    from .espacios import Espacios
    espacios = Espacios()
    espacios.changed.connect(api.spaceChanged)
    api.spacesReady.connect(espacios.drawn)
    api.spaceDark.connect(espacios.change_now)
    espacios.capsules.connect(api.capsulesMoved)
    api.capsuleOpened.connect(espacios.show_window)
    engine = QQmlApplicationEngine()
    from .layer_shell import configure_layer_shell
    radial_available = configure_layer_shell(engine)
    qml_root = qml_dir()
    engine.addImportPath(str(qml_root))
    from .icons_provider import ThemeIconProvider, configure_icon_theme

    configure_icon_theme()
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    from .astros import Astros
    engine.addImageProvider("astro", Astros())
    # Keep context prop as fallback for Main.qml bindings.
    engine.rootContext().setContextProperty("centerApi", api)

    main_qml = qml_root / "Main.qml"
    clipboard_qml = qml_root / "ClipboardWindow.qml"
    emoji_qml = qml_root / "EmojiWindow.qml"
    notifications_qml = qml_root / "NotificationsWindow.qml"
    notification_deck_qml = qml_root / "NotificationDeckWindow.qml"
    notification_toast_qml = qml_root / "NotificationToastWindow.qml"
    volume_osd_qml = qml_root / "VolumeOsdWindow.qml"
    for path in (
        main_qml,
        clipboard_qml,
        emoji_qml,
        notifications_qml,
        notification_deck_qml,
        notification_toast_qml,
        volume_osd_qml,
        qml_root / "NetworkWindow.qml",
        qml_root / "BluetoothWindow.qml",
        qml_root / "PowerWindow.qml",
        qml_root / "TasksWindow.qml",
        qml_root / "WeatherWindow.qml",
        qml_root / "ClockWindow.qml",
        qml_root / "MemoryWindow.qml",
        qml_root / "PinnedWindow.qml",
        qml_root / "AskWindow.qml",
        qml_root / "MediaWindow.qml",
        qml_root / "WorkspaceWindow.qml",
        qml_root / "SteamWindow.qml",
        qml_root / "NotesWindow.qml",
        qml_root / "FloatingNotes.qml",
        qml_root / "MonitorConfirmWindow.qml",
        qml_root / "CronoWindow.qml",
        qml_root / "FilePicker.qml",
    ):
        if not path.is_file():
            print(f"jugoo --qt-center: missing {path}", file=sys.stderr)
            clear_pid()
            return 1
    engine.load(QUrl.fromLocalFile(str(main_qml)))
    engine.load(QUrl.fromLocalFile(str(clipboard_qml)))
    engine.load(QUrl.fromLocalFile(str(emoji_qml)))
    engine.load(QUrl.fromLocalFile(str(notifications_qml)))
    engine.load(QUrl.fromLocalFile(str(notification_deck_qml)))
    engine.load(QUrl.fromLocalFile(str(notification_toast_qml)))
    engine.load(QUrl.fromLocalFile(str(volume_osd_qml)))
    engine.load(QUrl.fromLocalFile(str(qml_root / "NetworkWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "BluetoothWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "PowerWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "TasksWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "WeatherWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "ClockWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "MemoryWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "PinnedWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "AskWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "MediaWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "WorkspaceWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "SteamWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "NotesWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "FloatingNotes.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "MonitorConfirmWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "CronoWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(qml_root / "FilePicker.qml")))
    if radial_available:
        engine.load(QUrl.fromLocalFile(str(qml_root / "RadialLauncherWindow.qml")))
        engine.load(QUrl.fromLocalFile(str(qml_root / "BarWindow.qml")))
        engine.load(QUrl.fromLocalFile(str(qml_root / "StageWindow.qml")))
        engine.load(QUrl.fromLocalFile(str(qml_root / "SpaceWindow.qml")))
        engine.load(QUrl.fromLocalFile(str(qml_root / "CapsuleWindow.qml")))
        engine.load(QUrl.fromLocalFile(str(qml_root / "TrayMenuWindow.qml")))
        engine.load(QUrl.fromLocalFile(str(qml_root / "AppDockWindow.qml")))
        engine.load(QUrl.fromLocalFile(str(qml_root / "CapturaWindow.qml")))
        engine.load(QUrl.fromLocalFile(str(qml_root / "OrbitWindow.qml")))
    else:
        print("jugoo: radial requires layer-shell-qt (QML module org.kde.layershell)", file=sys.stderr)
    roots = engine.rootObjects()
    if len(roots) < (33 if radial_available else 24):
        print(
            "jugoo --qt-center: failed to load Main/Clipboard/Emoji/Notifications/Deck/Toast/Volume/Radial QML",
            file=sys.stderr,
        )
        clear_pid()
        return 1

    title_windows(roots)

    from PyQt6.QtQuick import QQuickWindow
    from .memoria import LiberadorDeVentanas
    liberador = LiberadorDeVentanas([obj for obj in roots if isinstance(obj, QQuickWindow)], parent=app)  # noqa: F841
    espacios.start()
    app.aboutToQuit.connect(espacios.close)
    api.start()
    app.aboutToQuit.connect(api.shutdown)
    app.aboutToQuit.connect(crono.close)
    app.aboutToQuit.connect(clear_pid)
    code = app.exec()
    clear_pid()
    return int(code)
