"""Locate the KDE QML layer-shell module, including the local vendor fallback."""
from __future__ import annotations

import ctypes
from pathlib import Path

from ...identity import project_root

_libraries = []


def _system_qml_roots() -> list[Path]:
    roots: list[Path] = []
    try:
        from PyQt6.QtCore import QLibraryInfo

        roots.append(Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.QmlImportsPath)))
    except Exception:  # noqa: BLE001 - fall back to well-known distro layouts
        pass
    # Arch/CachyOS, Fedora (lib64) and Debian/Ubuntu (multiarch triplet).
    roots += [Path("/usr/lib/qt6/qml"), Path("/usr/lib64/qt6/qml")]
    roots += sorted(Path("/usr/lib").glob("*-linux-gnu*/qt6/qml"))
    return roots


def configure_layer_shell(engine):
    for root in _system_qml_roots():
        if (root / "org/kde/layershell/qmldir").is_file():
            engine.addImportPath(str(root))
            return True
    local_lib = project_root() / ".vendor/layer-shell-qt/usr/lib"
    library = local_lib / "libLayerShellQtInterface.so.6"
    if library.is_file():
        # Preload its SONAME so the QML plugin can resolve the local library
        # without changing the loader paths of unrelated Qt plugins.
        _libraries.append(ctypes.CDLL(str(library), mode=ctypes.RTLD_GLOBAL))
        engine.addImportPath(str(local_lib / "qt6/qml"))
        return True
    return False
