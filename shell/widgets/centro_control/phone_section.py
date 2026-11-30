"""Phone (KDE Connect) section: pairing, find my phone, send files and links."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")

from gi.repository import Gdk, Gtk, Pango

from ...models import PHONE_PAIR_REQUESTED, PhoneDevice, PhoneSnapshot
from ...servicios.movil.kdeconnect import PhoneService, phone_icon_name, phone_status_label
from ...ui import ShellModule

_URL_PREFIXES = ("http://", "https://", "mailto:", "geo:", "tel:")


class ControlCenterPhoneSection(ShellModule):
    """Rebuilt from each PhoneSnapshot; every action goes through PhoneService."""

    def __init__(self, phone_service: PhoneService) -> None:
        super().__init__("control-center-phone-section", spacing=0)
        self._service = phone_service
        self._file_chooser: Gtk.FileChooserNative | None = None

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.get_style_context().add_class("control-center-section")
        self.pack_start(box, True, True, 0)

        heading = Gtk.Label(label="Móvil", xalign=0)
        heading.get_style_context().add_class("control-center-section-title")
        box.pack_start(heading, False, False, 0)

        self._rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.pack_start(self._rows, False, False, 0)

    def refresh(self, snapshot: PhoneSnapshot) -> None:
        for child in self._rows.get_children():
            child.destroy()
        if not snapshot.available:
            self._rows.pack_start(
                self._hint(
                    "KDE Connect no está activo. Instala «kdeconnect» en el PC "
                    "y la app KDE Connect en tu teléfono.",
                ),
                False,
                False,
                0,
            )
        elif not snapshot.devices:
            self._rows.pack_start(
                self._hint(
                    "Abre KDE Connect en tu teléfono, conectado a la misma red Wi-Fi.",
                ),
                False,
                False,
                0,
            )
        else:
            for device in snapshot.devices:
                self._rows.pack_start(self._device_row(device), False, False, 0)
        self._rows.show_all()

    def _device_row(self, device: PhoneDevice) -> Gtk.Widget:
        row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        row.get_style_context().add_class("control-center-subsection")
        row.get_style_context().add_class("phone-device-row")
        if device.connected:
            row.get_style_context().add_class("phone-device-connected")

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        icon = Gtk.Image.new_from_icon_name(phone_icon_name(device), Gtk.IconSize.MENU)
        icon.set_pixel_size(16)
        icon.get_style_context().add_class("phone-device-icon")
        header.pack_start(icon, False, False, 0)

        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        name = Gtk.Label(label=device.name, xalign=0)
        name.get_style_context().add_class("control-center-subsection-title")
        name.set_ellipsize(Pango.EllipsizeMode.END)
        texts.pack_start(name, False, False, 0)
        status = Gtk.Label(label=phone_status_label(device), xalign=0)
        status.get_style_context().add_class("control-center-detail-muted")
        texts.pack_start(status, False, False, 0)
        header.pack_start(texts, True, True, 0)
        row.pack_start(header, False, False, 0)

        if device.pair_requested_by_peer:
            if device.verification_key:
                code = Gtk.Label(label=device.verification_key, xalign=0)
                code.get_style_context().add_class("phone-verification-key")
                code.set_selectable(True)
                row.pack_start(code, False, False, 0)
            row.pack_start(
                self._actions(
                    ("Aceptar", lambda: self._service.accept_pairing(device.id)),
                    ("Rechazar", lambda: self._service.reject_pairing(device.id)),
                ),
                False,
                False,
                0,
            )
        elif device.connected:
            row.pack_start(
                self._actions(
                    ("Buscar", lambda: self._service.ring(device.id)),
                    ("Enviar archivo…", lambda: self._choose_files(device.id)),
                    ("Enviar portapapeles", lambda: self._send_clipboard(device.id)),
                ),
                False,
                False,
                0,
            )
            row.pack_start(
                self._actions(("Desemparejar", lambda: self._service.unpair(device.id))),
                False,
                False,
                0,
            )
        elif device.paired:
            row.pack_start(
                self._actions(("Desemparejar", lambda: self._service.unpair(device.id))),
                False,
                False,
                0,
            )
        elif device.reachable and device.pair_state != PHONE_PAIR_REQUESTED:
            row.pack_start(
                self._actions(("Emparejar", lambda: self._service.request_pairing(device.id))),
                False,
                False,
                0,
            )
        return row

    def _actions(self, *buttons: tuple[str, object]) -> Gtk.Widget:
        bar = Gtk.FlowBox()
        bar.set_selection_mode(Gtk.SelectionMode.NONE)
        bar.set_homogeneous(False)
        bar.set_column_spacing(6)
        bar.set_row_spacing(6)
        bar.set_max_children_per_line(4)
        for label, callback in buttons:
            button = Gtk.Button(label=label, relief=Gtk.ReliefStyle.NONE)
            button.get_style_context().add_class("control-center-action")
            button.connect("clicked", lambda _button, cb=callback: cb())
            bar.add(button)
        return bar

    def _hint(self, text: str) -> Gtk.Widget:
        label = Gtk.Label(label=text, xalign=0)
        label.get_style_context().add_class("control-center-detail-muted")
        label.set_line_wrap(True)
        label.set_max_width_chars(44)
        return label

    def _choose_files(self, device_id: str) -> None:
        parent = self.get_toplevel()
        chooser = Gtk.FileChooserNative.new(
            "Enviar al teléfono",
            parent if isinstance(parent, Gtk.Window) else None,
            Gtk.FileChooserAction.OPEN,
            "Enviar",
            "Cancelar",
        )
        chooser.set_select_multiple(True)
        chooser.connect("response", self._on_files_chosen, device_id)
        self._file_chooser = chooser
        chooser.show()

    def _on_files_chosen(
        self,
        chooser: Gtk.FileChooserNative,
        response: int,
        device_id: str,
    ) -> None:
        if response == Gtk.ResponseType.ACCEPT:
            paths = [path for path in chooser.get_filenames() if path]
            self._service.share_files(device_id, paths)
        chooser.destroy()
        self._file_chooser = None

    def _send_clipboard(self, device_id: str) -> None:
        clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)

        def on_text(_clipboard: Gtk.Clipboard, text: str | None) -> None:
            value = (text or "").strip()
            if not value:
                return
            if value.startswith(_URL_PREFIXES) and " " not in value:
                self._service.share_url(device_id, value)
            else:
                self._service.share_text(device_id, value)

        clipboard.request_text(on_text)
