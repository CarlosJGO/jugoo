#!/usr/bin/env python3
"""First-run / new-machine setup for Jugoo.

Installs system packages, XDG identity (``jugoo`` wrapper), Hyprland integration
(binds, window rules, popup placement, autostart) and an initial theme export.

Usage (from the Jugoo checkout)::

    python3 acomodador.py
    python3 acomodador.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shell.config import ACTIVE_THEME, HYPRLAND_THEME_EXPORT_PATH  # noqa: E402
from shell.desktop_install import install_identity  # noqa: E402
from shell.identity import project_root  # noqa: E402
from shell.ui.theme import export_hypr_theme, load_theme  # noqa: E402

HYPR_CONFIG_HOME = Path(
    os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")
) / "hypr"
HYPR_LUA_DIR = HYPR_CONFIG_HOME / "config"
HYPRLAND_LUA = HYPR_CONFIG_HOME / "hyprland.lua"
PACKAGING_HYPR = ROOT / "packaging" / "hyprland"

# Pacman packages required for a working Jugoo + Hyprland integration.
# Keep in sync with REQUIRED in instalar.sh (the cross-distro installer).
REQUIRED_PACKAGES = (
    "hyprland", "hyprcursor", "hyprlock", "hypridle", "hyprpaper", "hyprpolkitagent", "polkit",
    "python", "python-gobject", "python-cairo", "python-numpy",
    "gtk3", "gtk-layer-shell", "libdbusmenu-gtk3", "glib2",
    "desktop-file-utils", "gtk-update-icon-cache",
    "python-pyqt6", "qt6-declarative", "qt6-wayland", "qt6-svg", "layer-shell-qt",
    "adwaita-icon-theme", "librsvg",
    "pipewire", "pipewire-audio", "pipewire-pulse", "wireplumber", "libpulse",
    "networkmanager", "wl-clipboard", "wtype", "grim", "procps-ng", "hwdata", "xorg-xrdb", "curl",
)

OPTIONAL_PACKAGES = (
    "bluez", "bluez-utils", "bluez-obex",
    "dnsmasq", "nftables", "iw",
    "playerctl",
    "hyprsunset", "uwsm",
    "python-pipx", "git",
    "kitty", "brightnessctl", "hyprpicker",
)

# Compartido con la autorreparación de Jugoo al arrancar (shell/autorreparar.py).
from shell.autorreparar import (  # noqa: E402
    JUGOO_REQUIRE_BLOCK,
    MANAGED_LUA,
    MARKER_BEGIN,
    MARKER_END,
)

YOUTUBE_MUSIC_BIN = "jugoo-youtube-music"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Configure Jugoo on a new machine")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print actions without writing or installing packages",
    )
    parser.add_argument(
        "--skip-packages",
        action="store_true",
        help="Skip pacman installs (identity + Hyprland only)",
    )
    parser.add_argument(
        "--with-optional",
        action="store_true",
        help="Also install optional packages (e.g. playerctl)",
    )
    args = parser.parse_args(argv)

    expected = (
        Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "jugoo"
    ).resolve()
    checkout = project_root().resolve()
    print("Jugoo acomodador")
    print(f"  checkout: {checkout}")
    print(f"  hypr:     {HYPR_CONFIG_HOME}")
    if checkout != expected:
        print()
        print(
            f"⚠ Recomendado clonar en {expected} (XDG config).\n"
            f"  Actual: {checkout}\n"
            "  El wrapper `jugoo` y varios paths asumen ese layout."
        )
    print()

    if not args.skip_packages:
        _install_packages(args.with_optional, dry_run=args.dry_run)
        _enable_hyprpolkitagent(dry_run=args.dry_run)
    else:
        print("• packages: skipped")

    _warn_missing_file_manager()
    _configure_hotspot_firewall(dry_run=args.dry_run)

    if args.dry_run:
        print("• identity: would run python3 -m shell --install")
    else:
        print("• identity: installing XDG wrapper / .desktop / task-watcher…")
        install_identity()

    _install_hyprland_snippets(dry_run=args.dry_run)
    _install_youtube_music_helper(dry_run=args.dry_run)
    _ensure_hyprland_lua(dry_run=args.dry_run)
    _export_theme(dry_run=args.dry_run)

    print()
    print("Listo.")
    print("  Arranque:  jugoo")
    print("  Dev:       python3 -m shell")
    print("  Acciones:  jugoo action list")
    print("  Recarga Hyprland: hyprctl reload")
    print()
    print(
        "Si ya tenías binds de Jugoo en config/binds.lua, quita los duplicados "
        "para no registrar la misma tecla dos veces."
    )
    return 0


def _install_packages(with_optional: bool, *, dry_run: bool) -> None:
    if not shutil.which("pacman"):
        print("• packages: este sistema no usa pacman; instala con ./instalar.sh")
        return
    ordered = list(REQUIRED_PACKAGES)
    if with_optional:
        ordered.extend(OPTIONAL_PACKAGES)

    print(f"• packages: {' '.join(ordered)}")
    cmd = ["sudo", "pacman", "-S", "--needed", "--noconfirm", *ordered]
    if dry_run:
        print(f"  dry-run: {' '.join(cmd)}")
        return
    result = subprocess.run(cmd, check=False)
    if result.returncode != 0:
        print(
            "  aviso: pacman falló (¿sudo?). Usa ./instalar.sh o system-requirements.txt.",
            file=sys.stderr,
        )


def _warn_missing_file_manager() -> None:
    if not shutil.which("aidycexplorer"):
        print("• falta AidyCExplorer, el explorador de archivos: instálalo con ./instalar.sh")


def _configure_hotspot_firewall(*, dry_run: bool) -> None:
    """Add AP-only exceptions when UFW is already in use; NM owns DHCP/NAT."""
    if not shutil.which("ufw"):
        return
    try:
        devices = subprocess.run(
            ["nmcli", "-t", "-f", "DEVICE,TYPE", "device", "status"],
            capture_output=True, text=True, check=True, timeout=5,
        )
        wifi = [line.split(":", 1)[0] for line in devices.stdout.splitlines() if line.endswith(":wifi")]
        routes = subprocess.run(
            ["ip", "-j", "-4", "route", "show", "default"],
            capture_output=True, text=True, check=True, timeout=5,
        )
        uplinks = sorted(json.loads(routes.stdout), key=lambda route: route.get("metric", 0))
        if len(wifi) != 1 or not uplinks or uplinks[0].get("dev") == wifi[0]:
            print("• hotspot: se requiere un adaptador Wi-Fi y una salida a Internet independiente")
            print("  Configuración manual: sudo python3 packaging/network/jugoo-hotspot-firewall --interface <wifi> --upstream <salida>")
            return
        cmd = ["sudo", sys.executable, str(ROOT / "packaging/network/jugoo-hotspot-firewall"),
               "--interface", wifi[0], "--upstream", uplinks[0]["dev"]]
        if dry_run:
            print("• hotspot firewall dry-run:", " ".join(cmd))
            return
        subprocess.run(cmd, check=True)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(f"  aviso: no se pudo configurar UFW para el hotspot ({exc})", file=sys.stderr)


def _enable_hyprpolkitagent(*, dry_run: bool) -> None:
    cmd = ["systemctl", "--user", "enable", "--now", "hyprpolkitagent.service"]
    print("• polkit agent: hyprpolkitagent")
    if dry_run:
        print(f"  dry-run: {' '.join(cmd)}")
        return
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        print(f"  aviso: no se pudo activar hyprpolkitagent ({detail or 'error'})")


def _install_hyprland_snippets(*, dry_run: bool) -> None:
    if not PACKAGING_HYPR.is_dir():
        print("• hypr snippets: packaging/hyprland missing", file=sys.stderr)
        return
    print(f"• hypr snippets → {HYPR_LUA_DIR}")
    if dry_run:
        for name in MANAGED_LUA:
            print(f"  dry-run: copy {name}")
        return
    HYPR_LUA_DIR.mkdir(parents=True, exist_ok=True)
    for name in MANAGED_LUA:
        src = PACKAGING_HYPR / name
        if not src.is_file():
            print(f"  aviso: falta {src}", file=sys.stderr)
            continue
        dest = HYPR_LUA_DIR / name
        shutil.copy2(src, dest)
        print(f"  wrote {dest}")


def _ensure_hyprland_lua(*, dry_run: bool) -> None:
    print(f"• hyprland.lua: {HYPRLAND_LUA}")
    if dry_run:
        print("  dry-run: ensure jugoo require block")
        return

    HYPR_CONFIG_HOME.mkdir(parents=True, exist_ok=True)
    if not HYPRLAND_LUA.is_file():
        content = (
            "-- Generated by Jugoo acomodador for a minimal Hyprland entry.\n"
            "-- Merge with your full CachyOS/Hyprland config as needed.\n\n"
            f"{JUGOO_REQUIRE_BLOCK}\n"
        )
        HYPRLAND_LUA.write_text(content, encoding="utf-8")
        print("  created minimal hyprland.lua with Jugoo requires")
        return

    text = HYPRLAND_LUA.read_text(encoding="utf-8")
    if MARKER_BEGIN in text and MARKER_END in text:
        pattern = re.compile(
            re.escape(MARKER_BEGIN) + r".*?" + re.escape(MARKER_END),
            re.DOTALL,
        )
        updated = pattern.sub(JUGOO_REQUIRE_BLOCK.strip(), text)
        if updated != text:
            HYPRLAND_LUA.write_text(updated, encoding="utf-8")
            print("  refreshed jugoo require block")
        else:
            print("  jugoo require block already up to date")
        return

    # Append managed block; keep any existing theme require if present.
    addition = "\n" + JUGOO_REQUIRE_BLOCK
    if "jugoo_theme_generated" in text:
        print(
            "  aviso: ya hay referencias a jugoo_theme_generated; "
            "revisa duplicados tras el bloque añadido."
        )
    HYPRLAND_LUA.write_text(text.rstrip() + "\n" + addition + "\n", encoding="utf-8")
    print("  appended jugoo require block")


def _install_youtube_music_helper(*, dry_run: bool) -> None:
    src = PACKAGING_HYPR / "jugoo_youtube_music.sh"
    dest = Path(os.environ.get("XDG_BIN_HOME", Path.home() / ".local" / "bin")) / YOUTUBE_MUSIC_BIN
    print(f"• youtube music helper → {dest}")
    if dry_run:
        print(f"  dry-run: install {src.name} to {dest}")
        return
    if not src.is_file():
        print(f"  aviso: falta {src}", file=sys.stderr)
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    dest.chmod(dest.stat().st_mode | 0o111)
    print(f"  wrote {dest}")


def _export_theme(*, dry_run: bool) -> None:
    theme_path = ROOT / "themes" / f"{ACTIVE_THEME}.toml"
    dest = Path(HYPRLAND_THEME_EXPORT_PATH).expanduser()
    print(f"• theme export: {theme_path.name} → {dest}")
    if dry_run:
        print("  dry-run: export_hypr_theme")
        return
    if not theme_path.is_file():
        print(f"  aviso: no existe {theme_path}", file=sys.stderr)
        return
    try:
        theme = load_theme(theme_path)
        export_hypr_theme(theme, dest)
        print("  theme written (reload Hyprland / start Jugoo to apply live)")
    except Exception as error:  # noqa: BLE001
        print(f"  aviso: no se pudo exportar el tema ({error})", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
