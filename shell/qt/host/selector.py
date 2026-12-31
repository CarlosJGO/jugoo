"""The file chooser of the whole system: what an app asks xdg-desktop-portal, FilePicker.qml answers.

The files in packaging/portal send those requests here; shell/autorreparar.py installs them.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gi.repository import Gio, GLib

from ..bridge.protocol import Message

BUS_NAME = "org.freedesktop.impl.portal.desktop.jugoo"
OBJECT_PATH = "/org/freedesktop/portal/desktop"
_ARGS = """<arg type="o" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/>
<arg type="s" direction="in"/><arg type="a{sv}" direction="in"/><arg type="u" direction="out"/><arg type="a{sv}" direction="out"/>"""
_XML = f"""<node>
<interface name="org.freedesktop.impl.portal.FileChooser">
<method name="OpenFile">{_ARGS}</method><method name="SaveFile">{_ARGS}</method><method name="SaveFiles">{_ARGS}</method>
</interface>
<interface name="org.freedesktop.impl.portal.Request"><method name="Close"/></interface>
</node>"""


@dataclass(eq=False)
class _Request:
    payload: dict[str, Any]     # what FilePicker.qml shows
    options: dict[str, Any]
    invocation: Any
    registration: int           # its org.freedesktop.impl.portal.Request
    writes: bool


def _text(value) -> str:
    """The portal sends paths as bytes ending in zero."""
    return bytes(value).rstrip(b"\0").decode("utf-8", "ignore")


def _payload(ident: int, method: str, title: str, options: dict[str, Any]) -> dict[str, Any]:
    folder, name = _text(options.get("current_folder", b"")), options.get("current_name", "")
    if current := _text(options.get("current_file", b"")):
        folder, name = os.path.split(current)
    filters = _filters(options)
    return {
        "id": ident,
        "mode": "folder" if method == "SaveFiles" or options.get("directory") else "save" if method == "SaveFile" else "open",
        "title": title,
        "accept": options.get("accept_label", "").replace("_", ""),    # the underscore marks its shortcut
        "multiple": bool(options.get("multiple")) and not options.get("directory"),
        "folder": folder,
        "name": name,
        "filters": filters,
        "filter": filters.index(options["current_filter"]) if options.get("current_filter") in filters else 0,
    }


def _filters(options: dict[str, Any]) -> list:
    """Name and patterns of each kind of file the app accepts."""
    return options.get("filters") or ([options["current_filter"]] if "current_filter" in options else [])


def _free_paths(folder: str, names: list[str]) -> list[str]:
    """Where to leave several files at once without replacing any."""
    taken: list[str] = []
    for name in names:
        name = os.path.basename(name) or "archivo"
        stem, suffix = os.path.splitext(name)
        path, number = os.path.join(folder, name), 1
        while path in taken or os.path.lexists(path):
            path, number = os.path.join(folder, f"{stem} ({number}){suffix}"), number + 1
        taken.append(path)
    return taken


class QtSelector:
    def __init__(self, host):
        self._host = host
        self._asked: list[_Request] = []    # the first one is on screen; the others wait
        self._last_id = 0
        self._chooser, self._request = Gio.DBusNodeInfo.new_for_xml(_XML).interfaces

    def start(self) -> None:
        Gio.bus_own_name(Gio.BusType.SESSION, BUS_NAME, Gio.BusNameOwnerFlags.NONE, self._on_bus, None, None)

    def _on_bus(self, bus, _name) -> None:
        bus.register_object(OBJECT_PATH, self._chooser, self._on_ask, None, None)

    def _on_ask(self, bus, _sender, _path, _interface, method, params, invocation) -> None:
        handle, _app, _window, title, options = params.unpack()
        self._last_id += 1
        payload = _payload(self._last_id, method, title, options)
        request = _Request(payload, options, invocation, 0, method == "OpenFile")
        request.registration = bus.register_object(
            handle, self._request, lambda *call: self._on_close(request, call[-1]), None, None)
        self._asked.append(request)
        if len(self._asked) == 1:
            self._host.start_if_needed()    # if the UI is not there, it asks for this on arrival
            self._show()

    def _on_close(self, request: _Request, invocation) -> None:
        """The app no longer wants it."""
        invocation.return_value(None)
        if request in self._asked:
            self._finish(request, [], 0)

    def snapshot(self) -> dict[str, Any]:
        return self._asked[0].payload if self._asked else {}

    def handle(self, payload) -> dict[str, Any]:
        if payload["id"] != self.snapshot().get("id"):
            return {"ok": False}
        self._finish(self._asked[0], payload["paths"], payload["filter"])
        return {"ok": True}

    def _show(self) -> None:
        self._host._server.broadcast(Message(op="chooser.changed", payload=self.snapshot()))

    def _finish(self, request: _Request, paths: list[str], chosen_filter: int) -> None:
        self._asked.remove(request)
        request.invocation.get_connection().unregister_object(request.registration)
        results: dict[str, GLib.Variant] = {}
        if paths:
            if "files" in request.options:
                paths = _free_paths(paths[0], [_text(name) for name in request.options["files"]])
            results["uris"] = GLib.Variant("as", [Path(path).as_uri() for path in paths])
            # shortcut: an app's extra options answer their default, draw them when one needs them
            results["choices"] = GLib.Variant("a(ss)", [
                (ident, default or (values[0][0] if values else "false"))
                for ident, _label, values, default in request.options.get("choices", [])])
            if filters := request.payload["filters"]:
                results["current_filter"] = GLib.Variant("(sa(us))", filters[min(chosen_filter, len(filters) - 1)])
            if request.writes:
                results["writable"] = GLib.Variant("b", True)
        request.invocation.return_value(GLib.Variant("(ua{sv})", (0 if paths else 1, results)))
        self._show()
