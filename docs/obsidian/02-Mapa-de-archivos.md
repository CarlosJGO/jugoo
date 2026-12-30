# Mapa de archivos

## Archivos raíz

| Ruta | Responsabilidad |
| --- | --- |
| [`shell/`](../../shell/) | Jugoo: proceso GTK (servicios y popups) y proceso Qt (barra y ventanas). |
| [`themes/`](../../themes/) | Temas TOML semánticos; `space.toml` es el predeterminado. |

## Shell

| Ruta | Buscar aquí cuando... |
| --- | --- |
| [`shell/app.py`](../../shell/app.py) | Necesitas montar, quitar u ordenar módulos, servicios o controllers. |
| [`shell/config.py`](../../shell/config.py) | Necesitas cambiar tamaños, intervalos, offsets o límites editables. |
| [`shell/style.css`](../../shell/style.css) | Necesitas selectores, layout CSS o estados visuales estructurales. No contiene la paleta. |
| [`shell/ui/theme.py`](../../shell/ui/theme.py) | Necesitas carga, validación, recarga o exportación de temas. |
| [`shell/qt/qml/BarWindow.qml`](../../shell/qt/qml/BarWindow.qml) | Necesitas cambiar las zonas de la barra. |
| [`shell/qt/qml/bar/`](../../shell/qt/qml/bar/) | Necesitas modificar un módulo visible de la barra. |
| [`shell/qt/host/bar.py`](../../shell/qt/host/bar.py) | Necesitas cambiar qué datos recibe la barra o qué hace un clic. |
| [`shell/qt/runtime/memoria.py`](../../shell/qt/runtime/memoria.py) | Necesitas cambiar cuándo sueltan memoria las ventanas cerradas. |
| [`shell/window_identity.py`](../../shell/window_identity.py) | Necesitas títulos, clases, identidad o reglas de ventanas GTK. |
| [`shell/identity.py`](../../shell/identity.py) | Necesitas el application ID, nombres de superficies o el logo. |
| [`shell/desktop_install.py`](../../shell/desktop_install.py) | Necesitas instalar el `.desktop`, el comando `jugoo` o el icono XDG. |
| [`shell/assets/`](../../shell/assets/) | Necesitas colocar el logo oficial cuando exista. |
| [`shell/popup_handle.py`](../../shell/popup_handle.py) | Necesitas fade, referencias lazy o cierre por puntero fuera. |
| [`shell/ui/`](../../shell/ui/) | Necesitas primitivas visuales y tokens compartidos. |
| [`shell/ui/escenas/`](../../shell/ui/escenas/) | Necesitas el fondo animado de un tema, o añadir otro. |
| [`shell/ui/theme_model.py`](../../shell/ui/theme_model.py) | Necesitas qué lleva un tema y qué se deduce. |
| [`shell/assets/icons/`](../../shell/assets/icons/) | Necesitas los iconos propios de la barra y los paneles. |
| [`shell/qt/host/popups.py`](../../shell/qt/host/popups.py) | Necesitas los popups del calendario, la memoria y las apps ancladas. |
| [`shell/widgets/centro_control/`](../../shell/widgets/centro_control/) | Necesitas modificar el centro de control y sus secciones. |
| [`shell/widgets/espacios_trabajo/`](../../shell/widgets/espacios_trabajo/) | Necesitas paneles o popups de workspaces. |
| [`shell/widgets/multimedia/`](../../shell/widgets/multimedia/) | Necesitas popup, formato o espectro multimedia. |
| [`shell/widgets/notificaciones/`](../../shell/widgets/notificaciones/) | Necesitas historial, popup, toast o icono de notificaciones. |
| [`shell/servicios/`](../../shell/servicios/) | Necesitas cambiar de dónde se obtiene un dato o cómo se ejecuta una acción. |
| [`shell/controllers/`](../../shell/controllers/) | Necesitas cambiar qué ocurre al hacer click, hover, scroll o cerrar una vista. |
| [`shell/tests/`](../../shell/tests/) | Necesitas ver contratos existentes o añadir una verificación. |

## Atajo por síntoma

- “No aparece el dato”: servicio y fuente del sistema.
- “El dato es incorrecto”: parser o selección de sensor en servicio.
- “El dato está bien pero se ve mal”: `themes/space.toml`, widget y `shell/style.css`.
- “El popup se abre o cierra mal”: controller, widget popup y `popup_handle.py`.
- “El módulo no aparece”: `shell/qt/host/bar.py` y `shell/qt/qml/BarWindow.qml`.
