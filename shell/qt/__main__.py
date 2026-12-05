"""``python -m shell.qt`` / ``jugoo --qt-center`` entry point."""

from __future__ import annotations

import sys
from pathlib import Path


def _ensure_vendor_path() -> None:
    root = Path(__file__).resolve().parents[2]
    vendor = root / ".vendor"
    if vendor.is_dir():
        path = str(vendor)
        if path not in sys.path:
            sys.path.insert(0, path)


def main(argv: list[str] | None = None) -> int:
    _ensure_vendor_path()
    from .runtime.app import run_qt_center

    return run_qt_center(argv)


if __name__ == "__main__":
    raise SystemExit(main())
