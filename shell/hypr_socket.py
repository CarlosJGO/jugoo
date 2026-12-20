"""Ask Hyprland over its request socket, as ``hyprctl`` does, without a process.

Spawning ``hyprctl`` costs about 9 ms of CPU per query; the socket, 0.1 ms.
"""

from __future__ import annotations

import os
import socket


def hypr_query(command: str, timeout: float) -> str:
    """Return the raw reply (``j/clients`` for JSON). Raises ``OSError``."""
    signature = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", "")
    runtime = os.environ.get("XDG_RUNTIME_DIR", "")
    if not (signature and runtime):
        raise FileNotFoundError("no Hyprland session in the environment")
    chunks: list[bytes] = []
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(timeout)
        client.connect(os.path.join(runtime, "hypr", signature, ".socket.sock"))
        client.sendall(command.encode())
        client.shutdown(socket.SHUT_WR)
        while chunk := client.recv(65536):
            chunks.append(chunk)
    return b"".join(chunks).decode(errors="replace")
