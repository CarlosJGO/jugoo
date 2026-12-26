# Monitor GPU Radeon

## Ruta completa

```text
/sys/class/hwmon/<dispositivo amdgpu>/*_input
        -> shell/servicios/sistema/system.py
        -> GpuStats
        -> shell/controllers/stats.py (lee cada pocos segundos, tooltip)
        -> shell/qt/host/bar.py
        -> shell/qt/qml/bar/StatsBlock.qml
```

## Qué hace cada archivo

- [`system.py`](../../shell/servicios/sistema/system.py): busca el hwmon cuyo `name` es `amdgpu`, elige `edge`, `junction` y `mem`, lee temperaturas en miligrados y obtiene la VRAM desde `/sys/class/drm/card*/device/mem_info_vram_*`.
- [`controllers/stats.py`](../../shell/controllers/stats.py): pide las lecturas y compone el tooltip.
- [`StatsBlock.qml`](../../shell/qt/qml/bar/StatsBlock.qml): dibuja el ventilador, lo gira y le da el color térmico.
- [`shell/config.py`](../../shell/config.py): controla el intervalo de actualización y los umbrales.

## Umbrales actuales

Los valores vivos están en `shell/config.py` y se editan en el apartado Estadísticas. Por defecto:

- `STATS_GPU_COLD_C` / `STATS_GPU_NORMAL_C`: hasta 49 °C `cold`, hasta 72 °C `normal`, desde 73 °C `hot`.
- `STATS_GPU_FAN_START_C`: desde 50 °C se anima el ventilador.
- El hot spot no decide el color ni el giro; se muestra como dato adicional del tooltip.

## Cambiar el tooltip

Edita `gpu_tooltip()` en [`controllers/stats.py`](../../shell/controllers/stats.py). El formato actual es:

```text
<nombre>
Temperatura: <edge> °C
Hot spot: <junction> °C   # solo si existe
```

El tooltip muestra también `vram_used_bytes` y `vram_total_bytes` convertidos a GiB. Para añadir otro dato, primero amplía `GpuStats` y la fuente de lectura.

## Diagnóstico manual

```sh
for device in /sys/class/hwmon/hwmon*; do
    printf '%s: ' "$device"
    cat "$device/name" 2>/dev/null
done

grep -H . /sys/class/hwmon/hwmon*/temp*_label /sys/class/hwmon/hwmon*/temp*_input 2>/dev/null
```

Los valores `*_input` están en miligrados Celsius. Si el driver no expone `amdgpu`, el widget queda en `-- °C` y el tooltip indica `sin datos`.