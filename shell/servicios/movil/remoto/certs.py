"""Local CA + server certificate for trusted LAN HTTPS (PWA install)."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Sequence

CA_CERT_FILENAME = "remote_ca.crt"
CA_KEY_FILENAME = "remote_ca.key"
CERT_FILENAME = "remote_cert.pem"
KEY_FILENAME = "remote_key.pem"
HOSTS_FILENAME = "remote_cert_hosts.json"


class CertificateError(RuntimeError):
    """openssl is missing or could not create the certificate chain."""


def ensure_certificate(
    directory: Path,
    hosts: Sequence[str] | None = None,
) -> tuple[Path, Path, Path]:
    """Return ``(server_cert, server_key, ca_cert)``, creating/renewing as needed.

    Phones install ``ca_cert`` once; the server cert is reissued when the LAN IP
    (or other SANs) change without forcing a new CA install.
    """
    directory.mkdir(parents=True, exist_ok=True)
    ca_cert = directory / CA_CERT_FILENAME
    ca_key = directory / CA_KEY_FILENAME
    cert = directory / CERT_FILENAME
    key = directory / KEY_FILENAME
    hosts_path = directory / HOSTS_FILENAME

    wanted = _normalize_hosts(hosts)
    if not ca_cert.is_file() or not ca_key.is_file():
        _make_ca(ca_cert, ca_key)
        _remove_server_files(cert, key, hosts_path)

    previous = _load_hosts(hosts_path)
    if (
        not cert.is_file()
        or not key.is_file()
        or previous != wanted
        or not _signed_by_ca(cert, ca_cert)
    ):
        _make_server_cert(cert, key, ca_cert, ca_key, wanted)
        _save_hosts(hosts_path, wanted)

    os.chmod(ca_key, 0o600)
    os.chmod(key, 0o600)
    return cert, key, ca_cert


def certificate_hosts(*, lan_ip: str = "", extras: Sequence[str] = ()) -> tuple[str, ...]:
    hosts = ["localhost", "127.0.0.1", "jugoo.local", *extras]
    if lan_ip:
        hosts.append(lan_ip)
    return _normalize_hosts(hosts)


def _normalize_hosts(hosts: Sequence[str] | None) -> tuple[str, ...]:
    ordered: list[str] = []
    seen: set[str] = set()
    for raw in hosts or ("localhost", "127.0.0.1"):
        host = str(raw).strip().lower()
        if not host or host in seen:
            continue
        seen.add(host)
        ordered.append(host)
    return tuple(ordered)


def _load_hosts(path: Path) -> tuple[str, ...]:
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return ()
    if not isinstance(data, list):
        return ()
    return _normalize_hosts(str(item) for item in data)


def _save_hosts(path: Path, hosts: Sequence[str]) -> None:
    path.write_text(json.dumps(list(hosts)))


def _remove_server_files(*paths: Path) -> None:
    for path in paths:
        try:
            path.unlink()
        except OSError:
            pass


def _run_openssl(command: list[str]) -> None:
    try:
        result = subprocess.run(command, capture_output=True, timeout=30, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise CertificateError(str(exc)) from exc
    if result.returncode != 0:
        raise CertificateError(result.stderr.decode(errors="replace").strip() or "openssl failed")


def _make_ca(ca_cert: Path, ca_key: Path) -> None:
    _run_openssl(
        [
            "openssl", "req", "-x509", "-newkey", "ec",
            "-pkeyopt", "ec_paramgen_curve:prime256v1",
            "-nodes", "-sha256", "-days", "3650",
            "-subj", "/CN=Jugoo Remote CA/O=Jugoo",
            "-keyout", str(ca_key), "-out", str(ca_cert),
        ]
    )


def _san_extension(hosts: Sequence[str]) -> str:
    parts: list[str] = []
    for host in hosts:
        if _looks_like_ip(host):
            parts.append(f"IP:{host}")
        else:
            parts.append(f"DNS:{host}")
    return "subjectAltName=" + ",".join(parts)


def _looks_like_ip(value: str) -> bool:
    bits = value.split(".")
    if len(bits) != 4:
        return False
    try:
        return all(0 <= int(bit) <= 255 for bit in bits)
    except ValueError:
        return False


def _make_server_cert(
    cert: Path,
    key: Path,
    ca_cert: Path,
    ca_key: Path,
    hosts: Sequence[str],
) -> None:
    csr = cert.with_suffix(".csr")
    ext = cert.with_suffix(".ext")
    try:
        _run_openssl(
            [
                "openssl", "req", "-new", "-newkey", "ec",
                "-pkeyopt", "ec_paramgen_curve:prime256v1",
                "-nodes", "-sha256",
                "-subj", f"/CN={hosts[0] if hosts else 'jugoo.local'}/O=Jugoo",
                "-keyout", str(key), "-out", str(csr),
            ]
        )
        ext.write_text(
            "basicConstraints=CA:FALSE\n"
            "keyUsage=digitalSignature,keyEncipherment\n"
            "extendedKeyUsage=serverAuth\n"
            f"{_san_extension(hosts)}\n"
        )
        _run_openssl(
            [
                "openssl", "x509", "-req", "-in", str(csr),
                "-CA", str(ca_cert), "-CAkey", str(ca_key), "-CAcreateserial",
                "-out", str(cert), "-days", "825", "-sha256",
                "-extfile", str(ext),
            ]
        )
    finally:
        for path in (csr, ext, ca_cert.with_suffix(".srl")):
            try:
                path.unlink()
            except OSError:
                pass


def _signed_by_ca(cert: Path, ca_cert: Path) -> bool:
    try:
        result = subprocess.run(
            ["openssl", "verify", "-CAfile", str(ca_cert), str(cert)],
            capture_output=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0
