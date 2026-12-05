"""Socket client used by the Qt process (stdlib only until Qt wires it)."""

from __future__ import annotations

import socket
import threading
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ..bridge.paths import qt_center_socket_path
from ..bridge.protocol import BridgeError, Message, decode_line, encode_message

PushHandler = Callable[[Message], None]


class BridgeClient:
    """Connects to the GTK host socket and multiplexes request/response + pushes."""

    def __init__(
        self,
        *,
        socket_path: Path | None = None,
        on_push: PushHandler | None = None,
    ) -> None:
        self._socket_path = socket_path or qt_center_socket_path()
        self._on_push = on_push
        self._sock: socket.socket | None = None
        self._lock = threading.Lock()
        self._pending: dict[str, tuple[threading.Event, dict[str, Any]]] = {}
        self._reader: threading.Thread | None = None
        self._stopping = threading.Event()

    @property
    def connected(self) -> bool:
        return self._sock is not None

    def connect(self, *, timeout_s: float = 3.0) -> None:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(timeout_s)
        sock.connect(str(self._socket_path))
        sock.settimeout(0.5)
        self._sock = sock
        self._stopping.clear()
        self._reader = threading.Thread(
            target=self._read_loop,
            name="jugoo-qt-bridge-reader",
            daemon=True,
        )
        self._reader.start()

    def close(self) -> None:
        self._stopping.set()
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None
        if self._reader is not None:
            self._reader.join(timeout=2.0)
            self._reader = None
        with self._lock:
            for event, box in self._pending.values():
                box["error"] = ConnectionError("bridge closed")
                event.set()
            self._pending.clear()

    def notify(self, op: str, payload: dict[str, Any]) -> None:
        """Send transient presentation metadata without waiting on the host UI."""
        raw = encode_message(Message(op=op, payload=payload))
        with self._lock:
            if self._sock is None:
                raise ConnectionError("not connected")
            self._sock.sendall(raw)

    def request(
        self,
        op: str,
        payload: dict[str, Any] | None = None,
        *,
        timeout_s: float = 5.0,
    ) -> dict[str, Any]:
        if self._sock is None:
            raise ConnectionError("not connected")
        msg_id = uuid.uuid4().hex
        event = threading.Event()
        box: dict[str, Any] = {}
        with self._lock:
            self._pending[msg_id] = (event, box)
            self._sock.sendall(
                encode_message(Message(op=op, id=msg_id, payload=payload))
            )
        if not event.wait(timeout=timeout_s):
            with self._lock:
                self._pending.pop(msg_id, None)
            raise TimeoutError(f"request timed out: {op}")
        if "error" in box:
            raise box["error"]
        return dict(box.get("payload") or {})

    def _read_loop(self) -> None:
        assert self._sock is not None
        buffer = b""
        while not self._stopping.is_set():
            try:
                chunk = self._sock.recv(65536)
            except socket.timeout:
                continue
            except OSError:
                break
            if not chunk:
                break
            buffer += chunk
            while b"\n" in buffer:
                line, buffer = buffer.split(b"\n", 1)
                self._dispatch_line(line)
        self._sock = None

    def _dispatch_line(self, line: bytes) -> None:
        try:
            message = decode_line(line)
        except BridgeError:
            return
        if message.op in {"result", "error"} and message.id:
            with self._lock:
                pending = self._pending.pop(message.id, None)
            if pending is not None:
                event, box = pending
                if message.op == "error":
                    detail = (message.payload or {}).get("message", "bridge error")
                    box["error"] = RuntimeError(str(detail))
                else:
                    box["payload"] = dict(message.payload or {})
                event.set()
                return
        if self._on_push is not None:
            self._on_push(message)
