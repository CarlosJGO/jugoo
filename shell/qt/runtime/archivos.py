"""What the file chooser (FilePicker.qml) shows: the usual places and what a folder holds."""

from __future__ import annotations

import getpass
import os
from pathlib import Path

from PyQt6.QtCore import QStandardPaths, QUrl

KINDS = {
    "image": (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg"),
    "audio": (".ogg", ".oga", ".opus", ".wav", ".mp3", ".flac", ".m4a", ".aac"),
}
_PLACES = (("HomeLocation", "user-home"), ("DesktopLocation", "user-desktop"), ("DownloadLocation", "folder-download"),
           ("DocumentsLocation", "folder-documents"), ("PicturesLocation", "folder-pictures"),
           ("MusicLocation", "folder-music"), ("MoviesLocation", "folder-videos"))
_STARTS = {"image": "folder-pictures", "audio": "folder-music"}


def places(drives: Path | None = None) -> list[dict[str, str]]:
    found = {}
    for location, icon in _PLACES:
        path = QStandardPaths.writableLocation(getattr(QStandardPaths.StandardLocation, location))
        if path and os.path.isdir(path):    # an unset one points to the home folder
            found.setdefault(path, {"path": path, "name": "Inicio" if icon == "user-home" else os.path.basename(path), "icon": icon})
    try:
        for drive in sorted((drives or Path("/run/media") / getpass.getuser()).iterdir()):
            found[str(drive)] = {"path": str(drive), "name": drive.name, "icon": "drive-removable-media"}
    except OSError:
        pass
    return list(found.values())


def start_folder(kind: str) -> str:
    return next((place["path"] for place in places() if place["icon"] == _STARTS.get(kind)), str(Path.home()))


def list_folder(path: str, kind: str = "", hidden: bool = False) -> dict:
    """Folders first. A path to a file comes back as ``file``; what cannot be read, with ``error``."""
    folder = os.path.abspath(os.path.expanduser(path or "~"))
    if os.path.isfile(folder):
        return {"path": folder, "file": True, "entries": []}
    wanted, entries = KINDS.get(kind), []
    try:
        with os.scandir(folder) as found:
            for entry in found:
                name = entry.name
                if (name.startswith(".") and not hidden) or not name.isprintable():     # also names that are not UTF-8
                    continue
                is_dir = entry.is_dir()
                if not is_dir and (not entry.is_file() or (wanted and not name.lower().endswith(wanted))):
                    continue
                picture = not is_dir and name.lower().endswith(KINDS["image"])
                entries.append({"name": name, "path": entry.path, "dir": is_dir,
                                "url": QUrl.fromLocalFile(entry.path).toString(QUrl.ComponentFormattingOption.FullyEncoded) if picture else ""})
    except OSError as error:
        return {"path": folder, "error": error.strerror or "No se puede abrir", "entries": []}
    entries.sort(key=lambda item: (not item["dir"], item["name"].casefold()))
    return {"path": folder, "entries": entries}
