# Servicios y fuentes de datos

| Servicio | Archivo | Fuente o integración |
| --- | --- | --- |
| Sistema | [`shell/servicios/sistema/system.py`](../../shell/servicios/sistema/system.py) | `/proc`, `/sys/class/hwmon`, `pci.ids` |
| Hyprland | [`shell/servicios/escritorio/hyprland.py`](../../shell/servicios/escritorio/hyprland.py) | IPC y comandos de Hyprland |
| Audio | [`shell/servicios/audio/audio.py`](../../shell/servicios/audio/audio.py) | PipeWire/WirePlumber mediante comandos o eventos |
| Visualizador | [`shell/servicios/audio/audio_visualizer.py`](../../shell/servicios/audio/audio_visualizer.py) | `pw-cat` y PCM |
| Red | [`shell/servicios/red/network.py`](../../shell/servicios/red/network.py) | NetworkManager |
| Bluetooth | [`shell/servicios/bluetooth/bluetooth.py`](../../shell/servicios/bluetooth/bluetooth.py) | BlueZ / `bluetoothd` vía D-Bus; archivos con OBEX (`obexd`) |
| Multimedia | [`shell/servicios/multimedia/media.py`](../../shell/servicios/multimedia/media.py) | MPRIS por D-Bus |
| Arte multimedia | [`shell/servicios/multimedia/media_artwork.py`](../../shell/servicios/multimedia/media_artwork.py) | URI/cache de carátulas |
| Notificaciones | [`shell/servicios/notificaciones/notifications.py`](../../shell/servicios/notificaciones/notifications.py) | `org.freedesktop.Notifications` |
| Energía | [`shell/servicios/energia/power.py`](../../shell/servicios/energia/power.py) | comandos de sesión |
| Bandeja | [`shell/servicios/bandeja/tray.py`](../../shell/servicios/bandeja/tray.py) | D-Bus StatusNotifierItem |
| Clima | [`shell/servicios/clima/servicio.py`](../../shell/servicios/clima/servicio.py) | MET Norway (pronóstico), Nominatim (nombres de lugar), GeoClue 2 (ciudad automática) |

## Conexión Wi-Fi

- `connect_wifi` reutiliza el perfil guardado de esa red (`Update` +
  `ActivateConnection`) o crea uno (`AddAndActivateConnection`).
- Los ajustes se pasan como diccionarios de `GLib.Variant`. `GetSettings` se lee
  con `_settings_from_reply`, nunca con `unpack()`: pierde los tipos y `Update`
  los exige.
- El resultado sale de las señales `StateChanged` de la conexión activa y del
  dispositivo. El estado «failed» dura menos de medio segundo, así que leerlo en
  un refresco no es fiable. Los motivos están en `_WIFI_FAILURE_REASONS`.
- Si falla, se borra el perfil creado por ese intento (no los que ya existían) y
  el panel vuelve a pedir la contraseña.
- Si había otra red conectada, se vuelve a ella (`_return_to_wifi`), salvo que ya
  haya otra conexión en marcha. Nunca se vuelve al punto de acceso, ni se deshace
  que el usuario desconecte o apague el Wi-Fi a mitad.
- «Ver contraseña»: Jugoo no guarda ninguna copia. `pc_password_ok` comprueba la
  clave de sesión con `unix_chkpwd` (PAM) y solo entonces `wifi_password` pide a
  NetworkManager la que ya tiene (`GetSecrets`). Es un candado del panel:
  cualquier programa del usuario puede pedírsela a NetworkManager sin clave.
- `network_view` dice qué conexión está en uso (punto de acceso, cable o Wi-Fi):
  de ahí salen el icono de la barra y la pestaña con que se abre el panel.
- `test_wifi_connect.py` lo prueba con un NetworkManager falso en un bus D-Bus
  privado, sin tocar la conexión del equipo.

## Clima

- La ciudad elegida en Configuración › Barra › Clima manda. Sin ciudad y con
  «Ubicación automática», GeoClue da la ciudad (precisión de ciudad). En
  Hyprland no hay agente de GeoClue: hace falta
  `/etc/geoclue/conf.d/90-jugoo.conf` con `[com.jugoo.Shell] system=true`
  (ver el README).
- MET Norway se consulta cada 30 minutos como mucho (o cuando diga su
  `Expires`), con `If-Modified-Since` y coordenadas de 2 decimales. Es gratis
  también para uso comercial y exige un User-Agent con contacto
  (`shell/servicios/clima/http.py`).
- Nominatim solo se consulta al pulsar Buscar (su política prohíbe
  autocompletar) y para nombrar la ubicación automática.
- Caché: `~/.cache/waybar-shell/clima.json`. Sin red se muestra el último dato
  con su hora; pasadas 3 h el botón se atenúa.
- Sin hilos ni procesos residentes: un temporizador de GLib cada minuto y un
  hilo corto cuando toca consultar.

## Regla para añadir una métrica

1. Añade el campo al dataclass del servicio.
2. Añade su descubrimiento/lectura en el mismo servicio.
3. Devuélvelo en el snapshot principal.
4. Pinta el dato en el widget.
5. Añade o reutiliza una clase CSS.
6. Agrega una prueba con fuente falsa o mock.