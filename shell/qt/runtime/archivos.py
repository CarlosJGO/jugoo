"""What the file chooser (FilePicker.qml) shows: the usual places and what a folder holds,
and where a file would be saved."""

from __future__ import annotations

import getpass
import os
from fnmatch import fnmatchcase
from pathlib import Path

from PyQt6.QtCore import QMimeDatabase, QStandardPaths, QUrl

KINDS = {
    "image": (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg"),
    "audio": (".ogg", ".oga", ".opus", ".wav", ".mp3", ".flac", ".m4a", ".aac"),
}
_PLACES = (("HomeLocation", "user-home"), ("DesktopLocation", "user-desktop"), ("DownloadLocation", "folder-download"),
           ("DocumentsLocation", "folder-documents"), ("PicturesLocation", "folder-pictures"),
           ("MusicLocation", "folder-music"), ("MoviesLocation", "folder-videos"))
_STARTS = {"image": "folder-pictures", "audio": "folder-music", "save": "folder-download"}
_MIMES = QMimeDatabase()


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


def _wanted(name: str, kind: str, patterns: list | None) -> bool:
    """``patterns``: those of a portal filter, (0, glob) or (1, MIME type). None if there is no filter."""
    name = name.lower()
    if patterns is None:
        return name.endswith(KINDS.get(kind, ""))
    mime = _MIMES.mimeTypeForFile(name, QMimeDatabase.MatchMode.MatchExtension)
    return any(fnmatchcase(name, wanted.lower()) if not is_mime else fnmatchcase(mime.name(), wanted) or mime.inherits(wanted)
               for is_mime, wanted in patterns)


def list_folder(path: str, kind: str = "", hidden: bool = False, patterns: list | None = None) -> dict:
    """Folders first. A path to a file comes back as ``file``; what cannot be read, with ``error``."""
    folder = os.path.abspath(os.path.expanduser(path or "~"))
    if os.path.isfile(folder):
        return {"path": folder, "file": True, "entries": []}
    entries = []
    try:
        with os.scandir(folder) as found:
            for entry in found:
                name = entry.name
                if (name.startswith(".") and not hidden) or not name.isprintable():     # also names that are not UTF-8
                    continue
                is_dir = entry.is_dir()
                if not is_dir and (not entry.is_file() or not _wanted(name, kind, patterns)):
                    continue
                picture = not is_dir and name.lower().endswith(KINDS["image"])
                entries.append({"name": name, "path": entry.path, "dir": is_dir,
                                "url": QUrl.fromLocalFile(entry.path).toString(QUrl.ComponentFormattingOption.FullyEncoded) if picture else ""})
    except OSError as error:
        return {"path": folder, "error": error.strerror or "No se puede abrir", "entries": []}
    entries.sort(key=lambda item: (not item["dir"], item["name"].casefold()))
    files = [entry for entry in entries if not entry["dir"]]
    return {"path": folder, "entries": entries, "pictures": bool(files) and all(entry["url"] for entry in files)}


def save_target(folder: str, name: str) -> dict:
    """Where ``name``, or a typed path, would be saved: ``folder`` if it is one, else ``path`` and whether it ``exists``."""
    if not name.strip():
        return {"error": "Falta el nombre"}
    path = os.path.abspath(os.path.join(folder, os.path.expanduser(name)))
    parent, exists = os.path.dirname(path), os.path.lexists(path)
    if os.path.isdir(path):
        return {"folder": path}
    if not os.path.isdir(parent):
        return {"error": "Esa carpeta no existe"}
    if len(os.fsencode(os.path.basename(path))) > 255:
        return {"error": "El nombre es demasiado largo"}
    if not os.access(path if os.path.exists(path) else parent, os.W_OK):
        return {"error": "No tienes permiso para guardar ahí"}
    return {"path": path, "exists": exists}


def make_folder(folder: str, name: str) -> dict:
    if not name.strip() or "/" in name:
        return {"error": "Ese nombre no vale para una carpeta"}
    path = os.path.join(folder, name.strip())
    try:
        os.mkdir(path)
    except OSError as error:
        return {"error": error.strerror or "No se pudo crear"}
    return {"path": path}
