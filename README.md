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

* Arch / CachyOS, o Debian / Ubuntu
* Hyprland (configuración Lua, versión reciente)

El inventario completo de dependencias —obligatorias y opcionales, con el
nombre del paquete en Arch y en Debian y para qué sirve cada una— está en
[`system-requirements.txt`](system-requirements.txt).

### Instalar dependencias

Desde la raíz del proyecto, en una terminal (pedirá la contraseña de sudo):

```sh
./instalar.sh
./instalar.sh --dry-run   # solo mostrar qué haría
```

Hace tres preguntas: instalar las **obligatorias**, instalar las **opcionales**
(todas o grupo a grupo: Bluetooth, punto de acceso, música, modo nocturno, uwsm,
programas de los atajos) y ejecutar la **integración con Hyprland**
(`acomodador.py`). Si se lanza sin terminal, se reabre en una.

Con las obligatorias se instala también
[AidyCExplorer](https://github.com/aidycsolutions-ctrl/aidycexplorer), el
explorador de archivos, en `~/.local`.

El grupo de música compila [Rustica](https://github.com/CarlosJGO/Rustica), el
reproductor integrado. Tarda varios minutos y solo la primera vez.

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

`acomodador.py` configura la identidad XDG, prepara la integración con Hyprland y exporta el tema (en Arch también puede instalar los paquetes; `instalar.sh` ya lo llama con `--skip-packages`).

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


### Energía y batería

El botón de energía de la barra (o la propia batería) abre el panel con el porcentaje, el tiempo que queda, la salud de la batería y el perfil: **Ahorro**, **Equilibrado** o **Rendimiento**. En equipos de mesa la salud es la de la fuente si el hardware la informa; si no, ∞.

El primer cambio de perfil puede pedir la contraseña para instalar un ayudante en `/usr/lib/jugoo`; después ya no. Los avisos de batería al 20 % y al 10 % no existen en equipos sin batería.

- **Modo juego:** rendimiento mientras hay algo en el workspace `gaming` y lo estás viendo; al salir vuelve tu perfil.
- **Automático:** rendimiento cuando la CPU va cargada un rato, equilibrado cuando está tranquila y ahorro con la batería baja. Elegir un perfil a mano lo apaga.

Las tres opciones están en **Configuración → General → Energía**.


### Volumen y brillo

Al cambiar el volumen o el brillo de la pantalla aparece abajo el mismo indicador. El brillo se detecta lo cambie quien lo cambie (teclas, `brightnessctl`…), sin tocar los atajos; en equipos sin luz de fondo regulable no aparece. Su duración está en **Configuración → Sonido y multimedia → Volumen**.


### Capturas de pantalla

- **SUPER+SHIFT+C** congela la pantalla para elegir una zona. Arrastra para dibujarla; después puedes moverla desde dentro, cambiarle el tamaño desde los bordes y esquinas, o dibujar otra fuera. Las flechas la mueven píxel a píxel y con Shift cambian su tamaño. **Ctrl+C** la copia, **Ctrl+S** la guarda y **Esc** sale. Con **Ctrl+C** antes de elegir nada se copia la pantalla entera, sin guardarla.
- **SUPER+SHIFT+C + Espacio** (sin soltar la C) toma la pantalla completa al momento, sin congelar nada: la guarda y la copia.

Se guardan en la carpeta `Capturas` dentro de tu carpeta de imágenes. También están como `jugoo action screenshot` y `jugoo action screenshot-full`.


### Buscador

Además de aplicaciones, el buscador (MainMod+Espacio) entiende:

- **Cuentas:** `12*(3+4)` muestra el resultado mientras escribes; Enter lo copia. Suma, resta, multiplica, divide y acepta paréntesis.
- **Ajustes:** empieza con `:` (por ejemplo `:inicio`) y Enter abre Configuración en ese ajuste.
- **Carpetas:** empieza con `/` (por ejemplo `/.config` o `/proyectos/juego`). Busca solo carpetas dentro de tu home y las abre con el administrador de archivos que tengas en SUPER+E; si no lo encuentra, con el del sistema.


### Selector de archivos

El de Jugoo es el de todo el sistema: sale al abrir, guardar o elegir una carpeta en cualquier app que use el portal de escritorio (los navegadores, por ejemplo).

- Al guardar, el nombre ya viene puesto: **Enter** guarda. Si el archivo existe, pregunta antes de reemplazarlo. También puedes escribir una ruta (`~/…`) o crear una carpeta.
- Si la app acepta varios, **Ctrl** o **Mayús** al hacer clic. Con el teclado, **Ctrl+Espacio** marca uno y **Ctrl+A**, todos.

Se activa solo al arrancar Jugoo. Para volver al de GTK, pon `org.freedesktop.impl.portal.FileChooser=gtk` en `~/.config/xdg-desktop-portal/hyprland-portals.conf` y reinicia `xdg-desktop-portal`.

### Tamaño de los widgets de la barra

En **Configuración → Barra → Tamaño de los widgets**, «General» agranda o encoge todos a la vez (60–130 %) y cada widget tiene además su propio control. El que muevas a mano deja de seguir al general; «Nivelar todos» los devuelve a ese número.

En la misma categoría, **Alto de la barra** (30–80 px) la hace más baja o más alta. Nunca baja de lo que necesitan los widgets: 40 px con todos al 100 %, 32 px al 80 %.

El bloque de la izquierda (ventana activa y música) solo se alarga mientras suena algo, para dejar sitio al visualizador.

### Órbitas: los espacios de trabajo como soles

**SUPER+Tab** (o `jugoo action orbit`) muestra cada espacio de trabajo como un sol, con su número o su logo, y sus ventanas como planetas en órbita. El espacio en el que estás lleva un anillo claro.

- Clic en un sol: ir a ese espacio. Clic en un planeta: ir a esa ventana.
- Arrastra un planeta a otro sol y la ventana pasa a ese espacio; la vista sigue abierta.
- Las órbitas se paran en el sistema bajo el puntero, para poder agarrar sus planetas. Al señalar uno sale su nombre y su título.
- De fondo flotan tres gatos distintos, elegidos al azar, tecleando solos sobre su nebulosa; si suena música, bailan a su ritmo, como la mascota de la barra. Cuando uno se sale de la pantalla, entra otro. Los vetados no salen.
- Esc, o SUPER+Tab otra vez: salir.

El sol con más planetas ocupa más sitio, y sus planetas encogen para que quepan todos los soles. Las órbitas se reparten solas; para fijar cuántas ventanas comparten cada una: **Configuración → Barra → Workspaces → Planetas por órbita**.

### Actualizar el sistema

Clic derecho en la mascota de la barra → «Actualizar» abre una terminal que actualiza el sistema: usa tu función o alias `act` (fish, bash o zsh) si la tienes; si no, `yay -Syu`, `sudo pacman -Syu` o, en Debian, `sudo apt update && sudo apt upgrade`. El progreso se ve en el círculo de descargas, que sale a su lado mientras dura. Si ya hay una actualización abierta, te lleva a ella.

La mascota baila cuando suena música: Rustica, YouTube Music en cualquier espacio, o cualquier sonido en el espacio `Musica`. **SUPER+SHIFT+M** lleva ahí la ventana activa, para que baile con lo que sea. Se queda quieta con algo en pantalla completa; las de las órbitas, no. Se apaga en Configuración → Mascotas → «La mascota baila con la música».

De vez en cuando sale a pasear y se queda en otro sitio de la barra: junto al lanzador, a un lado u otro de los espacios de trabajo o junto al sonido. Clic derecho → «ReRoll» la cambia por otra al azar, que queda elegida también en Configuración. Siempre que se cambia una por otra, la que estaba se va con su propio truco, una nube de humo tapa el relevo y la nueva sale de ella con el suyo. Las que tienen dos almas (Julius, y Santa y Krampus) añaden «Cambiar de alma», que las transforma en el momento. Clic derecho → «Pasear» la saca a pasear en el momento, también con los paseos apagados, y la cuenta hasta el siguiente vuelve a empezar. Mientras camina no se la puede pulsar ni cambia por otra. Se apaga en Configuración → Mascotas → «La mascota pasea por la barra»; debajo, en «Minutos entre paseos», se elige el mínimo y el máximo, y cada espera es un tiempo al azar entre los dos.

Al escribir, cada tecla mueve la pata de su mitad del teclado: baja al pulsar, se queda abajo mientras se mantiene y sube al soltar. Con ritmo suben más y le cambia la cara. A la barra solo le llega qué pata golpea, nunca qué tecla fue.

### Pedirle recordatorios a la mascota

`jugoo action ask` abre una caja bajo la barra. Escríbele con tus palabras, en cualquier orden, cuándo y qué: «recuérdame en 20 sacar la ropa», «ahorita en 30 tengo que llamar a mi mamá, me recuerdas», «el viernes a las 10 am entregar el informe, avísame». Un número a secas son minutos. No usa IA ni internet.

- Contesta en su globo a qué hora te avisará, con «Deshacer». Si falta algo o la hora es dudosa, lo pregunta en la misma caja y no guarda nada: complétalo y pulsa Enter.
- A su hora lo dice en el globo, con «Hecho» y «15 min más». Si no contestas, insiste a los 5 minutos, luego a los 10 y después cada 15. Con «no molestar» o la pantalla bloqueada espera.
- «Mis recordatorios» los enseña y «borra el recordatorio de la ropa» quita uno. Sobreviven a un reinicio.
- También se repiten: «todos los días a las 8 de la noche», «los lunes y miércoles a las 6 pm», «de lunes a viernes a las 7 am», «el 15 de cada mes a las 9», «cada 2 horas». «Hecho» lo deja para la próxima vez, «15 min más» no le cambia la hora y se quita con «borra el recordatorio de…». Todavía no sabe parar en una fecha («hasta el viernes») ni repetir cada año.
- Sin hora fija: «recuérdame de vez en cuando cobrarle a Juan hasta que me pague». «De vez en cuando» y «cada tanto» son cada uno o dos días, a la hora en que lo pediste o a la que digas; «cada rato», cada 2 o 3 horas; también «cada 3 o 5 días». Con «hasta que…», para cuando le dices «ya me pagó» o pulsas «Deja de avisarme»; si no dices cada cuánto, es de vez en cuando.
- «Háblame en 3 minutos» y «despiértame a las 6 am» también valen.

### Contarle cosas para que las recuerde

En la misma caja, con tus palabras: «la placa de mi carro es ABC123», «dejé las llaves en el cajón», «Juan me debe 50.000», «anota que…». Otro día se lo preguntas: «¿cuál es la placa?», «¿dónde dejé las llaves?». Entiende sinónimos (carro y coche, clave y contraseña) y, si sabe que tu novia se llama Ana, «el cumpleaños de mi novia» es el de Ana.

- Si le cuentas algo distinto de lo mismo, se queda con lo nuevo y te dice lo de antes. «Qué sabes de mí» lo enseña todo y «olvida la placa» lo borra; las dos cosas se pueden deshacer.
- Lo que lleva fecha («mi mamá cumple el 12 de marzo», «la entrega es el viernes») lo avisa la víspera desde las 17:00 y ese día. Con una hora, «anota…» crea un recordatorio.
- Se guarda en `~/.local/share/waybar-shell/memoria.json`, que solo puede leer tu usuario, **sin cifrar**: para contraseñas importantes, mejor un gestor de contraseñas.

### Preguntarle por el tiempo

- **Tu agenda:** «qué tengo mañana», «cómo pinta el viernes», «qué tengo esta semana». Junta recordatorios, tareas, las fechas que le contaste y el clima.
- **Fechas:** «cuánto falta para navidad», «para mi cumpleaños» o «para las 5», «qué día cae el 15 de marzo», «qué fecha es en 45 días», «hace cuánto fue semana santa».
- **Clima:** «va a llover mañana», «necesito sombrilla», «qué clima hace». Usa la ciudad de Configuración → Barra → Clima.
- **Hora en otros sitios:** «qué hora es en Tokio».

### Seguir la conversación

- **Cambiar de idea:** después de un recordatorio o una tarea, «mejor a las 6», «no, mañana» o «deshazlo» (durante diez minutos). Lo que no digas se queda como estaba.
- **Seguir preguntando:** tras «qué tengo mañana» basta «¿y el viernes?»; «otro» repite lo último que pediste y «repite», lo último que dijo.
- **Dos cosas a la vez:** «abre descargas y recuérdame en 20 comer». Hace la segunda cuando se va el globo de la primera, o a los cuatro segundos y medio.
- **Erratas:** «recuerdme», «abre descragas», «abre frefox». Si es un archivo o una aplicación, pregunta antes de abrirlo.

### Contestarle

Sus globos se van solos, según lo que se tarde en leerlos (de 6 segundos a un minuto; alarmas y recordatorios, 15 segundos), y esperan si llevas el puntero encima. Si preguntó algo —un recordatorio, una tarea, cuál de varios archivos—, la próxima vez que abras su caja sale la pregunta con sus respuestas: **→** completa la sugerida, **↑↓** la cambia y **Enter** responde. También vale con tus palabras: «ya lo hice», «luego», «el segundo». Una vez contestada, la caja vuelve a ser la de siempre.

Mientras espera respuesta puedes pedirle cualquier otra cosa. Los recordatorios esperan hasta que contestes; las tareas, una hora, y los archivos, diez minutos.

### Lo que no entiende

Lo que no entiende va a la IA local si está encendida. Si no, lo dice y apunta la frase en `~/.local/share/waybar-shell/frases-sin-entender.txt`, que no sale de tu equipo.

### Las tareas, con la mascota

En la misma caja: «tarea: comprar pan», «anota como tarea pagar la luz para mañana», «agrégame una tarea: leer todos los días» y «¿qué tareas tengo?». Se guardan en la lista de tareas de siempre.

Las que vencen hoy te las recuerda ella, con «Ya la hice» y «En una hora»: desde las 19:00, o desde las 8:00 si llevas 20 minutos con un juego o un vídeo. Entre avisos de una misma tarea pasa cada vez más tiempo, y son cuatro como mucho. Incluye las de AidyC asignadas a ti y con fecha, si la integración está activa. Con «no molestar» o la pantalla bloqueada espera. Se enciende en **Configuración → Tareas → «La mascota recuerda las tareas»**.

### El saludo de la mascota

Al prender el PC te saluda una vez, sin IA: según la hora, el día, si llevabas días sin venir, tus tareas, el próximo recordatorio, la batería y el clima. No repite frases mientras le queden otras. Se apaga en **Configuración → Tareas → «La mascota saluda al prender el PC»**.

Para enseñarle más frases, añade líneas en `shell/servicios/saludo/frases.py`.

En su caja también contesta a «hola» y hace cuentas: «cuánto es el 19% de 80.000», «80.000 más el 19%».

### La mascota habla durante el día

- **Avisos:** descargas e instalaciones que terminan (de 20 segundos o más), internet que se va o vuelve (y si fue el wifi, el cable o el router), Bluetooth, batería, alarmas, temporizador y lluvia cercana. El aviso de batería al 10 % sigue saliendo como notificación normal.
- **El equipo:** procesador o gráfica muy calientes o calentándose, procesador a tope, y memoria (también la de la gráfica) llena o llenándose. Si sabe qué app es la responsable, la nombra. De cada cosa habla como mucho cada hora y media; lo crítico, cada media hora. La gráfica solo se mide en las AMD dedicadas.
- **Notificaciones vacías:** si abres la campana y no hay nada, se burla. Como mucho tres veces cada media hora, con 3 minutos o más entre una y otra.
- **Cuidarte:** pausas según cuánto llevas seguido, almuerzo, cena y la hora de dormir.
- **Lo que haces:** terminal, código, navegador, juegos, chat, documentos, música…
- **Lo que recuerda:** tu app del día y de la semana, días seguidos, comparación con ayer y tu día más largo.
- **Porque sí:** datos curiosos, chistes, ocurrencias y trucos.

Se le puede escribir «cómo voy», «cuánto llevo en Firefox», «¿qué suena?», «cuéntame algo», «un chiste», «ayuda» y «silencio» (hasta mañana). Y hablarle de casi cualquier cosa, sin IA ni internet:

- **Cómo estás:** «estoy cansado», «tengo hambre», «me fue bien», «me dejó mi novia», «no funciona». Si alguien escribe que quiere hacerse daño, contesta solo con dónde pedir ayuda (línea 106 y 123, de Colombia).
- **Jugar:** «adivinanza», «trivia», «ponme una multiplicación», «piensa un número», «piedra, papel o tijera». Entiende «pista», «me rindo» y «otra».
- **Decidir:** «¿pizza o arepa?», «elige entre…», «¿debería salir?», «lanza una moneda», «2d20», «un número del 1 al 50».
- **Inventar:** cuentos, poemas, refranes torcidos, excusas, nombres, menús, regalos, horóscopo, retos. Se arman por piezas, así que casi nunca sale lo mismo.
- **Útil:** «5 millas a km», «30 °C a fahrenheit», «capital de Perú», «la tabla del 7», «2027 en romanos», «cuántas letras tiene…», «genera una clave» (queda copiada), «temporizador de 10 minutos».
- **Lo que no tiene previsto** lo contesta con tus palabras: «estoy armando un mueble», «quiero aprender guitarra», «tengo que estudiar».

 Cuánto habla se elige en **Configuración → Tareas → «La mascota habla durante el día»**. No habla con «no molestar», en pantalla completa, con la pantalla bloqueada ni si no estás.

Cada mascota sabe cómo se llama: «¿cómo te llamas?», «¿eres Kira?» o solo «Kira». También se le puede pedir todo por su nombre: «Kira, abre descargas», «¿qué hora es, Kira?». En una orden, el nombre al final lleva coma; sin ella se toma por parte de lo que pides («busca Kira»).

Para cambiar de mascota basta pedirla: «pásame con Luffy», «quiero hablar con Krampus», «que venga Goku», «¿está Tux?» o «pásame con alguien más». Sale la nueva, contesta ella y queda elegida en Configuración.

Mientras mueve la boca suena su voz, un balbuceo sin palabras distinto en cada una. La última sílaba cae sola; si la interrumpes, se desvanece. Con las animaciones apagadas no mueve la boca, y tampoco suena.

Recuerda solo cantidades y nombres (minutos por app y por artista, número de teclas), durante cinco semanas y en este equipo: `~/.local/share/waybar-shell/charla.json`.

Para enseñarle más, añade líneas en `shell/servicios/charla/frases.py` (lo que dice por su cuenta) o un tema en `repertorio.py` (lo que contesta: cómo se lo dicen y sus respuestas); `gramatica.py` explica los huecos. Los juegos están en `ingenio.py`.

### Pedirle carpetas y archivos a la mascota

En la misma caja: «abre descargas», «ábreme la carpeta proyectos», «busca el pdf de la factura», «¿dónde está el contrato de arriendo?». Busca en todo el sistema: primero lo tuyo, luego lo oculto, luego el resto y al final cachés y dependencias. Con un lugar solo mira ahí: «busca los pdf en descargas», «busca pacman.conf en /etc».

Usa un índice propio (`~/.cache/waybar-shell/indice-archivos.bin`) que se pone al día al abrir la caja y a los 30 s de arrancar Jugoo; no deja nada encendido. Quedan fuera las unidades de red y lo que tu usuario no puede leer. Se puede borrar: se hace de nuevo.

- «Abre…» lo abre si está claro cuál es; «busca…» solo dice dónde está, con «Abrir» y «Ver en su carpeta». Si hay varios parecidos, da a elegir hasta cinco.
- Si varias carpetas o archivos se llaman igual, pregunta cuál. De las carpetas dice en dos palabras qué tienen: «Documentos/Trabajo · proyecto en Rust», «.config · settings.ini». No pregunta si una está directamente en tu carpeta personal (Descargas, Documentos…) o en el lugar que dijiste.
- Las imágenes se ven en el propio globo; si hay varias, en pequeño junto a cada una.
- Las carpetas se abren con el administrador de SUPER+E y los archivos con su programa de siempre. De un programa o un script abre la carpeta, no lo ejecuta.
- «Abre steam» abre la aplicación, si hay una que se llame justo así.
- **Copiar el archivo:** «cópiame el contrato», «dame el archivo de la factura», «busca el contrato y cópialo». Se pega en una carpeta, un chat o el navegador.
- **Copiar solo la ruta:** «dame la ruta del contrato», «cópiame la factura, pero solo la ruta». Después de copiar o encontrar algo bastan «mejor la ruta», «el archivo» o «cópialo» (durante diez minutos).
- **Lo último:** «lo último que se descargó, cópiamelo», «dame la ruta de lo último que se modificó en la carpeta proyectos», «abre la última captura», «los últimos pdf de documentos» (da a elegir). Lo descargado se mira solo en la propia carpeta; lo modificado, también en las de dentro. No cuenta lo oculto ni las descargas a medias.

### Elegir y vetar mascotas

En **Configuración → Mascotas** se elige la mascota de la barra y si cambia sola cada cierto tiempo o cada cierto número de pulsaciones. La ✕ de cada una la veta: no vuelve a salir en la lista ni en la barra, tampoco después de actualizar Jugoo. No se puede deshacer desde la interfaz; los vetos son de cada usuario y están en `~/.local/share/waybar-shell/gatos-vetados.txt`, una por línea.

### Cambiar el cursor del ratón

En **Configuración → Cursores** se elige el cursor y su tamaño. «Hyprland» es el que tendrías sin Jugoo; los demás son las carpetas de `shell/assets/cursors/`. El cambio es inmediato, pero algunas apps que ya estaban abiertas no lo muestran hasta volver a abrirlas. Para crear uno nuevo: `libreto/CURSORES.md`.

### Añadir una mascota y sus animaciones

Cada carpeta de `shell/assets/cat/keyboard/` es una mascota. Dentro va una carpeta por estado y, en ella, los cuadros de la animación con un número como nombre: `1.svg`, `2.svg`, `3.svg`… en el orden en que se ven (SVG, PNG o WebP).

Las que tienen script en `libreto/` ya vienen dibujadas. Para cambiar una no se tocan sus cuadros: se cambia su script, se pasa `python3 libreto/generar.py` y se suben los dos. Las que hagas tú sin script son una carpeta normal.

| Carpeta | Cuándo se ve |
| --- | --- |
| `idle` | en reposo; es la única obligatoria |
| `teclear` | al pulsar teclas o hacer clic |
| `hablando` | mientras dice algo en su globo, con un mini rebote en cada sílaba; las patas siguen tecleando. Son cuerpos sin patas (el primero callado, los demás sílabas, el último el énfasis) y necesita `patas` |
| `saludar` | al abrir o recargar Jugoo, al volver de la suspensión y al desbloquear |
| `despedir` | al apagar o reiniciar, y al suspender desde el menú de Jugoo |
| `pensar` | mientras trabaja una IA (Claude Code, Codex o un modelo local) o carga una página en el navegador (se estima por el título y los datos que bajan) |
| `caricia` | al hacerle un clic |
| `caminar` | cuando pasea por la barra; hacia la izquierda se ve reflejado, así que se dibuja mirando a la derecha. Si hay más de tres cuadros, los tres primeros lo transforman de reposo a caminar: se ven una vez al empezar y, al revés, al parar; el bucle empieza en el cuarto. Con el paseo apagado, de vez en cuando en su sitio |
| `bailar` | con música, al ritmo si se reconoce; el balanceo lo hacen todas |
| `trajes` | no es un estado: la misma mascota con otra ropa, una carpeta completa por traje. En cada reposo se pone el siguiente (Tux, una distro cada vez) |
| `patas` | no es un estado: el cuerpo y las patas sueltas para teclear, que la barra mueve con cada tecla. Todas las de Jugoo la traen; cómo se hace, en `libreto/GATOS.md` |

Si falta una carpeta o está vacía, esa mascota simplemente no tiene ese estado. Sin `patas`, y con uno o dos cuadros en `teclear`, son las patas: bajan al pulsar y suben al soltar. Con tres o más es una animación que avanza con cada tecla.

### Clima

La barra muestra la temperatura junto al reloj; al pulsarla se abre el pronóstico. Elige tu ciudad en **Configuración → Barra → Clima**. La ubicación automática necesita GeoClue (`geoclue`) y que autorices a Jugoo, porque Hyprland no trae agente:

```ini
# /etc/geoclue/conf.d/90-jugoo.conf
[com.jugoo.Shell]
allowed=true
system=true
users=
```


### Recomendaciones y estadísticas de Steam

Abre el panel con MainMod+ALT+S y elige **Para ti**. Allí aparecen juegos para estrenar y para retomar (con el porqué), lo último que jugaste, tu top de jugados y unas pocas curiosidades. **Otras ideas** cambia las sugerencias y **Actualizar** relee los datos sin esperar a la semana. Las sugerencias salen de toda tu biblioteca (incluida Steam Families), no solo de lo instalado: comparan las etiquetas y reseñas de cada juego con lo que más juegas. Si eliges uno sin instalar, Steam te ofrece instalarlo.

Los datos los lee [steam-game-list](https://github.com/aesxsc/steam-game-list-exporter) de la caché local de Steam, sin red ni clave de API. Se actualizan solos una vez por semana y se guardan en `~/.local/share/waybar-shell/steam-biblioteca.json`. Se instala con `./instalar.sh` (grupo de Steam).


### Notas / post-it

Abre el tablero con **MainMod+Alt+A** o `jugoo action notes`. Pulsa **+** para crear una nota; haz clic en una tarjeta para editarla. El campo **Grupo** permite escribir un grupo nuevo (por ejemplo, Rutina) y el selector del tablero muestra solo ese grupo. Los cambios se guardan automáticamente en `notas/` dentro de Jugoo.

En **Personalizar** puedes cambiar papel, tinta, líneas y pin mediante color hexadecimal o selector, además de fuente, tamaño, interlineado, inclinación, esquinas y visibilidad del rayado/pin. Escape vuelve al tablero y una segunda pulsación lo cierra. **Borrar** activa el modo papelera: cada clic elimina esa nota y su archivo; Escape sale de ese modo.

El campo Grupo despliega los grupos existentes y filtra mientras escribes. Las notas de un grupo se presentan juntas y más pequeñas en el mismo lienzo; cambiar un color actualiza ese color en las demás notas del grupo. Las nuevas notas heredan la paleta del grupo y reciben una inclinación aleatoria entre −20° y +20°.

Para mantener una nota a la vista, **arrastra su tarjeta fuera del panel y suéltala**. El tablero se cierra y aparece una ventana de nota rápida; la original sigue en el panel. Puedes moverla desde la cabecera, cambiar su tamaño desde la esquina inferior derecha y editar su texto. **×** cierra solo la ventana flotante. El tablero aprovecha primero el ancho de la pantalla y usa scroll cuando necesita más espacio.

**MainMod+T** abre directamente una nota rápida vacía, lista para escribir (sustituye el anterior atajo del editor). Si la cierras sin título ni texto, se descarta; los espacios solos tampoco la guardan. Si escribes contenido, se guarda automáticamente y aparece en el tablero. Si borras todo y cierras, también se descarta esa nota rápida.
