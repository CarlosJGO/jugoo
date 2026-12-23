"""Tests never touch the user's own data.

Services default to the real files (notifications, tasks, settings…): one test
that forgot to pass a path used to wipe the notification history and the muted
apps of whoever ran the suite. Set before any shell module is imported.
"""
import atexit
import os
import shutil
import tempfile

_HOME = tempfile.mkdtemp(prefix="jugoo-tests-")
atexit.register(shutil.rmtree, _HOME, ignore_errors=True)
os.environ["XDG_DATA_HOME"] = os.path.join(_HOME, "data")
os.environ["XDG_CACHE_HOME"] = os.path.join(_HOME, "cache")
