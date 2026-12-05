"""Qt dismissal reuses the desktop effect and cannot hide a reopened card."""
from threading import Event
from unittest.mock import Mock

import pytest


@pytest.fixture(autouse=True)
def silence_native_animation(monkeypatch):
    from shell import window_identity
    monkeypatch.setattr(window_identity, "silence_popup_animation", lambda *_: None)

from shell.qt.host import close_effects
from shell.qt.host.close_effects import QtCloseEffects
from shell.qt.runtime.api import CenterApi


def test_effect_captures_each_card_off_thread_before_hide(monkeypatch):
    done = Event()
    completions = []
    requests = []
    monkeypatch.setattr(close_effects.effect._DISINTEGRATE_SCRIPT.__class__, "is_file", lambda _: True)
    monkeypatch.setattr(close_effects.effect, "_client_global_rect", lambda title: (10, 20, 360, 540))
    monkeypatch.setattr(close_effects.subprocess, "run", lambda args, **kw: requests.append(args))

    def dispatch(callback):
        completions.append(callback)
        done.set()

    closer = QtCloseEffects(dispatch)
    finished = []
    assert closer.start(("Jugoo Qt Notifications", "Jugoo Qt Notification Deck"), finished.append)
    assert done.wait(2)
    assert closer.pending and not finished
    assert len(requests) == 2
    assert all(args[-3:] == ["--overlay-only", "--geometry", "10,20 360x540"] for args in requests)
    completions.pop()()
    assert finished == [True]
    assert not closer.pending


def test_reopening_invalidates_pending_close_completion(monkeypatch):
    done = Event()
    completions = []
    monkeypatch.setattr(close_effects.effect._DISINTEGRATE_SCRIPT.__class__, "is_file", lambda _: True)
    monkeypatch.setattr(close_effects.effect, "_client_global_rect", lambda _: None)

    def dispatch(callback):
        completions.append(callback)
        done.set()

    closer = QtCloseEffects(dispatch)
    finished = []
    closer.start(("Jugoo Qt Notifications",), finished.append)
    assert done.wait(2)
    closer.cancel()
    completions.pop()()
    assert finished == []
    assert not closer.pending


def test_capture_failure_still_completes_close(monkeypatch):
    done = Event()
    completions = []
    monkeypatch.setattr(close_effects.effect._DISINTEGRATE_SCRIPT.__class__, "is_file", lambda _: True)
    monkeypatch.setattr(close_effects.effect, "_client_global_rect", lambda _: None)

    def dispatch(callback):
        completions.append(callback)
        done.set()

    finished = []
    closer = QtCloseEffects(dispatch)
    closer.start(("Jugoo Qt Notifications",), finished.append)
    assert done.wait(2)
    completions.pop()()
    assert finished == [False]


def test_escape_leaves_card_mapped_until_host_effect_is_ready():
    api = CenterApi()
    api._visible = True
    api._safe_request = Mock(return_value={"ok": True})
    api.requestHide()
    assert api.visible
    api._safe_request.assert_called_once_with("hide", {})


def test_position_repair_waits_until_native_entrance_finishes(monkeypatch):
    from shell import window_identity as placement
    scheduled = []
    moves = []
    monkeypatch.setattr(placement, "cancel_hyprland_popup_move", lambda *_: None)
    monkeypatch.setattr(placement, "place_window_by_title_prefix", lambda *args: moves.append(args))
    monkeypatch.setattr(placement.GLib, "timeout_add", lambda delay, cb: scheduled.append((delay, cb)) or 1)
    title = "Jugoo Qt Notification Toast 777"
    placement.schedule_hyprland_popup_box(title, 20, 60, 400, 120,
                                         exact_title=False, preserve_entry=True)
    assert not moves
    assert [delay for delay, _ in scheduled] == [1000]
    scheduled[0][1]()
    assert moves == [(title, 20, 60, 400, 120)]
    placement._popup_move_tokens.pop(title, None)


def test_panel_close_crops_transparent_canvas(monkeypatch):
    done = Event(); requests = []
    monkeypatch.setattr(close_effects.effect._DISINTEGRATE_SCRIPT.__class__, 'is_file', lambda _: True)
    monkeypatch.setattr(close_effects.effect, '_client_global_rect', lambda _: (10,20,320,430))
    monkeypatch.setattr(close_effects.subprocess, 'run', lambda args, **kw: requests.append(args))
    closer = QtCloseEffects(lambda cb: done.set())
    assert closer.start(('Jugoo Qt Power Menu',), lambda _: None, card_heights={'Jugoo Qt Power Menu':304})
    assert done.wait(2)
    assert requests[0][-1] == '10,20 320x304'
    closer.cancel()



def test_native_layer_close_uses_its_exact_surface_rect(monkeypatch):
    done = Event(); requests = []
    monkeypatch.setattr(close_effects.effect._DISINTEGRATE_SCRIPT.__class__, 'is_file', lambda _: True)
    lookup = Mock(side_effect=AssertionError("Layer must not use an xdg client lookup"))
    monkeypatch.setattr(close_effects.effect, '_client_global_rect', lookup)
    monkeypatch.setattr(close_effects.subprocess, 'run', lambda args, **kw: requests.append(args))
    closer = QtCloseEffects(lambda cb: done.set())
    assert closer.start(('Jugoo Qt Power Menu',), lambda _: None, card_rects={'Jugoo Qt Power Menu':(1592,61,320,304)})
    assert done.wait(2)
    lookup.assert_not_called()
    assert requests[0][-1] == '1592,61 320x304'
    closer.cancel()
