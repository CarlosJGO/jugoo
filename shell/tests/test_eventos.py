"""Names of the events, and controllers that take what the bus gives them on GTK."""

from __future__ import annotations

import ast
from collections import defaultdict
from pathlib import Path
import threading
from types import SimpleNamespace
from unittest import mock

import gi
import pytest

gi.require_version("Gtk", "3.0")
from gi.repository import GLib

from shell.eventbus import EventBus
from shell.models import (
    ActiveWindow, ApplicationsSnapshot, AudioSnapshot, HyprlandSnapshot, SystemVolumeState,
)

_SHELL = Path(__file__).resolve().parents[1]


# —— names: one constant each, next to the service that emits it ——
def _is_text(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def _scan():
    """(literal names in bus calls, constant -> [(file, value)], constants used in bus calls)."""
    literal, defined, used = [], defaultdict(list), set()
    for path in sorted(_SHELL.rglob("*.py")):
        if "tests" in path.parts:
            continue
        name = str(path.relative_to(_SHELL))
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.Assign) and _is_text(node.value) and isinstance(node.targets[0], ast.Name):
                defined[node.targets[0].id].append((name, node.value.value))
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.args):
                continue
            if node.func.attr not in ("emit", "subscribe", "unsubscribe") or "bus" not in ast.unparse(node.func.value):
                continue
            event = node.args[0]
            if _is_text(event):
                literal.append(f"{name}:{node.lineno} {event.value}")
            elif isinstance(event, ast.Name):
                used.add(event.id)
    return literal, defined, used


def test_every_event_name_is_written_once() -> None:
    literal, defined, used = _scan()
    assert literal == []
    events = {value for constant in used for _file, value in defined[constant]}
    assert {"workspace_changed", "active_window_changed", "settings_changed"} <= events
    places = defaultdict(set)
    for constant, definitions in defined.items():
        for file, value in definitions:
            if value in events:
                places[value].add((file, constant))
    assert {value: where for value, where in places.items() if len(where) > 1} == {}


def test_the_bar_listens_to_events_that_exist() -> None:
    from shell.qt.host import bar

    declared = {value for definitions in _scan()[1].values() for _file, value in definitions}
    own = {"audio_visualizer_changed", "keyboard_cat_frame", "keyboard_cat_paws"}
    assert set(bar._EVENTS) | own <= declared


# —— one trip to GTK: when the callback runs, the work is done ——
def _window(fullscreen: bool) -> ActiveWindow:
    return ActiveWindow("0x1", "", "", "", "", fullscreen=int(fullscreen))


def _volume(percent: int) -> AudioSnapshot:
    return AudioSnapshot(workspaces_audio=(), system_volume=SystemVolumeState(
        sink_name="s", sink_description="Altavoz", volume=percent / 100, is_muted=False))


@pytest.fixture
def bus(monkeypatch) -> EventBus:
    """Delivers at once, and nobody may ask for a second trip."""
    def again(*_args, **_kwargs):
        raise AssertionError("second idle_add")
    monkeypatch.setattr(GLib, "idle_add", again)
    return EventBus()


def _emit(bus: EventBus, capsys, event: str, payload: object = None) -> None:
    bus.emit(event, payload)
    assert "failed in" not in capsys.readouterr().out  # the bus prints what a callback raises


def test_notifications_act_in_the_callback(monkeypatch, capsys) -> None:
    from shell.controllers import notifications
    from shell.servicios.escritorio.hyprland import ACTIVE_WINDOW_CHANGED, FULLSCREEN_CHANGED
    from shell.servicios.notificaciones.notifications import (
        NOTIFICATION_RECEIVED, NOTIFICATIONS_PAUSED_CHANGED,
    )
    toasts, assistant = mock.Mock(), mock.Mock()
    monkeypatch.setattr(notifications, "NotificationToastManager", lambda *_a, **_k: toasts)
    monkeypatch.setattr(notifications, "AssistantPresenter", lambda *_a, **_k: assistant)
    monkeypatch.setattr(GLib, "idle_add", lambda *_a: 0)  # the constructor looks once at the desktop
    real_bus, service = EventBus(), mock.Mock(paused=False)
    controller = notifications.NotificationsController(real_bus, service, mock.Mock(), mock.Mock())
    monkeypatch.setattr(GLib, "idle_add", mock.Mock(side_effect=AssertionError("second idle_add")))

    _emit(real_bus, capsys, FULLSCREEN_CHANGED, HyprlandSnapshot(workspaces=(), active_window=_window(True)))
    _emit(real_bus, capsys, ACTIVE_WINDOW_CHANGED, _window(False))
    assert toasts.set_fullscreen.call_args_list == [mock.call(True), mock.call(False)]

    _emit(real_bus, capsys, NOTIFICATIONS_PAUSED_CHANGED, False)
    toasts.clear_presentations.assert_not_called()
    service.paused = True
    _emit(real_bus, capsys, NOTIFICATIONS_PAUSED_CHANGED, True)
    toasts.clear_presentations.assert_called_once()
    _emit(real_bus, capsys, NOTIFICATION_RECEIVED, mock.Mock())  # paused: received and ignored

    controller.close()
    _emit(real_bus, capsys, ACTIVE_WINDOW_CHANGED, _window(True))
    assert toasts.set_fullscreen.call_count == 2


def test_the_audio_panel_and_the_volume_act_in_the_callback(bus, capsys) -> None:
    from shell.controllers.volume_osd import VolumeOsdController
    from shell.controllers.workspace_interaction import WorkspaceInteractionController
    from shell.servicios.audio.audio import AUDIO_CHANGED

    shell, audio = mock.Mock(), mock.Mock(snapshot=_volume(40))
    osd = VolumeOsdController(bus, audio, shell, hide_delay_ms=60_000)
    osd.start()
    interaction = WorkspaceInteractionController.__new__(WorkspaceInteractionController)
    panel = mock.Mock(workspace_id=2)
    interaction._panel = SimpleNamespace(maybe=panel)
    bus.subscribe(AUDIO_CHANGED, interaction._sync_panel_audio)
    changed = _volume(55)
    _emit(bus, capsys, AUDIO_CHANGED, changed)
    assert shell.qt_center.publish_volume_osd.call_args.args[0]["percent"] == 55
    panel.sync_audio.assert_called_once_with(changed.get_workspace_audio(2), changed)
    osd.close()


def test_media_mode_acts_in_the_callback(bus, capsys) -> None:
    from shell.controllers.media import MediaController
    from shell.servicios.multimedia.media import MEDIA_DISPLAY_MODE_CHANGED

    service, popup = mock.Mock(), mock.Mock()
    controller = MediaController(bus, service, mock.Mock(), mock.Mock())
    _emit(bus, capsys, MEDIA_DISPLAY_MODE_CHANGED, "player")  # no popup yet
    controller._popup = SimpleNamespace(maybe=popup)
    _emit(bus, capsys, MEDIA_DISPLAY_MODE_CHANGED, "player")
    popup.refresh.assert_called_once_with(service.snapshot)


def test_network_and_bluetooth_act_in_the_callback(bus, capsys) -> None:
    from shell.controllers.control_center import ControlCenterController
    from shell.servicios.bluetooth.bluetooth import BLUETOOTH_CHANGED
    from shell.servicios.red.network import NETWORK_CHANGED

    controller = ControlCenterController.__new__(ControlCenterController)
    popup = mock.Mock()
    controller._full_center = SimpleNamespace(maybe=popup)
    for event in (NETWORK_CHANGED, BLUETOOTH_CHANGED):
        bus.subscribe(event, controller._on_state_changed)
        _emit(bus, capsys, event)
    assert popup.refresh.call_count == 2


def test_pinned_apps_act_in_the_callback(bus, capsys) -> None:
    from shell.controllers.pinned_apps import PinnedAppsController

    controller = PinnedAppsController.__new__(PinnedAppsController)
    controller._open, controller._snapshot = True, ApplicationsSnapshot(applications=(), pinned_ids=("a",))
    controller.close_popup, controller._apply_runtime = mock.Mock(), mock.Mock()
    bus.subscribe("windows", controller._on_windows_changed)
    bus.subscribe("apps", controller._on_applications_changed)
    _emit(bus, capsys, "windows")
    controller._apply_runtime.assert_called_once()
    _emit(bus, capsys, "apps", ApplicationsSnapshot(applications=(), pinned_ids=()))
    controller.close_popup.assert_called_once()


def test_the_tasks_panel_opens_in_the_callback(bus, capsys) -> None:
    from shell.controllers.tasks import TasksController
    from shell.servicios.tareas.tasks import TASKS_PANEL_REQUESTED

    shell = SimpleNamespace(qt_center=mock.Mock(is_visible=False), control_center_controller=mock.Mock())
    controller = TasksController(bus, shell)
    _emit(bus, capsys, TASKS_PANEL_REQUESTED)
    shell.control_center_controller.toggle_tasks_panel.assert_called_once()
    controller.close()


def test_a_setting_still_waits_its_turn_but_the_bus_does_not(monkeypatch) -> None:
    """The setting hook does not come from the bus: its deferral is the only one."""
    from shell.app import ShellApplication

    queued: list = []
    monkeypatch.setattr(GLib, "idle_add", lambda callback, *_a: queued.append(callback) or 1)
    shell = ShellApplication.__new__(ShellApplication)
    shell.qt_center, shell.aidyc_tasks = mock.Mock(), mock.Mock()
    shell._on_tasks_panel_data_changed(None)
    shell.qt_center.tasks.changed.assert_called_once()
    assert queued == []
    shell._on_aidyc_setting_changed(None, None, None)
    shell.qt_center.tasks.changed.assert_called_once()
    (callback,) = queued
    assert not callback()  # GLib drops it after one run
    assert shell.qt_center.tasks.changed.call_count == 2


def test_from_a_thread_it_arrives_on_gtk_in_one_trip(monkeypatch) -> None:
    """The real bus and loop: every event queues one source, and it is enough."""
    from shell.controllers.volume_osd import VolumeOsdController
    from shell.servicios.audio.audio import AUDIO_CHANGED

    bus, seen = EventBus(dispatch_on_main=True), []
    shell = mock.Mock()
    shell.qt_center.publish_volume_osd.side_effect = lambda data: seen.append(
        (data["percent"], threading.current_thread()))
    osd = VolumeOsdController(bus, mock.Mock(snapshot=_volume(40)), shell, hide_delay_ms=60_000)
    osd.start()
    context = GLib.MainContext.default()
    while context.iteration(False):
        pass
    trips: list = []
    real = GLib.idle_add
    monkeypatch.setattr(GLib, "idle_add", lambda *args: trips.append(args) or real(*args))
    thread = threading.Thread(target=bus.emit, args=(AUDIO_CHANGED, _volume(70)))
    thread.start()
    thread.join()
    assert seen == []
    while context.iteration(False):
        pass
    assert seen == [(70, threading.main_thread())]
    assert len(trips) == 1
    bus.emit(AUDIO_CHANGED, _volume(80))
    osd.close()  # closed with one on its way: it no longer shows
    while context.iteration(False):
        pass
    assert [percent for percent, _thread in seen] == [70, 70]  # the second hides it
    bus.close()
