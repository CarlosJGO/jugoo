"""Outside clicks close all Qt pickers while preserving internal interactions."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from shell.qt.host.controller import QtCenterHost


@pytest.fixture
def probe(monkeypatch):
    host = QtCenterHost.__new__(QtCenterHost)
    host._server = SimpleNamespace(client_count=1)
    host._visible = True
    host._show_generation = 10
    host._current_view = "search"
    host._notifications_anchor = None
    host._open_group_ids = ()
    host.hide = Mock()
    pending = []
    host._dispatch_main = pending.append
    monkeypatch.setattr("threading.Thread", lambda **kw: SimpleNamespace(start=kw["target"]))
    point = Mock(return_value=(100, 100))
    rect = Mock(return_value=(50, 50, 500, 300))
    monkeypatch.setattr("shell.window_identity.hyprland_cursor_position", point)
    monkeypatch.setattr("shell.ui.disintegrate_hide._client_global_rect", rect)
    return host, point, rect, pending


@pytest.mark.parametrize("view", ["search", "settings", "clipboard", "emoji", "network", "bluetooth", "power"])
def test_inside_stays_open_and_outside_uses_the_existing_close_path(probe, view):
    host, point, rect, pending = probe
    host._current_view = view
    host.dismiss_outside()
    assert not pending
    host.hide.assert_not_called()
    point.return_value = (700, 400)
    host.dismiss_outside()
    assert len(pending) == 1
    host.hide.assert_not_called()  # the worker cannot touch UI state
    pending.pop()()
    host.hide.assert_called_once_with()


def test_the_gear_that_opened_settings_is_not_outside(probe):
    """Its click closes them; closing here too made that click open them again."""
    host, point, _rect, pending = probe
    host._current_view = "settings"
    host.bar = SimpleNamespace(_anchors={"settings": SimpleNamespace(_jugoo_qt_geometry=(1268, 6, 29, 40))})
    point.return_value = (1280, 20)
    host.dismiss_outside()
    assert not pending
    host._current_view = "search"  # for any other window it is
    host.dismiss_outside()
    assert len(pending) == 1


def test_unknown_geometry_and_unknown_pointer_do_not_close(probe):
    host, point, rect, pending = probe
    rect.return_value = None
    host.dismiss_outside()
    assert not pending
    point.return_value = None
    host.dismiss_outside()
    assert not pending
    host.hide.assert_not_called()


@pytest.mark.parametrize("change", ["reopen", "view", "dialog"])
def test_old_click_cannot_close_a_new_view_or_owned_dialog(probe, change):
    host, point, rect, pending = probe
    point.return_value = (700, 400)
    host.dismiss_outside()
    if change == "reopen":
        host._show_generation += 1
    elif change == "view":
        host._current_view = "clipboard"
    else:
        host._outside_dismiss_epoch = 2  # a dialog opened and closed after the click
    pending.pop()()
    host.hide.assert_not_called()


def test_file_chooser_suspends_outside_dismissal_and_restores_it(probe, monkeypatch):
    host, point, rect, pending = probe
    point.return_value = (700, 400)

    def choose(*args, **kw):
        assert host._native_dialog_open
        host.dismiss_outside()
        assert not pending
        return None

    monkeypatch.setattr("shell.ui.image_files.choose_image_path", choose)
    assert host._pick_image("general.avatar_path", "Imagen") == {"ok": False, "cancelled": True}
    assert not host._native_dialog_open
    host.dismiss_outside()
    pending.pop()()
    host.hide.assert_called_once_with()


def test_geometry_can_have_a_plain_title_on_negative_monitor_coordinates(probe):
    host, point, rect, pending = probe
    rect.side_effect = [None, (-1800, -100, 500, 300)]
    point.return_value = (-1600, 0)
    host.dismiss_outside()
    assert rect.call_count == 2
    assert not pending


@pytest.mark.parametrize("view", ["network", "bluetooth", "power"])
def test_panel_anchor_release_does_not_dismiss_just_opened_panel(probe, view):
    host, point, rect, pending = probe
    host._current_view = view
    setattr(host, "_" + view + "_anchor", dict(x=700, y=0, width=26, height=49))
    point.return_value = (710, 20)
    host.dismiss_outside()
    assert not pending
    host.hide.assert_not_called()


def test_transparent_part_of_panel_canvas_is_outside_the_visible_card(probe):
    host, point, rect, pending = probe
    host._current_view = 'bluetooth'
    host.bluetooth = SimpleNamespace(geometry=dict(x=50,y=50,width=500,height=150))
    point.return_value = (100, 250)  # Inside native 300px canvas, below 150px card.
    host.dismiss_outside()
    assert len(pending) == 1
    pending.pop()()
    host.hide.assert_called_once()
