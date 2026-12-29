# Arquitectura

## Diagrama de arranque

```mermaid
flowchart TD
    A[shell/__main__.py] --> B[shell/app.py]
    B --> C[ShellApplication]
    C --> D[Servicios]
    C --> F[QtBarHost y QtCenterHost]
    C --> G[ThemeManager]
    G --> K[themes/space.toml]
    G --> L[shell/style.css]
    G --> M[Hyprland theme export]
    D --> H[EventBus]
    H --> I[Controllers]
    I --> E[Popups GTK, al abrirlos]
    F <--> J[puente: proceso shell.qt, barra y ventanas QML]
```

## Capas

### Entrada y composición

- [`shell/__main__.py`](../../shell/__main__.py) llama a `main`.
- [`shell/app.py`](../../shell/app.py) crea servicios, controllers, CSS y los adaptadores de Qt. No tiene ventana: la barra la dibuja Qt. `--install` registra la identidad XDG sin arrancar la barra.
- [`shell/identity.py`](../../shell/identity.py) define `com.jugoo.Shell` y los títulos de superficie.
- [`shell/qt/qml/BarWindow.qml`](../../shell/qt/qml/BarWindow.qml) coloca los bloques de la barra.

### Servicios

Los servicios leen Linux, D-Bus, PipeWire o Hyprland. No deberían construir widgets. Ejemplos: `SystemStatsService`, `AudioService`, `NetworkService` y `HyprlandService`.

### Widgets

Lo que se ve es QML ([`shell/qt/qml/`](../../shell/qt/qml/)), salvo unos popups que siguen en GTK y se crean al abrirlos (calendario, memoria, multimedia, centro de control, apps ancladas). Esos están agrupados por zona o función en [`shell/widgets/`](../../shell/widgets/).

### Controllers

Los controllers conectan eventos con acciones o popups. La lógica de interacción suele estar en [`shell/controllers/`](../../shell/controllers/), no en el servicio que obtiene el dato.

### Anclas

Un popup sale debajo de su bloque de la barra. QML manda el rectángulo de cada bloque (`layout`) y el host lo guarda en `shell.bar_anchors` (`BarAnchor`, en [`window_identity.py`](../../shell/window_identity.py)). No hay widgets ocultos detrás.

### Memoria de las ventanas Qt

[`shell/qt/runtime/memoria.py`](../../shell/qt/runtime/memoria.py) suelta los gráficos de las ventanas que llevan 30 s cerradas (unos 10 MB y 5 hilos cada una). Reabrir antes es inmediato; después cuesta lo mismo que la primera vez. La de las animaciones no se suelta nunca. Al soltarlas, Qt olvida el dibujo de los `Shape` con `CurveRenderer` y no lo rehace si su geometría no cambia, así que `memoria.py` los marca para que se vuelvan a dibujar al abrir.

### Estado y eventos

[`shell/eventbus.py`](../../shell/eventbus.py) distribuye eventos internos. Cada nombre de evento es una constante que vive junto al servicio que lo produce; los demás la importan de ahí, sin copiarla ni escribir el texto a mano (lo vigila `shell/tests/test_eventos.py`).

Cada suscripción se entrega de una de estas dos formas:

| | Normal (sin `on_main`) | `on_main=False` |
|---|---|---|
| Dónde corre | En el hilo de GTK | En el hilo que llama a `emit` |
| Cuándo | Después, en orden; `emit` no espera | Dentro de `emit`, que espera a que termine |
| Tocar GTK | Sí, directamente | No: hay que pasar por `GLib.idle_add` |
| Trabajo lento | No: congela la interfaz | Tampoco: muchos eventos se emiten desde GTK. Necesita su propio hilo |
| Varias a la vez | Nunca | Posible: hay que proteger el estado |

- En la entrega normal, otro `GLib.idle_add` dentro del callback solo añade una vuelta de retraso.
- `EventBus()` sin argumentos (pruebas y servicios sueltos) entrega siempre en directo. El de la aplicación se crea con `dispatch_on_main=True`.
- No se agrupa nada: diez avisos son diez llamadas.
- Tras `unsubscribe` aún puede llegar una vez lo que ya estaba en cola; solo `close()` lo cancela.

### Tema

[`shell/ui/theme.py`](../../shell/ui/theme.py) valida el TOML activo, compila
los roles semánticos junto con la hoja estructural y conserva el
`Gtk.CssProvider` global. El evento `theme_changed` actualiza componentes
programáticos como el espectro. Un cambio inválido se rechaza sin sustituir el
último tema válido.

GTK3 recibe color, opacidad y radios. El blur se exporta a Hyprland, porque GTK3
no puede desenfocar por sí mismo el fondo del compositor.

## Ciclo de un dato

1. Un servicio descubre una fuente del sistema.
2. El servicio devuelve un dataclass o snapshot.
3. `QtBarHost` (o el adaptador de esa ventana) lo recoge por un evento o un timer y lo manda por el puente, solo si cambia algo visible.
4. QML lo pinta con los colores del tema.

## Punto de entrada real de la barra propia

[`shell/qt/host/bar.py`](../../shell/qt/host/bar.py) reúne lo que muestra la barra y recibe sus clics; [`BarWindow.qml`](../../shell/qt/qml/BarWindow.qml) y `shell/qt/qml/bar/` la dibujan.
