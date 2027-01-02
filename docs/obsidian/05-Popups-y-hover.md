# Popups y hover

## No todos los tooltips son popups

- Tooltip: un texto que sale al dejar el puntero encima, como el de la Radeon.
- Popup: una ventana QML que sale de su bloque de la barra. Los de la barra comparten canal (`POPUP_VIEWS`): su clase en [`shell/qt/host/popups.py`](../../shell/qt/host/popups.py) y su QML, basado en [`BarPopup.qml`](../../shell/qt/qml/components/BarPopup.qml).
- Se cierran con Esc o con un clic fuera (`jugoo action dismiss-popups-outside`, un bind de Hyprland al *press*, non-consuming). No se cierran por foco ni al sacar el puntero.

## Elegir un archivo

`CenterApi.chooseFile(título, clase, función)` abre [`FilePicker.qml`](../../shell/qt/qml/FilePicker.qml) encima de la ventana que lo pide; `clase` es `"image"`, `"audio"` o `""`. La función recibe la ruta después, y solo si se elige algo: nadie espera. Mientras está abierto, un clic fuera no cierra la ventana de debajo.

## Puertas (pickers centrados)

Search (menú/launcher), Clipboard y Emoji son ventanas Qt: `Main.qml`, `ClipboardWindow.qml` y `EmojiWindow.qml`, en [`shell/qt/qml/`](../../shell/qt/qml/).

Hyprland no debe animar estas layers (`layers` → `slide` las hace “caer” desde arriba). En `~/.config/hypr/config/windowrules.lua` hay `layer_rule` `jugoo-puertas-no-anim`.

## Salida desde la barra

Los popups anclados a un bloque de la barra son ventanas normales. Jugoo publica su sitio (centrado en el bloque si cabe, y por debajo de la barra) y Hyprland las coloca (`jugoo_popup_place.lua`). Las puertas centradas no entran aquí. Las notificaciones agrupadas salen en una carta aparte, detrás del popup, que nunca se mueve ni cambia de tamaño. Detalle en [10-Ventana-de-grupo-tipo-mazo](10-Ventana-de-grupo-tipo-mazo.md).

- **Hover**: el popup y la carta forman una sola región, comprobada con la posición del cursor que da Hyprland. Los huecos entre tarjetas no la cortan; salir de ella devuelve la carta tras un margen corto.
- **Foco**: la carta recibe el puntero (rueda incluida) pero no el foco de teclado (`no_follow_mouse`), así que el borde del popup no cambia al cruzar.
- **Movimiento**: lo hace Hyprland con `windowsMove`; Jugoo envía una sola orden por salida o vuelta.

## Las ventanas salen de su icono

Cada ventana de la barra se abre a su manera, según lo que es, y al cerrar hace lo mismo al revés hasta volver a ser su icono.

| Ventana | Acto (`qml/stage/acts/`) |
|---|---|
| Notificaciones | `Fall`: el altavoz cae y del golpe sale la ventana |
| Red | `Waves`: el icono se vuelve antena (y lo sigue siendo mientras está abierta) y sus ondas descubren la ventana |
| Bluetooth | `Pair`: se parte en dos que se emparejan con un haz, y el haz despliega la ventana |
| Tareas | `Build`: la nota se despliega vacía y sus piezas llegan una a una |
| Clima | `Sky`: el cielo de ahora: sol, estrellas, lluvia, nieve, rayos o niebla |
| Energía | `Crt`: una chispa la enciende como una tele vieja |
| Configuración | `Rack`: el engranaje rueda por el borde y saca la ventana como una cremallera |
| Cronómetro | `Hand`: una aguja da la vuelta y la va dejando ver |
| Calendario | `Leaves`: los días pasados se arrancan de la fecha y la hoja del mes cae de sus anillas; al cerrar, se pasa la página |
| Memoria | `Bits`: los bits caen y se apilan en columnas hasta ser la ventana |
| Multimedia | `Staff`: la clave salta del reproductor y desenrolla un pentagrama con sus notas; sus líneas se separan y lo que hay entre ellas es la ventana |
| Búsqueda | `Lens`: una lupa busca por la pantalla y su cristal se abre hasta ser la ventana |
| Portapapeles | `Paste`: el puntero arrastra una selección y Ctrl+V la pega ahí; al cerrar, Ctrl+X |
| Emojis | `Pop`: una carita se infla y estalla en emojis; al cerrar se los traga |
| Steam | `Blocks`: el panel se construye con bloques que caen |
| Notas | `Scribble`: un lápiz garabatea el tablero; al cerrar, su goma lo borra |
| Menú de bandeja | `Blind`: una persiana con su cordón |
| Avisos | `stage/Letter.qml`: un sobre se abre y saca la carta; al irse se dobla en avión de papel. A pantalla completa, tres puntos que se abren en el texto |
| Volumen y brillo | `stage/Meter.qml`: las barras de un ecualizador suben y son la tarjeta, encendidas hasta el nivel que hay; el brillo, un sol que la descubre con sus rayos. Cada cambio es un latido del altavoz |
| Barrita de apps | `stage/Pier.qml`: es un muelle: sus tablas salen del borde, antes las de junto al ratón, y cada app atraca balanceándose |
| Notas flotantes | `stage/Pinned.qml`: se clavan con su alfiler y se balancean; al cerrar se desclavan y caen, o acaban en una bola de papel si estaban vacías |
| Quitar un monitor | `stage/Unplug.qml`: un enchufe se suelta y la pregunta sale entre los dos cabos; si se vuelve a activar, se enchufa con su chispa; si no, los cables caen |
| Audio de un workspace | `Deck`: sus ventanas salen en abanico, con sus iconos, y caen en el panel |
| Workspace scratch | `stage/Claw.qml`: la pata del gato de la barra araña la pantalla y las rajas se abren hasta ser el espacio; al cerrar se cosen. Las mascotas sin garras abren cada una a su manera, con `stage/openings/` |
| Workspace gaming | `stage/Invaders.qml`: una manada de invasores con orejas de gato cruza la pantalla y arrastra la oscuridad; el juego aparece por bloques. Al salir, una nave los revienta |
| Workspace Música | `stage/Chord.qml`: una púa arrastra una cuerda de guitarra por la pantalla y la suelta; su vibración, al calmarse, deja ver la música. Al salir, la cuerda se rompe |
| Minimizados | `CapsuleWindow.qml` y `stage/Capsule.qml`: cada ventana viaja en una cápsula de máquina de bolas, con su icono dentro, entre su sitio y la barra; también al minimizar o restaurar una sola |
| Elegir un archivo, o dónde guardar (también para las demás apps) | `FilePicker.qml`: una carpeta cerrada cuya tapa cae hacia ti; al irse se cierra |
| Radial | el cohete llega al eje de un revólver; las apps son sus balas, en `RadialLauncherWindow.qml` |

- [`Stage.qml`](../../shell/qt/qml/stage/Stage.qml): la tabla `acts` (duraciones; `out`: el icono falta de la barra mientras la ventana está abierta; `disguise`: icono que se pone) y un único reloj, `clock`, que va hacia delante o hacia atrás. Se puede dar la vuelta a mitad.
- **Sin icono** (`alone`: búsqueda, portapapeles, emojis, Steam, notas, bandeja): todo pasa dentro de la ventana, con `Emerge.appear()`. El acto lee el tamaño del panel en vivo, porque la primera vez la ventana aún no lo tiene. Búsqueda y Configuración comparten ventana: `Emerge.become()` cambia de acto.
- **Lo que llega solo** (avisos, volumen, notas, muelle, monitor): cada uno es un [`Solo.qml`](../../shell/qt/qml/stage/Solo.qml), con su propio reloj, porque pueden coincidir varios y con otra ventana abriéndose. `arrive()` y `leave()` se pueden cruzar a mitad; `mask` funciona como en un acto; `gone` avisa de que ya se puede ocultar la ventana.
- **Workspaces con animación propia** (scratch, gaming, Música): [`SpaceWindow.qml`](../../shell/qt/qml/SpaceWindow.qml) cubre la pantalla, sin recibir clics, solo mientras dura; su tabla `acts` dice qué acto es de cada uno, y cada acto tiene `change(open)`. [`runtime/espacios.py`](../../shell/qt/runtime/espacios.py) escucha a Hyprland directamente, porque por el host llegaría tarde.
  - Hyprland cambia en el acto y Jugoo solo dibuja encima. `jugoo_windowrules.lua` cambia la animación que ya está en marcha, y solo si Jugoo puso `JUGOO_SPACES`. En scratch retrasa el fundido hasta que las rajas están abiertas. En gaming y Música ([`Curtain.qml`](../../shell/qt/qml/stage/Curtain.qml)) el cambio espera debajo hasta que el acto lo tapa todo (`dark()` → `JUGOO_SPACE_NOW()`); si la señal no llega, termina solo en 0,7 s.
  - Necesita las tablas globales `SPECIAL_WORKSPACE_IN` y `WORKSPACES` de `~/.config/hypr/config/animations.lua`, para devolver su animación a los demás.
  - Uno nuevo de este tipo va en tres sitios: `acts`, `OWN` (`espacios.py`) y `own` (`jugoo_windowrules.lua`); un test comprueba que coinciden.
  - Minimizados no usa `acts`: `jugoo_windowrules.lua` manda el evento `custom>>jugoo-capsules,…` con cada ventana y sus sitios, y esconde las que llegan con la etiqueta `jugoo-capsule` hasta que su cápsula se abre (o 700 ms como mucho).
  - Sin juegos, `gaming.lua` vuelve a los 60 ms: antes de tenerlo todo tapado, la manada da la vuelta.
  - La pata de cada gato está en `assets/cat/keyboard/<gato>/zarpazo/1.svg` (`libreto/zarpazo.py`).
  - Sin garras: la tabla `ABRE` (`servicios/teclado/gatos.py`) dice qué archivo de `stage/openings/` usa cada mascota. Todos salen de `Opening.qml`: dicen la forma del hueco, `hole(o, rim)`, y al cerrar es lo mismo al revés. En `t` = 0,62 tiene que estar todo tapado, porque Hyprland ya enseña el scratch; lo comprueba un test. Los polígonos van todos en el mismo sentido: si no, donde se cruzan se anulan.
- **Radial de apps (revólver)**: la app elegida está siempre frente al cañón, que al abrir apunta a la derecha. `turn` es lo que el tambor ha girado dentro del arma, `aim` adonde apunta el cañón y `entry` lo que queda del giro de entrada; `spin`, la suma, es lo que se ve y lo que descuenta `hitTest`.
  - Al abrir da una vuelta entera con la curva de `spin.wav` (`entrance`): si se cambia ese sonido, hay que ajustar su duración y su curva. El menú responde mientras tanto.
  - Flechas y rueda giran una recámara; `change.wav` suena cuando cada una encaja (`countChambers()`).
  - Con el ratón es al revés (`pivot()`): el tambor se queda quieto en la pantalla y el arma gira a su alrededor hasta la app señalada, con los mismos clics. `aim` avanza lo que `turn` retrocede, con la misma curva, así que `spin` no cambia y ninguna app se mueve bajo el puntero. Si se cambia de app a medio giro, sigue desde donde está.
  - Para que no baile (`look()`, `under()`): la app elegida conserva 4 px de sus vecinas; al abrir, y tras una flecha o la rueda, el puntero no elige hasta moverse 6 px; mientras el tambor entra dando vueltas, espera a que pare; fuera del tambor o en el eje sigue elegida la última.
  - Al elegir (`choose()`), el arma gira hacia el cursor (`swing`, 70 ms como mucho con la duración normal del tema), se queda apuntando 34 ms y dispara. El culatazo (`kick`) espera a que la bala haya salido: antes, el cañón parecía no haber llegado. Si se pulsa otra app, ella casi no se mueve: es el cañón el que va. Con el cursor en el eje, dispara a la derecha. El disparo dura lo mismo que el cierre.
  - Sonidos: `assets/revolver/*.wav` (`spin` y `change` son del usuario; `shot` sale de `libreto/revolver.py`); los mezcla [`servicios/audio/revolver.py`](../../shell/servicios/audio/revolver.py) en un solo canal.
- **Clic fuera**: el botón de la barra que abrió la ventana no cuenta como fuera (`QtCenterHost._bar_button`); si contara, el mismo clic la cerraría y la volvería a abrir.
- **Un acto nuevo**: un archivo basado en `Act.qml`, dibujado en px de la pantalla en función de `cue` (parte del icono) y `t` (parte de la ventana). Se pinta dos veces, en [`StageWindow.qml`](../../shell/qt/qml/StageWindow.qml) (franja de la barra) y en la ventana ([`Emerge.qml`](../../shell/qt/qml/stage/Emerge.qml)). `mask` dice qué se ve del panel; `growX/growY`, su tamaño (nunca más de 1). Dentro de `mask`, ocultar con `opacity`: `visible` no se nota en una capa oculta.
- **Sin esperas**: el icono sale en cuanto su capa está en pantalla; solo si llega antes que la ventana la espera. El teclado es de la ventana desde el principio. Si algo falla, la ventana se abre igual.
- **Hyprland**: capas y ventanas llevan `no_anim`. Una ventana normal vacía se difumina entera, por eso nacen con `no_blur` (`SHELL-QT-EMERGE`) y `CenterApi.glass` lo cambia al terminar y al cerrar. Las notas flotantes, igual con la sombra (`CenterApi.shade`).
- Hyprland compara el título entero, y Qt le añade « — Jugoo Qt Center»: las reglas terminan en `.*$`.
- Con las animaciones apagadas o la barra escondida, abren y cierran como siempre.

## Cronómetro, temporizador y alarmas: una ventana que no se cierra sola

Clic derecho en la hora la abre y la cierra (el izquierdo sigue siendo el calendario). No es un panel: como las notas flotantes, no pasa por `show`/`hide` del centro Qt. Se cierra con ✕, Esc u otro clic derecho, y sigue contando cerrada. Su regla de Hyprland (`SHELL-QT-CRONO`) la fija en todos los workspaces.

- **Clic fuera**: si el temporizador o el cronómetro cuentan, la ventana se va y el tiempo sigue junto al gato ([`bar/CronoChip.qml`](../../shell/qt/qml/bar/CronoChip.qml)); un clic en el chip la vuelve a abrir en el reloj que cuenta. Parado, sonando o mientras se escribe la hora, un clic fuera no la toca. El chip lee el crono por `CenterApi.crono`, que avisa una vez por segundo: en QML no hay ningún temporizador. Con cada segundo sus números se balancean como los de la ventana ([`bar/CronoDigits.qml`](../../shell/qt/qml/bar/CronoDigits.qml)). El clic lo avisa Hyprland (`dismiss-popups-outside`) y el host lo compara con la ventana, solo mientras ella lo pide (`crono.watch`): no vale perder el foco, porque el foco sigue al ratón.
- **El chasquido** de cada segundo se oye con la ventana abierta y también con el tiempo en la barra (`CRONO_BAR_CLICKS` en `config.py`). Con la barra escondida, calla. Si cuentan los dos, suena uno.
- **Alarmas** (tercera pestaña): la hora con dos ruletas, «Una vez» o «Cada día», y se guardan en `~/.local/share/waybar-shell/alarmas.json`. Siguen la hora de la pared, no `CLOCK_BOOTTIME`. Sin alarmas encendidas no hay temporizador; con alguna, despierta al cambiar de minuto. Si el equipo dormía, la que pasó hace menos de 30 min suena al despertar y una de una vez más vieja se apaga sin sonar. Al sonar abre la ventana, avisa con una notificación y se puede posponer 5 min.
- [`shell/qt/runtime/crono.py`](../../shell/qt/runtime/crono.py): la cuenta, con `CLOCK_BOOTTIME`, y las alarmas (`Alarmas`).
- [`shell/qt/qml/CronoWindow.qml`](../../shell/qt/qml/CronoWindow.qml) y [`crono/TimeWheel.qml`](../../shell/qt/qml/crono/TimeWheel.qml): el aro, las ruletas y el balanceo.
- [`shell/servicios/audio/chasquido.py`](../../shell/servicios/audio/chasquido.py): el chasquido y la alarma, por un solo canal de libpulse. No usar `pw-play` por segundo: cada proceso despierta al servicio de audio.
- [`shell/qt/host/crono.py`](../../shell/qt/host/crono.py): dónde se abre y el aviso al terminar.

## Entrada de la barra

Al aparecer (inicio de sesión o reinicio) la barra cae vacía y sus bloques llegan uno a uno. El orden y el estilo de cada bloque están en la lista `pieces` de [`BarWindow.qml`](../../shell/qt/qml/BarWindow.qml); los estilos (`hit`, `fromRight`, `fade`, `flip`, `drop`, `rise`, `fromLeft`, `stretch`, `roll`, `stamp`), en [`bar/Arrival.qml`](../../shell/qt/qml/bar/Arrival.qml). Un `Loader` la carga solo mientras dura. Con las animaciones apagadas, o detrás de una ventana a pantalla completa, la barra sale entera.

El gato llega saludando. Al empezar, la barra avisa (`entrance`) y él espera, sin verse, en el primer cuadro del saludo (`Animador.preparar`); cuando le toca, `cat_arrives` lo pone en marcha. Si su saludo ya es una entrada (`Gato.cae` es falso) usa el estilo `appear` en vez de `drop`. Los dos avisos van con `CenterApi.barCue`, que no espera al host para no congelar la caída.

## Popups pequeños de la barra (Qt)

Calendario, memoria, apps ancladas, multimedia, el audio de un workspace y la pregunta a la IA comparten un canal (`popup.changed`, `popup.action`): solo hay uno abierto a la vez. Para añadir otro: su clase en [`host/popups.py`](../../shell/qt/host/popups.py) (qué enseña y qué hacen sus botones), su ventana sobre [`BarPopup.qml`](../../shell/qt/qml/components/BarPopup.qml), su nombre en `POPUP_VIEWS`, su carga en `runtime/app.py`, su acto en `Stage.qml` y su sitio en la regla `SHELL-QT-STAGE` de Hyprland.

## Dónde localizar cada popup

| Popup | Widget | Controller o dueño |
| --- | --- | --- |
| Multimedia | [`MediaWindow.qml`](../../shell/qt/qml/MediaWindow.qml) y `QtMediaPopup` | `media.py` |

El popup multimedia es un reproductor vertical (portada, transporte, loop, volumen).

- **Reproductor**: siempre Rustica (sin fallback a otras fuentes). Si no corre, la barra/popup muestran estado vacío y play lo lanza.
- **Ventana**: fuentes no musicales (nunca Rustica) + tarjeta con play/pausa; el cava sigue esa fuente.
- El bloque de la barra siempre abre el popup (también sin fuentes MPRIS).
| Panel de workspace | [`WorkspaceWindow.qml`](../../shell/qt/qml/WorkspaceWindow.qml) y `QtWorkspacePopup` | `workspace_interaction.py` |
| Notificaciones | [`NotificationsWindow.qml`](../../shell/qt/qml/NotificationsWindow.qml) (Qt) | `notifications.py` |
| OSD de volumen | [`VolumeOsdWindow.qml`](../../shell/qt/qml/VolumeOsdWindow.qml) (Qt) | `volume_osd.py` |
| Calendario | [`ClockWindow.qml`](../../shell/qt/qml/ClockWindow.qml) y `QtClockPopup` | `calendar.py` |
| Memoria | [`MemoryWindow.qml`](../../shell/qt/qml/MemoryWindow.qml) y `QtMemoryPopup` | `stats.py` |
| Apps ancladas (y su menú, dentro) | [`PinnedWindow.qml`](../../shell/qt/qml/PinnedWindow.qml) y `QtPinnedPopup` | `pinned_apps.py` |
| Preguntar a la IA | [`AskWindow.qml`](../../shell/qt/qml/AskWindow.qml) y `QtAskPopup` | `ai_prompt.py` |
| La mascota hablando (respuestas, resumen del arranque) | [`bar/CatSpeech.qml`](../../shell/qt/qml/bar/CatSpeech.qml) y `QtAssistant` | `notifications.py` |
| Menú de energía | `shell/qt/qml/` (Qt) | `control_center.py` (abrir) y `power.py` (acciones) |

Cuando el comportamiento de cierre sea extraño, sigue primero el controller y después `PopupOutsideDismiss`; no empieces por CSS.