"""Closing asks the host first, and placing a toast does not cut its entrance."""
from unittest.mock import Mock

from shell.qt.runtime.api import CenterApi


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
