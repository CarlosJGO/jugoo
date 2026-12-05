# Jugoo

> [!abstract] Identidad
>
> **Jugoo**, mi desktop shell personal para **Hyprland**, construida sobre CachyOS.
>
> Empezó como una modificación de Waybar y terminó convirtiéndose en una interfaz propia para mi escritorio: ventanas, workspaces, música, estadísticas, notificaciones y otros componentes del entorno.
>
> **Jugoo = JGO + Universe + Orbit.**
>
**JGO** representa a quien lo construye.
**Universe**, el entorno que estoy creando.
**Orbit**, las trayectorias que cambian cuando distintas cosas se encuentran.

> *“Do you believe in gravity?”*

Quizás algunas cosas simplemente tienen una forma de encontrarse.

**Jugoo = JGO + Universe + Orbit.**

>
> En pocas palabras: **mi propio universo, en mi propia órbita.**

---

## Tema visual

Jugoo utiliza un tema semántico centralizado en [`themes/space.toml`](themes/space.toml).

Desde ahí se controlan colores, opacidad, blur, radios y animaciones de la shell.

Con Jugoo abierta, guarda el TOML para recargar el tema automáticamente o ejecuta:

```sh
jugoo --reload-theme
```

El tema también genera:

```text
~/.config/hypr/config/jugoo_theme_generated.lua
```

para mantener la identidad visual entre Jugoo y Hyprland.

---

## Instalación

Jugoo está diseñada para vivir dentro de la configuración XDG del usuario.

Clona el repositorio en:

```text
~/.config/jugoo
```

Por ejemplo:

```sh
mkdir -p ~/.config
cd ~/.config
git clone <url-del-repo> jugoo
cd jugoo
```

### Requisitos

* Arch / CachyOS
* Hyprland
* Python 3
* GTK3 / layer-shell
* BlueZ (`bluez` / `bluez-utils` / `bluez-obex`) para Bluetooth — Jugoo usa BlueZ mediante D-Bus; BlueZ y obexd deben estar instalados y ejecutándose en el sistema para control y transferencia de archivos

Los paquetes necesarios están especificados en [`system-requirements.txt`](system-requirements.txt).

El punto de acceso usa NetworkManager en modo compartido: su instancia de
`dnsmasq` entrega IP y DNS, y `nftables` configura NAT. No actives
`dnsmasq.service` por separado. Si UFW está activo, el instalador permite
DHCP (UDP 67), DNS (UDP/TCP 53) solo por Wi-Fi y reenvío hacia la interfaz
con salida a Internet. Conserva el cortafuegos activo y sus demás reglas.

Para reparar esas reglas en una instalación existente (ajusta las interfaces):

```sh
sudo python3 packaging/network/jugoo-hotspot-firewall --interface wlan0 --upstream enp42s0
```

El panel del hotspot muestra las estaciones asociadas mediante `iw` y su IPv4
cuando aparece en la tabla ARP; si aún no se observa la IP, lo indica.

### Configuración inicial

Desde la raíz del proyecto:

```sh
python3 acomodador.py
```

El instalador configura la identidad XDG, instala los paquetes necesarios, prepara la integración con Hyprland y exporta el tema.

Opciones:

```sh
python3 acomodador.py --dry-run
python3 acomodador.py --skip-packages
python3 acomodador.py --with-optional
```

Después:

```sh
hyprctl reload
```

---

## Uso

Iniciar Jugoo:

```sh
jugoo
```

Ejecutarla directamente desde el repositorio:

```sh
python3 -m shell
```

Ver las acciones disponibles para Hyprland:

```sh
jugoo action list
```

Recargar el tema:

```sh
jugoo --reload-theme
```

---

## Datos

|                 |                                 |
| --------------- | ------------------------------- |
| **Nombre**      | Jugoo                           |
| **Tipo**        | Desktop Shell                   |
| **Entorno**     | Hyprland                        |
| **Origen**      | Waybar → proyecto independiente |
| **Significado** | JGO + Universe + Orbit          |
| **Tema**        | Space                           |


### Recomendaciones y estadísticas de Steam

Abre el panel con MainMod+ALT+S y elige **Para ti**. Allí aparecen sugerencias explicadas, tu top de jugados y unas pocas curiosidades. **Otras ideas** cambia las sugerencias y **Actualizar** relee los datos locales. Los cálculos se consumen desde el proyecto SteamAnalytics enlazado; Jugoo mantiene su catálogo de instalados habitual.


### Notas / post-it

Abre el tablero con **MainMod+Alt+A** o `jugoo action notes`. Pulsa **+** para crear una nota; haz clic en una tarjeta para editarla. El campo **Grupo** permite escribir un grupo nuevo (por ejemplo, Rutina) y el selector del tablero muestra solo ese grupo. Los cambios se guardan automáticamente en `notas/` dentro de Jugoo.

En **Personalizar** puedes cambiar papel, tinta, líneas y pin mediante color hexadecimal o selector, además de fuente, tamaño, interlineado, inclinación, esquinas y visibilidad del rayado/pin. Escape vuelve al tablero y una segunda pulsación lo cierra. **Borrar** activa el modo papelera: cada clic elimina esa nota y su archivo; Escape sale de ese modo.

El campo Grupo despliega los grupos existentes y filtra mientras escribes. Las notas de un grupo se presentan juntas y más pequeñas en el mismo lienzo; cambiar un color actualiza ese color en las demás notas del grupo. Las nuevas notas heredan la paleta del grupo y reciben una inclinación aleatoria entre −20° y +20°.

Para mantener una nota a la vista, **arrastra su tarjeta fuera del panel y suéltala**. El tablero se cierra y aparece una ventana de nota rápida; la original sigue en el panel. Puedes moverla desde la cabecera, cambiar su tamaño desde la esquina inferior derecha y editar su texto. **×** cierra solo la ventana flotante. El tablero aprovecha primero el ancho de la pantalla y usa scroll cuando necesita más espacio.

**MainMod+T** abre directamente una nota rápida vacía, lista para escribir (sustituye el anterior atajo del editor). Si la cierras sin título ni texto, se descarta; los espacios solos tampoco la guardan. Si escribes contenido, se guarda automáticamente y aparece en el tablero. Si borras todo y cierras, también se descarta esa nota rápida.
