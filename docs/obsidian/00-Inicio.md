# Waybar Shell: mapa de trabajo

Esta carpeta es un vault pequeño para entender y modificar el proyecto sin depender de memoria externa. Las notas usan enlaces de Obsidian (`[[...]]`) y enlaces Markdown a archivos reales.

#esto es para reinstalar el logo
python3 -m shell --install


## Ruta recomendada

1. [[01-Arquitectura]] para entender el arranque y las capas.
2. [[02-Mapa-de-archivos]] para localizar cada responsabilidad.
3. [[03-Monitor-GPU-Radeon]] para el caso del ventilador y su tooltip.
4. [[04-Configuracion-editable]] para saber qué valores cambiar primero.
5. [[05-Popups-y-hover]] para ventanas flotantes y cierres por puntero.
6. [[06-Servicios-y-fuentes-de-datos]] para saber de dónde sale cada dato.
7. [[07-Como-hacer-cambios]] para trabajar con una secuencia segura.
8. [[08-Pruebas-y-verificacion]] para comprobar cambios manuales.

## Resumen del estado

- Jugoo son dos procesos: `shell` (servicios, lógica y algunos popups GTK 3) y `shell.qt` (la barra y las ventanas, en QML).
- El shell propio arranca desde `shell/__main__.py` y monta servicios y controllers desde `shell/app.py`.
- La identidad Linux oficial es `com.jugoo.Shell`. En desarrollo: `python3 -m shell`. Integración de escritorio: `python3 -m shell --install`.
- El icono de la Radeon está en `shell/qt/qml/bar/StatsBlock.qml` y su tooltip en `shell/controllers/stats.py`.
- Las lecturas Radeon vienen de `/sys/class/hwmon` a través de `shell/servicios/sistema/system.py`.

## Pregunta concreta: ¿dónde está el popup de la Radeon?

No es un popup: es el ventilador de `StatsBlock.qml`. El texto que se muestra al dejar el cursor encima se compone en `gpu_tooltip()`:

[`shell/controllers/stats.py`](../../shell/controllers/stats.py)

La lectura se resuelve aquí:

[`shell/servicios/sistema/system.py`](../../shell/servicios/sistema/system.py#L172-L218)

Para cambiar el texto del tooltip, edita `gpu_tooltip()`. Para añadir otro dato, primero añádelo a `GpuStats`, luego léelo en `_read_gpu()` y finalmente inclúyelo en `gpu_tooltip()`.

## Regla mental

**Servicio = obtiene datos. QML (o popup GTK) = presenta datos. Config = ajusta constantes. CSS = apariencia. Controller = coordina interacción.**
