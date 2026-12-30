"""Tests never touch the user's own data.

Services default to the real files (notifications, tasks, settings…): one test
that forgot to pass a path used to wipe the notification history and the muted
apps of whoever ran the suite. Set before any shell module is imported.
"""
import atexit
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

_HOME = tempfile.mkdtemp(prefix="jugoo-tests-")
atexit.register(shutil.rmtree, _HOME, ignore_errors=True)
os.environ["XDG_DATA_HOME"] = os.path.join(_HOME, "data")
os.environ["XDG_CACHE_HOME"] = os.path.join(_HOME, "cache")
# Pets are not in git: draw the missing ones before any test lists them (instant if up to date).
subprocess.run([sys.executable, Path(__file__).parents[2] / "libreto/generar.py"], check=True)


@pytest.fixture(autouse=True)
def sin_altavoz(monkeypatch):
    """Nor do they make a noise: no test opens the real sound card."""
    def closed(*_args, **_kwargs):
        raise OSError("tests")
    monkeypatch.setattr("shell.servicios.audio.chasquido._Stream.__init__", closed)
