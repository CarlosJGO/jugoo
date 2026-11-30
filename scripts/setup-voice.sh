#!/usr/bin/env bash
# Optional voice deps for Jugoo Super+I listen (Vosk + Spanish model).
# Usage: bash scripts/setup-voice.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}/waybar-shell"
MODEL_DIR="${DATA}/vosk/model-es"
MODEL_URL="https://alphacephei.com/vosk/models/vosk-model-small-es-0.42.zip"
MODEL_NAME="vosk-model-small-es-0.42"

echo "==> Voice setup for Jugoo"
echo "    data: ${DATA}"

if [[ -x "${ROOT}/.venv/bin/pip" ]]; then
  echo "==> Installing vosk into project .venv"
  "${ROOT}/.venv/bin/pip" install -q vosk
elif [[ -x "${DATA}/voice-venv/bin/pip" ]]; then
  echo "==> Installing vosk into ${DATA}/voice-venv"
  "${DATA}/voice-venv/bin/pip" install -q vosk
else
  echo "==> Creating ${DATA}/voice-venv"
  python3 -m venv "${DATA}/voice-venv"
  "${DATA}/voice-venv/bin/pip" install -q --upgrade pip
  "${DATA}/voice-venv/bin/pip" install -q vosk
fi

if [[ -d "${MODEL_DIR}" ]]; then
  echo "==> Model already present: ${MODEL_DIR}"
else
  echo "==> Downloading Spanish Vosk model (~38 MB)"
  tmp="$(mktemp -d)"
  trap 'rm -rf "${tmp}"' EXIT
  curl -L --fail -o "${tmp}/model.zip" "${MODEL_URL}"
  unzip -qo "${tmp}/model.zip" -d "${tmp}"
  mkdir -p "${DATA}/vosk"
  mv "${tmp}/${MODEL_NAME}" "${MODEL_DIR}"
  echo "==> Model installed: ${MODEL_DIR}"
fi

if ! command -v pw-record >/dev/null 2>&1 && ! command -v arecord >/dev/null 2>&1; then
  echo "!! Missing recorder: install pipewire-bin (pw-record) or alsa-utils (arecord)"
else
  echo "==> Recorder OK ($(command -v pw-record || command -v arecord))"
fi

echo
echo "Done. Bind: Super+I → jugoo action listen"
echo "If Hyprland already runs, refresh binds from packaging/hyprland/jugoo_binds.lua"
echo "(or re-run your acomodador / copy the Super+I line into jugoo_binds)."
