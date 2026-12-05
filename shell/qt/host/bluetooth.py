"""Qt presentation adapter for the existing BlueZ/OBEX service."""
from dataclasses import asdict
from uuid import uuid4

from ...models import BluetoothSnapshot
from ...servicios.bluetooth.bluetooth import bluetooth_icon_name
from ..bridge.protocol import Message
from .panel_geometry import place_control_panel


def bluetooth_payload(snapshot):
    data = asdict(snapshot)
    data["icon"] = bluetooth_icon_name(snapshot)
    if snapshot.transfer:
        data["transfer"].update(active=snapshot.transfer.active, progress=snapshot.transfer.progress)
    return data


class QtBluetoothPanel:
    def __init__(self, host, service):
        self.host, self.service = host, service
        self.geometry = None
        self._signatures = {}
        self._tokens = {}
        self._choosing = False
        self._feedback = ""
        self._closed = False

    def _sync_requests(self):
        snapshot = self.service.snapshot if self.service else BluetoothSnapshot.empty()
        transfer = snapshot.transfer
        signatures = dict(pairing=snapshot.pairing, incoming=snapshot.incoming_file,
            transfer=(transfer.direction, transfer.name, transfer.device_address) if transfer and transfer.active else None)
        for key, signature in signatures.items():
            if signature != self._signatures.get(key):
                self._signatures[key] = signature
                self._tokens[key] = uuid4().hex if signature is not None else ""
        return snapshot

    def snapshot(self):
        snapshot = self._sync_requests()
        return dict(bluetooth_payload(snapshot), session=self.host._show_generation,
            tokens=dict(self._tokens), choosing_file=self._choosing, feedback=self._feedback,
            card_geometry=self.geometry, max_height=getattr(self, "max_height", None))

    def changed(self, _snapshot=None):
        self._sync_requests()  # Track requests even while the panel is hidden.
        if not self._closed and self.host.is_visible and self.host.current_view == "bluetooth":
            self.host._server.broadcast(Message(op="bluetooth.changed", payload=self.snapshot()))

    def place(self, anchor):
        from ...identity import TITLE_QT_BLUETOOTH
        placement, self.geometry = place_control_panel(self.host, anchor, TITLE_QT_BLUETOOTH)
        self.max_height = self.geometry["height"]
        return dict(placement, popup_max_height=self.max_height)

    def close(self):
        self._closed = True

    def _active(self, session):
        return (not self._closed and self.service is not None and self.host.is_visible
                and self.host.current_view == "bluetooth" and session == self.host._show_generation)

    def handle(self, payload):
        if not self._active(payload.get("session")):
            return {"ok": False, "error": "El panel de Bluetooth ya no está activo"}
        snapshot = self._sync_requests()
        kind = payload.get("kind")
        self._feedback = ""
        service = self.service
        if not snapshot.available or (kind != "power" and not snapshot.powered):
            return {"ok": False, "error": "El adaptador Bluetooth no está disponible o está apagado"}
        if kind in {"connect", "disconnect", "pair", "remove", "send"}:
            address = payload["address"].upper()
            device = next((d for d in snapshot.devices if d.address.upper() == address), None)
            if device is None:
                return {"ok": False, "error": "El dispositivo ya no está disponible"}
            if kind == "send":
                if not device.paired or not snapshot.obex_available:
                    return {"ok": False, "error": "Empareja el dispositivo y comprueba que OBEX esté disponible"}
                return self._choose_and_send(address, payload["session"])
            getattr(service, {"connect": "connect_device", "disconnect": "disconnect_device",
                "pair": "pair_device", "remove": "remove_device"}[kind])(device.address)
        elif kind == "power":
            service.set_powered(payload["enabled"])
        elif kind == "discovery":
            (service.start_discovery if payload["enabled"] else service.stop_discovery)()
        elif kind == "receiving":
            service.set_receiving(payload["enabled"])
        elif kind in {"accept_pairing", "reject_pairing", "accept_incoming", "reject_incoming", "cancel_transfer"}:
            key = "pairing" if kind.endswith("pairing") else "transfer" if kind == "cancel_transfer" else "incoming"
            if not self._tokens.get(key) or payload.get("token") != self._tokens[key]:
                return {"ok": False, "error": "La solicitud ya no está pendiente"}
            kwargs = {}
            if key == "pairing":
                challenge = snapshot.pairing
                if challenge is None or challenge.kind not in {"confirmation", "pin", "passkey"}:
                    return {"ok": False, "error": "Este aviso no requiere confirmación"}
                if kind == "accept_pairing" and challenge.kind in {"pin", "passkey"}:
                    field = challenge.kind
                    if field not in payload:
                        return {"ok": False, "error": "Introduce el PIN / código solicitado"}
                    kwargs[field] = payload[field]
            self._tokens[key] = ""  # A repeated click cannot answer the next request.
            getattr(service, {"accept_incoming": "accept_incoming_file", "reject_incoming": "reject_incoming_file"}.get(kind, kind))(**kwargs)
            self.changed()
        else:
            return {"ok": False, "error": "Acción Bluetooth desconocida"}
        return {"ok": True}

    def _choose_and_send(self, address, session):
        if self._choosing:
            return {"ok": False, "error": "Ya hay un selector de archivos abierto"}
        self._choosing = True
        self.changed()

        def choose():
            from ...ui.image_files import choose_file_path
            host = self.host
            if not self._active(session):
                self._choosing = False
                return False
            host._outside_dismiss_epoch += 1
            host._native_dialog_open = True
            try:
                path = choose_file_path(None, title="Enviar por Bluetooth")
                current = self.service.snapshot
                device = next((d for d in current.devices if d.address.upper() == address), None)
                if path is not None and self._active(session):
                    if current.available and current.powered and current.obex_available and device and device.paired:
                        self.service.send_file(device.address, str(path))
                    else:
                        self._feedback = "El dispositivo o el servicio de archivos ya no está disponible"
            except Exception:
                self._feedback = "No se pudo abrir el selector de archivos"
            finally:
                host._native_dialog_open = False
                host._outside_dismiss_epoch += 1
                self._choosing = False
                self.changed()
            return False

        # Reply to IPC first; the chooser's nested GTK loop may stay open minutes.
        self.host._dispatch_main(choose)
        return {"ok": True, "choosing": True}
