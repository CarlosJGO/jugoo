#!/usr/bin/env bash
# Build the hyprbars plugin (title bars) against the installed Hyprland and
# enable it for Jugoo. Debian's hyprland-plugin-hyprbars targets another ABI,
# so it is compiled locally from hyprland-plugins plus a small drag-end patch.
#
#   bash scripts/setup-hyprbars.sh
#
# HYPRBARS_REV overrides the hyprland-plugins commit (default: pin for 0.55.x).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PACKAGING="$ROOT/packaging/hyprland"
REV="${HYPRBARS_REV:-3aa21f2e0ca72412f1b434c3126f8f1fec3c716c}"
HYPR_HOME="${XDG_CONFIG_HOME:-$HOME/.config}/hypr"
PLUGIN_DIR="$HOME/.local/lib/jugoo"
PLUGIN="$PLUGIN_DIR/hyprbars.so"
CONF="$HYPR_HOME/config/jugoo_hyprbars.conf"
SOURCE_LINE="source = $CONF"
PACKAGES=(hyprland-dev pkgconf libpango1.0-dev libpixman-1-dev libudev-dev g++ git)

missing=()
for pkg in "${PACKAGES[@]}"; do
    dpkg -s "$pkg" >/dev/null 2>&1 || missing+=("$pkg")
done
if ((${#missing[@]})); then
    echo "• instalando dependencias: ${missing[*]}"
    sudo apt-get install -y --no-install-recommends "${missing[@]}"
fi

running="$(dpkg-query -W -f='${Version}' hyprland)"
headers="$(dpkg-query -W -f='${Version}' hyprland-dev)"
if [[ "$running" != "$headers" ]]; then
    echo "error: hyprland ($running) y hyprland-dev ($headers) no coinciden" >&2
    exit 1
fi

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
echo "• descargando hyprland-plugins @ ${REV:0:7}"
git clone -q --filter=blob:none https://github.com/hyprwm/hyprland-plugins "$work/src"
git -C "$work/src" checkout -q "$REV"
git -C "$work/src" apply "$PACKAGING/hyprbars-dragend.patch"

echo "• compilando hyprbars"
cd "$work/src/hyprbars"
# shellcheck disable=SC2046
g++ -shared -fPIC -O2 -std=c++2b -Wno-c++11-narrowing --no-gnu-unique \
    $(pkg-config --cflags pixman-1 libdrm hyprland libinput libudev wayland-server xkbcommon pangocairo lua5.4) \
    main.cpp barDeco.cpp BarPassElement.cpp -o hyprbars.so
install -Dm644 hyprbars.so "$PLUGIN"
echo "  → $PLUGIN"

mkdir -p "$(dirname "$CONF")"
sed -e "s|@PLUGIN@|$PLUGIN|g" -e "s|@VENTANAS@|$HYPR_HOME/scripts/ventanas|g" \
    "$PACKAGING/jugoo_hyprbars.conf.in" >"$CONF"
CSD="$(dirname "$CONF")/jugoo_hyprbars_csd.conf"
if [[ ! -f "$CSD" ]]; then
    printf '%s\n' "# Generado por ventanas. No editar." >"$CSD"
fi
echo "  → $CONF"

if [[ -f "$HYPR_HOME/hyprland.conf" ]] && ! grep -qxF "$SOURCE_LINE" "$HYPR_HOME/hyprland.conf"; then
    printf '\n%s\n' "$SOURCE_LINE" >>"$HYPR_HOME/hyprland.conf"
    echo "  → añadido '$SOURCE_LINE' a hyprland.conf"
fi

if [[ -n "${HYPRLAND_INSTANCE_SIGNATURE:-}" ]]; then
    hyprctl reload >/dev/null
    sleep 1
    hyprctl plugin list
fi
echo "Listo: arrastra la barra superior de cualquier ventana."
