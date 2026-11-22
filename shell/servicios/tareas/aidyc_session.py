"""Persisted AIDYC login for Jugoo tasks.

The file holds the session token and the account identity. It never holds
the password.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from ...runtime_paths import aidyc_session_path


@dataclass(frozen=True)
class AidycSession:
    token: str
    expires: str = ""
    usuario: str = ""
    nombre: str = ""
    tipo: str = ""
    padre_db: str = ""


def session_is_current(session: AidycSession, *, now: datetime | None = None) -> bool:
    if not session.token.strip():
        return False
    text = (session.expires or "").strip()
    if not text:
        return True
    try:
        expires = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return True
    current = now or datetime.now(timezone.utc)
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    return expires > current


def load_session(path: Path | None = None) -> AidycSession | None:
    target = path if path is not None else aidyc_session_path()
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeError):
        return None
    if not isinstance(raw, dict):
        return None
    token = str(raw.get("token") or "").strip()
    if not token:
        return None
    return AidycSession(
        token=token,
        expires=str(raw.get("expires") or ""),
        usuario=str(raw.get("usuario") or ""),
        nombre=str(raw.get("nombre") or ""),
        tipo=str(raw.get("tipo") or ""),
        padre_db=str(raw.get("padre_db") or ""),
    )


def save_session(session: AidycSession, path: Path | None = None) -> None:
    target = path if path is not None else aidyc_session_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(asdict(session), ensure_ascii=False).encode("utf-8")
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, payload)
    finally:
        os.close(fd)
    os.chmod(target, 0o600)


def clear_session(path: Path | None = None) -> None:
    target = path if path is not None else aidyc_session_path()
    try:
        target.unlink()
    except FileNotFoundError:
        return
