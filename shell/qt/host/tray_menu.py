"""Tray menus: a libdbusmenu client per icon, drawn by Qt."""
import gi

gi.require_version("Dbusmenu", "0.4")

from gi.repository import Dbusmenu, GLib
from ..bridge.protocol import Message


class QtTrayMenu:
    def __init__(self, bar):
        self.bar = bar
        self.client = None
        self._clients = {}
        self.address = ""
        self.anchor = None
        self.bounds = None
        self.generation = 0
        self._timer = 0
        self._last = None

    def close(self):
        self.generation += 1
        if self._timer:
            GLib.source_remove(self._timer)
            self._timer = 0
        self.client = None
        self.address = ""
        self.bounds = None
        self._last = None
        self.bar.center._server.broadcast(Message(op="bar.menu", payload={"visible": False}))

    def sync(self, items):
        """One client per icon with a menu, created early: its layout arrives by D-Bus."""
        wanted = {item.address: (item.menu_bus, item.menu_path)
                  for item in items if item.menu_bus and item.menu_path}
        self._clients = {address: (key, self._clients[address][1]) if self._clients.get(address, (None,))[0] == key
                         else (key, Dbusmenu.Client.new(*key)) for address, key in wanted.items()}

    def open(self, item, anchor):
        self.close()
        self.sync(self.bar.shell.tray_service.snapshots)
        if item.address not in self._clients:
            self.bar.shell.tray_service.context_menu(item.address, anchor[0], anchor[1] + anchor[3])
            return
        self.address = item.address
        self.client = self._clients[item.address][1]
        self.anchor = anchor
        root = self.client.get_root()
        if root:
            root.send_about_to_show(None, None)
        self._timer = GLib.timeout_add(200, self.publish)
        self.publish()

    @staticmethod
    def serialize(item, depth=0):
        if depth > 8:
            return []
        children = []
        for child in item.get_children()[:300]:
            if child.property_exist("visible") and not child.property_get_bool("visible"):
                continue
            children.append({"id": child.get_id(), "label": child.property_get("label") or "",
                             "separator": child.property_get("type") == "separator",
                             "enabled": not child.property_exist("enabled") or child.property_get_bool("enabled"),
                             "toggle": child.property_get("toggle-type") or "",
                             "checked": child.property_get_int("toggle-state") == 1,
                             "icon": child.property_get("icon-name") or "",
                             "submenu": child.property_get("children-display") == "submenu" or bool(child.get_children()),
                             "children": QtTrayMenu.serialize(child, depth + 1)})
        return children

    def snapshot(self):
        root = self.client.get_root() if self.client else None
        return {"visible": bool(self.client), "address": self.address, "anchor": list(self.anchor or (0,0,1,1)),
                "bar_bottom": self.bar.geometry[1] + self.bar.geometry[3] if self.bar.geometry else 0,
                "generation": self.generation, "items": self.serialize(root) if root else []}

    def publish(self):
        payload = self.snapshot()
        if payload != self._last:
            self._last = payload
            self.bar.center._server.broadcast(Message(op="bar.menu", payload=payload))
        return bool(self.client)

    def event(self, payload):
        if payload.get("generation") != self.generation or self.client is None:
            return {"ok": False}
        kind = payload.get("kind")
        if kind == "menu_close":
            self.close()
        elif kind == "menu_geometry":
            self.bounds = tuple(payload["rect"])
        else:
            root = self.client.get_root()
            item = root.find_id(payload["id"]) if root else None
            if item is None:
                return {"ok": False}
            if kind == "menu_open":
                item.send_about_to_show(None, None)
                self.publish()
            elif not item.property_exist("enabled") or item.property_get_bool("enabled"):
                item.handle_event("clicked", GLib.Variant("i", 0), 0)
                self.close()
        return {"ok": True}

    def dismiss_outside(self):
        if not self.client or not self.bounds:
            return
        from threading import Thread
        from ...window_identity import hyprland_cursor_position
        generation, bounds = self.generation, self.bounds
        def probe():
            point = hyprland_cursor_position()
            if point is None:
                return
            rects = (bounds, tuple(self.anchor))
            if any(x <= point[0] < x+w and y <= point[1] < y+h for x,y,w,h in rects):
                return
            def finish():
                if generation == self.generation:
                    self.close()
                return False
            self.bar.center._dispatch_main(finish)
        Thread(target=probe, name="qt-tray-outside", daemon=True).start()
