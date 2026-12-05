"""Unix-socket JSON bridge server for the Qt central menu.

Accept/read loops run on daemon threads. Handlers run on the GTK main loop via
``on_main`` and the client thread waits for the reply (timeout). Socket mode
``0o600``.
"""

from __future__ import annotations

import os
import socket
import threading
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from ..bridge.paths import qt_center_socket_path
from ..bridge.protocol import BridgeError, Message, decode_line, encode_message

Handler = Callable[[Message], Mapping[str, Any] | None]
# Schedules ``callback`` on the UI thread. Callback must return False if used
# with GLib.idle_add. May run synchronously in tests.
MainDispatcher = Callable[[Callable[[], bool | None]], None]

_HANDLER_TIMEOUT_S = 5.0


class BridgeServer:
    """One listening socket, fan-out to connected Qt clients."""

    def __init__(
        self,
        *,
        socket_path: Path | None = None,
        handler: Handler | None = None,
        on_main: MainDispatcher | None = None,
    ) -> None:
        self._socket_path = socket_path or qt_center_socket_path()
        self._handler = handler
        self._on_main = on_main
        self._server: socket.socket | None = None
        self._clients: list[socket.socket] = []
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._stopping = threading.Event()

    @property
    def path(self) -> Path:
        return self._socket_path

    @property
    def client_count(self) -> int:
        with self._lock:
            return len(self._clients)

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stopping.clear()
        self._socket_path.parent.mkdir(parents=True, exist_ok=True)
        if self._socket_path.exists():
            try:
                self._socket_path.unlink()
            except OSError:
                pass
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        server.bind(str(self._socket_path))
        os.chmod(self._socket_path, 0o600)
        server.listen(4)
        server.settimeout(0.5)
        self._server = server
        self._thread = threading.Thread(
            target=self._accept_loop,
            name="jugoo-qt-bridge",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        self._stopping.set()
        with self._lock:
            clients = list(self._clients)
            self._clients.clear()
        for client in clients:
            try:
                client.close()
            except OSError:
                pass
        if self._server is not None:
            try:
                self._server.close()
            except OSError:
                pass
            self._server = None
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None
        try:
            if self._socket_path.exists():
                self._socket_path.unlink()
        except OSError:
            pass

    def broadcast(self, message: Message) -> None:
        raw = encode_message(message)
        with self._lock:
            clients = list(self._clients)
        dead: list[socket.socket] = []
        for client in clients:
            try:
                client.sendall(raw)
            except OSError:
                dead.append(client)
        if dead:
            with self._lock:
                self._clients = [c for c in self._clients if c not in dead]
            for client in dead:
                try:
                    client.close()
                except OSError:
                    pass

    def set_handler(self, handler: Handler) -> None:
        self._handler = handler

    def _accept_loop(self) -> None:
        assert self._server is not None
        while not self._stopping.is_set():
            try:
                client, _addr = self._server.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            client.settimeout(0.5)
            with self._lock:
                self._clients.append(client)
            threading.Thread(
                target=self._client_loop,
                args=(client,),
                name="jugoo-qt-bridge-client",
                daemon=True,
            ).start()

    def _client_loop(self, client: socket.socket) -> None:
        buffer = b""
        try:
            while not self._stopping.is_set():
                try:
                    chunk = client.recv(65536)
                except socket.timeout:
                    continue
                except OSError:
                    break
                if not chunk:
                    break
                buffer += chunk
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    self._handle_line(client, line)
        finally:
            with self._lock:
                if client in self._clients:
                    self._clients.remove(client)
            try:
                client.close()
            except OSError:
                pass

    def _handle_line(self, client: socket.socket, line: bytes) -> None:
        try:
            message = decode_line(line)
        except BridgeError as error:
            self._send(
                client,
                Message(op="error", payload={"message": str(error)}),
            )
            return

        try:
            payload = self._invoke_handler(message)
        except Exception as error:  # noqa: BLE001
            self._send(
                client,
                Message(
                    op="error",
                    id=message.id,
                    payload={"message": str(error), "op": message.op},
                ),
            )
            return
        if payload is None:
            return
        self._send(
            client,
            Message(op="result", id=message.id, payload=dict(payload)),
        )

    def _invoke_handler(self, message: Message) -> Mapping[str, Any] | None:
        if self._handler is None:
            return {"ok": True}
        if self._on_main is None:
            return self._handler(message)

        box: dict[str, Any] = {}
        done = threading.Event()

        def run() -> bool:
            try:
                box["payload"] = self._handler(message) if self._handler else {"ok": True}
            except Exception as error:  # noqa: BLE001
                box["error"] = error
            finally:
                done.set()
            return False

        self._on_main(run)
        if not done.wait(timeout=_HANDLER_TIMEOUT_S):
            raise TimeoutError(f"handler timed out for op={message.op}")
        if "error" in box:
            raise box["error"]
        return box.get("payload")

    def _send(self, client: socket.socket, message: Message) -> None:
        try:
            client.sendall(encode_message(message))
        except OSError:
            pass
