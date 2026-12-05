"""Spawn and track the Qt center child process (singleton)."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from ..bridge.paths import qt_center_pid_path


def project_python() -> str:
    """Interpreter that can import shell + optional .vendor PyQt6."""
    return sys.executable


def vendor_pythonpath(root: Path) -> str:
    vendor = root / ".vendor"
    parts = [str(root)]
    if vendor.is_dir():
        parts.insert(0, str(vendor))
    existing = os.environ.get("PYTHONPATH", "")
    if existing:
        parts.append(existing)
    return os.pathsep.join(parts)


def read_pid(path: Path | None = None) -> int | None:
    pid_path = path or qt_center_pid_path()
    if not pid_path.is_file():
        return None
    try:
        text = pid_path.read_text(encoding="utf-8").strip()
        return int(text)
    except (OSError, ValueError):
        return None


def write_pid(pid: int, path: Path | None = None) -> None:
    pid_path = path or qt_center_pid_path()
    pid_path.parent.mkdir(parents=True, exist_ok=True)
    pid_path.write_text(f"{pid}\n", encoding="utf-8")
    try:
        os.chmod(pid_path, 0o600)
    except OSError:
        pass


def clear_pid(path: Path | None = None) -> None:
    pid_path = path or qt_center_pid_path()
    try:
        pid_path.unlink(missing_ok=True)
    except OSError:
        pass


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    # An exited child can remain a zombie until Popen's next cleanup. kill(0)
    # succeeds for it, but it cannot reconnect or draw the bar.
    try:
        state = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
        if state in {"Z", "X"}:
            return False
    except (OSError, IndexError):
        pass
    return True


def _kill_orphan_qt_centers() -> None:
    """Best-effort cleanup when the pid file is missing but a child still runs."""
    try:
        matched = subprocess.check_output(
            ["pgrep", "-f", r"python3? -m shell\.qt"],
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return
    self_pid = os.getpid()
    for line in matched.splitlines():
        try:
            pid = int(line.strip())
        except ValueError:
            continue
        if pid <= 0 or pid == self_pid:
            continue
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            continue


def ensure_qt_center(
    *,
    root: Path,
    env: dict[str, str] | None = None,
    extra_args: tuple[str, ...] = (),
) -> subprocess.Popen[bytes] | None:
    """Start ``python -m shell.qt`` if no live singleton exists."""
    existing = read_pid()
    if existing is not None and pid_alive(existing):
        return None

    # Stale cutover: pid file gone but an old process still holds Wayland seats.
    _kill_orphan_qt_centers()
    clear_pid()
    python = project_python()
    command = [python, "-m", "shell.qt", *extra_args]
    process_env = os.environ.copy()
    process_env["PYTHONPATH"] = vendor_pythonpath(root)
    process_env.setdefault("QT_QPA_PLATFORM", "wayland")
    if env:
        process_env.update(env)

    log_path = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "jugoo" / "qt-center.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_file = open(log_path, "a", encoding="utf-8")  # noqa: SIM115 — kept by child
    try:
        log_file.write(f"\n--- spawn pid pending {time.strftime('%Y-%m-%d %H:%M:%S')} ---\n")
        log_file.flush()
    except OSError:
        pass

    process = subprocess.Popen(
        command,
        cwd=str(root),
        env=process_env,
        start_new_session=True,
        stdout=log_file,
        stderr=log_file,
    )
    try:
        log_file.close()
    except OSError:
        pass
    write_pid(process.pid)
    return process


def stop_qt_center(*, timeout_s: float = 2.0) -> None:
    pid = read_pid()
    if pid is None or not pid_alive(pid):
        clear_pid()
        _kill_orphan_qt_centers()
        return
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        clear_pid()
        _kill_orphan_qt_centers()
        return
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if not pid_alive(pid):
            break
        time.sleep(0.05)
    if pid_alive(pid):
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
    clear_pid()
    _kill_orphan_qt_centers()
