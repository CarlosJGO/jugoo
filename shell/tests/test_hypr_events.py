"""One change in Hyprland is one round of queries and events, and none gets lost."""

from __future__ import annotations

import socket
import threading
import time

import pytest

from shell.eventbus import EventBus
from shell.servicios.escritorio import hyprland
from shell.servicios.escritorio.hyprland import HyprlandService

NAMES = (
    "workspace_changed", "active_window_changed", "window_opened", "window_closed",
    "fullscreen_changed", "monitor_changed", "floating_layout_changed",
)


class FakeHyprland:
    """Answers with its present state, as the compositor does, and notes each query."""

    def __init__(self) -> None:
        self.queries: list[str] = []
        self.windows = {"0x1": 1, "0x2": 1}
        self.floating: set[str] = set()
        self.focused_window = "0x1"
        self.fullscreen: str | None = None
        self.monitors = {"eDP-1": 1}
        self.focused = "eDP-1"
        self.special: dict[str, str] = {}

    def ask(self, command: str):
        self.queries.append(command)
        return getattr(self, f"_{command}")()

    def _client(self, address: str) -> dict:
        return {
            "address": address, "class": "kitty", "title": address, "mapped": True,
            "workspace": {"id": self.windows[address], "name": str(self.windows[address])},
            "floating": address in self.floating, "at": [0, 0], "size": [100, 100],
            "fullscreen": 2 if address == self.fullscreen else 0,
        }

    def _clients(self):
        return [self._client(address) for address in self.windows]

    def _workspaces(self):
        return [{"id": n, "name": str(n)} for n in sorted({*self.windows.values(), *self.monitors.values()})]

    def _activeworkspace(self):
        shown = self.monitors[self.focused]
        return {"id": shown, "name": str(shown)}

    def _activewindow(self):
        return self._client(self.focused_window) if self.focused_window in self.windows else {}

    def _monitors(self):
        return [
            {
                "name": name, "focused": name == self.focused,
                "activeWorkspace": {"id": shown, "name": str(shown)},
                "specialWorkspace": {"name": self.special.get(name, "")},
            }
            for name, shown in self.monitors.items()
        ]


@pytest.fixture
def desk(monkeypatch):
    hypr, bus = FakeHyprland(), EventBus()
    service = HyprlandService(bus, None)
    service._configured_workspace_names = ()
    monkeypatch.setattr(service, "_json", hypr.ask)
    service._refresh_full()
    hypr.queries.clear()
    emitted: list[tuple[str, object]] = []
    for name in NAMES:
        bus.subscribe(name, lambda payload, name=name: emitted.append((name, payload)))

    def happens(*lines: str) -> list[str]:
        """The socket says all of ``lines``; returns what was emitted."""
        hypr.queries.clear()
        emitted.clear()
        ours, theirs = socket.socketpair()
        with ours, theirs:
            theirs.sendall("".join(f"{line}\n" for line in lines).encode())
            theirs.shutdown(socket.SHUT_WR)
            service._read_events(ours)
        return [name for name, _ in emitted]

    yield hypr, service, happens, emitted
    service.close()


def _windows(service: HyprlandService) -> dict[int, set[str]]:
    return {w.id: {window.address for window in w.windows} for w in service.snapshot.workspaces}


def test_moving_a_window_is_one_round(desk):
    hypr, service, happens, _ = desk
    hypr.windows["0x2"] = 2
    assert happens("movewindow>>2,2", "movewindowv2>>2,2,2") == ["workspace_changed", "active_window_changed"]
    assert sorted(hypr.queries) == ["activewindow", "clients", "monitors", "workspaces"]
    assert _windows(service) == {1: {"0x1"}, 2: {"0x2"}}


def test_changing_workspace_is_one_light_round(desk):
    hypr, service, happens, _ = desk
    hypr.windows["0x2"] = 2
    happens("movewindow>>2,2")
    hypr.monitors["eDP-1"], hypr.focused_window = 2, "0x2"
    names = happens("activewindow>>kitty,0x2", "activewindowv2>>2", "workspace>>2", "workspacev2>>2,2")
    assert names == ["workspace_changed", "active_window_changed"]
    assert sorted(hypr.queries) == ["activewindow", "monitors"]
    assert [w.id for w in service.snapshot.workspaces if w.active] == [2]
    assert service.snapshot.active_window.address == "0x2"
    assert service.workspace_name_on("eDP-1") == "2"
    assert service.active_workspace_id == 2  # the bar and the orbits ask for this one


@pytest.mark.parametrize("event,shown", [("monitoradded", {"eDP-1": 1, "DP-1": 3}), ("monitorremoved", {"eDP-1": 1})])
def test_a_monitor_that_comes_or_goes_is_one_round(desk, event, shown):
    hypr, service, happens, _ = desk
    hypr.monitors = shown
    assert happens(f"{event}>>DP-1", f"{event}v2>>1,DP-1,Dell") == ["monitor_changed", "active_window_changed"]
    assert len(hypr.queries) == 4
    assert service.visible_workspace_names == frozenset(str(n) for n in shown.values())


def test_two_moves_in_a_row_both_count(desk):
    """Same event, different windows: the answer comes after both."""
    hypr, service, happens, _ = desk
    hypr.windows.update({"0x1": 3, "0x2": 2})
    names = happens("movewindow>>1,3", "movewindowv2>>1,3,3", "movewindow>>2,2", "movewindowv2>>2,2,2")
    assert names == ["workspace_changed", "active_window_changed"]
    assert _windows(service) == {1: set(), 2: {"0x2"}, 3: {"0x1"}}


def test_a_change_after_the_answer_has_its_own_round(desk):
    """The second event arrives when Hyprland has already been asked about the first."""
    hypr, service, _, emitted = desk
    emitted.clear()
    ours, theirs = socket.socketpair()
    ask = hypr.ask
    moved = threading.Event()

    def ask_and_move(command):
        reply = ask(command)
        if not moved.is_set() and command == "monitors":
            moved.set()
            hypr.windows["0x1"] = 3
            theirs.sendall(b"movewindow>>1,3\nmovewindowv2>>1,3,3\n")
        return reply

    service._json = ask_and_move
    reader = threading.Thread(target=service._read_events, args=(ours,), daemon=True)
    reader.start()
    try:
        hypr.windows["0x2"] = 2
        theirs.sendall(b"movewindow>>2,2\nmovewindowv2>>2,2,2\n")
        limit = time.monotonic() + 3
        while len(emitted) < 4 and time.monotonic() < limit:
            time.sleep(0.005)
    finally:
        theirs.close()
        reader.join(3)
        ours.close()
    assert [name for name, _ in emitted] == ["workspace_changed", "active_window_changed"] * 2
    assert _windows(service) == {1: set(), 2: {"0x2"}, 3: {"0x1"}}


def test_different_changes_at_once_each_have_their_event(desk):
    hypr, service, happens, emitted = desk
    del hypr.windows["0x2"]
    hypr.windows["0x3"] = 1
    hypr.focused_window = hypr.fullscreen = "0x3"
    names = happens("closewindow>>2", "openwindow>>3,1,kitty,0x3", "activewindow>>kitty,0x3", "fullscreen>>1")
    assert names == ["window_closed", "window_opened", "workspace_changed", "fullscreen_changed",
                     "active_window_changed"]
    assert len(hypr.queries) == 4
    assert all(payload is service.snapshot for name, payload in emitted if name != "active_window_changed")
    assert _windows(service) == {1: {"0x1", "0x3"}}
    assert service.monitor_has_fullscreen("eDP-1")


def test_only_the_focus_asks_only_for_the_focus(desk):
    hypr, service, happens, _ = desk
    hypr.focused_window = "0x2"
    assert set(happens("activewindow>>kitty,0x2", "activewindowv2>>2")) == {"workspace_changed", "active_window_changed"}
    assert hypr.queries == ["activewindow"]
    assert service.snapshot.active_window.address == "0x2"


def test_what_does_not_matter_asks_nothing(desk):
    hypr, _, happens, _ = desk
    assert happens("openlayer>>jugoo", "activelayout>>kbd,es", "submap>>") == [] and hypr.queries == []


def test_a_special_workspace_is_known_without_asking(desk):
    hypr, service, happens, _ = desk
    hypr.special["eDP-1"] = "special:scratch"
    happens("activespecial>>special:scratch,eDP-1", "activespecialv2>>special:scratch,special:scratch,eDP-1")
    hypr.queries.clear()
    assert service.visible_special_workspace_names == {"special:scratch"}
    hypr.special.clear()
    assert hypr.queries == []
    happens("activespecial>>,eDP-1", "activespecialv2>>,,eDP-1")
    assert service.visible_special_workspace_names == frozenset()


def test_a_workspace_sent_to_another_monitor_is_seen_there(desk):
    hypr, service, happens, _ = desk
    hypr.monitors = {"eDP-1": 1, "DP-1": 2}
    happens("monitoradded>>DP-1")
    hypr.monitors = {"eDP-1": 2, "DP-1": 1}
    assert "workspace_changed" in happens("moveworkspace>>2,eDP-1", "moveworkspacev2>>2,2,eDP-1")
    assert (service.workspace_name_on("eDP-1"), service.workspace_name_on("DP-1")) == ("2", "1")


def test_following_a_float_asks_only_for_the_windows(desk):
    """It runs on GTK's thread thirty times a second."""
    hypr, service, happens, emitted = desk
    hypr.floating.add("0x2")
    emitted.clear()
    service.poll_floating_layout()
    assert hypr.queries == ["clients"]
    assert [name for name, _ in emitted] == ["floating_layout_changed"]
    service.poll_floating_layout()
    assert len(emitted) == 1
    assert service.active_workspace_id == 1


def test_without_a_focused_monitor_it_asks_for_the_workspace(desk, monkeypatch):
    hypr, service, happens, _ = desk

    def ask(command):
        if command == "monitors":
            raise hyprland.HyprlandError("no monitors")
        return hypr.ask(command)

    monkeypatch.setattr(service, "_json", ask)
    hypr.monitors["eDP-1"] = 2
    happens("workspace>>2", "workspacev2>>2,2")
    assert "activeworkspace" in hypr.queries and service.active_workspace_id == 2


def test_a_named_workspace_has_no_number_in_either_answer(desk, monkeypatch):
    hypr, service, happens, _ = desk
    monitors = [{"name": "eDP-1", "focused": True, "activeWorkspace": {"name": "gaming"}, "specialWorkspace": {}}]
    monkeypatch.setattr(service, "_json", lambda command: monitors if command == "monitors" else hypr.ask(command))
    happens("workspace>>gaming", "workspacev2>>gaming,gaming")
    assert service.active_workspace_id == 0 and service.workspace_name_on("eDP-1") == "gaming"
    assert "activeworkspace" not in hypr.queries


def test_the_end_of_hyprland_is_told_once_and_only_after_having_seen_it(monkeypatch, tmp_path):
    path = tmp_path / "socket2"
    monkeypatch.setattr(HyprlandService, "_event_socket_path", staticmethod(lambda: path))
    monkeypatch.setattr(HyprlandService, "_refresh_full", lambda self: (_ for _ in ()).throw(hyprland.HyprlandError("x")))
    bus, gone = EventBus(), threading.Event()
    bus.subscribe(hyprland.HYPRLAND_GONE, lambda _payload: gone.set())
    service = HyprlandService(bus, ())
    reader = threading.Thread(target=service._event_loop, daemon=True)
    reader.start()
    try:
        assert not gone.wait(1.3)  # it has not started yet: keep trying
        with socket.socket(socket.AF_UNIX) as server:
            server.bind(str(path))
            server.listen()
            server.settimeout(3)
            connection, _ = server.accept()
            connection.close()
        path.unlink()
        assert gone.wait(4)
        reader.join(2)
        assert not reader.is_alive()
    finally:
        service._stop_event.set()
