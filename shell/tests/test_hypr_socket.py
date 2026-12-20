"""Hyprland queries go over the socket; ``hyprctl`` is only the fallback."""

from __future__ import annotations

import json
import socket
import tempfile
import threading
from pathlib import Path
from unittest import mock

import pytest

from shell.servicios.escritorio import hyprland
from shell.servicios.escritorio.hyprland import HyprlandError, HyprlandService


@pytest.fixture
def hypr_server(monkeypatch):
    """Fake request socket; ``serve(reply)`` answers one query (None: never)."""
    with tempfile.TemporaryDirectory() as runtime:  # short path: sun_path limit
        folder = Path(runtime) / "hypr" / "sig"
        folder.mkdir(parents=True)
        monkeypatch.setenv("XDG_RUNTIME_DIR", runtime)
        monkeypatch.setenv("HYPRLAND_INSTANCE_SIGNATURE", "sig")
        received, release, threads = [], threading.Event(), []
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:

            def serve(reply):
                listener.bind(str(folder / ".socket.sock"))
                listener.listen(1)

                def answer():
                    client, _ = listener.accept()
                    with client:
                        received.append(client.recv(1024).decode())
                        if reply is None:
                            release.wait(5)
                        else:
                            client.sendall(reply)

                threads.append(threading.Thread(target=answer, daemon=True))
                threads[0].start()
                return received

            yield serve
            release.set()
            for thread in threads:
                thread.join(2)


def test_query_reads_large_utf8_reply_without_spawning(hypr_server):
    clients = [{"address": hex(i), "title": "canción ñ " * 40} for i in range(400)]
    received = hypr_server(json.dumps(clients, ensure_ascii=False).encode())
    with mock.patch.object(hyprland.subprocess, "run") as run:
        assert HyprlandService._json("clients") == clients
    assert received == ["j/clients"]
    run.assert_not_called()


def test_query_falls_back_to_hyprctl_without_socket(monkeypatch):
    monkeypatch.delenv("HYPRLAND_INSTANCE_SIGNATURE", raising=False)
    with mock.patch.object(
        hyprland.subprocess, "run", return_value=mock.Mock(stdout='{"id": 3}')
    ) as run:
        assert HyprlandService._json("activeworkspace") == {"id": 3}
    assert run.call_args.args[0] == ["hyprctl", "-j", "activeworkspace"]


def test_stuck_compositor_does_not_wait_twice(hypr_server):
    hypr_server(None)
    query = hyprland.hypr_query
    with mock.patch.object(hyprland.subprocess, "run") as run, mock.patch.object(
        hyprland, "hypr_query", lambda command, timeout: query(command, timeout=0.05)
    ), pytest.raises(HyprlandError):
        HyprlandService._json("clients")
    run.assert_not_called()


def test_invalid_reply_is_a_hyprland_error(hypr_server):
    hypr_server(b"unknown request")
    with pytest.raises(HyprlandError):
        HyprlandService._json("clients")
