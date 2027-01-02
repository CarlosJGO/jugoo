"""QObject façade exposed to QML. Talks to the host via BridgeClient."""

from __future__ import annotations

import json
import sys
import time
from typing import Any

from PyQt6.QtCore import QObject, QTimer, QMargins, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtQml import QJSValue

from ..bridge.protocol import PANEL_VIEWS, POPUP_VIEWS, Message
from ..host.process import write_pid
from .client import BridgeClient

_CENTER_VIEWS = frozenset({"search", "settings"})
_ALL_VIEWS = _CENTER_VIEWS | PANEL_VIEWS | {"clipboard", "emoji", "notifications", "steam", "notes"}


class CenterApi(QObject):
    """Single context object for QML: apps, settings, clipboard, emoji, theme."""

    visibleChanged = pyqtSignal()
    viewChanged = pyqtSignal()
    categoryChanged = pyqtSignal()
    queryChanged = pyqtSignal()
    appsJsonChanged = pyqtSignal()
    settingsJsonChanged = pyqtSignal()
    themeJsonChanged = pyqtSignal()
    includeHiddenChanged = pyqtSignal()
    includeIgnoredChanged = pyqtSignal()
    connectionChanged = pyqtSignal()
    statusMessageChanged = pyqtSignal()
    profileJsonChanged = pyqtSignal()
    clipboardJsonChanged = pyqtSignal()
    emojiJsonChanged = pyqtSignal()
    toastsJsonChanged = pyqtSignal()
    barMenuJsonChanged = pyqtSignal()
    barJsonChanged = pyqtSignal()
    barSpectrumJsonChanged = pyqtSignal()
    barLiveJsonChanged = pyqtSignal()
    barPaws = pyqtSignal(bool, bool, int, arguments=["left", "right", "hit"])
    volumeOsdJsonChanged = pyqtSignal()
    monitorTrialJsonChanged = pyqtSignal()
    dockJsonChanged = pyqtSignal()
    monitorsChanged = pyqtSignal()
    sddmChanged = pyqtSignal(str)
    notesJsonChanged = pyqtSignal()
    steamJsonChanged = pyqtSignal()
    powerJsonChanged = pyqtSignal()
    tasksJsonChanged = pyqtSignal()
    tasksAnchorJsonChanged = pyqtSignal()
    powerAnchorJsonChanged = pyqtSignal()
    bluetoothJsonChanged = pyqtSignal()
    bluetoothAnchorJsonChanged = pyqtSignal()
    networkJsonChanged = pyqtSignal()
    networkAnchorJsonChanged = pyqtSignal()
    weatherJsonChanged = pyqtSignal()
    weatherAnchorJsonChanged = pyqtSignal()
    popupJsonChanged = pyqtSignal()
    assistantJsonChanged = pyqtSignal()
    popupAnchorJsonChanged = pyqtSignal()
    # Answer of weatherSearch(), from its thread: {"query", "results", "error"}.
    weatherSearchDone = pyqtSignal(str)
    # Right click on the clock: open or close the timer/stopwatch window.
    cronoToggled = pyqtSignal(int, int)
    cronoChanged = pyqtSignal()
    fileChooserAsked = pyqtSignal(str, str)  # title, kind
    chooserJsonChanged = pyqtSignal()
    cronoOutside = pyqtSignal()  # a click outside its window, while it is watched
    spaceChanged = pyqtSignal(str, str, bool)  # name, monitor, open (runtime/espacios.py)
    # SpaceWindow.qml: it draws those changes; it is all dark, Hyprland can change now.
    spacesReady = pyqtSignal(bool)
    spaceDark = pyqtSignal()
    # CapsuleWindow.qml: the windows that are minimized or come back, and one that has arrived.
    capsulesMoved = pyqtSignal(str, str)  # monitor, JSON (Espacios.capsules)
    capsuleOpened = pyqtSignal(str)  # address
    orbitChanged = pyqtSignal(str)  # OrbitWindow.qml: qt/host/orbita.py
    shotChanged = pyqtSignal(str)  # CapturaWindow.qml: qt/host/captura.py
    radialJsonChanged = pyqtSignal()
    notificationPopupHeightChanged = pyqtSignal()
    notificationsJsonChanged = pyqtSignal()
    appRulesJsonChanged = pyqtSignal()
    notificationsGroupJsonChanged = pyqtSignal()
    notificationsAnchorJsonChanged = pyqtSignal()
    notificationsPointerInsideChanged = pyqtSignal()
    focusSearchRequested = pyqtSignal()
    settingRequested = pyqtSignal(str)
    _foldersReady = pyqtSignal()
    focusClipboardSearchRequested = pyqtSignal()
    focusEmojiSearchRequested = pyqtSignal()
    focusNotificationsRequested = pyqtSignal()
    # Reader thread → Qt main thread. QTimer.singleShot from a non-Qt thread
    # silently drops events (first open via hello worked; later show/hide did not).
    _pushReceived = pyqtSignal(object)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        from .theme_background import register_theme_background
        register_theme_background()
        self._animate_close = False
        self._crono: QObject | None = None
        self._visible = False
        self._view = "search"
        self._category = "general"
        self._query = ""
        self._apps_json = "[]"
        self._settings_json = "{}"
        self._theme_json = "{}"
        self._profile_json = "{}"
        self._clipboard_rows: list[dict[str, Any]] = []
        self._clipboard_json = "[]"
        self._emoji_catalog: list[dict[str, Any]] = []
        self._emoji_recent: list[dict[str, Any]] = []
        self._emoji_json = "{}"
        self._emoji_columns = 9
        self._toasts_json = "{}"
        self._bar_menu_json = '{"visible":false}'
        self._bar_json = '{"enabled":false}'
        self._dock_json = "{}"
        self._bar_spectrum_json = '{"visible":false,"bars":[]}'
        self._bar_live_json = "{}"
        self._volume_osd_json = '{"visible":false}'
        self._monitor_trial: dict[str, Any] = {}
        self._notes_json = "{}"
        self._steam_json = "{}"
        self._power_json = "{}"
        self._tasks_json = "{}"
        self._tasks_anchor_json = "{}"
        self._power_anchor_json = "{}"
        self._bluetooth_json = "{}"
        self._bluetooth_anchor_json = "{}"
        self._network_json = "{}"
        self._network_anchor_json = "{}"
        self._weather_json = "{}"
        self._weather_anchor_json = "{}"
        self._popup_json = "{}"
        self._assistant_json = "{}"
        self._popup_anchor_json = "{}"
        self._radial_json = '{"visible":false}'
        self._revolver = None  # its sounds, made the first time it opens
        self._voz = None  # the cat's, made the first time it speaks
        self._notification_popup_height = 540
        self._notifications_json = "{}"
        self._app_rules_json = "{}"
        self._notifications_group_json = '{"open":false,"items":[]}'
        self._notifications_anchor_json = "{}"
        self._notif_history_hover = False
        self._notif_deck_hover = False
        self._include_hidden = False
        self._include_ignored = False
        self._connected = False
        self._file_chosen: QJSValue | None = None
        self._chooser_json = "{}"
        self._status = "starting"
        self._client = BridgeClient(on_push=self._on_push)
        self._pushReceived.connect(self._handle_push)
        self._folders = None  # Carpetas, on the first "/" search
        self._foldersReady.connect(self._on_folders_ready)
        self._reconnect = QTimer(self)
        self._reconnect.setInterval(400)
        self._reconnect.timeout.connect(self._try_connect)

    def start(self) -> None:
        import os

        write_pid(os.getpid())
        self._try_connect()
        self._reconnect.start()

    def shutdown(self) -> None:
        self._reconnect.stop()
        try:
            if self._connected:
                self._client.request("quit", {})
        except Exception:  # noqa: BLE001
            pass
        self._client.close()
        if self._revolver is not None:
            self._revolver.close()
        if self._voz is not None:
            self._voz.close()

    @pyqtProperty(bool, notify=visibleChanged)
    def animateClose(self) -> bool:
        return self._animate_close

    @pyqtProperty(bool, notify=visibleChanged)
    def visible(self) -> bool:
        return self._visible

    @pyqtProperty(str, notify=viewChanged)
    def view(self) -> str:
        return self._view

    @pyqtProperty(str, notify=categoryChanged)
    def category(self) -> str:
        return self._category

    @pyqtProperty(str, notify=queryChanged)
    def query(self) -> str:
        return self._query

    @pyqtProperty(str, notify=appsJsonChanged)
    def appsJson(self) -> str:
        return self._apps_json

    @pyqtProperty(str, notify=settingsJsonChanged)
    def settingsJson(self) -> str:
        return self._settings_json

    @pyqtProperty(str, notify=themeJsonChanged)
    def themeJson(self) -> str:
        return self._theme_json

    @pyqtProperty(str, notify=profileJsonChanged)
    def profileJson(self) -> str:
        return self._profile_json

    @pyqtProperty(str, notify=clipboardJsonChanged)
    def clipboardJson(self) -> str:
        return self._clipboard_json

    @pyqtProperty(str, notify=emojiJsonChanged)
    def emojiJson(self) -> str:
        return self._emoji_json

    @pyqtProperty(int, notify=emojiJsonChanged)
    def emojiColumns(self) -> int:
        return self._emoji_columns

    @pyqtProperty(str, notify=toastsJsonChanged)
    def toastsJson(self) -> str:
        return self._toasts_json

    def _apply_theme_payload(self, payload):
        from PyQt6.QtGui import QGuiApplication, QPalette, QColor
        encoded = json.dumps(payload, ensure_ascii=False)
        if encoded == self._theme_json:
            return
        colors = payload.get("colors", {})
        app = QGuiApplication.instance()
        if app is not None and colors:
            palette = QPalette(app.palette())
            roles = {"Window": "background", "WindowText": "text", "Base": "surface",
                     "AlternateBase": "surface_alt", "ToolTipBase": "surface_alt",
                     "ToolTipText": "text", "Text": "text", "Button": "surface_alt",
                     "ButtonText": "text", "BrightText": "text", "Highlight": "primary",
                     "HighlightedText": "text", "Link": "primary", "LinkVisited": "secondary",
                     "PlaceholderText": "text_muted", "Mid": "border"}
            for role, token in roles.items():
                color = QColor(colors.get(token, ""))
                if color.isValid():
                    palette.setColor(getattr(QPalette.ColorRole, role), color)
            disabled = QColor(colors.get("text_disabled", ""))
            if disabled.isValid():
                for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText, QPalette.ColorRole.ButtonText):
                    palette.setColor(QPalette.ColorGroup.Disabled, role, disabled)
            app.setPalette(palette)
        self._theme_json = encoded
        self.themeJsonChanged.emit()

    def _apply_bar_preferences(self, payload):
        from PyQt6.QtGui import QGuiApplication, QFont
        theme = payload.get("theme")
        if theme:
            self._apply_theme_payload(theme)
        if "font" in payload:
            app = QGuiApplication.instance()
            if app is not None:
                if not hasattr(self, "_default_ui_font"):
                    self._default_ui_font = QFont(app.font())
                family = str(payload.get("font") or "")
                if family == "__system__":
                    family = ""
                if family != getattr(self, "_bar_font_family", None):
                    font = QFont(self._default_ui_font)
                    if family:
                        font.setFamily(family)
                    app.setFont(font)
                    self._bar_font_family = family

    @pyqtProperty(str, notify=barMenuJsonChanged)
    def barMenuJson(self):
        return self._bar_menu_json

    @pyqtProperty(str, notify=barJsonChanged)
    def barJson(self):
        return self._bar_json

    def _apply_dock(self, bar):
        # bar.state y bar.live llegan por muchos motivos: solo avisa si cambia lo suyo,
        # para no rehacer los iconos bajo el ratón.
        data = json.dumps(bar.get("dock") or {}, ensure_ascii=False)
        if data != self._dock_json:
            self._dock_json = data
            self.dockJsonChanged.emit()

    @pyqtProperty(str, notify=dockJsonChanged)
    def dockJson(self):
        return self._dock_json

    @pyqtSlot(QObject, "QVariantList")
    def setInputRegion(self, window, rects):
        """Solo esos rectángulos de ``window`` reciben ratón; el resto lo deja pasar."""
        from PyQt6.QtGui import QRegion
        region = QRegion()
        for rect in rects:
            region += QRegion(rect.toAlignedRect())
        # Una máscara vacía sería lo contrario: toda la ventana.
        window.setMask(QRegion(0, 0, 1, 1) if region.isEmpty() else region)

    @pyqtProperty(str, notify=barLiveJsonChanged)
    def barLiveJson(self):
        """Last ``bar.live``: only the sections that changed (stats, cat, downloads)."""
        return self._bar_live_json

    @pyqtProperty(str, notify=barSpectrumJsonChanged)
    def barSpectrumJson(self):
        return self._bar_spectrum_json

    # The timer/stopwatch/alarms (runtime/crono.py) for the bar's chip. Through
    # CenterApi and not its own singleton: a bar without it just shows no chip.
    @pyqtProperty(QObject, notify=cronoChanged)
    def crono(self) -> QObject | None:
        return self._crono

    @pyqtSlot(bool)
    def watchCronoOutside(self, on: bool) -> None:
        self._safe_request("crono.watch", {"on": on})

    def set_crono(self, crono: QObject | None) -> None:
        self._crono = crono
        self.cronoChanged.emit()

    @pyqtProperty(QObject, notify=barJsonChanged)
    def barScreen(self):
        from PyQt6.QtGui import QGuiApplication
        name = json.loads(self._bar_json).get("monitor", "")
        screens = QGuiApplication.screens()
        origin = json.loads(self._bar_json).get("monitor_origin")
        from PyQt6.QtCore import QPoint
        fallback = QGuiApplication.screenAt(QPoint(*origin)) if origin else None
        return next((screen for screen in screens if screen.name() == name), fallback or QGuiApplication.primaryScreen())

    @pyqtSlot(str, result=QObject)
    def screenNamed(self, name: str):
        from PyQt6.QtGui import QGuiApplication
        from PyQt6.QtQml import QQmlEngine
        screen = next((screen for screen in QGuiApplication.screens() if screen.name() == name), None) or self.barScreen
        # What a slot returns belongs to QML, whose garbage collector would delete the screen.
        QQmlEngine.setObjectOwnership(screen, QQmlEngine.ObjectOwnership.CppOwnership)
        return screen

    @pyqtSlot(str, bool)
    def glass(self, title: str, on: bool) -> None:
        """Blur behind an ordinary window; its rule (SHELL-QT-EMERGE) maps it without."""
        self._window_prop(title, "no_blur", not on)

    @pyqtSlot(str, bool)
    def shade(self, title: str, on: bool) -> None:
        """The shadow of a loose note (SHELL-QT-QUICK-NOTE), as ``glass``."""
        self._window_prop(title, "no_shadow", not on)

    @staticmethod
    def _window_prop(title: str, prop: str, value: bool) -> None:
        from PyQt6.QtGui import QGuiApplication
        if QGuiApplication.platformName() != "wayland":
            return
        from .crono import hyprctl
        hyprctl("dispatch", f'hl.dsp.window.set_prop({{ window = "title:^{title}.*$", prop = "{prop}", value = "{int(value)}" }})')

    @pyqtSlot(int, int, result=QMargins)
    def trayMenuMargins(self, left, top):
        return QMargins(left, top, 0, 0)

    @pyqtSlot(int, result=QMargins)
    def barMargins(self, top):
        return QMargins(0, top, 0, 0)

    @pyqtSlot(str)
    def barEvent(self, data):
        try:
            payload = json.loads(data)
        except (ValueError, TypeError):
            return
        self._safe_request("bar.event", payload)

    @pyqtSlot(str)
    def barCue(self, kind):
        """Something just happened in the bar's entrance. It never waits for the
        host, busy starting up: the animation would freeze. If it gets lost, the
        layout sent at the end makes up for it."""
        if self._connected:
            try:
                self._client.notify("bar.event", {"kind": kind})
            except OSError:
                pass

    @pyqtSlot(str, int)
    def panelResize(self, view, height):
        if not self._visible or self._view != view or view not in PANEL_VIEWS:
            return
        state = json.loads(self._popup_json if view in POPUP_VIEWS else getattr(self, "_" + view + "_json"))
        payload = dict(view=view, height=height, session=state.get("session", -1))
        if not self._connected:
            self._safe_request("panel.resize", payload)
            return
        try:
            self._client.notify("panel.resize", payload)
        except (OSError, ConnectionError):
            self._connected = False
            self.connectionChanged.emit()
            self._reconnect.start()

    @pyqtProperty(QObject, notify=notesJsonChanged)
    def notesScreen(self):
        return self.steamScreen

    @pyqtProperty(str, notify=notesJsonChanged)
    def notesJson(self):
        return self._notes_json

    def _apply_notes(self, payload):
        self._notes_json = json.dumps(payload, ensure_ascii=False)
        self.notesJsonChanged.emit()

    @pyqtSlot(QObject, int)
    def noteLineSpacing(self, quick_document, spacing):
        from PyQt6.QtGui import QTextCursor, QTextBlockFormat
        if quick_document is None or not hasattr(quick_document, "textDocument"):
            return
        document = quick_document.textDocument()
        if document is None:
            return
        cursor = QTextCursor(document)
        cursor.select(QTextCursor.SelectionType.Document)
        fmt = QTextBlockFormat()
        fmt.setLineHeight(max(20, min(60, spacing)), QTextBlockFormat.LineHeightTypes.FixedHeight.value)
        if document.begin().blockFormat().lineHeight() != fmt.lineHeight():
            cursor.mergeBlockFormat(fmt)

    @pyqtSlot(str, int, result=str)
    def notesLayoutJson(self, notes_json, width):
        from ...servicios.notas.presentation import board_layout
        return json.dumps(board_layout(json.loads(notes_json), width), ensure_ascii=False)

    @pyqtSlot(QObject, result=bool)
    def moveNoteWindow(self, window):
        from PyQt6.QtGui import QWindow
        return bool(isinstance(window, QWindow) and window.startSystemMove())

    @pyqtSlot(QObject, result=bool)
    def resizeNoteWindow(self, window):
        from PyQt6.QtCore import Qt
        from PyQt6.QtGui import QWindow
        return bool(isinstance(window, QWindow) and window.startSystemResize(Qt.Edge.RightEdge | Qt.Edge.BottomEdge))

    @pyqtSlot(str, str, result=str)
    def notesAction(self, kind, encoded):
        try:
            data = json.loads(encoded)
            if not isinstance(data, dict):
                return "Nota inválida"
            if kind == "detach":
                from PyQt6.QtCore import QPoint
                from PyQt6.QtGui import QGuiApplication
                screen = QGuiApplication.screenAt(QPoint(int(data.get("x", 0)) + 170, int(data.get("y", 0)) + 30)) or QGuiApplication.primaryScreen()
                if screen is not None:
                    rect = screen.availableGeometry()
                    data["x"] = max(rect.x(), min(int(data.get("x", 0)), rect.right() - 339))
                    data["y"] = max(rect.y(), min(int(data.get("y", 0)), rect.bottom() - 379))
            data.update(kind=kind, session=json.loads(self._notes_json).get("session", -1))
            reply = self._safe_request("notes.action", data)
            return "" if reply and reply.get("ok") else (reply or {}).get("error", "Sin conexión con Jugoo")
        except (ValueError, TypeError):
            return "Nota inválida"

    @pyqtProperty(str, notify=steamJsonChanged)
    def steamJson(self):
        return self._steam_json

    def _apply_steam(self, payload):
        self._steam_json = json.dumps(payload, ensure_ascii=False)
        self.steamJsonChanged.emit()

    @pyqtSlot(str, str, bool)
    def steamAction(self, kind, appid, alternative):
        self._safe_request("steam.action", dict(kind=kind, appid=appid, alternative=alternative,
            session=json.loads(self._steam_json).get("session", -1)))

    @pyqtProperty(QObject, notify=steamJsonChanged)
    def steamScreen(self):
        from PyQt6.QtGui import QGuiApplication, QCursor
        return QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()

    @pyqtSlot(QObject)
    def prepareSteamWindow(self, window):
        from PyQt6.QtGui import QGuiApplication, QCursor, QWindow
        if isinstance(window, QWindow):
            screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
            if screen != window.screen():
                window.hide()
                window.setScreen(screen)

    @pyqtSlot(str, str, result=str)
    def filteredSteamJson(self, games_json, query):
        from ...models import SteamGame
        from ...widgets.juegos.presentation import filter_games
        rows = json.loads(games_json)
        order = filter_games(tuple(SteamGame(appid=row['appid'], name=row['name'], library_path='') for row in rows), query)
        by_id = {row['appid']: row for row in rows}
        return json.dumps([by_id[game.appid] for game in order], ensure_ascii=False)

    @pyqtProperty(str, notify=powerJsonChanged)
    def powerJson(self):
        return self._power_json

    @pyqtProperty(str, notify=powerAnchorJsonChanged)
    def powerAnchorJson(self):
        return self._power_anchor_json

    def _apply_power(self, payload):
        self._power_json = json.dumps(payload, ensure_ascii=False)
        self.powerJsonChanged.emit()

    @pyqtSlot()
    def refreshPower(self):
        data = self._safe_request("power.snapshot", {})
        if data is not None:
            self._apply_power(data)

    @pyqtSlot(str, str, str, result=str)
    def powerEvent(self, kind, action, token):
        data = dict(kind=kind, session=json.loads(self._power_json).get("session", -1))
        if action:
            data["action"] = action
        if token:
            data["token"] = token
        reply = self._safe_request("power.event", data)
        return "" if reply and reply.get("ok") else (reply or {}).get("error", "Sin conexión con Jugoo")

    @pyqtProperty(str, notify=tasksJsonChanged)
    def tasksJson(self):
        return self._tasks_json

    @pyqtProperty(str, notify=tasksAnchorJsonChanged)
    def tasksAnchorJson(self):
        return self._tasks_anchor_json

    def _apply_tasks(self, payload):
        self._tasks_json = json.dumps(payload, ensure_ascii=False)
        self.tasksJsonChanged.emit()

    @pyqtSlot()
    def refreshTasks(self):
        data = self._safe_request("tasks.snapshot", {})
        if data is not None:
            self._apply_tasks(data)

    @pyqtSlot(str, str, result=str)
    def tasksAction(self, kind, data_json):
        """Run a tasks panel action; returns "" or the error to show."""
        try:
            data = json.loads(data_json or "{}")
        except ValueError:
            data = {}
        if not isinstance(data, dict):
            data = {}
        data["kind"] = kind
        data["session"] = json.loads(self._tasks_json).get("session", -1)
        reply = self._safe_request("tasks.action", data)
        return "" if reply and reply.get("ok") else (reply or {}).get("error", "Sin conexión con Jugoo")

    @pyqtProperty(str, notify=bluetoothJsonChanged)
    def bluetoothJson(self):
        return self._bluetooth_json

    @pyqtProperty(str, notify=bluetoothAnchorJsonChanged)
    def bluetoothAnchorJson(self):
        return self._bluetooth_anchor_json

    def _apply_bluetooth(self, payload):
        self._bluetooth_json = json.dumps(payload, ensure_ascii=False)
        self.bluetoothJsonChanged.emit()

    @pyqtSlot()
    def refreshBluetooth(self):
        data = self._safe_request("bluetooth.snapshot", {})
        if data is not None:
            self._apply_bluetooth(data)

    @pyqtSlot(str, str, result=str)
    def bluetoothAction(self, kind, data_json):
        try:
            data = json.loads(data_json)
        except (ValueError, TypeError):
            return "No se pudo leer la acción"
        if not isinstance(data, dict):
            return "Acción inválida"
        data["kind"] = kind
        data["session"] = json.loads(self._bluetooth_json).get("session", -1)
        reply = self._safe_request("bluetooth.action", data)
        return "" if reply and reply.get("ok") else (reply or {}).get("error", "Sin conexión con Jugoo")

    # Of whichever popup of the bar is open: both say their ``view``.
    @pyqtProperty(str, notify=assistantJsonChanged)
    def assistantJson(self):
        return self._assistant_json

    def _apply_assistant(self, payload):
        self._assistant_json = json.dumps(payload, ensure_ascii=False)
        self.assistantJsonChanged.emit()

    @pyqtProperty(str, notify=popupJsonChanged)
    def popupJson(self):
        return self._popup_json

    @pyqtProperty(str, notify=popupAnchorJsonChanged)
    def popupAnchorJson(self):
        return self._popup_anchor_json

    def _apply_popup(self, payload):
        self._popup_json = json.dumps(payload, ensure_ascii=False)
        self.popupJsonChanged.emit()

    @pyqtSlot(str, str, "QVariantMap", result=str)
    def popupAction(self, view, kind, data):
        session = json.loads(self._popup_json).get("session", -1)
        reply = self._safe_request("popup.action", dict(data, view=view, kind=kind, session=session))
        return "" if reply and reply.get("ok") else (reply or {}).get("error", "Sin conexión con Jugoo")

    @pyqtProperty(str, notify=weatherJsonChanged)
    def weatherJson(self):
        return self._weather_json

    @pyqtProperty(str, notify=weatherAnchorJsonChanged)
    def weatherAnchorJson(self):
        return self._weather_anchor_json

    def _apply_weather(self, payload):
        self._weather_json = json.dumps(payload, ensure_ascii=False)
        self.weatherJsonChanged.emit()

    @pyqtSlot()
    def refreshWeather(self):
        data = self._safe_request("weather.snapshot", {})
        if data is not None:
            self._apply_weather(data)

    @pyqtSlot(str, result=str)
    def weatherAction(self, kind):
        data = dict(kind=kind, session=json.loads(self._weather_json).get("session", -1))
        reply = self._safe_request("weather.action", data)
        return "" if reply and reply.get("ok") else (reply or {}).get("error", "Sin conexión con Jugoo")

    @pyqtSlot(str)
    def weatherSearch(self, query):
        """City search for Settings. Runs here, in a short thread: the host
        answers on its UI thread and an HTTP wait there would freeze the bar."""
        import threading

        def search():
            from ...servicios.clima import geocodificacion
            try:
                answer = {"results": geocodificacion.buscar(query), "error": ""}
            except geocodificacion.ErrorRed:
                answer = {"results": [], "error": "Sin conexión: no se pudo buscar"}
            except geocodificacion.ErrorBusqueda as error:
                answer = {"results": [], "error": str(error)}
            self.weatherSearchDone.emit(json.dumps(answer | {"query": query}, ensure_ascii=False))

        threading.Thread(target=search, name="jugoo-clima-buscar", daemon=True).start()

    @pyqtProperty(str, notify=networkJsonChanged)
    def networkJson(self):
        return self._network_json

    @pyqtProperty(str, notify=networkAnchorJsonChanged)
    def networkAnchorJson(self):
        return self._network_anchor_json

    def _apply_network(self, payload):
        self._network_json = json.dumps(payload, ensure_ascii=False)
        self.networkJsonChanged.emit()

    @pyqtSlot()
    def refreshNetwork(self):
        data = self._safe_request("network.snapshot", {})
        if data is not None:
            self._apply_network(data)

    @pyqtSlot(str, str, result=str)
    def networkAction(self, kind, data_json):
        try:
            data = json.loads(data_json)
        except (ValueError, TypeError):
            return "No se pudo leer la acción"
        if not isinstance(data, dict):
            return "Acción inválida"
        data["kind"] = kind
        data["session"] = json.loads(self._network_json).get("session", -1)
        reply = self._safe_request("network.action", data)
        return "" if reply and reply.get("ok") else (reply or {}).get("error", "Sin conexión con Jugoo")

    @pyqtSlot(str, result=str)
    def revealWifiPassword(self, pc_password):
        """JSON con ``password`` o ``error``: la clave no pasa por networkJson."""
        session = json.loads(self._network_json).get("session", -1)
        reply = self._safe_request("network.action", {
            "kind": "reveal", "password": pc_password, "session": session})
        return json.dumps(reply or {"error": "Sin conexión con Jugoo"}, ensure_ascii=False)

    @pyqtProperty(str, notify=volumeOsdJsonChanged)
    def volumeOsdJson(self) -> str:
        return self._volume_osd_json

    @pyqtSlot(result=QMargins)
    def volumeOsdMargins(self):
        return QMargins(0, 0, 0, 96)

    @pyqtProperty(str, notify=radialJsonChanged)
    def radialJson(self) -> str:
        return self._radial_json

    @pyqtProperty(QObject, notify=radialJsonChanged)
    def radialScreen(self):
        from PyQt6.QtCore import QPoint
        from PyQt6.QtGui import QGuiApplication
        monitor = json.loads(self._radial_json).get("monitor", {})
        point = QPoint(int(monitor.get("x", 0) + monitor.get("width", 0) / 2),
                       int(monitor.get("y", 0) + monitor.get("height", 0) / 2))
        return QGuiApplication.screenAt(point) or QGuiApplication.primaryScreen()

    @pyqtSlot(str, str, bool)
    def radialEvent(self, kind, app_id="", visible=False):
        state = json.loads(self._radial_json)
        self._safe_request("radial.event", {"session": state.get("session", 0),
                           "kind": kind, "id": app_id, "visible": visible})

    @pyqtSlot(int, str, "QVariantList")
    def shotEvent(self, session, kind, rect):
        payload = {"session": session, "kind": kind}
        if kind in {"copy", "save"}:
            payload["rect"] = [int(value) for value in rect]
        self._safe_request("shot.event", payload)

    @pyqtSlot(int, str, int, str)
    def orbitEvent(self, session, kind, workspace, address):
        payload = {"session": session, "kind": kind}
        if kind in {"workspace", "move"}:
            payload["id"] = workspace
        if kind in {"window", "move"}:
            payload["address"] = address
        self._safe_request("orbit.event", payload)

    @pyqtSlot(str)
    def radialSound(self, name):
        if self._revolver is None:
            from ...servicios.audio.revolver import Revolver
            self._revolver = Revolver()
        self._revolver.play(name)

    @pyqtSlot(QObject)
    def prepareRadialWindow(self, window):
        from PyQt6.QtGui import QWindow
        if isinstance(window, QWindow) and window.screen() != self.radialScreen:
            window.hide()
            window.setScreen(self.radialScreen)

    @pyqtSlot(int, str, bool, str)
    def toastEvent(self, note_id, kind, inside=False, action=""):
        self._safe_request("notifications.toast_event",
                           {"id": note_id, "kind": kind, "inside": inside, "action": action})

    @pyqtSlot(int, int, result=QMargins)
    def whisperMargins(self, slot, height):
        from ...config import NOTIFICATIONS_WHISPER_TOP_MARGIN
        return QMargins(0, NOTIFICATIONS_WHISPER_TOP_MARGIN + max(0, slot) * (height + 8), 0, 0)

    @pyqtProperty(str, notify=notificationsJsonChanged)
    def notificationsJson(self) -> str:
        return self._notifications_json

    @pyqtProperty(str, notify=appRulesJsonChanged)
    def appRulesJson(self) -> str:
        """Apps muted or blocked in notifications: {muted: [...], blocked: [...]}."""
        return self._app_rules_json

    @pyqtProperty(str, notify=notificationsGroupJsonChanged)
    def notificationsGroupJson(self) -> str:
        return self._notifications_group_json

    @pyqtProperty(str, notify=notificationsAnchorJsonChanged)
    def notificationsAnchorJson(self) -> str:
        return self._notifications_anchor_json

    @pyqtProperty(bool, notify=notificationsPointerInsideChanged)
    def notificationsPointerInside(self) -> bool:
        return bool(self._notif_history_hover or self._notif_deck_hover)

    @pyqtProperty(bool, notify=includeHiddenChanged)
    def includeHidden(self) -> bool:
        return self._include_hidden

    @pyqtProperty(bool, notify=includeIgnoredChanged)
    def includeIgnored(self) -> bool:
        return self._include_ignored

    @pyqtProperty(bool, notify=connectionChanged)
    def connected(self) -> bool:
        return self._connected

    @pyqtProperty(str, notify=statusMessageChanged)
    def statusMessage(self) -> str:
        return self._status

    @pyqtSlot()
    def requestHide(self) -> None:
        # The host captures the mapped card before starting its close effect.
        # Keep pixels visible until the overlay is ready; offline Esc still works.
        if self._safe_request("hide", {}) is None:
            self._set_visible(False, animate=True)

    @pyqtSlot(str)
    def setView(self, view: str) -> None:
        if view not in _ALL_VIEWS:
            return
        if self._view != view:
            self._view = view
            self.viewChanged.emit()
            if self._visible:
                self._sync_native_window(True)

    @pyqtSlot(str)
    def setCategory(self, category: str) -> None:
        if not category:
            return
        if self._category != category:
            self._category = category
            self.categoryChanged.emit()
        self.setView("settings")

    @pyqtSlot(str)
    def setQuery(self, query: str) -> None:
        if query == self._query:
            return
        self._query = query
        self.queryChanged.emit()
        self.refreshApps()

    def _special_rows(self) -> list[dict[str, Any]] | None:
        """Rows for a sum, ``:setting`` or ``/folder``; None when searching apps."""
        query = self._query.strip()
        if query.startswith(":"):
            from ...servicios.busqueda.ajustes import buscar_ajustes

            return buscar_ajustes(json.loads(self._settings_json or "{}"), query[1:])
        if query.startswith("/"):
            if self._folders is None:
                from ...servicios.busqueda.carpetas import Carpetas

                self._folders = Carpetas(self._foldersReady.emit)
            self._folders.preparar()
            return self._folders.buscar(query[1:])
        # Most searches are names: skip them before loading the calculator.
        if not any(char.isdigit() for char in query):
            return None
        from ...servicios.busqueda.cuentas import calcular

        result = calcular(query)
        if result is None:
            return None
        return [{"kind": "sum", "id": result, "name": result, "comment": "Enter para copiar el resultado",
                 "icon": "accessories-calculator"}]

    def _on_folders_ready(self) -> None:
        if self._visible and self._view == "search" and self._query.strip().startswith("/"):
            self.refreshApps()

    @pyqtProperty("QVariantMap", constant=True)
    def coveredSettings(self) -> dict[str, bool]:
        """Settings without a row of their own: the card of another one edits them."""
        from ...servicios.busqueda.ajustes import CUBIERTOS

        return dict.fromkeys(CUBIERTOS, True)

    @pyqtSlot(str, str, result=str)
    def openResult(self, kind: str, target: str) -> str:
        """Open a search row that is not an app; returns "" or the error to show."""
        if kind == "setting":
            category, _, key = target.partition("\n")
            self.setCategory(category)
            self.settingRequested.emit(key)
            return ""
        if kind == "folder":
            reply = self._safe_request("search.open_folder", {"path": target})
        elif kind == "sum":
            reply = self._safe_request("search.copy", {"text": target})
        else:
            return ""
        if reply and reply.get("ok"):
            self.requestHide()
            return ""
        return (reply or {}).get("error") or "No se pudo completar la acción"

    @pyqtSlot()
    def refreshApps(self) -> None:
        rows = self._special_rows()
        if rows is not None:
            self._apps_json = json.dumps(rows, ensure_ascii=False)
            self.appsJsonChanged.emit()
            return
        data = self._safe_request("apps.snapshot", {"query": self._query})
        if not data:
            return
        self._apply_apps_payload(data)

    @pyqtSlot(str)
    def launchApp(self, app_id: str) -> None:
        if self._safe_request("apps.launch", {"id": app_id}):
            self.requestHide()

    @pyqtSlot(str)
    def newInstance(self, app_id: str) -> None:
        self._safe_request("apps.new_instance", {"id": app_id})

    @pyqtSlot(str)
    def togglePin(self, app_id: str) -> None:
        self._safe_request("apps.pin", {"id": app_id})

    @pyqtSlot(str)
    def toggleFavorite(self, app_id: str) -> None:
        self._safe_request("apps.favorite", {"id": app_id})

    @pyqtSlot(str)
    def toggleIgnore(self, app_id: str) -> None:
        self._safe_request("apps.ignore", {"id": app_id})

    @pyqtSlot(bool)
    def setIncludeHidden(self, enabled: bool) -> None:
        self._safe_request("apps.show_hidden", {"enabled": bool(enabled)})

    @pyqtSlot(bool)
    def setIncludeIgnored(self, enabled: bool) -> None:
        self._safe_request("apps.show_ignored", {"enabled": bool(enabled)})

    @pyqtSlot(str, str)
    def setSettingJson(self, key: str, value_json: str) -> None:
        try:
            value = json.loads(value_json)
        except json.JSONDecodeError:
            value = value_json
        # SettingsStore coerces string/path via str(value). A list/dict becomes a
        # Python repr (single quotes) and breaks *_json settings — keep canonical JSON text.
        if isinstance(value, (list, dict)):
            value = json.dumps(value, ensure_ascii=False)
        self._safe_request("settings.set", {"key": key, "value": value})

    @pyqtSlot(str, str, result=str)
    def wallpaperPreviewUrl(self, mode: str, path: str) -> str:
        data = self._safe_request("wallpaper.preview", {"mode": mode, "path": path or ""})
        if not data:
            return ""
        return str(data.get("url") or "")

    @pyqtSlot(str, str, result=str)
    def wallpaperPreviewName(self, mode: str, path: str) -> str:
        data = self._safe_request("wallpaper.preview", {"mode": mode, "path": path or ""})
        if not data:
            return ""
        return str(data.get("name") or "")

    @pyqtSlot(str)
    def vetoCat(self, name: str) -> None:
        """Hide a bar cat for good: there is no request to bring it back."""
        data = self._safe_request("settings.veto_cat", {"name": name})
        if not data or "choices" not in data:
            return
        current = json.loads(self._settings_json or "{}")
        for page in current.get("categories") or ():
            for item in page.get("settings") or ():
                if item.get("key") == "barra.keyboard_cat_style":
                    item["choices"] = data["choices"]
        self._settings_json = json.dumps(current, ensure_ascii=False)
        self.settingsJsonChanged.emit()

    @pyqtSlot(str, result=str)
    def keyboardCatPreviewUrl(self, name: str) -> str:
        """Idle sprite of a cat, read straight from the assets folder."""
        from ...servicios.teclado.gatos import idle_uri

        return idle_uri(name)

    @pyqtSlot(str, result=str)
    def keyboardCatGreeting(self, name: str) -> str:
        """JSON with a cat's greeting as in the bar: its pieces, or its frames and how long each one shows."""
        from ...servicios.teclado.animacion import RITMOS
        from ...servicios.teclado.gatos import SALUDAR, saludo

        return json.dumps({"ms": RITMOS[SALUDAR].ms, **saludo(name)})

    @pyqtSlot(result=str)
    def keyboardAccess(self) -> str:
        """JSON on why the cat cannot follow the keyboard; {} when it can.

        Checked here: this process inherits its groups from the bar.
        """
        from ...servicios.teclado.permiso import estado

        return json.dumps(estado(), ensure_ascii=False)

    @pyqtSlot(result=bool)
    def grantKeyboardAccess(self) -> bool:
        """Ask for the password to add the user to the input group."""
        return bool((self._safe_request("settings.keyboard_access", {}) or {}).get("ok"))

    @pyqtSlot(str, result=str)
    def catScene(self, folder: str) -> str:
        """How the pieces of a cat's state move, read straight from its folder."""
        from ...servicios.teclado.gatos import escena

        return escena(folder)

    @pyqtSlot(str, int, float, bool, bool)
    def catVoice(self, folder: str, mouth: int, ms: float, strong: bool, last: bool) -> None:
        """The sound of one of its talking pictures, from their folder; with 0 ms, it fades out."""
        if self._voz is None:
            from ...servicios.audio.voz import Voz
            self._voz = Voz()
        if ms <= 0:
            self._voz.callar()
            return
        cat, _, state = folder.rpartition("/keyboard/")[2].partition("/")
        self._voz.decir(f"{cat}/otra" if state.endswith("otra_hablando") else cat, mouth, ms, strong, last)

    @pyqtSlot(str, result="QVariantList")
    def catTrick(self, folder: str) -> list[str]:
        """The frames a cat changes shape with, read straight from its folder."""
        from ...servicios.teclado.gatos import truco

        return truco(folder)

    @pyqtSlot(str, result=str)
    def cursorPreviews(self, name: str) -> str:
        """JSON list of images of a mouse cursor, read straight from the files."""
        from ...servicios.escritorio.cursores import vistas

        return json.dumps(vistas(name))

    @pyqtSlot(result=str)
    def themeCatalog(self) -> str:
        """Every theme in themes/, whole, so its card can be drawn with it.

        Read from the files each time: a new theme shows up without a restart.
        """
        from dataclasses import asdict

        from ...identity import project_root
        from ...ui.theme_model import theme_catalog
        from ..bridge.serialize import serialize_theme_tokens

        return json.dumps([
            {"key": entry.key, "name": entry.theme.name if entry.theme else entry.key, "error": entry.error,
             "theme": serialize_theme_tokens(asdict(entry.theme.colors), theme=entry.theme) if entry.theme else None}
            for entry in theme_catalog(project_root() / "themes")
        ], ensure_ascii=False)

    # ---- The file chooser (FilePicker.qml). The answer comes later: nobody waits for it.
    @pyqtSlot(str, str, QJSValue)
    def chooseFile(self, title: str, kind: str, done: QJSValue) -> None:
        """``kind``: "image", "audio" or "" for any; ``done(path)`` only runs if one is chosen."""
        self._file_chosen = QJSValue(done)  # PyQt only lends it for this call
        self._safe_request("chooser.open", {"open": True})
        self.fileChooserAsked.emit(title, kind)

    @pyqtSlot(str)
    def fileChosen(self, path: str) -> None:
        done, self._file_chosen = self._file_chosen, None
        self._safe_request("chooser.open", {"open": False})
        if path and done is not None:
            result = done.call([QJSValue(path)])
            if result.isError():
                print(f"jugoo --qt-center: file chooser: {result.toString()}", file=sys.stderr)

    @pyqtProperty(str, notify=chooserJsonChanged)
    def chooserJson(self) -> str:
        """What another app is asking for (qt/host/selector.py); {} if none is."""
        return self._chooser_json

    def _apply_chooser(self, payload) -> None:
        self._chooser_json = json.dumps(payload, ensure_ascii=False)
        self.chooserJsonChanged.emit()

    @pyqtSlot(int, str, int)
    def chooserDone(self, ident: int, paths: str, chosen_filter: int) -> None:
        self._safe_request("chooser.done", {"id": ident, "paths": json.loads(paths), "filter": chosen_filter})

    @pyqtSlot(result=str)
    def filePlaces(self) -> str:
        from .archivos import places
        return json.dumps(places())

    @pyqtSlot(str, result=str)
    def fileStart(self, kind: str) -> str:
        from .archivos import start_folder
        return start_folder(kind)

    @pyqtSlot(str, str, bool, str, result=str)
    def listFolder(self, path: str, kind: str, hidden: bool, patterns: str) -> str:
        """``patterns``: JSON list with those of an app's filter; "" for none."""
        from .archivos import list_folder
        return json.dumps(list_folder(path, kind, hidden, json.loads(patterns) if patterns else None))

    @pyqtSlot(str, str, result=str)
    def saveTarget(self, folder: str, name: str) -> str:
        from .archivos import save_target
        return json.dumps(save_target(folder, name))

    @pyqtSlot(str, str, result=str)
    def makeFolder(self, folder: str, name: str) -> str:
        from .archivos import make_folder
        return json.dumps(make_folder(folder, name))

    @pyqtSlot(str, result=str)
    def pickFile(self, path: str) -> str:
        """How to run a chosen file: JSON {path, name, command}, or "" if it cannot be."""
        data = self._safe_request("settings.pick_file", {"path": path})
        if not data or not data.get("ok"):
            return ""
        return json.dumps(
            {"path": data.get("path", ""), "name": data.get("name", ""), "command": data.get("command", "")},
            ensure_ascii=False,
        )

    @pyqtSlot(str)
    def previewSound(self, key: str) -> None:
        self._safe_request("settings.preview_sound", {"key": key})

    @pyqtSlot(result=str)
    def nightModeStatus(self) -> str:
        """JSON {ok, message}: what night mode is doing right now."""
        return json.dumps(self._safe_request("night_mode.status", {}) or {}, ensure_ascii=False)

    @pyqtSlot(str, result=str)
    def sddmAction(self, kind: str) -> str:
        """status/apply/restore; JSON state now, ``sddmChanged`` when it finishes."""
        return json.dumps(self._safe_request("sddm.action", {"kind": kind}) or {}, ensure_ascii=False)

    @pyqtSlot(result=str)
    def shortcutsJson(self) -> str:
        """User shortcuts + active Hyprland binds (read-only), as JSON."""
        data = self._safe_request("shortcuts.snapshot", {})
        return json.dumps(data or {"shortcuts": [], "active_binds": []}, ensure_ascii=False)

    @pyqtSlot(str, str, result=str)
    def saveShortcut(self, ident: str, entry_json: str) -> str:
        """Add (empty ident) or update a user shortcut; returns "ok" or the error."""
        try:
            entry = json.loads(entry_json or "{}")
        except json.JSONDecodeError:
            return "Datos del atajo no válidos."
        if not isinstance(entry, dict):
            return "Datos del atajo no válidos."
        payload = {
            field: str(entry.get(field) or "")
            for field in ("kind", "app_id", "app_name", "command", "mods", "key", "description")
        }
        payload["kind"] = payload["kind"] or "app"
        if ident:
            payload["id"] = ident
        data = self._safe_request("shortcuts.update" if ident else "shortcuts.add", payload)
        return self._shortcut_result(data)

    @pyqtSlot(str, str, result=str)
    def describeBind(self, signature: str, description: str) -> str:
        """Descripción propia de un bind de base; vacía = volver a la de base."""
        return self._shortcut_result(self._safe_request(
            "shortcuts.describe", {"signature": signature, "description": description}))

    @pyqtSlot(str, result=str)
    def deleteShortcut(self, ident: str) -> str:
        return self._shortcut_result(self._safe_request("shortcuts.remove", {"id": ident}))

    @staticmethod
    def _shortcut_result(data) -> str:
        if data and data.get("ok"):
            return "ok"
        return str((data or {}).get("error") or "No se pudo guardar el atajo.")

    @pyqtSlot(result=str)
    def allAppsJson(self) -> str:
        """Installed apps without touching the launcher's query state."""
        data = self._safe_request("apps.snapshot", {"query": ""})
        return json.dumps((data or {}).get("apps") or [], ensure_ascii=False)

    @pyqtSlot(str, str, result=str)
    def pickImage(self, key: str, path: str) -> str:
        """Save a chosen image in a setting; returns where it is now, or "" if it could not be."""
        data = self._safe_request(
            "settings.pick_image",
            {"key": key, "path": path},
        )
        if not data or not data.get("ok"):
            return ""
        path = str(data.get("path") or data.get("value") or "")
        # Host already persisted; refresh local values cache if present.
        try:
            current = json.loads(self._settings_json) if self._settings_json else {}
        except json.JSONDecodeError:
            current = {}
        current.setdefault("values", {})
        current["values"][key] = path
        self._settings_json = json.dumps(current, ensure_ascii=False)
        self.settingsJsonChanged.emit()
        if key in {"general.avatar_path", "general.machine_image_path"}:
            profile = self._safe_request("profile.snapshot", {})
            if profile:
                self._profile_json = json.dumps(profile, ensure_ascii=False)
                self.profileJsonChanged.emit()
        return path

    @pyqtSlot(str, result=str)
    def applyDesktopWallpaper(self, path: str) -> str:
        """Apply the fixed wallpaper; returns "" on success or a user-facing error."""
        data = self._safe_request("desktop_wallpaper.apply", {"path": path or ""})
        if not data:
            return "Sin conexión con Jugoo."
        if not data.get("ok"):
            return str(data.get("error") or "No se pudo aplicar el fondo.")
        return ""

    @pyqtSlot(result=str)
    def monitorsJson(self) -> str:
        """Connected monitors, their real modes and the saved rule, as JSON."""
        data = self._safe_request("monitors.snapshot", {})
        return json.dumps(data or {"monitors": [], "scales": []}, ensure_ascii=False)

    @pyqtProperty(str, notify=monitorTrialJsonChanged)
    def monitorTrialJson(self) -> str:
        """Monitor recién desactivado a la espera de confirmar: {token, name, seconds} o {}."""
        return json.dumps(self._monitor_trial, ensure_ascii=False)

    def _monitor_request(self, op: str, payload: dict[str, Any]) -> tuple[dict[str, Any], str]:
        data = self._safe_request(op, payload)
        if not data:
            return {}, "Sin conexión con Jugoo."
        if not data.get("ok"):
            return {}, str(data.get("error") or "No se pudo cambiar el monitor.")
        return data, ""

    def _set_monitor_trial(self, trial: dict[str, Any]) -> None:
        self._monitor_trial = trial
        self.monitorTrialJsonChanged.emit()
        self.monitorsChanged.emit()

    @pyqtSlot(str, result=str)
    def disableMonitor(self, name: str) -> str:
        """Desactiva en vivo y abre la cuenta atrás; "" o el error."""
        data, error = self._monitor_request("monitors.disable", {"name": name})
        if not error:
            self._set_monitor_trial({key: data[key] for key in ("token", "name", "seconds")})
        return error

    @pyqtSlot(str, result=str)
    def enableMonitor(self, name: str) -> str:
        _, error = self._monitor_request("monitors.enable", {"name": name})
        self.monitorsChanged.emit()
        return error

    @pyqtSlot(bool, result=str)
    def resolveMonitorTrial(self, keep: bool) -> str:
        """Mantener o revertir. Si falla la conexión, el vigilante revierte solo."""
        token = self._monitor_trial.get("token")
        if not token:
            return ""
        _, error = self._monitor_request("monitors.confirm" if keep else "monitors.revert", {"token": token})
        self._set_monitor_trial({})
        return error

    @pyqtSlot(str, str, str, result=str)
    def setMonitorMode(self, name: str, mode: str, scale: str) -> str:
        """Save mode/scale for one monitor and reload Hyprland; "" or the error."""
        data = self._safe_request(
            "monitors.set", {"name": name or "", "mode": mode or "auto", "scale": scale or "auto"}
        )
        if not data:
            return "Sin conexión con Jugoo."
        if not data.get("ok"):
            return str(data.get("error") or "No se pudo cambiar la pantalla.")
        return ""

    @pyqtSlot()
    def openSearch(self) -> None:
        self.setView("search")
        if self._visible and self._view == "search":
            QTimer.singleShot(0, self.focusSearchRequested.emit)

    @pyqtSlot()
    def refreshClipboard(self) -> None:
        data = self._safe_request("clipboard.snapshot", {})
        if data:
            self._apply_clipboard_payload(data)

    @pyqtSlot(str)
    def selectClipboard(self, entry_id: str) -> None:
        if not entry_id:
            return
        # Host hides + pastes; clear local visibility immediately for snappy UX.
        self._set_visible(False)
        self._safe_request("clipboard.select", {"id": entry_id})

    @pyqtSlot(str, result=str)
    def filteredClipboardJson(self, query: str) -> str:
        rows = self._clipboard_rows
        if not rows:
            return "[]"
        needle = (query or "").strip()
        if not needle:
            return json.dumps(rows, ensure_ascii=False)
        from ...servicios.portapapeles.historia import ClipboardEntry, search_entries

        entries = tuple(
            ClipboardEntry(
                id=str(row.get("id") or ""),
                text=str(row.get("text") or ""),
                copied_at=float(row.get("copied_at") or 0.0),
                kind=str(row.get("kind") or "text"),
                mime=str(row.get("mime") or ""),
            )
            for row in rows
            if row.get("id")
        )
        matched = {entry.id for entry in search_entries(entries, needle)}
        filtered = [row for row in rows if row.get("id") in matched]
        return json.dumps(filtered, ensure_ascii=False)

    @pyqtSlot(str, str, result=str)
    def clipboardPreview(self, text: str, query: str) -> str:
        from ...config import CLIPBOARD_PREVIEW_CHARS, CLIPBOARD_PREVIEW_LINES
        from ...servicios.portapapeles.historia import preview_match, preview_text

        if (query or "").strip():
            return preview_match(
                text or "",
                query,
                max_chars=CLIPBOARD_PREVIEW_CHARS,
                max_lines=CLIPBOARD_PREVIEW_LINES,
            )
        return preview_text(
            text or "",
            max_chars=CLIPBOARD_PREVIEW_CHARS,
            max_lines=CLIPBOARD_PREVIEW_LINES,
        )

    @pyqtSlot(float, result=str)
    def formatCopiedAgo(self, copied_at: float) -> str:
        from ...servicios.portapapeles.historia import format_copied_ago

        return format_copied_ago(float(copied_at or 0.0), now=time.time())

    @pyqtSlot()
    def refreshEmoji(self) -> None:
        data = self._safe_request("emoji.snapshot", {})
        if data:
            self._apply_emoji_payload(data)

    @pyqtSlot(str)
    def selectEmoji(self, glyph: str) -> None:
        if not glyph:
            return
        self._set_visible(False)
        self._safe_request("emoji.select", {"glyph": glyph})

    @pyqtProperty(int, notify=notificationPopupHeightChanged)
    def notificationPopupHeight(self) -> int:
        return self._notification_popup_height

    @pyqtSlot(int)
    def notificationsResize(self, height: int) -> None:
        height = max(110, min(540, int(height)))
        changed = height != self._notification_popup_height
        self._notification_popup_height = height
        if changed:
            self.notificationPopupHeightChanged.emit()
        self._safe_request("notifications.resize", {"height": height})

    @pyqtSlot()
    def refreshNotifications(self) -> None:
        data = self._safe_request("notifications.snapshot", {})
        if data:
            self._apply_notifications_payload(data)

    @pyqtSlot()
    def refreshAppRules(self) -> None:
        data = self._safe_request("notifications.app_rules", {})
        if data:
            self._apply_app_rules(data)

    def _apply_app_rules(self, payload: dict[str, Any]) -> None:
        text = json.dumps(
            {name: payload.get(name) or [] for name in ("muted", "blocked")}, ensure_ascii=False
        )
        if text != self._app_rules_json:
            self._app_rules_json = text
            self.appRulesJsonChanged.emit()

    @pyqtSlot(int)
    def notificationsMarkRead(self, note_id: int) -> None:
        self._safe_request("notifications.mark_read", {"id": int(note_id)})

    @pyqtSlot()
    def notificationsMarkAllRead(self) -> None:
        self._safe_request("notifications.mark_all_read", {})

    @pyqtSlot(int)
    def notificationsDismiss(self, note_id: int) -> None:
        self._safe_request("notifications.dismiss", {"id": int(note_id)})

    @pyqtSlot(str)
    def notificationsDismissMany(self, ids_json: str) -> None:
        try:
            ids = json.loads(ids_json or "[]")
        except json.JSONDecodeError:
            return
        if not isinstance(ids, list):
            return
        clean = [int(item) for item in ids if isinstance(item, int)]
        if clean:
            self._safe_request("notifications.dismiss_many", {"ids": clean})

    @pyqtSlot()
    def notificationsClearAll(self) -> None:
        self._safe_request("notifications.clear_all", {})

    @pyqtSlot(int, str)
    @pyqtSlot(int, str, bool)
    def notificationsInvoke(
        self, note_id: int, action: str, activate: bool = False
    ) -> None:
        if not action:
            return
        self._safe_request(
            "notifications.invoke",
            {
                "id": int(note_id),
                "action": str(action),
                "activate": bool(activate),
            },
        )

    @pyqtSlot()
    def notificationsTogglePaused(self) -> None:
        self._safe_request("notifications.toggle_paused", {})

    @pyqtSlot(str)
    def notificationsToggleAppMute(self, app_key: str) -> None:
        if not app_key:
            return
        self._safe_request("notifications.toggle_app_mute", {"app_key": str(app_key)})

    @pyqtSlot(str)
    def notificationsToggleAppBlocked(self, app_key: str) -> None:
        if not app_key:
            return
        self._safe_request(
            "notifications.toggle_app_blocked", {"app_key": str(app_key)}
        )

    @pyqtSlot(str)
    def notificationsOpenGroup(self, ids_json: str) -> None:
        try:
            ids = json.loads(ids_json or "[]")
        except json.JSONDecodeError:
            return
        if not isinstance(ids, list):
            return
        clean = [int(item) for item in ids if isinstance(item, int)]
        if not clean:
            return
        data = self._safe_request("notifications.open_group", {"ids": clean})
        if data:
            self._apply_notifications_group_payload(data)

    @pyqtSlot()
    def notificationsCloseGroup(self) -> None:
        self._safe_request("notifications.close_group", {})
        self._apply_notifications_group_payload(
            {"open": False, "ids": [], "items": [], "title": ""}
        )

    @pyqtSlot(bool)
    def notificationsHover(self, inside: bool) -> None:
        self.notificationsZoneHover("history", bool(inside))

    @pyqtSlot(str, bool)
    def notificationsZoneHover(self, zone: str, inside: bool) -> None:
        """Track pointer across history + deck windows as one hover region."""
        before = self.notificationsPointerInside
        key = str(zone or "")
        flag = bool(inside)
        if key == "deck":
            self._notif_deck_hover = flag
        else:
            self._notif_history_hover = flag
        if before == self.notificationsPointerInside:
            return
        self.notificationsPointerInsideChanged.emit()
        self._safe_request(
            "notifications.hover",
            {"inside": bool(self._notif_history_hover or self._notif_deck_hover)},
        )

    @pyqtSlot(float, result=str)
    def formatNotificationTime(self, timestamp: float) -> str:
        from datetime import datetime

        try:
            value = float(timestamp or 0.0)
        except (TypeError, ValueError):
            return ""
        if value <= 0:
            return ""
        return datetime.fromtimestamp(value).strftime("%H:%M")

    @pyqtSlot(str, result=str)
    def filteredEmojiJson(self, query: str) -> str:
        rows = self._emoji_catalog
        if not rows:
            return "[]"
        needle = (query or "").strip()
        if not needle:
            return json.dumps(rows, ensure_ascii=False)
        from ...servicios.emojis.catalogo import EmojiRecord, search_emojis

        entries = tuple(
            EmojiRecord(
                glyph=str(row.get("glyph") or ""),
                name=str(row.get("name") or ""),
                aliases=tuple(str(item) for item in (row.get("aliases") or []) if item),
            )
            for row in rows
            if row.get("glyph")
        )
        matched = {entry.glyph for entry in search_emojis(entries, needle)}
        filtered = [row for row in rows if row.get("glyph") in matched]
        return json.dumps(filtered, ensure_ascii=False)

    def _try_connect(self) -> None:
        if self._connected and self._client.connected:
            return
        try:
            if not self._client.connected:
                self._client.connect()
            hello = self._client.request("hello", {"role": "qt-center"})
            self._apply_hello(hello)
            self._connected = True
            self._status = "connected"
            self.connectionChanged.emit()
            self.statusMessageChanged.emit()
            self._reconnect.stop()
        except Exception as error:  # noqa: BLE001
            self._connected = False
            self._status = f"waiting host: {error}"
            self.connectionChanged.emit()
            self.statusMessageChanged.emit()

    def _on_push(self, message: Message) -> None:
        self._pushReceived.emit(message)

    def _handle_push(self, message: object) -> None:
        if not isinstance(message, Message):
            return
        op = message.op
        payload = message.payload or {}
        if op == "show":
            view = str(payload.get("view") or "search")
            category = payload.get("category")
            anchor = payload.get("anchor")
            if view not in _ALL_VIEWS:
                view = "search"
            if view == "settings" and isinstance(category, str) and category:
                self._category = category
                self.categoryChanged.emit()
            if view == "power":
                self._power_anchor_json = json.dumps(anchor or {})
                self.powerAnchorJsonChanged.emit()
            if view == "bluetooth":
                self._bluetooth_anchor_json = json.dumps(anchor or {})
                self.bluetoothAnchorJsonChanged.emit()
            if view == "tasks":
                self._tasks_anchor_json = json.dumps(anchor or {})
                self.tasksAnchorJsonChanged.emit()
            if view == "network":
                self._network_anchor_json = json.dumps(anchor or {})
                self.networkAnchorJsonChanged.emit()
            if view == "weather":
                self._weather_anchor_json = json.dumps(anchor or {})
                self.weatherAnchorJsonChanged.emit()
            if view in POPUP_VIEWS:
                self._popup_anchor_json = json.dumps(dict(anchor or {}, view=view))
                self.popupAnchorJsonChanged.emit()
            if view == "notifications":
                if isinstance(anchor, dict):
                    self._notifications_anchor_json = json.dumps(anchor, ensure_ascii=False)
                else:
                    self._notifications_anchor_json = "{}"
                self.notificationsAnchorJsonChanged.emit()
            self.setView(view)
            # Force re-present even if we thought we were already visible (stuck hide).
            self._set_visible(True, force=True)
            # Defer snapshot so mapping/focus are not blocked on a sync IPC round-trip.
            if view == "clipboard":
                QTimer.singleShot(0, self.refreshClipboard)
            elif view == "emoji":
                QTimer.singleShot(0, self.refreshEmoji)
            elif view == "notifications":
                QTimer.singleShot(0, self.refreshNotifications)
            elif view == "network":
                QTimer.singleShot(0, self.refreshNetwork)
            elif view == "bluetooth":
                QTimer.singleShot(0, self.refreshBluetooth)
            elif view == "power":
                QTimer.singleShot(0, self.refreshPower)
            elif view == "tasks":
                QTimer.singleShot(0, self.refreshTasks)
            elif view == "weather":
                QTimer.singleShot(0, self.refreshWeather)
            return
        if op == "hide":
            self._set_visible(False, animate=not bool(payload.get("immediate")))
            self._apply_notifications_group_payload(
                {"open": False, "ids": [], "items": [], "title": ""}
            )
            return
        if op == "quit":
            from PyQt6.QtGui import QGuiApplication

            self._set_visible(False)
            app = QGuiApplication.instance()
            if app is not None:
                app.quit()
            return
        if op == "apps.changed":
            # The push carries every app: with something typed, ask for its matches.
            if self._query.strip():
                self.refreshApps()
            else:
                self._apply_apps_payload(payload)
            return
        if op == "sddm.changed":
            self.sddmChanged.emit(json.dumps(payload, ensure_ascii=False))
            return
        if op == "settings.changed":
            self._merge_settings_values(payload)
            return
        if op == "theme.changed":
            self._apply_theme_payload(payload)
            return
        if op == "profile.changed":
            self._profile_json = json.dumps(payload, ensure_ascii=False)
            self.profileJsonChanged.emit()
            return
        if op == "clipboard.changed":
            self._apply_clipboard_payload(payload)
            return
        if op == "notifications.toasts":
            self._toasts_json = json.dumps(payload, ensure_ascii=False)
            self.toastsJsonChanged.emit()
            return
        if op == "bar.menu":
            self._bar_menu_json = json.dumps(payload, ensure_ascii=False)
            self.barMenuJsonChanged.emit()
            return
        if op == "bar.state":
            self._apply_bar_preferences(payload)
            self._bar_json = json.dumps(payload, ensure_ascii=False)
            self.barJsonChanged.emit()
            self._apply_dock(payload)
            return
        if op == "bar.live":
            if "dock" in payload:
                self._apply_dock(payload)
                payload = {key: value for key, value in payload.items() if key != "dock"}
            if payload:
                self._bar_live_json = json.dumps(payload, ensure_ascii=False)
                self.barLiveJsonChanged.emit()
            return
        if op == "bar.paws":
            left, right = payload["down"]
            self.barPaws.emit(left, right, payload["hit"])
            return
        if op == "bar.spectrum":
            self._bar_spectrum_json = json.dumps(payload, ensure_ascii=False)
            self.barSpectrumJsonChanged.emit()
            return
        if op == "assistant.changed":
            self._apply_assistant(payload)
            return
        if op == "volume.osd":
            self._volume_osd_json = json.dumps(payload, ensure_ascii=False)
            self.volumeOsdJsonChanged.emit()
            return
        if op == "orbit.state":
            self.orbitChanged.emit(json.dumps(payload))
            return
        if op == "shot.state":
            self.shotChanged.emit(json.dumps(payload))
            return
        if op == "radial.state":
            from .icons_provider import configure_icon_theme
            configure_icon_theme(str(payload.get("icon_theme") or ""))
            self._radial_json = json.dumps(payload, ensure_ascii=False)
            self.radialJsonChanged.emit()
            return
        if op == "notes.changed":
            self._apply_notes(payload)
            return
        if op == "chooser.changed":
            self._apply_chooser(payload)
            return
        if op == "steam.changed":
            self._apply_steam(payload)
            return
        if op == "tasks.changed":
            self._apply_tasks(payload)
            return
        if op == "power.changed":
            self._apply_power(payload)
            return
        if op == "bluetooth.changed":
            self._apply_bluetooth(payload)
            return
        if op == "network.changed":
            self._apply_network(payload)
            return
        if op == "crono.outside":
            self.cronoOutside.emit()
            return
        if op == "crono.toggle":
            self.cronoToggled.emit(int(payload.get("x", 0)), int(payload.get("y", 0)))
            return
        if op == "weather.changed":
            self._apply_weather(payload)
            return
        if op == "popup.changed":
            self._apply_popup(payload)
            return
        if op == "notifications.changed":
            self._apply_notifications_payload(payload)
            return
        if op == "notifications.app_rules":
            self._apply_app_rules(payload)
            return
        if op == "notifications.group":
            self._apply_notifications_group_payload(payload)

    def _apply_hello(self, hello: dict[str, Any]) -> None:
        self._bar_menu_json = json.dumps(hello.get("bar_menu") or {"visible": False})
        self.barMenuJsonChanged.emit()
        self._apply_bar_preferences(hello.get("bar") or {})
        self._bar_json = json.dumps(hello.get("bar") or {"enabled": False}, ensure_ascii=False)
        self._apply_dock(hello.get("bar") or {})
        self._bar_spectrum_json = json.dumps((hello.get("bar") or {}).get("spectrum") or {}, ensure_ascii=False)
        self.barJsonChanged.emit()
        self.barSpectrumJsonChanged.emit()
        # hello result wraps state under the request reply payload.
        apps = hello.get("apps") or {}
        settings = hello.get("settings") or {}
        theme = hello.get("theme") or {}
        profile = hello.get("profile") or {}
        clipboard = hello.get("clipboard") or {}
        notifications = hello.get("notifications") or {}
        self._apply_apps_payload(apps)
        self._settings_json = json.dumps(settings, ensure_ascii=False)
        self.settingsJsonChanged.emit()
        self._apply_theme_payload(theme)
        self._profile_json = json.dumps(profile, ensure_ascii=False)
        self.profileJsonChanged.emit()
        self._apply_clipboard_payload(clipboard)
        self._toasts_json = json.dumps(hello.get("toasts") or {}, ensure_ascii=False)
        self.toastsJsonChanged.emit()
        self._apply_assistant(hello.get("assistant") or {})
        self._volume_osd_json = json.dumps(hello.get("volume_osd") or {"visible": False}, ensure_ascii=False)
        self.volumeOsdJsonChanged.emit()
        self._radial_json = json.dumps(hello.get("radial") or {"visible": False}, ensure_ascii=False)
        from .icons_provider import configure_icon_theme
        configure_icon_theme(str((hello.get("radial") or {}).get("icon_theme") or ""))
        self.radialJsonChanged.emit()
        self._apply_notifications_payload(notifications)
        self._apply_network(hello.get("network") or {})
        self._apply_bluetooth(hello.get("bluetooth") or {})
        self._apply_notes(hello.get("notes") or {})
        self._apply_steam(hello.get("steam") or {})
        self._apply_chooser(hello.get("chooser") or {})
        self._apply_power(hello.get("power") or {})
        self._apply_tasks(hello.get("tasks") or {})
        self._apply_weather(hello.get("weather") or {})
        self._apply_popup(hello.get("popup") or {})
        pending = hello.get("pending_show")
        if isinstance(pending, dict):
            self._handle_push(Message(op="show", payload=pending))
        elif hello.get("visible"):
            self._set_visible(True)

    def _apply_apps_payload(self, payload: dict[str, Any]) -> None:
        apps = payload.get("apps")
        if not isinstance(apps, list):
            apps = []
        self._apps_json = json.dumps(apps, ensure_ascii=False)
        self.appsJsonChanged.emit()
        hidden = bool(payload.get("include_hidden", self._include_hidden))
        ignored = bool(payload.get("include_ignored", self._include_ignored))
        if hidden != self._include_hidden:
            self._include_hidden = hidden
            self.includeHiddenChanged.emit()
        if ignored != self._include_ignored:
            self._include_ignored = ignored
            self.includeIgnoredChanged.emit()

    def _apply_clipboard_payload(self, payload: dict[str, Any]) -> None:
        entries = payload.get("entries")
        if not isinstance(entries, list):
            entries = []
        self._clipboard_rows = [row for row in entries if isinstance(row, dict)]
        self._clipboard_json = json.dumps(self._clipboard_rows, ensure_ascii=False)
        self.clipboardJsonChanged.emit()

    def _apply_emoji_payload(self, payload: dict[str, Any]) -> None:
        catalog = payload.get("catalog")
        recent = payload.get("recent")
        if not isinstance(catalog, list):
            catalog = []
        if not isinstance(recent, list):
            recent = []
        self._emoji_catalog = [row for row in catalog if isinstance(row, dict)]
        self._emoji_recent = [row for row in recent if isinstance(row, dict)]
        try:
            self._emoji_columns = max(1, int(payload.get("columns") or 9))
        except (TypeError, ValueError):
            self._emoji_columns = 9
        self._emoji_json = json.dumps(
            {
                "catalog": self._emoji_catalog,
                "recent": self._emoji_recent,
                "columns": self._emoji_columns,
            },
            ensure_ascii=False,
        )
        self.emojiJsonChanged.emit()

    def _apply_notifications_payload(self, payload: dict[str, Any]) -> None:
        groups = payload.get("groups")
        if not isinstance(groups, list):
            groups = []
        muted = payload.get("muted_apps")
        blocked = payload.get("blocked_apps")
        if not isinstance(muted, dict):
            muted = {}
        if not isinstance(blocked, dict):
            blocked = {}
        data = {
            "groups": [row for row in groups if isinstance(row, dict)],
            "count": int(payload.get("count") or 0),
            "unread": int(payload.get("unread") or 0),
            "paused": bool(payload.get("paused")),
            "muted_apps": muted,
            "blocked_apps": blocked,
        }
        self._notifications_json = json.dumps(data, ensure_ascii=False)
        self.notificationsJsonChanged.emit()

    def _apply_notifications_group_payload(self, payload: dict[str, Any]) -> None:
        items = payload.get("items")
        if not isinstance(items, list):
            items = []
        ids = payload.get("ids")
        if not isinstance(ids, list):
            ids = []
        data = {
            "open": bool(payload.get("open")),
            "ids": [int(item) for item in ids if isinstance(item, int)],
            "title": str(payload.get("title") or ""),
            "app_name": str(payload.get("app_name") or ""),
            "items": [row for row in items if isinstance(row, dict)],
        }
        encoded = json.dumps(data, ensure_ascii=False)
        if encoded != self._notifications_group_json:
            self._notifications_group_json = encoded
            self.notificationsGroupJsonChanged.emit()

    def _merge_settings_values(self, payload: dict[str, Any]) -> None:
        try:
            current = json.loads(self._settings_json) if self._settings_json else {}
        except json.JSONDecodeError:
            current = {}
        values = payload.get("values")
        if isinstance(values, dict):
            current["values"] = values
        elif "key" in payload:
            current.setdefault("values", {})
            current["values"][payload["key"]] = payload.get("value")
        self._settings_json = json.dumps(current, ensure_ascii=False)
        self.settingsJsonChanged.emit()

    def _set_visible(self, visible: bool, *, force: bool = False, animate: bool = False) -> None:
        self._animate_close = animate and not visible
        if self._visible == visible:
            if force and visible:
                # QML present() is driven by visibleChanged — re-fire so show works
                # after a compositor unmap that left our flag stuck true.
                self.visibleChanged.emit()
                self._sync_native_window(True)
                self._request_focus_for_view()
            return
        self._visible = visible
        if not visible:
            self._notif_history_hover = False
            self._notif_deck_hover = False
            self.notificationsPointerInsideChanged.emit()
        self.visibleChanged.emit()
        self._sync_native_window(visible)
        if visible:
            self._request_focus_for_view()

    def _request_focus_for_view(self) -> None:
        if self._view == "clipboard":
            QTimer.singleShot(0, self.focusClipboardSearchRequested.emit)
        elif self._view == "emoji":
            QTimer.singleShot(0, self.focusEmojiSearchRequested.emit)
        elif self._view == "notifications":
            QTimer.singleShot(0, self.focusNotificationsRequested.emit)
        elif self._view in _CENTER_VIEWS:
            QTimer.singleShot(0, self.focusSearchRequested.emit)

    def _sync_native_window(self, visible: bool) -> None:
        """Map/unmap QQuickWindows from Python — more reliable than QML alone on Wayland."""
        from PyQt6.QtGui import QGuiApplication

        from ...identity import (
            TITLE_QT_CENTER,
            TITLE_QT_CLIPBOARD,
            TITLE_QT_EMOJI,
            TITLE_QT_NOTIFICATIONS,
            TITLE_QT_NOTIFICATION_DECK,
        )

        app = QGuiApplication.instance()
        if app is None:
            return
        show_center = visible and self._view in _CENTER_VIEWS
        show_clipboard = visible and self._view == "clipboard"
        show_emoji = visible and self._view == "emoji"
        show_notifications = visible and self._view == "notifications"
        for window in app.topLevelWindows():
            name = window.objectName() or ""
            title = window.title() or ""
            # Prefer objectName: Wayland/Hyprland may append " — AppDisplayName" to title.
            is_center = name == "jugoo-qt-center" or title.startswith(TITLE_QT_CENTER)
            is_clipboard = name == "jugoo-qt-clipboard" or title.startswith(
                TITLE_QT_CLIPBOARD
            )
            is_emoji = name == "jugoo-qt-emoji" or title.startswith(TITLE_QT_EMOJI)
            is_deck = name == "jugoo-qt-notification-deck" or title.startswith(
                TITLE_QT_NOTIFICATION_DECK
            )
            is_notifications = name == "jugoo-qt-notifications" or (
                title.startswith(TITLE_QT_NOTIFICATIONS) and not is_deck
            )
            panel_view = name.removeprefix("jugoo-qt-")
            if panel_view in PANEL_VIEWS:
                show_panel = visible and self._view == panel_view
                if show_panel or self._view != panel_view or not self._animate_close:
                    window.setVisible(show_panel)
                if show_panel:
                    window.requestActivate()
                    window.raise_()
            elif is_center:
                # QML hides them once they have gone back where they came from.
                if show_center or not self._animate_close:
                    window.setVisible(show_center)
                if show_center:
                    window.requestActivate()
                    window.raise_()
            elif is_clipboard:
                if show_clipboard or not self._animate_close:
                    window.setVisible(show_clipboard)
                if show_clipboard:
                    window.requestActivate()
                    window.raise_()
            elif is_emoji:
                if show_emoji or not self._animate_close:
                    window.setVisible(show_emoji)
                if show_emoji:
                    window.requestActivate()
                    window.raise_()
            elif is_deck:
                # Deck maps itself when a group opens; force-hide with the popup.
                if not show_notifications and not self._animate_close:
                    window.setVisible(False)
            elif is_notifications:
                if show_notifications or not self._animate_close:
                    window.setVisible(show_notifications)
                if show_notifications:
                    window.requestActivate()
                    window.raise_()

    def _safe_request(self, op: str, payload: dict[str, Any]) -> dict[str, Any] | None:
        if not self._connected:
            self._status = "offline"
            self.statusMessageChanged.emit()
            return None
        try:
            return self._client.request(op, payload)
        except Exception as error:  # noqa: BLE001
            self._status = str(error)
            self.statusMessageChanged.emit()
            self._connected = False
            self.connectionChanged.emit()
            if not self._reconnect.isActive():
                self._reconnect.start()
            return None
