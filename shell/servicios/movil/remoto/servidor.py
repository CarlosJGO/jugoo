"""LAN HTTPS + WebSocket server that turns the phone into a touchpad and keyboard."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import os
import secrets
import socket
import ssl
import threading
import time
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

from ....models import RemoteControlSnapshot
from ....runtime_paths import xdg_data_dir
from .bridge import RemoteDesktopBridge
from .certs import (
    CA_CERT_FILENAME,
    CertificateError,
    certificate_hosts,
    ensure_certificate,
)
from .entrada import Pointer, RemoteInput, run_wtype
from .uinput import UinputPointer, UinputUnavailable
from .websocket import WebSocket, WebSocketClosed, handshake_response, read_request

LOGGER = logging.getLogger(__name__)

REMOTE_CHANGED = "remote-control-changed"
DEFAULT_PORT = 8765
STATE_FILENAME = "remote_control.json"
PAGE_PATH = Path(__file__).with_name("pagina.html")
ASSET_DIR = Path(__file__).resolve().parent
_STATIC_FILES = {
    "/": (PAGE_PATH, "text/html; charset=utf-8"),
    "/index.html": (PAGE_PATH, "text/html; charset=utf-8"),
    "/manifest.webmanifest": (
        ASSET_DIR / "manifest.webmanifest",
        "application/manifest+json",
    ),
    "/sw.js": (ASSET_DIR / "sw.js", "application/javascript; charset=utf-8"),
    "/icons/icon-180.png": (ASSET_DIR / "icons" / "icon-180.png", "image/png"),
    "/icons/icon-192.png": (ASSET_DIR / "icons" / "icon-192.png", "image/png"),
    "/icons/icon-512.png": (ASSET_DIR / "icons" / "icon-512.png", "image/png"),
}

AUTH_TIMEOUT_S = 10.0
REQUEST_TIMEOUT_S = 10.0
MAX_AUTH_FAILURES = 5
AUTH_FAILURE_WINDOW_S = 60.0

PERMISSION_HINT = (
    "Sin permiso para /dev/uinput. Ejecuta «bash scripts/setup-remote-input.sh» "
    "y vuelve a activar el control remoto."
)


def certificate_fingerprint(cert: Path) -> str:
    try:
        der = ssl.PEM_cert_to_DER_cert(cert.read_text())
    except (OSError, ValueError):
        return ""
    digest = hashlib.sha256(der).hexdigest().upper()
    return ":".join(digest[index:index + 2] for index in range(0, 16, 2))


def detect_lan_ip() -> str:
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("192.0.2.1", 9))
        return probe.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        probe.close()


def remote_url(ip: str, port: int, token: str) -> str:
    return f"https://{ip}:{port}/#k={token}"


def ca_url(ip: str, port: int) -> str:
    return f"https://{ip}:{port}/ca.crt"


def make_certificates(directory: Path, lan_ip: str = "") -> tuple[Path, Path, Path]:
    return ensure_certificate(directory, certificate_hosts(lan_ip=lan_ip))


def origin_matches_host(origin: str | None, host: str | None) -> bool:
    """Browsers always send Origin on WebSocket upgrades; it must be our own page."""
    if not origin or not host:
        return False
    return urlsplit(origin).netloc.lower() == host.lower()


def load_state(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as handle:
        json.dump(state, handle)
    os.replace(tmp, path)


class AuthThrottle:
    def __init__(self, *, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._failures: dict[str, list[float]] = {}

    def blocked(self, peer: str) -> bool:
        now = self._clock()
        recent = [t for t in self._failures.get(peer, ()) if now - t < AUTH_FAILURE_WINDOW_S]
        if recent:
            self._failures[peer] = recent
        else:
            self._failures.pop(peer, None)
        return len(recent) >= MAX_AUTH_FAILURES

    def record_failure(self, peer: str) -> None:
        self._failures.setdefault(peer, []).append(self._clock())


def _http_response(
    status: str,
    body: bytes,
    content_type: str,
    *,
    extra_headers: tuple[str, ...] = (),
) -> bytes:
    headers = [
        f"HTTP/1.1 {status}",
        f"Content-Type: {content_type}",
        f"Content-Length: {len(body)}",
        "Cache-Control: no-store",
        "Referrer-Policy: no-referrer",
        "X-Frame-Options: DENY",
        "X-Content-Type-Options: nosniff",
        "Content-Security-Policy: default-src 'none'; "
        "script-src 'self' 'unsafe-inline'; worker-src 'self'; "
        "style-src 'unsafe-inline'; connect-src 'self'; "
        "img-src 'self' data:; manifest-src 'self'",
        *extra_headers,
        "Connection: close",
        "",
        "",
    ]
    return "\r\n".join(headers).encode("ascii") + body


class RemoteControlService:
    """Owns the asyncio server thread; all public methods are safe from the GTK thread."""

    def __init__(
        self,
        event_bus,
        *,
        state_dir: Path | None = None,
        port: int = DEFAULT_PORT,
        pointer_factory: Callable[[], Pointer] = UinputPointer,
        keystrokes: Callable[[tuple[str, ...] | list[str]], None] = run_wtype,
        cert_maker: Callable[[Path, str], tuple[Path, Path, Path]] = make_certificates,
        lan_ip: Callable[[], str] = detect_lan_ip,
        bridge: RemoteDesktopBridge | None = None,
    ) -> None:
        self._event_bus = event_bus
        self._state_dir = state_dir or xdg_data_dir()
        self._state_path = self._state_dir / STATE_FILENAME
        self._port = port
        self._pointer_factory = pointer_factory
        self._keystrokes = keystrokes
        self._cert_maker = cert_maker
        self._lan_ip = lan_ip
        self._bridge = bridge or RemoteDesktopBridge()
        self._lock = threading.RLock()
        self._token = ""
        self._enabled = False
        self._running = False
        self._error = ""
        self._fingerprint = ""
        self._ip = ""
        self._ca_path: Path | None = None
        self._sessions: set[WebSocket] = set()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._stop_event: asyncio.Event | None = None
        self._thread: threading.Thread | None = None
        self._throttle = AuthThrottle()
        self._sync_timer: threading.Timer | None = None

    def bind_bridge(self, bridge: RemoteDesktopBridge) -> None:
        """Attach Jugoo services after construction (windows, notifs, AI)."""
        with self._lock:
            self._bridge = bridge

    @property
    def snapshot(self) -> RemoteControlSnapshot:
        with self._lock:
            url = remote_url(self._ip, self._port, self._token) if self._running else ""
            trust = ca_url(self._ip, self._port) if self._running else ""
            return RemoteControlSnapshot(
                enabled=self._enabled,
                running=self._running,
                url=url,
                clients=len(self._sessions),
                error=self._error,
                fingerprint=self._fingerprint,
                ca_url=trust,
            )

    def start(self) -> None:
        state = load_state(self._state_path)
        token = state.get("token")
        with self._lock:
            self._token = token if isinstance(token, str) and len(token) >= 16 else ""
        if not self._token:
            self._rotate_token()
        if state.get("enabled") is True:
            self.set_enabled(True)
        else:
            self._publish()

    def set_enabled(self, enabled: bool) -> None:
        with self._lock:
            self._enabled = enabled
            self._error = ""
        self._persist()
        if enabled:
            self._start_thread()
        else:
            self._stop_thread()
        self._publish()

    def revoke(self) -> None:
        """New pairing token; phones holding the old QR are disconnected."""
        self._rotate_token()
        self._kick_sessions()
        self._publish()

    def refresh_address(self) -> None:
        with self._lock:
            if not self._running:
                return
            ip = self._lan_ip()
            changed = ip != self._ip
            self._ip = ip
        if changed:
            self._publish()

    def close(self) -> None:
        self._stop_thread()

    def _rotate_token(self) -> None:
        with self._lock:
            self._token = secrets.token_urlsafe(24)
        self._persist()

    def _persist(self) -> None:
        with self._lock:
            state = {"token": self._token, "enabled": self._enabled}
        try:
            save_state(self._state_path, state)
        except OSError:
            LOGGER.exception("no se pudo guardar el estado del control remoto")

    def _publish(self) -> None:
        self._event_bus.emit(REMOTE_CHANGED, self.snapshot)

    def _start_thread(self) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            thread = threading.Thread(target=self._thread_main, name="jugoo-remote", daemon=True)
            self._thread = thread
        thread.start()

    def _stop_thread(self) -> None:
        with self._lock:
            thread = self._thread
            loop = self._loop
            stop_event = self._stop_event
            self._thread = None
        if loop is not None and stop_event is not None:
            loop.call_soon_threadsafe(stop_event.set)
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=3)

    def broadcast(self, message: dict[str, Any]) -> None:
        """Push a JSON message to every authenticated phone session."""
        payload = json.dumps(message, ensure_ascii=False)
        with self._lock:
            loop = self._loop
            sessions = tuple(self._sessions)
        if loop is None or not sessions:
            return

        def push() -> None:
            for socket_ in sessions:
                asyncio.create_task(self._safe_send(socket_, payload))

        loop.call_soon_threadsafe(push)

    def push_desktop_sync(self) -> None:
        """Debounced full sync so Hyprland focus spam does not flood the phone."""
        with self._lock:
            if self._sync_timer is not None:
                self._sync_timer.cancel()
            timer = threading.Timer(0.25, self._flush_desktop_sync)
            timer.daemon = True
            self._sync_timer = timer
            timer.start()

    def _flush_desktop_sync(self) -> None:
        with self._lock:
            self._sync_timer = None
            bridge = self._bridge
            if not self._running or not self._sessions:
                return
        for message in bridge.sync_messages():
            self.broadcast(message)

    def push_notification(self, snapshot) -> None:
        from .bridge import notification_payload

        try:
            self.broadcast({"t": "notif", **notification_payload(snapshot)})
        except Exception:
            LOGGER.exception("no se pudo enviar la notificación al móvil")

    async def _safe_send(self, socket_: WebSocket, payload: str) -> None:
        try:
            await socket_.send_text(payload)
        except WebSocketClosed:
            with self._lock:
                self._sessions.discard(socket_)

    def _kick_sessions(self) -> None:
        with self._lock:
            loop = self._loop
            sessions = tuple(self._sessions)
        if loop is None:
            return
        for socket_ in sessions:
            loop.call_soon_threadsafe(lambda s=socket_: asyncio.create_task(s.close()))

    def _thread_main(self) -> None:
        loop = asyncio.new_event_loop()
        try:
            loop.run_until_complete(self._serve(loop))
        except Exception:
            LOGGER.exception("el servidor de control remoto terminó con error")
            with self._lock:
                self._error = "El servidor de control remoto falló; revisa el log."
        finally:
            loop.close()
            with self._lock:
                self._loop = None
                self._stop_event = None
                self._running = False
                self._sessions.clear()
            self._publish()

    async def _serve(self, loop: asyncio.AbstractEventLoop) -> None:
        try:
            lan_ip = self._lan_ip()
            cert, key, ca_cert = await loop.run_in_executor(
                None, self._cert_maker, self._state_dir, lan_ip
            )
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.minimum_version = ssl.TLSVersion.TLSv1_2
            context.load_cert_chain(str(cert), str(key))
        except (CertificateError, OSError, ssl.SSLError) as exc:
            LOGGER.warning("certificado del control remoto: %s", exc)
            self._fail("No se pudo crear el certificado HTTPS (¿falta openssl?).")
            return
        try:
            pointer = self._pointer_factory()
        except UinputUnavailable:
            self._fail(PERMISSION_HINT)
            return
        except OSError as exc:
            self._fail(f"No se pudo crear el puntero virtual: {exc}")
            return
        remote_input = RemoteInput(pointer, keystrokes=self._keystrokes)
        try:
            server = await asyncio.start_server(
                lambda r, w: self._handle_connection(r, w, remote_input),
                host="0.0.0.0",
                port=self._port,
                ssl=context,
                ssl_handshake_timeout=REQUEST_TIMEOUT_S,
            )
        except OSError as exc:
            _close_pointer(pointer)
            self._fail(f"No se pudo abrir el puerto {self._port}: {exc.strerror or exc}")
            return

        stop_event = asyncio.Event()
        with self._lock:
            self._loop = loop
            self._stop_event = stop_event
            self._running = True
            self._fingerprint = certificate_fingerprint(ca_cert)
            self._ip = lan_ip
            self._ca_path = ca_cert
        self._publish()
        activity_task = asyncio.create_task(self._activity_loop(stop_event))
        try:
            await stop_event.wait()
        finally:
            activity_task.cancel()
            try:
                await activity_task
            except asyncio.CancelledError:
                pass
            server.close()
            with self._lock:
                sessions = tuple(self._sessions)
                self._sessions.clear()
            for socket_ in sessions:
                try:
                    await socket_.close()
                except WebSocketClosed:
                    pass
            await server.wait_closed()
            _close_pointer(pointer)

    async def _activity_loop(self, stop_event: asyncio.Event) -> None:
        """Push CPU, window-title changes and watched apps while a phone is connected."""
        while not stop_event.is_set():
            try:
                await asyncio.wait_for(stop_event.wait(), 4)
                return
            except asyncio.TimeoutError:
                pass
            with self._lock:
                bridge = self._bridge
                if not self._running or not self._sessions:
                    continue
            try:
                message = await asyncio.get_running_loop().run_in_executor(
                    None, bridge.activity_message
                )
            except Exception:
                LOGGER.exception("no se pudo armar el estado del PC")
                continue
            self.broadcast(message)

    def _fail(self, message: str) -> None:
        with self._lock:
            self._error = message
            self._running = False

    async def _handle_connection(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        remote_input: RemoteInput,
    ) -> None:
        peer = writer.get_extra_info("peername")
        peer_ip = peer[0] if isinstance(peer, tuple) and peer else "?"
        try:
            if self._throttle.blocked(peer_ip):
                return
            try:
                request = await asyncio.wait_for(read_request(reader), REQUEST_TIMEOUT_S)
            except asyncio.TimeoutError:
                return
            if request is None or request.method != "GET":
                writer.write(_http_response("400 Bad Request", b"", "text/plain"))
                return
            path = urlsplit(request.path).path
            if request.wants_websocket and path == "/ws":
                if not origin_matches_host(request.headers.get("origin"), request.headers.get("host")):
                    writer.write(_http_response("403 Forbidden", b"", "text/plain"))
                    return
                writer.write(handshake_response(request.headers["sec-websocket-key"]))
                await writer.drain()
                await self._run_session(WebSocket(reader, writer), writer, peer_ip, remote_input)
                return
            if path == "/ca.crt":
                ca_path = self._ca_path or (self._state_dir / CA_CERT_FILENAME)
                try:
                    body = ca_path.read_bytes()
                except OSError:
                    writer.write(_http_response("404 Not Found", b"", "text/plain"))
                    return
                writer.write(
                    _http_response(
                        "200 OK",
                        body,
                        "application/x-x509-ca-cert",
                        extra_headers=(
                            'Content-Disposition: attachment; filename="jugoo-remote-ca.crt"',
                        ),
                    )
                )
                return
            static = _STATIC_FILES.get(path)
            if static is not None:
                file_path, content_type = static
                try:
                    body = file_path.read_bytes()
                except OSError:
                    writer.write(_http_response("404 Not Found", b"", "text/plain"))
                    return
                writer.write(_http_response("200 OK", body, content_type))
                return
            writer.write(_http_response("404 Not Found", b"", "text/plain"))
        except (ConnectionError, OSError, ssl.SSLError):
            pass
        finally:
            try:
                await writer.drain()
            except (ConnectionError, OSError, ssl.SSLError):
                pass
            writer.close()

    async def _run_session(
        self,
        socket_: WebSocket,
        writer: asyncio.StreamWriter,
        peer_ip: str,
        remote_input: RemoteInput,
    ) -> None:
        try:
            raw = await asyncio.wait_for(socket_.receive_text(), AUTH_TIMEOUT_S)
        except (asyncio.TimeoutError, WebSocketClosed):
            return
        if not self._token_valid(raw):
            self._throttle.record_failure(peer_ip)
            try:
                await socket_.send_text(json.dumps({"t": "auth", "ok": False}))
            except WebSocketClosed:
                pass
            await socket_.close(4001)
            return
        with self._lock:
            self._sessions.add(socket_)
            bridge = self._bridge
        self._publish()
        try:
            await socket_.send_text(json.dumps({"t": "auth", "ok": True}))
            for message in bridge.sync_messages():
                await socket_.send_text(json.dumps(message, ensure_ascii=False))
            await socket_.send_text(json.dumps(bridge.activity_message(), ensure_ascii=False))
            while True:
                raw = await socket_.receive_text()
                try:
                    message = json.loads(raw)
                except ValueError:
                    continue
                if not isinstance(message, dict):
                    continue
                kind = message.get("t")
                if kind == "ping":
                    await socket_.send_text('{"t":"pong"}')
                    continue
                if kind == "sync":
                    for payload in bridge.sync_messages():
                        await socket_.send_text(json.dumps(payload, ensure_ascii=False))
                    continue
                if await self._handle_shell_message(socket_, bridge, message):
                    continue
                remote_input.handle(message)
        except WebSocketClosed:
            pass
        finally:
            remote_input.reset()
            with self._lock:
                self._sessions.discard(socket_)
            self._publish()

    async def _handle_shell_message(
        self,
        socket_: WebSocket,
        bridge: RemoteDesktopBridge,
        message: dict[str, Any],
    ) -> bool:
        kind = message.get("t")
        if kind == "focus":
            ok = await asyncio.get_running_loop().run_in_executor(
                None, bridge.focus, message.get("a")
            )
            await socket_.send_text(json.dumps({"t": "focus_ok", "ok": ok}))
            return True
        if kind == "dismiss":
            ok = await asyncio.get_running_loop().run_in_executor(
                None, bridge.dismiss, message.get("id")
            )
            await socket_.send_text(json.dumps({"t": "dismiss_ok", "ok": ok, "id": message.get("id")}))
            return True
        if kind == "reply":
            ok = await asyncio.get_running_loop().run_in_executor(
                None, bridge.reply, message.get("id"), message.get("s")
            )
            await socket_.send_text(
                json.dumps({"t": "reply_ok", "ok": ok, "id": message.get("id")})
            )
            return True
        if kind == "ask":
            ok, info = await asyncio.get_running_loop().run_in_executor(
                None, bridge.ask, message.get("to"), message.get("s")
            )
            await socket_.send_text(
                json.dumps({"t": "ask_ok", "ok": ok, "to": message.get("to"), "msg": info})
            )
            return True
        if kind == "launch":
            ok, info = await asyncio.get_running_loop().run_in_executor(
                None, bridge.launch, message.get("id")
            )
            await socket_.send_text(
                json.dumps({"t": "launch_ok", "ok": ok, "id": message.get("id"), "msg": info})
            )
            return True
        return False

    def _token_valid(self, raw: str) -> bool:
        try:
            message = json.loads(raw)
        except ValueError:
            return False
        if not isinstance(message, dict) or message.get("t") != "auth":
            return False
        offered = message.get("k")
        with self._lock:
            token = self._token
        if not isinstance(offered, str) or not token:
            return False
        return hmac.compare_digest(offered.encode(), token.encode())


def _close_pointer(pointer: Pointer) -> None:
    close = getattr(pointer, "close", None)
    if callable(close):
        try:
            close()
        except OSError:
            LOGGER.exception("no se pudo cerrar el puntero virtual")

