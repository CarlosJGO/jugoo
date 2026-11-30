"""Phone touchpad section: on/off switch, pairing QR and access revocation."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")

from gi.repository import Gtk

from ...models import RemoteControlSnapshot
from ...servicios.movil.remoto.servidor import RemoteControlService
from ...ui import ShellModule
from .network_section import wifi_qr_matrix

_QR_SIZE_PX = 200


def remote_status_label(snapshot: RemoteControlSnapshot) -> str:
    if snapshot.error:
        return snapshot.error
    if not snapshot.enabled:
        return "Apagado. Actívalo para usar el teléfono como touchpad y teclado."
    if not snapshot.running:
        return "Iniciando…"
    if snapshot.clients == 1:
        return "1 dispositivo conectado"
    if snapshot.clients > 1:
        return f"{snapshot.clients} dispositivos conectados"
    return "Listo. Escanea el código QR con la cámara del teléfono."


class ControlCenterRemoteSection(ShellModule):
    """Widgets are updated in place so the QR reveal state survives refreshes."""

    def __init__(self, remote_service: RemoteControlService) -> None:
        super().__init__("control-center-remote-section", spacing=0)
        self._service = remote_service
        self._syncing = False
        self._qr_matrix: list[list[bool]] | None = None
        self._qr_url = ""

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.get_style_context().add_class("control-center-section")
        self.pack_start(box, True, True, 0)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        heading = Gtk.Label(label="Control remoto", xalign=0)
        heading.get_style_context().add_class("control-center-section-title")
        header.pack_start(heading, True, True, 0)
        self._switch = Gtk.Switch()
        self._switch.set_valign(Gtk.Align.CENTER)
        self._switch.connect("notify::active", self._on_switch)
        header.pack_end(self._switch, False, False, 0)
        box.pack_start(header, False, False, 0)

        self._status = Gtk.Label(xalign=0)
        self._status.get_style_context().add_class("control-center-detail-muted")
        self._status.set_line_wrap(True)
        self._status.set_max_width_chars(44)
        box.pack_start(self._status, False, False, 0)

        self._details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self._details.get_style_context().add_class("control-center-subsection")
        self._details.get_style_context().add_class("remote-control-details")
        box.pack_start(self._details, False, False, 0)

        self._qr = Gtk.DrawingArea()
        self._qr.set_size_request(_QR_SIZE_PX, _QR_SIZE_PX)
        self._qr.set_halign(Gtk.Align.CENTER)
        self._qr.connect("draw", self._on_draw_qr)
        self._qr.set_no_show_all(True)
        self._details.pack_start(self._qr, False, False, 0)

        self._url = Gtk.Label(xalign=0)
        self._url.get_style_context().add_class("remote-control-url")
        self._url.set_selectable(True)
        self._url.set_line_wrap(True)
        self._url.set_max_width_chars(44)
        self._url.set_no_show_all(True)
        self._details.pack_start(self._url, False, False, 0)

        self._hint = Gtk.Label(
            label=(
                "Para instalar la app (PWA) el teléfono debe confiar en Jugoo: "
                "abre el enlace del certificado CA, instálalo como «certificado de CA» "
                "y vuelve a abrir el QR. Solo hace falta una vez."
            ),
            xalign=0,
        )
        self._hint.get_style_context().add_class("control-center-detail-muted")
        self._hint.set_line_wrap(True)
        self._hint.set_max_width_chars(44)
        self._hint.set_no_show_all(True)
        self._details.pack_start(self._hint, False, False, 0)

        self._ca_url = Gtk.Label(xalign=0)
        self._ca_url.get_style_context().add_class("remote-control-url")
        self._ca_url.set_selectable(True)
        self._ca_url.set_line_wrap(True)
        self._ca_url.set_max_width_chars(44)
        self._ca_url.set_no_show_all(True)
        self._details.pack_start(self._ca_url, False, False, 0)

        self._fingerprint = Gtk.Label(xalign=0)
        self._fingerprint.get_style_context().add_class("control-center-detail-muted")
        self._fingerprint.set_selectable(True)
        self._details.pack_start(self._fingerprint, False, False, 0)

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._reveal = Gtk.ToggleButton(label="Mostrar código QR", relief=Gtk.ReliefStyle.NONE)
        self._reveal.get_style_context().add_class("control-center-action")
        self._reveal.connect("toggled", lambda *_args: self._sync_reveal())
        actions.pack_start(self._reveal, False, False, 0)
        revoke = Gtk.Button(label="Revocar acceso", relief=Gtk.ReliefStyle.NONE)
        revoke.get_style_context().add_class("control-center-action")
        revoke.set_tooltip_text("Genera un código nuevo y desconecta los teléfonos emparejados")
        revoke.connect("clicked", lambda *_args: self._revoke())
        actions.pack_start(revoke, False, False, 0)
        self._details.pack_start(actions, False, False, 0)
        actions.show_all()
        self._fingerprint.show()
        self._details.set_no_show_all(True)

    def refresh(self, snapshot: RemoteControlSnapshot) -> None:
        self._syncing = True
        try:
            self._switch.set_active(snapshot.enabled)
        finally:
            self._syncing = False
        self._status.set_text(remote_status_label(snapshot))
        if snapshot.url != self._qr_url:
            self._qr_url = snapshot.url
            self._qr_matrix = wifi_qr_matrix(snapshot.url) if snapshot.url else None
            self._qr.queue_draw()
        self._url.set_text(snapshot.url)
        self._ca_url.set_text(
            f"Certificado CA (instalar en el teléfono):\n{snapshot.ca_url}"
            if snapshot.ca_url
            else ""
        )
        self._fingerprint.set_text(
            f"Huella de la CA: {snapshot.fingerprint}…" if snapshot.fingerprint else ""
        )
        self._details.set_visible(snapshot.running)
        self._sync_reveal()

    def _sync_reveal(self) -> None:
        shown = self._reveal.get_active() and bool(self._qr_url)
        self._reveal.set_label("Ocultar código QR" if shown else "Mostrar código QR")
        self._qr.set_visible(shown and self._qr_matrix is not None)
        self._url.set_visible(shown)
        self._hint.set_visible(shown)
        self._ca_url.set_visible(shown)

    def _on_switch(self, switch: Gtk.Switch, _pspec) -> None:
        if self._syncing:
            return
        self._service.set_enabled(switch.get_active())

    def _revoke(self) -> None:
        self._service.revoke()
        self._reveal.set_active(True)

    def _on_draw_qr(self, area: Gtk.DrawingArea, cr) -> bool:
        matrix = self._qr_matrix
        if not matrix:
            return False
        size = min(area.get_allocated_width(), area.get_allocated_height())
        cell = size / len(matrix)
        offset_x = (area.get_allocated_width() - size) / 2
        offset_y = (area.get_allocated_height() - size) / 2
        cr.set_source_rgb(1, 1, 1)
        cr.rectangle(offset_x, offset_y, size, size)
        cr.fill()
        cr.set_source_rgb(0, 0, 0)
        for row_index, row in enumerate(matrix):
            for col_index, dark in enumerate(row):
                if dark:
                    cr.rectangle(
                        offset_x + col_index * cell,
                        offset_y + row_index * cell,
                        cell + 0.5,
                        cell + 0.5,
                    )
        cr.fill()
        return False
