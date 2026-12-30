#!/usr/bin/env bash
# Instalador de dependencias de Jugoo (Arch / CachyOS y Debian / Ubuntu).
#
#   ./instalar.sh            pregunta: obligatorias -> opcionales -> integración Hyprland
#   ./instalar.sh --dry-run  muestra lo que haría sin instalar nada
#   ./instalar.sh --si [--opcionales] [--sin-hypr]
#                            sin preguntas (para otros instaladores): obligatorias
#                            sí, opcionales solo con --opcionales, sin AUR, y
#                            acomodador.py salvo con --sin-hypr
#   --sin-hypr               no ejecuta acomodador.py (también al preguntar)
#
# Se ejecuta en una terminal visible para poder escribir la contraseña de sudo.
# Si se lanza sin terminal (p. ej. doble clic), se reabre en una.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DRY_RUN=0
RELAUNCHED=0
ASSUME_YES=0
WITH_OPTIONAL=0
SKIP_HYPR=0
for arg in "$@"; do
    case "$arg" in
        --dry-run) DRY_RUN=1 ;;
        --in-terminal) RELAUNCHED=1 ;;
        --si|--yes) ASSUME_YES=1 ;;
        --opcionales) WITH_OPTIONAL=1 ;;
        --sin-hypr) SKIP_HYPR=1 ;;
        -h|--help) sed -n 2,8p "$0"; exit 0 ;;
    esac
done

# ── Terminal visible ────────────────────────────────────────────────────────
if [ "$ASSUME_YES" = 0 ] && { [ ! -t 0 ] || [ ! -t 1 ]; }; then
    for term in "${TERMINAL:-}" kitty foot alacritty wezterm konsole gnome-terminal xfce4-terminal xterm; do
        [ -n "$term" ] && command -v "$term" >/dev/null 2>&1 || continue
        args=("$ROOT/$(basename "$0")" --in-terminal "$@")
        case "$term" in
            gnome-terminal) exec "$term" -- bash "${args[@]}" ;;
            wezterm)        exec "$term" start -- bash "${args[@]}" ;;
            *)              exec "$term" -e bash "${args[@]}" ;;
        esac
    done
    echo "Jugoo: no encontré un emulador de terminal; ejecuta ./instalar.sh desde una." >&2
    exit 1
fi

bold=$'\e[1m'; dim=$'\e[2m'; green=$'\e[32m'; yellow=$'\e[33m'; red=$'\e[31m'; reset=$'\e[0m'
say()  { printf '%s\n' "$*"; }
info() { printf '%s•%s %s\n' "$bold" "$reset" "$*"; }
warn() { printf '%s⚠ %s%s\n' "$yellow" "$*" "$reset"; }
fail() { printf '%s✗ %s%s\n' "$red" "$*" "$reset" >&2; }

finish() {
    local code=$1
    if [ "$RELAUNCHED" = 1 ]; then
        echo; read -rp "Pulsa Enter para cerrar…" _ || true
    fi
    exit "$code"
}

# ask "pregunta" S|N  -> 0 si sí. Con --si responde sin preguntar (ASK_ANSWER o el valor por defecto).
ask() {
    local prompt=$1 default=$2 hint reply
    if [ "$ASSUME_YES" = 1 ]; then
        reply="${ASK_ANSWER:-$default}"
        say "$prompt ${reply}"
        [[ "$reply" =~ ^[SsYy] ]]
        return
    fi
    if [ "$default" = S ]; then hint="[S/n]"; else hint="[s/N]"; fi
    read -rp "$prompt $hint " reply || reply=""
    reply="${reply:-$default}"
    [[ "$reply" =~ ^[SsYy] ]]
}

# ── Distribución ────────────────────────────────────────────────────────────
DISTRO=""
if [ -r /etc/os-release ]; then
    # shellcheck disable=SC1091
    . /etc/os-release
    for id in ${ID:-} ${ID_LIKE:-}; do
        case "$id" in
            arch|cachyos|endeavouros|manjaro) DISTRO=arch; break ;;
            debian|ubuntu|linuxmint|pop) DISTRO=debian; break ;;
        esac
    done
fi
if [ -z "$DISTRO" ]; then
    fail "Distribución no soportada (${PRETTY_NAME:-desconocida}). Soportadas: Arch/CachyOS y Debian/Ubuntu."
    finish 1
fi

# ── Paquetes ────────────────────────────────────────────────────────────────
# Mantener sincronizado con system-requirements.txt (allí está el porqué de cada uno).
if [ "$DISTRO" = arch ]; then
    REQUIRED=(
        hyprland hyprcursor hyprlock hypridle hyprpaper hyprpolkitagent polkit
        python python-gobject python-cairo python-numpy
        gtk3 gtk-layer-shell libdbusmenu-gtk3 glib2 desktop-file-utils gtk-update-icon-cache
        python-pyqt6 qt6-declarative qt6-wayland qt6-svg layer-shell-qt
        adwaita-icon-theme librsvg
        pipewire pipewire-audio pipewire-pulse wireplumber libpulse
        networkmanager wl-clipboard wtype grim procps-ng hwdata xorg-xrdb curl
    )
    OPT_GROUPS=(bluetooth hotspot musica nocturno uwsm steam binds)
    OPT_bluetooth=(bluez bluez-utils bluez-obex)
    OPT_hotspot=(dnsmasq nftables iw)
    OPT_musica=(playerctl git)
    OPT_nocturno=(hyprsunset)
    OPT_uwsm=(uwsm)
    OPT_steam=(python-pipx git)
    OPT_binds=(kitty brightnessctl hyprpicker)
else
    REQUIRED=(
        hyprland hyprlock hypridle hyprpaper hyprpolkitagent polkitd pkexec
        python3 python3-gi python3-gi-cairo python3-cairo python3-numpy
        gir1.2-gtk-3.0 gir1.2-gtklayershell-0.1 gir1.2-dbusmenu-gtk3-0.4
        libglib2.0-bin libgtk-3-bin desktop-file-utils
        python3-pyqt6 qt6-wayland qml6-module-qtquick qml6-module-qtquick-controls
        qml6-module-qtquick-layouts qml6-module-qtquick-shapes qml6-module-qtquick-window
        qml6-module-qtquick-templates qml6-module-qtqml-workerscript
        layer-shell-qt qml6-module-org-kde-layershell
        qt6-svg-plugins adwaita-icon-theme librsvg2-common
        pipewire pipewire-pulse wireplumber pulseaudio-utils
        network-manager wl-clipboard wtype grim procps hwdata x11-xserver-utils curl
    )
    OPT_GROUPS=(bluetooth hotspot musica nocturno uwsm steam binds)
    OPT_bluetooth=(bluez bluez-obexd)
    OPT_hotspot=(dnsmasq-base nftables iw)
    OPT_musica=(playerctl git)
    OPT_nocturno=(hyprsunset)
    OPT_uwsm=(uwsm)
    OPT_steam=(pipx git)
    OPT_binds=(kitty brightnessctl hyprpicker)
fi

declare -A GROUP_LABEL=(
    [bluetooth]="Bluetooth (panel, emparejar y enviar archivos)"
    [hotspot]="Punto de acceso Wi-Fi"
    [musica]="Reproductor integrado (Rustica, se compila: tarda varios minutos) y control multimedia"
    [nocturno]="Modo nocturno"
    [uwsm]="Lanzar apps como unidades systemd (uwsm)"
    [steam]="Recomendaciones de Steam «Para ti» (instala steam-game-list con pipx)"
    [binds]="Programas de los atajos de Hyprland (terminal, brillo, color, capturas)"
)

SUDO=(sudo)
[ "$(id -u)" = 0 ] && SUDO=()
NOCONFIRM=()
if [ "$ASSUME_YES" = 1 ]; then
    if [ "$DISTRO" = arch ]; then NOCONFIRM=(--noconfirm); else NOCONFIRM=(-y); fi
    export DEBIAN_FRONTEND=noninteractive
fi

run() {
    say "${dim}\$ $*${reset}"
    [ "$DRY_RUN" = 1 ] && return 0
    "$@"
}

APT_UPDATED=0
# Deja en AVAILABLE solo lo que existe en los repositorios; avisa del resto.
filter_available() {
    AVAILABLE=(); MISSING=()
    local pkg
    if [ "$DISTRO" = debian ] && [ "$APT_UPDATED" = 0 ] && [ "$DRY_RUN" = 0 ]; then
        run "${SUDO[@]}" apt-get update && APT_UPDATED=1
    fi
    for pkg in "$@"; do
        if [ "$DISTRO" = arch ]; then
            pacman -Si "$pkg" >/dev/null 2>&1 || pacman -Qi "$pkg" >/dev/null 2>&1
        else
            apt-cache show "$pkg" >/dev/null 2>&1
        fi && AVAILABLE+=("$pkg") || MISSING+=("$pkg")
    done
    if [ "${#MISSING[@]}" -gt 0 ]; then
        warn "No están en tus repositorios: ${MISSING[*]}"
    fi
}

install_pkgs() {
    filter_available "$@"
    [ "${#AVAILABLE[@]}" -eq 0 ] && return 0
    if [ "$DISTRO" = arch ]; then
        run "${SUDO[@]}" pacman -S --needed "${NOCONFIRM[@]}" "${AVAILABLE[@]}"
    else
        run "${SUDO[@]}" apt-get install "${NOCONFIRM[@]}" "${AVAILABLE[@]}"
    fi
}

# Biblioteca completa de Steam para «Para ti»; va con pipx porque no está en los repositorios.
STEAM_EXPORTER=git+https://github.com/aesxsc/steam-game-list-exporter.git
install_steam_exporter() {
    if command -v steam-game-list >/dev/null 2>&1 || [ -x "$HOME/.local/bin/steam-game-list" ]; then
        info "steam-game-list ya está instalado."
        return 0
    fi
    if [ "$DRY_RUN" = 0 ] && ! command -v pipx >/dev/null 2>&1; then
        warn "Falta pipx: no se instaló steam-game-list."
        return 1
    fi
    run pipx ensurepath || warn "pipx no pudo añadir ~/.local/bin al PATH (Jugoo lo busca ahí igualmente)."
    run pipx install "$STEAM_EXPORTER"
}

# Explorador de archivos (obligatorio); no hay paquete: lo instala su propio instalador en ~/.local.
AIDYCEXPLORER_INSTALL=https://raw.githubusercontent.com/aidycsolutions-ctrl/aidycexplorer/main/install.sh
install_aidycexplorer() {
    if command -v aidycexplorer >/dev/null 2>&1 || [ -x "$HOME/.local/bin/aidycexplorer" ]; then
        info "AidyCExplorer ya está instalado."
        return 0
    fi
    run bash -o pipefail -c "curl -fsSL $AIDYCEXPLORER_INSTALL | bash"
}

# Reproductor integrado; se compila desde su repositorio porque no hay paquete.
RUSTICA_REPO=https://github.com/CarlosJGO/Rustica.git
install_rustica() {
    local src="${XDG_CACHE_HOME:-$HOME/.cache}/jugoo/rustica"
    if command -v rustica >/dev/null 2>&1 || [ -x "${XDG_BIN_HOME:-$HOME/.local/bin}/rustica" ]; then
        info "Rustica ya está instalada."
        return 0
    fi
    if [ -d "$src/.git" ]; then
        run git -C "$src" pull --ff-only || return 1
    else
        run git clone --depth 1 "$RUSTICA_REPO" "$src" || return 1
    fi
    local deps=("$src/instalar-dependencias.sh")
    [ "$ASSUME_YES" = 1 ] && deps+=(--si)
    run "${deps[@]}" && run "$src/instalar.sh" || return 1
    run rm -rf "$src/target"
}

# ── Inicio ──────────────────────────────────────────────────────────────────
say "${bold}Jugoo · instalador de dependencias${reset}"
say "  sistema:  ${PRETTY_NAME:-$DISTRO} (${DISTRO})"
say "  checkout: $ROOT"
[ "$DRY_RUN" = 1 ] && say "  ${yellow}modo dry-run: no se instalará nada${reset}"
expected="${XDG_CONFIG_HOME:-$HOME/.config}/jugoo"
if [ "$(realpath "$ROOT")" != "$(realpath -m "$expected")" ]; then
    warn "Se recomienda clonar Jugoo en $expected (el wrapper 'jugoo' asume esa ruta)."
fi
if [ "$DISTRO" = debian ]; then
    warn "Debian: Jugoo usa la configuración Lua de Hyprland (versión reciente)."
    warn "Si tu Hyprland de los repositorios es antiguo, instálalo desde otra fuente."
fi
echo

INSTALLED_REQUIRED=0
say "${bold}1) Dependencias obligatorias${reset}"
say "   ${REQUIRED[*]} aidycexplorer" | fold -s -w 100 | sed '2,$s/^/   /'
if ask "¿Instalar las dependencias obligatorias?" S; then
    if install_pkgs "${REQUIRED[@]}"; then
        INSTALLED_REQUIRED=1
        info "${green}Obligatorias listas.${reset}"
    else
        fail "La instalación de obligatorias falló; revisa el mensaje de arriba."
    fi
    install_aidycexplorer || fail "No se pudo instalar AidyCExplorer, el explorador de archivos."
else
    say "   (omitidas)"
fi
echo

say "${bold}2) Dependencias opcionales${reset}"
for group in "${OPT_GROUPS[@]}"; do
    declare -n pkgs="OPT_$group"
    printf '   %-10s %s\n              %s%s%s\n' "$group" "${GROUP_LABEL[$group]}" "$dim" "${pkgs[*]}" "$reset"
    unset -n pkgs
done
SELECTED=()
SELECTED_GROUPS=()
if ASK_ANSWER=$([ "$WITH_OPTIONAL" = 1 ] && echo S) ask "¿Instalar dependencias opcionales?" N; then
    choose_each=0
    ask "  ¿Todas? (n = elegir grupo a grupo)" S || choose_each=1
    for group in "${OPT_GROUPS[@]}"; do
        if [ "$choose_each" = 1 ]; then
            ask "  · ${GROUP_LABEL[$group]}?" S || continue
        fi
        declare -n pkgs="OPT_$group"
        SELECTED+=("${pkgs[@]}")
        SELECTED_GROUPS+=("$group")
        unset -n pkgs
    done
    if [ "${#SELECTED[@]}" -gt 0 ]; then
        install_pkgs "${SELECTED[@]}" || fail "Algunas opcionales no se instalaron."
        if [[ " ${SELECTED_GROUPS[*]} " = *" steam "* ]]; then
            install_steam_exporter || fail "No se pudo instalar steam-game-list."
        fi
        if [[ " ${SELECTED_GROUPS[*]} " = *" musica "* ]]; then
            install_rustica || fail "No se pudo instalar Rustica."
        fi
    fi
else
    say "   (omitidas)"
fi
echo

# ── Servicios ───────────────────────────────────────────────────────────────
enable_service() {  # enable_service [--user] unidad
    local scope=() unit
    if [ "$1" = --user ]; then scope=(--user); shift; fi
    unit=$1
    systemctl "${scope[@]}" list-unit-files "$unit" >/dev/null 2>&1 || return 0
    systemctl "${scope[@]}" is-enabled "$unit" >/dev/null 2>&1 && return 0
    if [ "${#scope[@]}" -gt 0 ]; then
        run systemctl --user enable --now "$unit" || warn "No se pudo activar $unit"
    else
        run "${SUDO[@]}" systemctl enable --now "$unit" || warn "No se pudo activar $unit"
    fi
}
if [ "$INSTALLED_REQUIRED" = 1 ]; then
    info "Servicios"
    enable_service NetworkManager.service
    enable_service --user hyprpolkitagent.service
fi
for group in "${SELECTED_GROUPS[@]}"; do
    if [ "$group" = bluetooth ]; then
        enable_service bluetooth.service
        enable_service --user obex.service
    fi
done

# ── Integración con Hyprland ────────────────────────────────────────────────
echo
say "${bold}3) Integración con Hyprland${reset}"
say "   Instala el comando 'jugoo', copia binds/reglas a ~/.config/hypr/config y exporta el tema."
if [ "$SKIP_HYPR" = 1 ]; then
    # También sin --si: quien pasa --sin-hypr gestiona ~/.config/hypr por su cuenta.
    say "   Omitido (--sin-hypr)."
elif ask "¿Ejecutar ahora acomodador.py?" S; then
    flags=(--skip-packages)
    [ "$DRY_RUN" = 1 ] && flags+=(--dry-run)
    if ! python3 -c 'import gi' >/dev/null 2>&1; then
        fail "Falta PyGObject: instala las obligatorias antes de configurar."
    else
        # acomodador ya respeta --dry-run por sí mismo: se ejecuta siempre.
        say "${dim}\$ python3 $ROOT/acomodador.py ${flags[*]}${reset}"
        python3 "$ROOT/acomodador.py" "${flags[@]}" || fail "acomodador.py terminó con error."
    fi
fi

echo
say "${bold}Notas${reset}"
say "  · Gato del teclado (opcional): sudo usermod -aG input \"\$USER\" y vuelve a iniciar sesión."
say "  · IA local (opcional): llama.cpp ('llama-cli') y un modelo .gguf en"
say "    \${XDG_DATA_HOME:-~/.local/share}/jugoo/models/ (o la ruta que elijas en Ajustes)."
say "  · Recarga Hyprland con: hyprctl reload"
finish 0
