"""Popup close work stays asynchronous and cannot hide a reopened surface."""

from __future__ import annotations

import subprocess
from unittest import mock

from shell import popup_handle
from shell.ui import disintegrate_hide as close_effect


def _popup():
    window = mock.Mock()
    window._jugoo_disintegrate_pending = None
    window._jugoo_disintegrate_connected = False
    window.get_visible.return_value = True
    return window


def test_close_waits_off_thread_and_hides_only_after_the_overlay_is_ready() -> None:
    window = _popup()
    workers = []
    completions = []
    snapshot = close_effect._ContentGeometry("Jugoo Test", "", 300, 200, 0, 0, True, None)
    with (
        mock.patch.object(close_effect, "_eligible", return_value=True),
        mock.patch.object(close_effect, "_DISINTEGRATE_SCRIPT") as script,
        mock.patch.object(close_effect, "_content_geometry", return_value=snapshot),
        mock.patch.object(close_effect, "_resolve_geometry", return_value="10,20 300x200") as resolve,
        mock.patch.object(close_effect.threading, "Thread") as thread,
        mock.patch.object(close_effect.subprocess, "run") as run,
        mock.patch.object(close_effect.GLib, "idle_add", side_effect=lambda callback, ok: completions.append((callback, ok))),
    ):
        script.is_file.return_value = True
        thread.side_effect = lambda **kwargs: workers.append(kwargs["target"]) or mock.Mock()
        assert close_effect.disintegrate_hide(window)
        assert close_effect.disintegrate_hide(window)
        assert len(workers) == 1
        resolve.assert_not_called()
        run.assert_not_called()
        window.hide.assert_not_called()
        workers.pop()()
        run.assert_called_once()
        assert "--overlay-only" in run.call_args.args[0]
        window.hide.assert_not_called()
        callback, ok = completions.pop()
        assert ok
        callback(ok)
        window.hide.assert_called_once()
        assert window._jugoo_disintegrate_pending is None


def test_cancelled_close_completion_leaves_the_reopened_window_visible() -> None:
    window = _popup()
    workers = []
    completions = []
    with (
        mock.patch.object(close_effect, "_eligible", return_value=True),
        mock.patch.object(close_effect, "_DISINTEGRATE_SCRIPT") as script,
        mock.patch.object(close_effect, "_content_geometry"),
        mock.patch.object(close_effect, "_resolve_geometry", return_value="10,20 300x200"),
        mock.patch.object(close_effect.threading, "Thread") as thread,
        mock.patch.object(close_effect.subprocess, "run"),
        mock.patch.object(close_effect.GLib, "idle_add", side_effect=lambda callback, ok: completions.append((callback, ok))),
    ):
        script.is_file.return_value = True
        thread.side_effect = lambda **kwargs: workers.append(kwargs["target"]) or mock.Mock()
        assert close_effect.disintegrate_hide(window)
        workers.pop()()
        close_effect.cancel_disintegrate_hide(window)
        callback, ok = completions.pop()
        callback(ok)
        window.hide.assert_not_called()
        assert window._jugoo_disintegrate_pending is None


def test_capture_failure_falls_back_on_the_gtk_thread() -> None:
    window = _popup()
    workers = []
    completions = []
    fallback = mock.Mock()
    with (
        mock.patch.object(close_effect, "_eligible", return_value=True),
        mock.patch.object(close_effect, "_DISINTEGRATE_SCRIPT") as script,
        mock.patch.object(close_effect, "_content_geometry"),
        mock.patch.object(close_effect, "_resolve_geometry", return_value="10,20 300x200"),
        mock.patch.object(close_effect.threading, "Thread") as thread,
        mock.patch.object(close_effect.subprocess, "run", side_effect=subprocess.TimeoutExpired("capture", 2.5)),
        mock.patch.object(close_effect.GLib, "idle_add", side_effect=lambda callback, ok: completions.append((callback, ok))),
    ):
        script.is_file.return_value = True
        thread.side_effect = lambda **kwargs: workers.append(kwargs["target"]) or mock.Mock()
        assert close_effect.disintegrate_hide(window, on_failure=fallback)
        workers.pop()()
        fallback.assert_not_called()
        callback, ok = completions.pop()
        assert not ok
        callback(ok)
        fallback.assert_called_once()
        window.hide.assert_not_called()
        assert window._jugoo_disintegrate_pending is None


def test_resolve_geometry_preserves_the_card_offset() -> None:
    snapshot = close_effect._ContentGeometry("Jugoo Test", "shell-settings", 600, 400, 660, 340, False, None)
    with mock.patch.object(close_effect, "_layer_global_origin", return_value=(1920, 0)):
        assert close_effect._resolve_geometry(snapshot) == "2580,340 600x400"
    snapshot = close_effect._ContentGeometry("Jugoo Test", "", 300, 200, 12, 8, False, None)
    with mock.patch.object(close_effect, "_client_global_rect", return_value=(100, 50, 400, 300)):
        assert close_effect._resolve_geometry(snapshot) == "112,58 300x200"


def test_reduced_motion_skips_the_external_close_effect() -> None:
    window = _popup()
    with (
        mock.patch.object(popup_handle, "_cancel_popup_fade"),
        mock.patch.object(popup_handle, "_abort_bar_emerge"),
        mock.patch.object(popup_handle, "active_theme") as theme,
        mock.patch.object(close_effect, "disintegrate_hide") as effect,
    ):
        theme.return_value.animation.enabled = False
        popup_handle.hide_popup(window)
        window.hide.assert_called_once()
        effect.assert_not_called()
