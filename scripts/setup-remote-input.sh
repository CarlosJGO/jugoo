#!/usr/bin/env bash
# Lets the "input" group create virtual pointers (/dev/uinput) for Jugoo's phone touchpad.
# Usage: bash scripts/setup-remote-input.sh
set -euo pipefail

RULE="/etc/udev/rules.d/60-jugoo-uinput.rules"
MODULES="/etc/modules-load.d/jugoo-uinput.conf"

echo "==> Remote input setup for Jugoo"

echo 'KERNEL=="uinput", SUBSYSTEM=="misc", GROUP="input", MODE="0660", OPTIONS+="static_node=uinput"' \
  | sudo tee "${RULE}" >/dev/null
echo "uinput" | sudo tee "${MODULES}" >/dev/null
echo "==> Wrote ${RULE} and ${MODULES}"

sudo modprobe uinput || true
sudo udevadm control --reload-rules
sudo udevadm trigger --name-match=uinput || true
sudo chgrp input /dev/uinput && sudo chmod 0660 /dev/uinput

if id -nG "${USER}" | tr ' ' '\n' | grep -qx input; then
  echo "==> ${USER} is already in the input group"
else
  sudo usermod -aG input "${USER}"
  echo "!! Added ${USER} to the input group: log out and back in for it to apply"
fi

ls -l /dev/uinput

for tool in openssl wtype; do
  if command -v "${tool}" >/dev/null 2>&1; then
    echo "==> ${tool} OK"
  else
    echo "!! Missing ${tool}: sudo apt install ${tool}"
  fi
done

echo
echo "Done. Open the phone panel in Jugoo (jugoo action phone) and turn on «Control remoto»."
echo "Firewall: allow TCP 8765 on your LAN if you use one."
