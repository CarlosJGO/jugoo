"""Visual module for the active-window state published by HyprlandService."""

from __future__ import annotations

from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Pango", "1.0")

from gi.repository import Gdk, GLib, Gtk, Pango

from ... import config as shell_config
from ...config import (
    ACTIVE_WINDOW_CONTENT_SPACING,
    ACTIVE_WINDOW_ICON_SIZE,
    ACTIVE_WINDOW_VOLUME_FLASH_MS,
    ACTIVE_WINDOW_WIDTH,
    AUDIO_VISUALIZER_BAR_COUNT,
)
from ...eventbus import EventBus
from ...models import ActiveWindow, AudioVisualizerSnapshot, MediaPlayerSnapshot, MediaSnapshot
from ...servicios.audio.audio_visualizer import AUDIO_VISUALIZER_CHANGED
from ...servicios.multimedia.media import (
    MEDIA_CHANGED,
    MEDIA_DISPLAY_MODE_CHANGED,
    MEDIA_DISPLAY_PLAYER,
    MEDIA_DISPLAY_WINDOW,
    MediaService,
    is_strawberry_player,
)
from ...ui.image_files import load_cover_pixbuf
from ..multimedia.audio_spectrum import paint_spectrum, paint_waveform
from ..multimedia.media_format import (
    compact_bar_primary,
    compact_bar_secondary,
    window_bar_primary,
    window_bar_secondary,
)

ACTIVE_WINDOW_CHANGED = "active_window_changed"
MEDIA_BAR_CLICKED = "media_bar_clicked"
_PLAYER_ARTWORK_SIZE = ACTIVE_WINDOW_ICON_SIZE


class ActiveWindowWidget(Gtk.EventBox):
    """Bar cava block with a compact Strawberry player in Reproductor mode."""

    def __init__(
        self,
        event_bus: EventBus,
        media_service: MediaService,
    ) -> None:
        super().__init__()
        self._event_bus = event_bus
        self._media_service = media_service
        self._active_window = ActiveWindow(
            address="",
            app_class="",
            application_name="",
            title="",
            icon="window-new-symbolic",
        )
        self._media_snapshot = media_service.snapshot
        self._visualizer_snapshot = AudioVisualizerSnapshot.hidden(AUDIO_VISUALIZER_BAR_COUNT)
        self._last_volume_percent: int | None = None
        self._volume_flash_source_id = 0
        self._player_artwork_key: str | None = None
        self._player_artwork_size = _PLAYER_ARTWORK_SIZE
        self._player_artwork_rendered_size = 0

        self.get_style_context().add_class("active-window-widget")
        self.set_size_request(ACTIVE_WINDOW_WIDTH, -1)
        self.set_app_paintable(True)
        self.set_above_child(False)
        self.set_visible_window(True)
        self.connect("draw", self._on_draw_spectrum)
        self.connect("size-allocate", self._on_size_allocate)

        # Same cava chrome, two non-overlapping hit targets:
        #   [ open_zone → popup ] [ transport → Strawberry only ]
        body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        body.set_hexpand(True)
        body.get_style_context().add_class("active-window-body")

        self._open_zone = Gtk.EventBox()
        self._open_zone.get_style_context().add_class("active-window-open-zone")
        self._open_zone.set_hexpand(True)
        self._open_zone.set_above_child(False)
        self._open_zone.set_tooltip_text(
            "Clic izquierdo: modo Ventana · Clic derecho: modo Reproductor"
        )
        self._open_zone.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self._open_zone.connect("button-press-event", self._on_open_zone_press)

        meta = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        meta.set_hexpand(True)
        meta.get_style_context().add_class("active-window-meta")

        header = Gtk.Box(spacing=ACTIVE_WINDOW_CONTENT_SPACING)
        header.get_style_context().add_class("active-window-header")
        header.set_hexpand(True)

        self._icon = Gtk.Image()
        self._icon.get_style_context().add_class("active-window-icon")
        self._primary = Gtk.Label()
        self._primary.get_style_context().add_class("active-window-application")
        self._configure_stable_label(self._primary)

        # Ventana-only playback glyph (hidden while transport is present).
        self._status = Gtk.Label()
        self._status.get_style_context().add_class("active-window-status")
        self._status.set_no_show_all(True)
        self._status.hide()
        self._status.set_xalign(1.0)
        self._status.set_halign(Gtk.Align.END)
        self._status.set_ellipsize(Pango.EllipsizeMode.NONE)
        self._status.set_single_line_mode(True)

        header.pack_start(self._icon, False, False, 0)
        header.pack_start(self._primary, True, True, 0)
        header.pack_end(self._status, False, False, 0)

        self._secondary = Gtk.Label()
        self._configure_stable_label(self._secondary)
        self._secondary.get_style_context().add_class("active-window-title")

        meta.pack_start(header, False, False, 0)
        meta.pack_start(self._secondary, False, False, 0)
        self._open_zone.add(meta)

        # Always packed inside the bar block; always visible; always Strawberry APIs.
        self._transport = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self._transport.get_style_context().add_class("active-window-transport")
        self._transport.set_valign(Gtk.Align.CENTER)
        self._transport.set_halign(Gtk.Align.END)

        self._prev_button = self._make_transport_button("⏮", "Anterior (Reproductor)")
        self._play_button = self._make_transport_button("▶", "Reproducir / pausar (Reproductor)")
        self._next_button = self._make_transport_button("⏭", "Siguiente (Reproductor)")
        self._prev_button.connect("clicked", self._on_previous_clicked)
        self._play_button.connect("clicked", self._on_play_pause_clicked)
        self._next_button.connect("clicked", self._on_next_clicked)
        self._transport.pack_start(self._prev_button, False, False, 0)
        self._transport.pack_start(self._play_button, False, False, 0)
        self._transport.pack_start(self._next_button, False, False, 0)

        body.pack_start(self._open_zone, True, True, 0)
        body.pack_end(self._transport, False, False, 0)

        # Keep Ventana's tree untouched. Reproductor gets its own compact
        # overlay so artwork and metadata do not add a row to the bar.
        self._player_body = self._build_player_body()
        self._body_stack = Gtk.Stack()
        self._body_stack.set_transition_type(Gtk.StackTransitionType.NONE)
        self._body_stack.add_named(body, MEDIA_DISPLAY_WINDOW)
        self._body_stack.add_named(self._player_body, MEDIA_DISPLAY_PLAYER)

        # Volume % sits in the cava panel's bottom-right corner (not in the transport row).
        self._volume_label = Gtk.Label(label="")
        self._volume_label.get_style_context().add_class("active-window-volume")
        self._volume_label.set_halign(Gtk.Align.END)
        self._volume_label.set_valign(Gtk.Align.END)
        self._volume_label.set_single_line_mode(True)
        self._volume_label.set_ellipsize(Pango.EllipsizeMode.NONE)
        self._volume_label.set_tooltip_text("Volumen de Strawberry")
        self._volume_label.set_no_show_all(True)
        self._volume_label.hide()

        overlay = Gtk.Overlay()
        overlay.add(self._body_stack)
        overlay.add_overlay(self._volume_label)
        self.add(overlay)

        self._event_bus.subscribe(ACTIVE_WINDOW_CHANGED, self._on_active_window_changed)
        self._event_bus.subscribe(MEDIA_CHANGED, self._on_media_changed)
        self._event_bus.subscribe(MEDIA_DISPLAY_MODE_CHANGED, self._on_display_mode_changed)
        self._event_bus.subscribe(AUDIO_VISUALIZER_CHANGED, self._on_visualizer_changed)
        self.connect("destroy", self._on_destroy)
        GLib.idle_add(self._render)

    def get_anchor_widget(self) -> Gtk.Widget:
        return self

    def _build_player_body(self) -> Gtk.Overlay:
        """Artwork and metadata over the CAVA painted by the parent widget."""
        content = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=ACTIVE_WINDOW_CONTENT_SPACING,
        )
        content.get_style_context().add_class("active-window-player-body")
        content.set_hexpand(True)

        self._player_artwork = Gtk.Image()
        self._player_artwork.get_style_context().add_class("active-window-player-artwork")
        self._player_artwork.set_size_request(
            _PLAYER_ARTWORK_SIZE,
            _PLAYER_ARTWORK_SIZE,
        )
        self._player_artwork.set_halign(Gtk.Align.CENTER)
        self._player_artwork.set_valign(Gtk.Align.CENTER)
        self._player_art_slot = Gtk.Overlay()
        self._player_art_slot.set_size_request(_PLAYER_ARTWORK_SIZE, _PLAYER_ARTWORK_SIZE)
        self._player_spinner = Gtk.Spinner()
        self._player_spinner.get_style_context().add_class("track-change-spinner")
        self._player_spinner.set_halign(Gtk.Align.CENTER)
        self._player_spinner.set_valign(Gtk.Align.CENTER)
        self._player_spinner.set_size_request(22, 22)
        self._player_spinner.set_no_show_all(True)
        self._player_art_slot.add(self._player_artwork)
        self._player_art_slot.add_overlay(self._player_spinner)

        metadata = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        metadata.get_style_context().add_class("active-window-player-meta")
        metadata.set_hexpand(True)
        metadata.set_valign(Gtk.Align.CENTER)
        self._player_primary = Gtk.Label()
        self._player_primary.get_style_context().add_class("active-window-application")
        self._configure_stable_label(self._player_primary)
        self._player_artist = Gtk.Label()
        self._player_artist.get_style_context().add_class("active-window-title")
        self._configure_stable_label(self._player_artist)
        metadata.pack_start(self._player_primary, False, False, 0)
        metadata.pack_start(self._player_artist, False, False, 0)

        content.pack_start(self._player_art_slot, False, False, 0)
        content.pack_start(metadata, True, True, 0)

        overlay = Gtk.Overlay()
        overlay.add(content)
        # This is intentionally an overlay, not a three-column layout: the
        # pointer targets take no space and never change the bar's geometry.
        hit_zone = Gtk.EventBox()
        hit_zone.get_style_context().add_class("active-window-player-hit-zone")
        hit_zone.set_visible_window(False)
        hit_zone.set_above_child(True)
        hit_zone.set_hexpand(True)
        hit_zone.set_vexpand(True)
        hit_zone.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        hit_zone.connect("button-press-event", self._on_player_hit_press)
        overlay.add_overlay(hit_zone)
        return overlay

    def _make_transport_button(self, label: str, tooltip: str) -> Gtk.Button:
        """Text glyphs match the old status style so controls blend into the cava chrome."""
        button = Gtk.Button(label=label, relief=Gtk.ReliefStyle.NONE)
        button.get_style_context().add_class("active-window-transport-btn")
        button.set_tooltip_text(tooltip)
        button.set_can_focus(False)
        button.set_focus_on_click(False)
        return button

    def _on_previous_clicked(self, _button: Gtk.Button) -> None:
        self._media_service.previous_track_player()

    def _on_play_pause_clicked(self, _button: Gtk.Button) -> None:
        self._media_service.play_pause_player()

    def _on_next_clicked(self, _button: Gtk.Button) -> None:
        self._media_service.next_track_player()

    @staticmethod
    def _configure_stable_label(label: Gtk.Label) -> None:
        label.set_xalign(0.0)
        label.set_halign(Gtk.Align.FILL)
        label.set_hexpand(True)
        label.set_ellipsize(Pango.EllipsizeMode.END)
        label.set_single_line_mode(True)
        label.set_max_width_chars(0)

    def _on_active_window_changed(self, active_window: ActiveWindow) -> None:
        GLib.idle_add(self._store_active_window, active_window)

    def _store_active_window(self, active_window: ActiveWindow) -> bool:
        self._active_window = active_window
        self._render()
        return False

    def _on_media_changed(self, snapshot: MediaSnapshot) -> None:
        self._store_media_snapshot(snapshot)

    def _store_media_snapshot(self, snapshot: MediaSnapshot) -> bool:
        self._media_snapshot = snapshot
        self._render()
        return False

    def _on_display_mode_changed(self, _mode: str) -> None:
        GLib.idle_add(self._render)

    def _showing_media(self) -> bool:
        if self._media_service.display_mode == MEDIA_DISPLAY_PLAYER:
            active = self._media_snapshot.active
            return active is not None and is_strawberry_player(active)
        return self._media_snapshot.has_media and self._media_snapshot.active is not None

    def _on_visualizer_changed(self, snapshot: AudioVisualizerSnapshot) -> None:
        GLib.idle_add(self._store_visualizer_snapshot, snapshot)

    def _store_visualizer_snapshot(self, snapshot: AudioVisualizerSnapshot) -> bool:
        self._visualizer_snapshot = snapshot
        self.queue_draw()
        return False

    def _sync_play_glyph(self) -> None:
        """Play glyph follows Strawberry status when present; otherwise idle ▶."""
        active = self._media_snapshot.active
        playing = (
            active is not None
            and is_strawberry_player(active)
            and active.status == "playing"
        )
        self._play_button.set_label("⏸" if playing else "▶")
        self._play_button.set_tooltip_text(
            "Pausar (Reproductor)" if playing else "Reproducir (Reproductor)"
        )

    def _strawberry_player(self) -> MediaPlayerSnapshot | None:
        for player in self._media_snapshot.players:
            if is_strawberry_player(player):
                return player
        return None

    def _sync_volume_badge(self) -> None:
        """Show Strawberry volume % beside transport; punch it when the value moves."""
        player = self._strawberry_player()
        style = self._volume_label.get_style_context()
        if player is None:
            self._last_volume_percent = None
            self._cancel_volume_flash()
            style.remove_class("active-window-volume-flash")
            style.remove_class("active-window-volume-empty")
            style.remove_class("active-window-volume-full")
            self._volume_label.set_no_show_all(True)
            self._volume_label.hide()
            return

        percent = int(round(max(0.0, min(1.0, float(player.volume))) * 100))
        self._volume_label.set_text(f"{percent}%")
        self._volume_label.set_tooltip_text(f"Volumen de Strawberry: {percent}%")
        self._volume_label.set_no_show_all(False)
        self._volume_label.show()

        style.remove_class("active-window-volume-empty")
        style.remove_class("active-window-volume-full")
        if percent <= 0:
            style.add_class("active-window-volume-empty")
        elif percent >= 100:
            style.add_class("active-window-volume-full")

        previous = self._last_volume_percent
        self._last_volume_percent = percent
        if previous is not None and previous != percent:
            self._punch_volume_badge()

    def _punch_volume_badge(self) -> None:
        style = self._volume_label.get_style_context()
        style.add_class("active-window-volume-flash")
        self._cancel_volume_flash()
        self._volume_flash_source_id = GLib.timeout_add(
            ACTIVE_WINDOW_VOLUME_FLASH_MS,
            self._clear_volume_flash,
        )

    def _clear_volume_flash(self) -> bool:
        self._volume_flash_source_id = 0
        self._volume_label.get_style_context().remove_class(
            "active-window-volume-flash"
        )
        return False

    def _cancel_volume_flash(self) -> None:
        if self._volume_flash_source_id:
            GLib.source_remove(self._volume_flash_source_id)
            self._volume_flash_source_id = 0

    def _render(self) -> bool:
        style = self.get_style_context()
        self._status.hide()

        if self._media_service.display_mode == MEDIA_DISPLAY_PLAYER:
            style.add_class("active-window-player-mode")
            self._body_stack.set_visible_child_name(MEDIA_DISPLAY_PLAYER)
            self._sync_transport_visibility()
            active = self._media_snapshot.active
            if active is not None and is_strawberry_player(active):
                style.add_class("active-window-media")
                self._render_player_media(active)
            else:
                style.add_class("active-window-media")
                self._render_player_idle()
        else:
            style.remove_class("active-window-player-mode")
            self._body_stack.set_visible_child_name(MEDIA_DISPLAY_WINDOW)
            self._sync_transport_visibility()
            if self._showing_media():
                style.add_class("active-window-media")
                self._render_media(self._media_snapshot.active)  # type: ignore[arg-type]
            else:
                style.remove_class("active-window-media")
                self._render_window(self._active_window)

        self._sync_play_glyph()
        self._sync_volume_badge()
        self.queue_draw()
        self.show_all()
        self._body_stack.set_visible_child_name(self._media_service.display_mode)
        self._sync_transport_visibility()
        self._status.hide()
        # Volume badge may stay hidden when Strawberry is offline.
        if self._strawberry_player() is None:
            self._volume_label.hide()
        return False

    def _sync_transport_visibility(self) -> None:
        """Ventana retains play/pause only; Reproductor owns its overlay zones."""
        if self._media_service.display_mode == MEDIA_DISPLAY_PLAYER:
            self._transport.hide()
            return
        self._transport.show_all()
        # These buttons target Strawberry and are inactive in Ventana. Keep the
        # functional center control without allocating visual controls for them.
        self._prev_button.hide()
        self._next_button.hide()

    def _on_draw_spectrum(self, widget: Gtk.EventBox, cr) -> bool:
        allocation = widget.get_allocation()
        width = max(1, allocation.width)
        height = max(1, allocation.height)
        style = widget.get_style_context()
        Gtk.render_background(style, cr, 0, 0, width, height)
        Gtk.render_frame(style, cr, 0, 0, width, height)

        snapshot = self._visualizer_snapshot
        if not (self._showing_media() and snapshot.visible and any(snapshot.bars)):
            return False
        visual_style = str(getattr(shell_config, "AUDIO_VISUALIZER_STYLE", "cava")).lower()
        if visual_style == "waveform":
            if self._media_service.display_mode == MEDIA_DISPLAY_PLAYER:
                spectrum_x = self._player_spectrum_origin(widget)
                cr.save()
                cr.translate(spectrum_x, 0)
                paint_waveform(
                    cr,
                    width=max(1, width - spectrum_x),
                    height=height,
                    bars=snapshot.bars,
                    colors=snapshot.colors,
                )
                cr.restore()
            else:
                paint_waveform(
                    cr,
                    width=width,
                    height=height,
                    bars=snapshot.bars,
                    colors=snapshot.colors,
                )
            return False

        if self._media_service.display_mode == MEDIA_DISPLAY_PLAYER:
            # The artwork obscures the left edge. Start CAVA at its right edge
            # so every painted bar remains visible behind the player metadata.
            spectrum_x = self._player_spectrum_origin(widget)
            cr.save()
            cr.translate(spectrum_x, 0)
            paint_spectrum(
                cr,
                width=max(1, width - spectrum_x),
                height=height,
                bars=snapshot.bars,
                colors=snapshot.colors,
                peaks=snapshot.peaks,
            )
            cr.restore()
        else:
            # Ventana keeps its original full-bleed CAVA behavior.
            paint_spectrum(
                cr,
                width=width,
                height=height,
                bars=snapshot.bars,
                colors=snapshot.colors,
                peaks=snapshot.peaks,
            )
        return False

    def _render_media(self, player) -> None:
        icon_name = (
            "media-playback-pause-symbolic"
            if player.status == "paused"
            else "audio-x-generic-symbolic"
        )
        self._icon.set_from_icon_name(icon_name, Gtk.IconSize.MENU)
        self._icon.set_pixel_size(ACTIVE_WINDOW_ICON_SIZE)
        self._primary.set_text(compact_bar_primary(player))
        self._status.set_text("")
        secondary = compact_bar_secondary(player)
        self._secondary.set_text(secondary)
        self._secondary.set_no_show_all(not bool(secondary.strip()))

    def _render_player_media(self, player: MediaPlayerSnapshot) -> None:
        """Render the dedicated, compact in-bar Strawberry player."""
        self._set_player_transport_busy(self._media_service.transport_busy)
        if not self._media_service.transport_busy:
            self._set_player_artwork(player.artwork_path)
        self._player_primary.set_text(player.title or player.identity or "Strawberry")
        artist = player.artist or player.identity
        self._player_artist.set_text(artist)
        self._player_artist.set_no_show_all(not bool(artist.strip()))

    def _set_player_transport_busy(self, busy: bool) -> None:
        if busy:
            self._player_artwork.hide()
            self._player_spinner.show()
            self._player_spinner.start()
            return
        self._player_spinner.stop()
        self._player_spinner.hide()
        self._player_artwork.show()

    def _set_player_artwork(self, artwork_path: str) -> None:
        """Fill the player block height with cached MPRIS artwork."""
        key = artwork_path.strip()
        size = self._player_artwork_size
        if (
            key == self._player_artwork_key
            and size == self._player_artwork_rendered_size
        ):
            return
        self._player_artwork_key = key
        self._player_artwork_rendered_size = size
        self._player_artwork.set_size_request(size, size)
        pixbuf = load_cover_pixbuf(Path(key), size) if key else None
        if pixbuf is not None:
            self._player_artwork.set_from_pixbuf(pixbuf)
            return
        self._player_artwork.set_from_icon_name(
            "audio-x-generic-symbolic",
            Gtk.IconSize.MENU,
        )
        self._player_artwork.set_pixel_size(max(16, size - 8))

    def _render_player_idle(self) -> None:
        self._set_player_transport_busy(False)
        self._set_player_artwork("")
        self._player_primary.set_text("Strawberry")
        self._player_artist.set_text("Sin reproducción")
        self._player_artist.set_no_show_all(False)

    def _render_window(self, active_window: ActiveWindow) -> None:
        if active_window.icon.startswith("/"):
            from gi.repository import GdkPixbuf
            try:
                self._icon.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(
                    active_window.icon, ACTIVE_WINDOW_ICON_SIZE, ACTIVE_WINDOW_ICON_SIZE, True))
            except GLib.Error:
                self._icon.set_from_icon_name("applications-games-symbolic", Gtk.IconSize.MENU)
        else:
            self._icon.set_from_icon_name(active_window.icon, Gtk.IconSize.MENU)
        self._icon.set_pixel_size(ACTIVE_WINDOW_ICON_SIZE)
        self._primary.set_text(window_bar_primary(active_window))
        self._status.set_text("")
        self._secondary.set_text(window_bar_secondary(active_window))
        self._secondary.set_no_show_all(False)

    def _on_size_allocate(self, _widget: Gtk.Widget, allocation: Gdk.Rectangle) -> None:
        """Scale cover art to the already allocated player height, never beyond it."""
        size = max(1, int(allocation.height))
        if size == self._player_artwork_size:
            return
        self._player_artwork_size = size
        if self._media_service.display_mode == MEDIA_DISPLAY_PLAYER:
            active = self._media_snapshot.active
            artwork_path = (
                active.artwork_path
                if active is not None and is_strawberry_player(active)
                else ""
            )
            self._set_player_artwork(artwork_path)

    def _player_spectrum_origin(self, widget: Gtk.Widget) -> int:
        """Return the CAVA start just beyond the allocated artwork slot."""
        # Matches the player-mode cover's compensation for the normal 6px
        # leading CAVA padding when coordinate translation is unavailable.
        fallback = (
            self._player_artwork_size
            + ACTIVE_WINDOW_CONTENT_SPACING
            + 6
        )
        try:
            translated = self._player_art_slot.translate_coordinates(widget, 0, 0)
            artwork_width = max(
                _PLAYER_ARTWORK_SIZE,
                self._player_art_slot.get_allocated_width(),
            )
            if len(translated) == 3:
                success, x, _y = translated
                if success:
                    return max(
                        0,
                        int(x)
                        + artwork_width
                        + ACTIVE_WINDOW_CONTENT_SPACING,
                    )
            elif len(translated) == 2:
                x, _y = translated
                return max(
                    0,
                    int(x)
                    + artwork_width
                    + ACTIVE_WINDOW_CONTENT_SPACING,
                )
        except (TypeError, ValueError):
            pass
        return fallback

    def _on_player_hit_press(
        self,
        widget: Gtk.EventBox,
        event: Gdk.EventButton,
    ) -> bool:
        """Three equal, invisible player controls across the existing block."""
        if event.button != Gdk.BUTTON_PRIMARY:
            return True
        width = max(1, widget.get_allocated_width())
        if event.x < width / 3:
            self._media_service.previous_track_player()
        elif event.x < (2 * width) / 3:
            self._media_service.play_pause_player()
        else:
            self._media_service.next_track_player()
        return True

    def _on_open_zone_press(self, _widget: Gtk.EventBox, event: Gdk.EventButton) -> bool:
        """Left → Ventana popup; right → Reproductor popup. Transport stays separate."""
        if event.button == Gdk.BUTTON_PRIMARY:
            self._event_bus.emit(MEDIA_BAR_CLICKED, MEDIA_DISPLAY_WINDOW)
            return True
        if event.button == Gdk.BUTTON_SECONDARY:
            self._event_bus.emit(MEDIA_BAR_CLICKED, MEDIA_DISPLAY_PLAYER)
            return True
        return False

    def _on_destroy(self, *_args) -> None:
        self._cancel_volume_flash()
        self._event_bus.unsubscribe(ACTIVE_WINDOW_CHANGED, self._on_active_window_changed)
        self._event_bus.unsubscribe(MEDIA_CHANGED, self._on_media_changed)
        self._event_bus.unsubscribe(MEDIA_DISPLAY_MODE_CHANGED, self._on_display_mode_changed)
        self._event_bus.unsubscribe(AUDIO_VISUALIZER_CHANGED, self._on_visualizer_changed)
