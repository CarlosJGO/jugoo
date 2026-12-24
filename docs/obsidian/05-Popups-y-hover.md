# Popups y hover

## No todos los tooltips son popups

- Tooltip GTK: texto nativo asignado con `set_tooltip_text`, como el de la Radeon.
- Popup GTK: una clase `Gtk.Window` separada, normalmente en `shell/widgets/**`.
- Controller: decide cuándo abrir o cerrar el popup.
- `PopupHandle`: crea ventanas bajo demanda y limpia la referencia cuando reciben `destroy`.

## Utilidades comunes

[`shell/popup_handle.py`](../../shell/popup_handle.py) contiene:

- `present_popup()` y `hide_popup()` para fades de opacidad.
- `PopupHandle` para creación lazy.
- `PopupOutsideDismiss` cierra con click en la barra o con `gapplication action com.jugoo.Shell dismiss-popups-outside` (Hyprland bind al *press*, non-consuming). No cierra por foco ni al sacar el puntero.
- `pointer_inside_widget()` para comprobar la posición real del puntero.

## Puertas (pickers centrados)

Search (menú/launcher), Clipboard y Emoji comparten [`PickerOverlay`](../../shell/widgets/pickers/overlay.py). La tarjeta hace un POP corto con escala y opacidad, con un pequeño rebote al abrir. El layout permanece fijo durante la animación; no se redimensiona ni se desplaza el contenido por frame.

La lógica vive en [`shell/ui/door.py`](../../shell/ui/door.py) (`BubblePop`).

Hyprland no debe animar estas layers (`layers` → `slide` las hace “caer” desde arriba). En `~/.config/hypr/config/windowrules.lua` hay `layer_rule` `jugoo-puertas-no-anim`.

## Salida desde la barra

Los popups anclados a un bloque de la barra son ventanas normales. Jugoo publica su sitio (centrado en el bloque si cabe, y por debajo de la barra) y Hyprland las coloca y anima la entrada y la salida (`jugoo_popup_place.lua`, `popin`). Las puertas centradas no entran aquí. Las notificaciones agrupadas salen en una carta aparte, detrás del popup, que nunca se mueve ni cambia de tamaño. Detalle en [10-Ventana-de-grupo-tipo-mazo](10-Ventana-de-grupo-tipo-mazo.md).

- **Hover**: el popup y la carta forman una sola región, comprobada con la posición del cursor que da Hyprland. Los huecos entre tarjetas no la cortan; salir de ella devuelve la carta tras un margen corto.
- **Foco**: la carta recibe el puntero (rueda incluida) pero no el foco de teclado (`no_follow_mouse`), así que el borde del popup no cambia al cruzar.
- **Movimiento**: lo hace Hyprland con `windowsMove`; Jugoo envía una sola orden por salida o vuelta.

## Cronómetro y temporizador: una ventana que no se cierra sola

Clic derecho en la hora la abre y la cierra (el izquierdo sigue siendo el calendario). No es un panel: como las notas flotantes, no pasa por `show`/`hide` del centro Qt, así que un clic fuera no la toca. Se cierra con ✕, Esc u otro clic derecho, y sigue contando cerrada. Su regla de Hyprland (`SHELL-QT-CRONO`) la fija en todos los workspaces.

- [`shell/qt/runtime/crono.py`](../../shell/qt/runtime/crono.py): la cuenta, con `CLOCK_BOOTTIME`.
- [`shell/qt/qml/CronoWindow.qml`](../../shell/qt/qml/CronoWindow.qml) y [`crono/TimeWheel.qml`](../../shell/qt/qml/crono/TimeWheel.qml): el aro, las ruletas y el balanceo.
- [`shell/servicios/audio/chasquido.py`](../../shell/servicios/audio/chasquido.py): el chasquido y la alarma, por un solo canal de libpulse. No usar `pw-play` por segundo: cada proceso despierta al servicio de audio.
- [`shell/qt/host/crono.py`](../../shell/qt/host/crono.py): dónde se abre y el aviso al terminar.

## Entrada de la barra

Al aparecer (inicio de sesión o reinicio) la barra cae vacía y sus bloques llegan uno a uno. El orden y el estilo de cada bloque están en la lista `pieces` de [`BarWindow.qml`](../../shell/qt/qml/BarWindow.qml); los estilos (`hit`, `fromRight`, `fade`, `flip`, `drop`, `rise`, `fromLeft`, `stretch`, `roll`, `stamp`), en [`bar/Arrival.qml`](../../shell/qt/qml/bar/Arrival.qml). Un `Loader` la carga solo mientras dura. Con las animaciones apagadas, o detrás de una ventana a pantalla completa, la barra sale entera.

## Dónde localizar cada popup

| Popup | Widget | Controller o dueño |
| --- | --- | --- |
| Centro de control | [`shell/widgets/centro_control/popup.py`](../../shell/widgets/centro_control/popup.py) | `control_center.py` |
| Multimedia | [`shell/widgets/multimedia/media_popup.py`](../../shell/widgets/multimedia/media_popup.py) | `media.py` |

El popup multimedia es un reproductor vertical (portada, transporte, loop, volumen).

- **Reproductor**: siempre Rustica (sin fallback a otras fuentes). Si no corre, la barra/popup muestran estado vacío y play lo lanza.
- **Ventana**: fuentes no musicales (nunca Rustica) + tarjeta con play/pausa; el cava sigue esa fuente.
- El bloque de la barra siempre abre el popup (también sin fuentes MPRIS).
| Audio por workspace | [`shell/widgets/espacios_trabajo/workspace_audio_popup.py`](../../shell/widgets/espacios_trabajo/workspace_audio_popup.py) | `workspace_interaction.py` |
| Panel de workspace | [`shell/widgets/espacios_trabajo/workspace_panel.py`](../../shell/widgets/espacios_trabajo/workspace_panel.py) | `workspace_interaction.py` |
| Notificaciones | [`shell/widgets/notificaciones/notification_popup.py`](../../shell/widgets/notificaciones/notification_popup.py) | `notifications.py` |
| OSD de volumen | [`shell/widgets/audio/volume_osd.py`](../../shell/widgets/audio/volume_osd.py) | `volume_osd.py` |
| Menú de energía | [`shell/widgets/barra/power.py`](../../shell/widgets/barra/power.py) | `PowerWidget` |

Cuando el comportamiento de cierre sea extraño, sigue primero el controller y después `PopupOutsideDismiss`; no empieces por CSS.