"""Relaunching or terminating Jugoo must not leave watcher processes behind."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from types import SimpleNamespace
from unittest import mock

import pytest
from gi.repository import GLib

from shell import app as app_module
from shell.app import ShellApplication, JugooApplication
from shell.runtime_relaunch import collect_inherited_children
from shell.controllers import power


def test_every_watcher_is_closed_even_if_one_fails():
    shell = SimpleNamespace(
        audio_visualizer=mock.Mock(), audio_service=mock.Mock(), clipboard_service=mock.Mock()
    )
    shell.audio_visualizer.close.side_effect = RuntimeError("boom")
    ShellApplication.stop_watcher_processes(shell)
    shell.audio_service.close.assert_called_once_with()
    shell.clipboard_service.close.assert_called_once_with()


def test_relaunch_closes_watchers_before_replacing_the_process(monkeypatch):
    calls = []
    shell = SimpleNamespace(stop_watcher_processes=lambda: calls.append("close"))
    monkeypatch.setattr(power, "relaunch_shell", lambda: calls.append("exec"))
    power.PowerController(None, shell)._relaunch_shell()
    assert calls == ["close", "exec"]


def test_sigterm_closes_watchers_and_still_dies_from_the_signal(monkeypatch):
    calls = []
    window = SimpleNamespace(stop_watcher_processes=lambda: calls.append("close"))
    monkeypatch.setattr(
        app_module.signal, "signal", lambda number, action: calls.append((number, action))
    )
    monkeypatch.setattr(app_module.os, "kill", lambda _pid, number: calls.append(number))
    JugooApplication._on_sigterm(SimpleNamespace(_shell_window=window))
    assert calls == ["close", (signal.SIGTERM, signal.SIG_DFL), signal.SIGTERM]


@pytest.mark.parametrize("already_dead", [False, True])
def test_children_kept_by_the_relaunch_do_not_stay_as_zombies(already_dead):
    child = subprocess.Popen(["sleep", "30"])
    path = f"/proc/{child.pid}"

    def until(condition):
        deadline = time.monotonic() + 3
        while not condition() and time.monotonic() < deadline:
            GLib.MainContext.default().iteration(False)
            time.sleep(0.01)
        return condition()

    if already_dead:
        child.kill()
        assert until(lambda: open(f"{path}/stat").read().rsplit(")", 1)[1].split()[0] == "Z")
    collect_inherited_children()
    if not already_dead:
        child.kill()
    assert until(lambda: not os.path.exists(path))
    child.poll()


def test_the_main_process_does_not_load_gtk():
    code = "import sys, shell.app; sys.exit(any(name.startswith('gi.repository.G') and name[14:] in ('Gtk', 'Gdk') for name in sys.modules))"
    assert subprocess.run([sys.executable, "-c", code]).returncode == 0
