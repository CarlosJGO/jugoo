# Configuración editable

## Configuración oficial

[`shell/config.py`](../../shell/config.py) contiene la configuración editable del shell GTK. La implementación clásica de Waybar fue retirada para mantener una única barra.

## Valores útiles del shell

| Constante | Efecto |
| --- | --- |
| `SYSTEM_STATS_UPDATE_INTERVAL` | Frecuencia de lectura de CPU, RAM y GPU. |
| `STATS_GPU_FAN_VISIBLE` | Si el abanico sale junto a CPU y RAM. De fábrica, solo con gráfica dedicada (`has_dedicated_gpu()`, una vez por arranque). Editable en Estadísticas. |
| `STATS_GPU_FAN_START_C` | Temperatura desde la que el icono gira. Editable en Estadísticas. |
| `STATS_CPU_COLD_C` / `STATS_CPU_NORMAL_C` / `STATS_CPU_WARM_C` | Escalones de color de la barra de CPU. |
| `STATS_GPU_COLD_C` / `STATS_GPU_NORMAL_C` | Escalones de color del abanico de la GPU. |
| `CONTROL_CENTER_POPUP_WIDTH` | Ancho del centro de control. |
| `MEDIA_POPUP_WIDTH` | Ancho del popup multimedia. |
| `NOTIFICATION_POPUP_WIDTH` | Ancho del popup de notificaciones. |

## CSS

La apariencia se define en [`themes/space.toml`](../../themes/space.toml).
`[colors]` contiene roles semánticos; `[effects]`, `[shape]` y `[animation]`
controlan opacidad/blur, radios y fades.

[`shell/style.css`](../../shell/style.css) solo contiene selectores y estructura.
No agregues colores literales allí ni en widgets. El tema se elige en
Configuración > Apariencia > Tema; para crear otro, mira
[Cambiar el tema](07-Como-hacer-cambios.md#cambiar-el-tema).

El archivo activo se vigila y recarga al guardarlo. También se puede forzar:

```sh
jugoo --reload-theme
```

Una recarga válida regenera
`~/.config/hypr/config/jugoo_theme_generated.lua` y ejecuta `hyprctl reload`.
La línea que aplica ese archivo debe permanecer al final de
`~/.config/hypr/hyprland.lua`.


## Fuentes externas

El código lee fuentes del sistema, no guarda esos valores en un archivo del proyecto: `/proc/stat`, `/proc/meminfo`, `/sys/class/hwmon` y `/usr/share/hwdata/pci.ids` o `/usr/share/misc/pci.ids`.
