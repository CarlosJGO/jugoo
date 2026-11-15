#!/usr/bin/env bash
set -u

URL="https://music.youtube.com/playlist?list=PLlbLJcfzcGR0zKDyS2FnM1W-EaBqSWTfJ"
WORKSPACE="name:Musica"
BROWSER_BIN="${BROWSER:-${ZEN_BROWSER:-zen-browser}}"

python3 - "$URL" "$WORKSPACE" "$BROWSER_BIN" <<'PY'
import json
import shlex
import shutil
import subprocess
import sys
import time

url, workspace, browser_raw = sys.argv[1:4]


def hyprctl_json(*args):
    proc = subprocess.run(["hyprctl", *args, "-j"], capture_output=True, text=True)
    if proc.returncode != 0:
        return []
    try:
        payload = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError:
        payload = []
    return payload if isinstance(payload, list) else []


def focus_workspace():
    expression = f"hl.dsp.focus({{ workspace = {json.dumps(workspace)} }})"
    subprocess.run(
        ["hyprctl", "dispatch", expression],
        check=True,
        capture_output=True,
        text=True,
        timeout=2,
    )


def find_music_window():
    for client in hyprctl_json("clients"):
        title = str(client.get("title") or "").strip().lower()
        if "youtube music" in title:
            return client
    return None


def move_and_focus(client):
    address = client.get("address")
    if not address:
        return
    expression = (
        "hl.dsp.window.move({"
        f'window={json.dumps(f"address:{address}")}, '
        f'workspace={json.dumps(workspace)}, '
        "follow=false"
        "})"
    )
    subprocess.run(
        ["hyprctl", "dispatch", expression],
        check=True,
        capture_output=True,
        text=True,
        timeout=2,
    )
    focus_workspace()
    expression = f"hl.dsp.focus({{ window = {json.dumps(f'address:{address}')} }})"
    subprocess.run(
        ["hyprctl", "dispatch", expression],
        check=True,
        capture_output=True,
        text=True,
        timeout=2,
    )


try:
    focus_workspace()
except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
    detail = error.stderr.strip() if isinstance(error, subprocess.CalledProcessError) else str(error)
    print(f"Could not focus the Musica workspace: {detail}", file=sys.stderr)
    sys.exit(1)

existing = find_music_window()
if existing is not None:
    try:
        move_and_focus(existing)
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        detail = error.stderr.strip() if isinstance(error, subprocess.CalledProcessError) else str(error)
        print(f"Could not focus the YouTube Music window: {detail}", file=sys.stderr)
        sys.exit(1)
    sys.exit(0)

browser_cmd = [token for token in shlex.split(browser_raw or "zen-browser") if token.strip()]
if not browser_cmd:
    browser_cmd = ["zen-browser"]

browser_executable = shutil.which(browser_cmd[0])
if browser_executable is None:
    print(f"Configured browser not found: {browser_cmd[0]}", file=sys.stderr)
    sys.exit(1)

browser_cmd[0] = browser_executable
browser_name = browser_cmd[0].rsplit("/", 1)[-1].lower()
browser_class = "zen" if "zen" in browser_name else browser_name
known_addresses = {
    str(client.get("address", ""))
    for client in hyprctl_json("clients")
    if client.get("address")
}
try:
    subprocess.Popen(browser_cmd + ["--new-window", url], start_new_session=True)
except OSError as error:
    print(f"Could not launch {browser_cmd[0]}: {error}", file=sys.stderr)
    sys.exit(1)

for _ in range(60):
    time.sleep(0.25)
    clients = hyprctl_json("clients")
    launched_window = next(
        (
            client
            for client in clients
            if client.get("address")
            and str(client["address"]) not in known_addresses
            and str(client.get("class", "")).lower() == browser_class
        ),
        None,
    )
    if launched_window is not None:
        try:
            move_and_focus(launched_window)
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
            detail = error.stderr.strip() if isinstance(error, subprocess.CalledProcessError) else str(error)
            print(f"Could not focus the YouTube Music window: {detail}", file=sys.stderr)
            sys.exit(1)
        sys.exit(0)

print("Browser launched, but its new window was not reported by Hyprland.", file=sys.stderr)
sys.exit(1)
PY