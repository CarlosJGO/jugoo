# Cómo hacer cambios

## Flujo recomendado

1. Define si el cambio es de fuente de datos, widget, controller, configuración o CSS.
2. Busca el símbolo exacto con `rg` antes de editar.
3. Cambia una sola responsabilidad por vez.
4. Ejecuta una prueba estrecha o compilación de Python.
5. Lanza el shell manualmente y prueba el comportamiento real.
6. Revisa el diff y anota decisiones importantes aquí si cambian la arquitectura.

## Ejemplo: añadir un dato al tooltip Radeon

1. Edita `GpuStats` en [`system.py`](../../shell/servicios/sistema/system.py).
2. Lee el nuevo sensor en `_read_gpu()`.
3. Añade una línea en `gpu_tooltip()` de [`controllers/stats.py`](../../shell/controllers/stats.py).
4. Comprueba el caso sensor ausente: todos los campos deben tolerar `None`.
5. Ejecuta las pruebas del servicio y una comprobación de sintaxis.

## Qué no hacer

- No leas `/sys` directamente desde el widget.
- No pongas comandos de sistema dentro del CSS.
- No confundas tooltip con `Gtk.Window`.
- No uses el hot spot para cambiar el estado del ventilador sin cambiar explícitamente el contrato térmico.
- No pongas colores literales en `shell/style.css` o widgets: usa un rol de tema.

## Cambiar el tema

1. Edita [`themes/space.toml`](../../themes/space.toml).
2. Los colores usan `#RRGGBB`. Lo que quites del archivo se deduce.
3. Guarda el archivo. Jugoo aplica el cambio automáticamente si es válido.
4. Si hace falta, fuerza la operación con `jugoo --reload-theme`.

Para añadir otro tema, copia [`themes/_plantilla.toml`](../../themes/_plantilla.toml)
como `themes/nombre.toml`. Bastan tres colores (`background`, `primary` y
`accent`); el resto se deduce en
[`theme_model.py`](../../shell/ui/theme_model.py). Sale solo en Configuración >
Apariencia > Tema, y si tiene un error su tarjeta dice cuál.

Para añadir otro fondo animado, crea `shell/ui/escenas/nombre.py` con una clase
`Escena` (hereda de [`base.py`](../../shell/ui/escenas/base.py)) y ponlo en el
tema: `[effects] background = "nombre"`. Hay que reiniciar Jugoo para cargarlo.
Lee los colores del tema, así cualquier paleta puede usar cualquier fondo.

La exportación Hyprland es automática. No edites
`~/.config/hypr/config/jugoo_theme_generated.lua`: se sobrescribe en cada
recarga. Los binds, autostart y window rules no forman parte del tema.

## Arranque manual

El entry point Python está en [`shell/__main__.py`](../../shell/__main__.py). El módulo se puede invocar desde la raíz del proyecto con:

```sh
python3 -m shell
```

La sesión debe tener GTK 3, PyGObject, Cairo, GTK Layer Shell y los servicios del escritorio disponibles.

## Identidad de aplicación

El application ID oficial es `com.jugoo.Shell`. Ese valor es también el Wayland `app_id` / Hyprland `class`. Los títulos (`Jugoo Launcher`, `Jugoo Pinned Overflow`, …) identifican la superficie, no la aplicación.

Desarrollo: sigue funcionando `python3 -m shell` desde el checkout.

Para registrar Jugoo en XDG (launcher `jugoo`, `.desktop` e icono si existe):

```sh
python3 -m shell --install
```

Es idempotente. Para quitar esa integración, sin borrar pins ni historial:

```sh
python3 -m shell --uninstall
```

El logo oficial todavía no está. Cuando exista, colócalo en [`shell/assets/`](../../shell/assets/) como `jugoo.svg`, `jugoo.png`, `com.jugoo.Shell.svg` o `logo.svg` y vuelve a ejecutar `--install`. Los archivos con `placeholder` en el nombre se ignoran.

Tras un arranque, comprueba que Hyprland ya no muestra `class: __main__.py`:

```sh
hyprctl clients
```
