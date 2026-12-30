"""Adapt the existing NetworkService to the Qt network panel."""
from dataclasses import asdict

from ..bridge.protocol import Message

from ...models import NetworkSnapshot
from ...servicios.red.network import (ethernet_icon_name, format_link_speed, network_view,
                                      pc_password_ok, wifi_scan_allowed)
from ...servicios.red.network_hotspot import hotspot_status_label


def network_payload(snapshot: NetworkSnapshot) -> dict:
    data = asdict(snapshot)
    ethernet = snapshot.ethernet
    data["ethernet_icon"] = ethernet_icon_name(snapshot) or "network-wired-disconnected-symbolic"
    data["ethernet_speed"] = format_link_speed(ethernet.speed_mbps) if ethernet else ""
    data["connectivity_label"] = snapshot.connectivity.summary_label
    data["scan_allowed"] = wifi_scan_allowed(snapshot)
    data["hotspot"]["status_label"] = hotspot_status_label(snapshot.hotspot)
    return data


class QtNetworkPanel:
    def __init__(self, host, service):
        self.host = host
        self.service = service
        self.geometry = None

    def snapshot(self):
        return dict(network_payload(self.service.snapshot if self.service else NetworkSnapshot.empty()),
                    session=self.host._show_generation, card_geometry=self.geometry,
                    max_height=getattr(self, "max_height", None))

    def changed(self, _snapshot=None):
        if self.host.is_visible and self.host.current_view == "network":
            self.host._server.broadcast(Message(
                op="network.changed", payload=self.snapshot()))

    def place(self, anchor):
        from ...identity import TITLE_QT_NETWORK
        from .panel_geometry import place_control_panel
        placement, self.geometry = place_control_panel(self.host, anchor, TITLE_QT_NETWORK)
        self.max_height = self.geometry["height"]
        snapshot = self.service.snapshot if self.service else NetworkSnapshot.empty()
        return dict(placement, popup_max_height=self.max_height,
                    tab=("ethernet", "wifi", "hotspot").index(network_view(snapshot)))

    def handle(self, payload):
        host, service = self.host, self.service
        if (service is None or not host.is_visible or host.current_view != "network"
                or payload.get("session") != host._show_generation):
            return {"ok": False, "error": "El panel de red ya no está activo"}
        kind = payload.get("kind")
        snapshot = service.snapshot
        if kind == "ethernet":
            if snapshot.ethernet is None:
                return {"ok": False, "error": "No hay interfaz Ethernet"}
            service.toggle_ethernet()
        elif kind == "wireless":
            service.set_wireless_enabled(payload["enabled"])
        elif kind == "scan":
            if not wifi_scan_allowed(snapshot):
                return {"ok": False, "error": "El adaptador Wi-Fi no está listo para buscar"}
            service.request_wifi_scan()
        elif kind == "connect":
            ap = next((ap for ap in snapshot.wifi_access_points if ap.path == payload["path"]), None)
            if ap is None or not wifi_scan_allowed(snapshot):
                return {"ok": False, "error": "La red ya no está disponible. Busca de nuevo."}
            service.connect_wifi(ap.path, payload.get("password", ""))
        elif kind == "disconnect":
            if snapshot.hotspot.active:
                return {"ok": False, "error": "Desactiva primero el punto de acceso"}
            service.disconnect_wifi()
        elif kind == "reveal":
            if snapshot.hotspot.active or snapshot.wifi is None or not snapshot.wifi.connected:
                return {"ok": False, "error": "No hay ninguna red Wi-Fi conectada"}
            if not pc_password_ok(payload["password"]):
                return {"ok": False, "error": "La contraseña del PC no es correcta"}
            password = service.wifi_password()
            if not password:
                return {"ok": False, "error": "No se pudo leer la contraseña de esta red"}
            return {"ok": True, "password": password}
        elif kind == "hotspot":
            service.set_hotspot_enabled(payload["enabled"], ssid=payload.get("ssid", ""),
                password=payload.get("password", ""), band=payload.get("band", "auto"))
        elif kind == "hotspot_apply":
            service.apply_hotspot_config(payload["ssid"], payload.get("password", ""), payload.get("band", "auto"))
        else:
            return {"ok": False, "error": "Acción de red desconocida"}
        return {"ok": True}
