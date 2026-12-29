"""Remember the user's Bluetooth power choice and last connected device.

Jugoo restores both at startup: Bluetooth stays off if the user left it off,
also when the adapter comes back from suspend; otherwise it is powered on and
the last device is reconnected.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class BluetoothMemory:
    powered: bool | None = None  # None: nothing saved yet, leave BlueZ alone.
    last_device: str = ""


def load_memory(path: Path) -> BluetoothMemory:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return BluetoothMemory()
    if not isinstance(data, dict):
        return BluetoothMemory()
    powered = data.get("powered")
    last_device = data.get("last_device")
    return BluetoothMemory(
        powered=powered if isinstance(powered, bool) else None,
        last_device=last_device.strip().upper() if isinstance(last_device, str) else "",
    )


def save_memory(path: Path, memory: BluetoothMemory) -> None:
    payload = {"powered": memory.powered, "last_device": memory.last_device}
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        tmp_path.replace(path)
    except OSError as error:
        print(f"shell: bluetooth: could not save {path}: {error}")
