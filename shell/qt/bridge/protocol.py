"""JSON-lines IPC protocol for the Qt central menu.

Independent of GTK and Qt. Every inbound message is validated before handlers run.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Mapping

PROTOCOL_VERSION = 1

# Windows under a block of the bar. The popups share one channel (host/popups.py).
POPUP_VIEWS = frozenset({"clock", "memory", "pinned", "ask", "media", "workspace"})
PANEL_VIEWS = POPUP_VIEWS | {"network", "bluetooth", "power", "tasks", "weather"}

# Client → server (or bidirectional control).
KNOWN_OPS = frozenset(
    {
        "hello",
        "ping",
        "show",
        "hide",
        "quit",
        "apps.snapshot",
        "apps.launch",
        "search.open_folder",
        "search.copy",
        "apps.new_instance",
        "apps.pin",
        "apps.favorite",
        "apps.ignore",
        "apps.show_hidden",
        "apps.show_ignored",
        "settings.catalog",
        "settings.get_all",
        "settings.set",
        "settings.veto_cat",
        "settings.keyboard_access",
        "settings.pick_image",
        "settings.pick_file",
        "chooser.open",
        "chooser.changed",
        "chooser.done",
        "settings.preview_sound",
        "night_mode.status",
        "sddm.action",
        "sddm.changed",
        "shortcuts.snapshot",
        "shortcuts.add",
        "shortcuts.update",
        "shortcuts.remove",
        "shortcuts.describe",
        "desktop_wallpaper.apply",
        "monitors.snapshot",
        "monitors.set",
        "monitors.disable",
        "monitors.enable",
        "monitors.confirm",
        "monitors.revert",
        "wallpaper.preview",
        "theme.snapshot",
        "profile.snapshot",
        "clipboard.snapshot",
        "clipboard.select",
        "emoji.snapshot",
        "emoji.select",
        "notifications.snapshot",
        "notifications.app_rules",
        "notifications.resize",
        "notifications.toasts",
        "volume.osd",
        "assistant.changed",
        "panel.resize",
        "power.snapshot",
        "power.event",
        "power.changed",
        "tasks.snapshot",
        "tasks.action",
        "tasks.changed",
        "bluetooth.snapshot",
        "bluetooth.action",
        "bluetooth.changed",
        "notes.snapshot",
        "notes.changed",
        "notes.action",
        "steam.snapshot",
        "steam.action",
        "steam.changed",
        "network.snapshot",
        "network.action",
        "network.changed",
        "weather.snapshot",
        "weather.action",
        "weather.changed",
        "popup.changed",
        "popup.action",
        "crono.toggle",
        "crono.finished",
        "crono.watch",
        "crono.outside",
        "bar.state",
        "bar.live",
        "bar.snapshot",
        "bar.spectrum",
        "bar.paws",
        "bar.menu",
        "bar.event",
        "radial.state",
        "radial.event",
        "shot.state",
        "shot.event",
        "orbit.state",
        "orbit.event",
        "notifications.toast_event",
        "notifications.mark_read",
        "notifications.mark_all_read",
        "notifications.dismiss",
        "notifications.dismiss_many",
        "notifications.clear_all",
        "notifications.invoke",
        "notifications.toggle_paused",
        "notifications.toggle_app_mute",
        "notifications.toggle_app_blocked",
        "notifications.open_group",
        "notifications.close_group",
        "notifications.hover",
        # Server → client pushes (also accepted when framing replies).
        "hello.ok",
        "pong",
        "error",
        "apps.changed",
        "settings.changed",
        "theme.changed",
        "profile.changed",
        "clipboard.changed",
        "notifications.changed",
        "notifications.group",
        "state",
        "result",
    }
)

_TASK_ACTIONS = frozenset({"view", "toggle", "delete", "snooze", "save", "sync", "login", "logout"})
_SHOW_VIEWS = PANEL_VIEWS | {"search", "settings", "clipboard", "emoji", "notifications", "steam", "notes"}


class BridgeError(ValueError):
    """Invalid IPC payload."""


@dataclass(frozen=True)
class Message:
    op: str
    id: str = ""
    payload: Mapping[str, Any] | None = None

    def as_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"v": PROTOCOL_VERSION, "op": self.op}
        if self.id:
            data["id"] = self.id
        if self.payload is not None:
            data["payload"] = dict(self.payload)
        return data


def encode_message(message: Message) -> bytes:
    validate_message(message.as_dict())
    return (json.dumps(message.as_dict(), ensure_ascii=False, separators=(",", ":")) + "\n").encode(
        "utf-8"
    )


def decode_line(line: bytes | str) -> Message:
    if isinstance(line, bytes):
        text = line.decode("utf-8")
    else:
        text = line
    text = text.strip()
    if not text:
        raise BridgeError("empty line")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise BridgeError(f"invalid json: {error}") from error
    if not isinstance(data, dict):
        raise BridgeError("message must be a JSON object")
    validate_message(data)
    payload = data.get("payload")
    if payload is not None and not isinstance(payload, Mapping):
        raise BridgeError("payload must be an object")
    return Message(
        op=str(data["op"]),
        id=str(data.get("id") or ""),
        payload=dict(payload) if payload is not None else None,
    )


def validate_message(data: Mapping[str, Any]) -> None:
    version = data.get("v", PROTOCOL_VERSION)
    try:
        version_i = int(version)
    except (TypeError, ValueError) as error:
        raise BridgeError("v must be an int") from error
    if version_i != PROTOCOL_VERSION:
        raise BridgeError(f"unsupported protocol version {version_i}")

    op = data.get("op")
    if not isinstance(op, str) or not op:
        raise BridgeError("op must be a non-empty string")
    if op not in KNOWN_OPS:
        raise BridgeError(f"unknown op: {op}")

    if "id" in data and data["id"] is not None and not isinstance(data["id"], str):
        raise BridgeError("id must be a string")

    payload = data.get("payload")
    if payload is None:
        return
    if not isinstance(payload, Mapping):
        raise BridgeError("payload must be an object")
    _validate_payload(op, payload)


def _check_file_path(op: str, payload: Mapping[str, Any]) -> None:
    _check_absolute(op, payload.get("path"))


def _check_absolute(op: str, path: Any) -> None:
    if not isinstance(path, str) or not path.startswith("/") or len(path) > 4096:
        raise BridgeError(f"{op}.path must be an absolute path")


def _validate_payload(op: str, payload: Mapping[str, Any]) -> None:
    if op == "notes.action":
        if type(payload.get("session")) is not int or payload.get("kind") not in {"create", "save", "delete", "detach", "float_close", "float_save"}:
            raise BridgeError("invalid notes action")
        if payload["kind"] in {"save", "delete", "detach", "float_close", "float_save"}:
            ident = payload.get("id")
            if not isinstance(ident, str) or len(ident) != 32 or any(c not in "0123456789abcdef" for c in ident):
                raise BridgeError("invalid note id")
        if payload["kind"] in {"float_close", "float_save"} and (not isinstance(payload.get("token"), str) or len(payload["token"]) != 32):
            raise BridgeError("invalid floating note token")
        if payload["kind"] == "detach" and any(type(payload.get(key)) is not int or abs(payload[key]) > 100000 for key in ("x", "y")):
            raise BridgeError("invalid floating note coordinates")
        for key, limit in (("title", 200), ("text", 100000), ("group", 80)):
            if key in payload and (not isinstance(payload[key], str) or len(payload[key]) > limit):
                raise BridgeError("invalid note text")
        if "color_keys" in payload and (not isinstance(payload["color_keys"], list) or len(payload["color_keys"]) > 4 or any(key not in {"paper", "ink", "lines", "pin"} for key in payload["color_keys"])):
            raise BridgeError("invalid group color keys")
        if "style" in payload and (not isinstance(payload["style"], dict) or len(payload["style"]) > 20):
            raise BridgeError("invalid note style")
        return
    if op == "steam.action":
        if type(payload.get("session")) is not int or payload.get("kind") not in {"activate", "insights", "insights_refresh"}:
            raise BridgeError("invalid Steam action")
        if payload["kind"] == "activate" and (not isinstance(payload.get("appid"), str) or not payload["appid"].isascii() or not payload["appid"].isdigit() or len(payload["appid"]) > 20):
            raise BridgeError("invalid Steam appid")
        if "alternative" in payload and type(payload["alternative"]) is not bool:
            raise BridgeError("invalid Steam alternative")
        return
    if op == "panel.resize":
        if payload.get("view") not in PANEL_VIEWS:
            raise BridgeError("invalid panel resize view")
        if type(payload.get("session")) is not int or type(payload.get("height")) is not int or not 100 <= payload["height"] <= 2000:
            raise BridgeError("invalid panel resize geometry")
        return
    if op == "tasks.action":
        if type(payload.get("session")) is not int:
            raise BridgeError("invalid tasks session")
        if payload.get("kind") not in _TASK_ACTIONS:
            raise BridgeError("invalid tasks action")
        for field in ("id", "tab", "source", "order", "date", "title", "notes", "repeat", "due_date",
                      "category_id", "priority_id", "assignee", "username", "password"):
            if field in payload and not isinstance(payload[field], str):
                raise BridgeError(f"tasks.action.{field} must be a string")
            if field in payload and len(payload[field]) > 4000:
                raise BridgeError(f"tasks.action.{field} is too long")
        if "remember" in payload and type(payload["remember"]) is not bool:
            raise BridgeError("tasks.action.remember must be a boolean")
        if "month_day" in payload and type(payload["month_day"]) is not int:
            raise BridgeError("tasks.action.month_day must be an integer")
        return
    if op == "power.event":
        if type(payload.get("session")) is not int or payload.get("kind") not in {"select", "confirm", "cancel", "profile", "auto"}:
            raise BridgeError("invalid power event")
        if payload["kind"] in {"select", "confirm"} and payload.get("action") not in {"lock", "suspend", "relaunch_shell", "logout", "reboot", "shutdown"}:
            raise BridgeError("invalid power action")
        if payload["kind"] == "profile" and payload.get("action") not in {"power-saver", "balanced", "performance"}:
            raise BridgeError("invalid power profile")
        if payload["kind"] == "auto" and payload.get("action") not in {"on", "off"}:
            raise BridgeError("invalid power auto action")
        if payload["kind"] == "confirm" and (not isinstance(payload.get("token"), str) or not 1 <= len(payload["token"]) <= 64):
            raise BridgeError("power confirmation token is required")
        return
    if op == "bluetooth.action":
        kind = payload.get("kind")
        if kind not in {"power", "discovery", "receiving", "connect", "disconnect", "pair", "remove", "send", "cancel_transfer", "accept_pairing", "reject_pairing", "accept_incoming", "reject_incoming"}:
            raise BridgeError("invalid bluetooth action")
        if type(payload.get("session")) is not int:
            raise BridgeError("bluetooth session must be an int")
        if kind in {"power", "discovery", "receiving"} and type(payload.get("enabled")) is not bool:
            raise BridgeError("bluetooth enabled must be a bool")
        if kind in {"connect", "disconnect", "pair", "remove", "send"}:
            address = payload.get("address")
            if not isinstance(address, str) or len(address) != 17 or any(len(part) != 2 or any(c not in "0123456789abcdefABCDEF" for c in part) for part in address.split(":")) or len(address.split(":")) != 6:
                raise BridgeError("invalid bluetooth address")
        if kind == "send":
            _check_file_path(op, payload)
        if kind in {"accept_pairing", "reject_pairing", "accept_incoming", "reject_incoming", "cancel_transfer"}:
            if not isinstance(payload.get("token"), str) or not 1 <= len(payload["token"]) <= 64:
                raise BridgeError("bluetooth request token is required")
        if "pin" in payload and (not isinstance(payload["pin"], str) or not 1 <= len(payload["pin"]) <= 16):
            raise BridgeError("invalid bluetooth PIN")
        if "passkey" in payload and (type(payload["passkey"]) is not int or not 0 <= payload["passkey"] <= 999999):
            raise BridgeError("invalid bluetooth passkey")
        return
    if op == "popup.action":
        if type(payload.get("session")) is not int or payload.get("view") not in POPUP_VIEWS:
            raise BridgeError("invalid popup action")
        for key, limit in (("kind", 32), ("id", 200), ("other", 200), ("date", 10), ("text", 4000)):
            if key in payload and (not isinstance(payload[key], str) or len(payload[key]) > limit):
                raise BridgeError(f"invalid popup {key}")
        value = payload.get("value", 0)
        if type(value) not in (int, float) or not 0 <= value <= 1:
            raise BridgeError("invalid popup value")
        return
    if op == "weather.action":
        if type(payload.get("session")) is not int or payload.get("kind") not in {"settings"}:
            raise BridgeError("invalid weather action")
        return
    if op == "crono.watch":
        if type(payload.get("on")) is not bool:
            raise BridgeError("invalid crono watch")
        return
    if op == "crono.finished":
        if "alarm" in payload:
            alarm = payload["alarm"]
            if (not isinstance(alarm, str) or len(alarm) != 5 or alarm[2] != ":"
                    or not (alarm[:2] + alarm[3:]).isdigit()
                    or int(alarm[:2]) > 23 or int(alarm[3:]) > 59):
                raise BridgeError("invalid alarm time")
            return
        if type(payload.get("seconds")) is not int or not 0 <= payload["seconds"] < 360000:
            raise BridgeError("invalid timer duration")
        return
    if op == "network.action":
        kind = payload.get("kind")
        if kind not in {"ethernet", "wireless", "scan", "connect", "disconnect", "reveal", "hotspot", "hotspot_apply"}:
            raise BridgeError("invalid network action")
        if type(payload.get("session")) is not int:
            raise BridgeError("network session must be an int")
        if kind in {"wireless", "hotspot"} and type(payload.get("enabled")) is not bool:
            raise BridgeError("network enabled must be a bool")
        if kind == "connect" and (not isinstance(payload.get("path"), str) or not payload["path"]):
            raise BridgeError("network path is required")
        if kind == "reveal" and not payload.get("password"):
            raise BridgeError("network password is required")
        for key, limit in (("password", 256), ("ssid", 128)):
            if key in payload and (not isinstance(payload[key], str) or len(payload[key]) > limit):
                raise BridgeError("invalid network credential")
        if kind == "hotspot_apply" and not isinstance(payload.get("ssid"), str):
            raise BridgeError("hotspot ssid is required")
        if kind in {"hotspot", "hotspot_apply"} and payload.get("band", "auto") not in {"auto", "2.4", "5"}:
            raise BridgeError("invalid hotspot band")
        return
    if op == "bar.event":
        kind = payload.get("kind")
        if kind not in {"layout", "click", "reorder", "scroll", "volume", "dock", "walk", "entrance", "cat_arrives", "menu_open", "menu_activate", "menu_close", "menu_geometry"}:
            raise BridgeError("invalid bar event")
        if kind in {"entrance", "cat_arrives"}:
            return  # they carry nothing
        def rect_ok(rect):
            return (isinstance(rect, list) and len(rect) == 4
                    and all(type(v) is int and abs(v) <= 100000 for v in rect)
                    and rect[2] > 0 and rect[3] > 0)
        if kind.startswith("menu_"):
            if type(payload.get("generation")) is not int:
                raise BridgeError("invalid tray menu generation")
            if kind in {"menu_open", "menu_activate"} and type(payload.get("id")) is not int:
                raise BridgeError("invalid tray menu item")
            if kind == "menu_geometry" and not rect_ok(payload.get("rect")):
                raise BridgeError("invalid tray menu geometry")
            return
        if kind == "layout":
            if not rect_ok(payload.get("geometry")):
                raise BridgeError("invalid bar geometry")
            if "monitor_rect" in payload and not rect_ok(payload["monitor_rect"]):
                raise BridgeError("invalid bar monitor geometry")
            anchors = payload.get("anchors", {})
            if not isinstance(anchors, Mapping) or len(anchors) > 512 or not all(isinstance(k, str) and rect_ok(v) for k, v in anchors.items()):
                raise BridgeError("invalid bar anchors")
            if not isinstance(payload.get("monitor", ""), str):
                raise BridgeError("invalid bar monitor")
        elif kind == "reorder":
            if any(type(payload.get(key)) is not int for key in ("source", "destination")):
                raise BridgeError("invalid bar reorder")
        elif kind == "volume":
            value = payload.get("value")
            if type(value) not in {int, float} or not 0 <= value <= 100:
                raise BridgeError("invalid bar volume")
        elif kind == "walk":
            if type(payload.get("distance")) is not int or not 1 <= payload["distance"] <= 100000:
                raise BridgeError("invalid cat walk")
        else:
            if not isinstance(payload.get("target"), str):
                raise BridgeError("invalid bar target")
            if "rect" in payload and not rect_ok(payload["rect"]):
                raise BridgeError("invalid bar anchor")
            if "button" in payload and (type(payload["button"]) is not int or payload["button"] not in {1, 2, 3}):
                raise BridgeError("invalid bar button")
            if "delta" in payload and (type(payload["delta"]) not in {int, float} or not -1000 <= payload["delta"] <= 1000):
                raise BridgeError("invalid bar scroll")
            if "orientation" in payload and payload["orientation"] not in {0, 1}:
                raise BridgeError("invalid bar orientation")
            if any(key in payload and (type(payload[key]) is not int or abs(payload[key]) > 100000) for key in ("x", "y")):
                raise BridgeError("invalid bar position")
        return
    if op == "shot.event":
        if type(payload.get("session")) is not int or payload.get("kind") not in {"close", "copy", "save", "full"}:
            raise BridgeError("invalid screenshot event")
        if payload["kind"] in {"copy", "save"}:
            rect = payload.get("rect")
            if (not isinstance(rect, list) or len(rect) != 4
                    or not all(type(v) is int and 0 <= v <= 100000 for v in rect) or not (rect[2] and rect[3])):
                raise BridgeError("invalid screenshot area")
        return
    if op == "orbit.event":
        kind = payload.get("kind")
        if type(payload.get("session")) is not int or kind not in {"close", "workspace", "window", "move"}:
            raise BridgeError("invalid orbit event")
        if kind in {"workspace", "move"} and type(payload.get("id")) is not int:
            raise BridgeError("orbit.event.id must be an int")
        if kind in {"window", "move"} and not (isinstance(payload.get("address"), str) and payload["address"]):
            raise BridgeError("orbit.event.address must be a string")
        return
    if op == "radial.event":
        if type(payload.get("session")) is not int:
            raise BridgeError("radial.event.session must be an int")
        if payload.get("kind") not in {"activate", "new_instance", "close", "finished"}:
            raise BridgeError("invalid radial event")
        if payload["kind"] in {"activate", "new_instance"} and not isinstance(payload.get("id"), str):
            raise BridgeError("radial.event.id must be a string")
        if payload["kind"] == "finished" and type(payload.get("visible")) is not bool:
            raise BridgeError("radial.event.visible must be a bool")
        return
    if op == "show":
        view = payload.get("view", "search")
        if view not in _SHOW_VIEWS:
            raise BridgeError("show.view must be search|settings|clipboard|emoji|notifications|network|bluetooth|power")
        if "category" in payload and payload["category"] is not None:
            if not isinstance(payload["category"], str):
                raise BridgeError("show.category must be a string")
        if "anchor" in payload and payload["anchor"] is not None:
            if not isinstance(payload["anchor"], Mapping):
                raise BridgeError("show.anchor must be an object")
        return

    if op in {
        "notifications.mark_read",
        "notifications.dismiss",
    }:
        note_id = payload.get("id")
        if not isinstance(note_id, int):
            raise BridgeError(f"{op}.id must be an int")
        return

    if op == "notifications.dismiss_many":
        ids = payload.get("ids")
        if not isinstance(ids, list) or not all(isinstance(item, int) for item in ids):
            raise BridgeError("notifications.dismiss_many.ids must be a list of ints")
        return

    if op == "notifications.invoke":
        note_id = payload.get("id")
        action = payload.get("action")
        if not isinstance(note_id, int):
            raise BridgeError("notifications.invoke.id must be an int")
        if not isinstance(action, str) or not action.strip():
            raise BridgeError("notifications.invoke.action must be a non-empty string")
        if "activate" in payload and payload["activate"] is not None:
            if not isinstance(payload["activate"], bool):
                raise BridgeError("notifications.invoke.activate must be a bool")
        return

    if op in {
        "notifications.toggle_app_mute",
        "notifications.toggle_app_blocked",
    }:
        app_key = payload.get("app_key")
        if not isinstance(app_key, str) or not app_key.strip():
            raise BridgeError(f"{op}.app_key must be a non-empty string")
        return

    if op == "notifications.open_group":
        ids = payload.get("ids")
        if not isinstance(ids, list) or not all(isinstance(item, int) for item in ids):
            raise BridgeError("notifications.open_group.ids must be a list of ints")
        return

    if op == "notifications.toast_event":
        if not isinstance(payload.get("id"), int):
            raise BridgeError("toast_event.id must be an int")
        if payload.get("kind") not in {"hover", "activate", "action", "close", "presented"}:
            raise BridgeError("invalid toast event kind")
        if "inside" in payload and not isinstance(payload["inside"], bool):
            raise BridgeError("toast_event.inside must be a bool")
        if "action" in payload and not isinstance(payload["action"], str):
            raise BridgeError("toast_event.action must be a string")
        return

    if op == "notifications.resize":
        height = payload.get("height")
        if type(height) is not int or not 110 <= height <= 540:
            raise BridgeError("notifications.resize.height must be 110..540")
        return

    if op == "notifications.hover":
        if "inside" not in payload or not isinstance(payload["inside"], bool):
            raise BridgeError("notifications.hover.inside must be a bool")
        return

    if op == "clipboard.select":
        entry_id = payload.get("id")
        if not isinstance(entry_id, str) or not entry_id.strip():
            raise BridgeError("clipboard.select.id must be a non-empty string")
        return

    if op == "emoji.select":
        glyph = payload.get("glyph")
        if not isinstance(glyph, str) or not glyph.strip():
            raise BridgeError("emoji.select.glyph must be a non-empty string")
        return

    if op == "search.open_folder":
        path = payload.get("path")
        if not isinstance(path, str) or not path.startswith("/") or "\0" in path or len(path) > 4096:
            raise BridgeError("search.open_folder.path must be an absolute path")
        return

    if op == "search.copy":
        text = payload.get("text")
        if not isinstance(text, str) or not 0 < len(text) <= 256:
            raise BridgeError("search.copy.text must be a short string")
        return

    if op in {"apps.launch", "apps.new_instance", "apps.pin", "apps.favorite", "apps.ignore"}:
        app_id = payload.get("id")
        if not isinstance(app_id, str) or not app_id.strip():
            raise BridgeError(f"{op}.id must be a non-empty string")
        return

    if op in {"apps.show_hidden", "apps.show_ignored"}:
        if "enabled" not in payload or not isinstance(payload["enabled"], bool):
            raise BridgeError(f"{op}.enabled must be a bool")
        return

    if op == "settings.set":
        key = payload.get("key")
        if not isinstance(key, str) or not key.strip():
            raise BridgeError("settings.set.key must be a non-empty string")
        if "value" not in payload:
            raise BridgeError("settings.set.value is required")
        return

    if op == "settings.veto_cat":
        if not isinstance(payload.get("name"), str) or not payload["name"].strip():
            raise BridgeError("settings.veto_cat.name must be a non-empty string")
        return

    if op in {"settings.pick_image", "settings.pick_file"}:
        key = payload.get("key")
        if op == "settings.pick_image" and (not isinstance(key, str) or not key.strip()):
            raise BridgeError("settings.pick_image.key must be a non-empty string")
        _check_file_path(op, payload)
        return

    if op == "chooser.open":
        if type(payload.get("open")) is not bool:
            raise BridgeError("chooser.open.open must be a bool")
        return

    if op == "chooser.done":
        if any(type(payload.get(key)) is not int or payload[key] < 0 for key in ("id", "filter")):
            raise BridgeError("invalid chooser answer")
        if not isinstance(payload.get("paths"), list):
            raise BridgeError("chooser.done.paths must be a list")
        for path in payload["paths"]:
            _check_absolute(op, path)
        return

    if op == "settings.preview_sound":
        if payload.get("key") not in {"multimedia.notification_sound_path", "multimedia.startup_sound_path"}:
            raise BridgeError(f"{op}.key must be a sound setting")
        return

    if op == "sddm.action":
        if payload.get("kind") not in {"status", "apply", "restore"}:
            raise BridgeError("sddm.action.kind must be status, apply or restore")
        return

    if op in {"shortcuts.add", "shortcuts.update", "shortcuts.remove"}:
        fields = ("id",) if op == "shortcuts.remove" else (
            "kind", "app_id", "app_name", "command", "mods", "key", "description"
        )
        if op == "shortcuts.update":
            fields = ("id", *fields)
        for field in fields:
            if not isinstance(payload.get(field, ""), str):
                raise BridgeError(f"{op}.{field} must be a string")
        if op != "shortcuts.remove" and payload.get("kind", "app") not in {"app", "file", "command"}:
            raise BridgeError(f"{op}.kind must be app, file or command")
        return

    if op == "shortcuts.describe":
        for field in ("signature", "description"):
            if not isinstance(payload.get(field, ""), str):
                raise BridgeError(f"shortcuts.describe.{field} must be a string")
        if not payload.get("signature"):
            raise BridgeError("shortcuts.describe.signature is required")
        return

    if op in {"monitors.disable", "monitors.enable", "monitors.confirm", "monitors.revert"}:
        field = "name" if op in {"monitors.disable", "monitors.enable"} else "token"
        if not isinstance(payload.get(field), str) or not payload[field].strip():
            raise BridgeError(f"{op}.{field} must be a non-empty string")
        return

    if op == "monitors.set":
        for field in ("name", "mode", "scale"):
            if not isinstance(payload.get(field, ""), str):
                raise BridgeError(f"monitors.set.{field} must be a string")
        if not str(payload.get("name") or "").strip():
            raise BridgeError("monitors.set.name must be a non-empty string")
        return

    if op == "wallpaper.preview":
        mode = payload.get("mode", "random")
        if not isinstance(mode, str):
            raise BridgeError("wallpaper.preview.mode must be a string")
        if "path" in payload and payload["path"] is not None and not isinstance(payload["path"], str):
            raise BridgeError("wallpaper.preview.path must be a string")
        return
