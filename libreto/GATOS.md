# GATOS — cómo crear un gato o sus estados

**Antes de dibujar, leer entero [`personalidad_para_dibujo_de_mascotas.md`](personalidad_para_dibujo_de_mascotas.md)**: quién eres cuando dibujas, de dónde sale el alma de una mascota y cómo mirar lo que haces. Esto de aquí es el cómo técnico.

`gatolib.py` pone el lienzo, las coreografías de los estados, la hoja de vista y el revisor. De cada gato solo se escriben sus **piezas** y los estados donde quiera personalidad propia. Ejemplos: `luchador.py` (el mínimo, solo piezas) y, con personalidad propia, `blackhole.py`, `serafin.py`, `demonio_negro.py`, `bauhaus.py` (plano y sin contornos), `blanco.py` (original en PNG, redibujado), `ciborg.py`, `morado.py`, `mutante.py`, `simio.py` (sin original: dibujado entero a partir de unas capturas, también `idle/1` y `teclear`), `mago.py` (sin cara), `cc.py` (una botella: ni cara ni manos, solo ojos) `cthulhu.py` (terrorífico; tentáculos), `camaleon.py` (cambia de color; sus estados, a mano y por piezas), `dave.py` (una persona, sin original; medio cuerpo tras la barra y entero al caminar), `batman.py` (sin original; a contraluz con `apaga`, onomatopeyas con `golpe`, y su planeo, a mano), `biter.py` (sin original; un insecto de seis patas, sin párpados, con cuatro mandíbulas), `bills.py` (sin original; orejas que hablan), `garou.py` (sin original; oscuro con filo claro, y los ojos cambian de fríos a rojos), `capibara.py` (sin original; cara de piedra y gafas que suben y bajan; `bailar`, a mano con `foto`), `atropos.py` (sin original; una polilla encapuchada, sin boca: ojos y antenas), `cuter.py` (sin original; una herramienta, con la hoja que sale y entra), `kobeni.py` (sin original; una persona con traje, y su baile y su coche de cuerpo entero), `makima.py` (sin original; una persona, con ojos de diana y sus huskies), `goku.py` (sin original; casi todo a mano, por piezas; cambia de forma con la caricia y se teletransporta), `yoruichi.py` (sin original; persona, pero se porta como gata, y camina hecha un gato negro), `kira.py` y `diego.py` (dos personajes a la vez), `rizos.py` (sin original; bloques rígidos: todos sus estados a mano, por piezas, y los cuadros son `foto` de ellas), `pulpitos.py` (sin original; dos de ganchillo, y cada uno es una pata entera) `silbon.py` (sin original; una persona, con filo de dos luces, y paseo y baile de cuerpo entero por piezas) `luffy.py` (sin original; una persona de goma, y con la música otro aspecto entero) `lobo_oveja.py` (sin original; una careta con agujeros de verdad encima de otra cara), `tux.py` (sin original; todo por piezas, y con armario: una prenda por distro), `jesus.py` (sin original; una persona por piezas, con codo, y armario de una sola prenda) e `isaac.py` (pixel art, con su propio motor de píxeles). (`alien.py` y `explorador.py` son anteriores y llevan todo dentro: no copiar de ahí.)

En este orden: los nueve estados y cómo se mueve cada uno → los pasos → teclear, hablar, los estados por piezas y la otra forma → los trucos ya cogidos → consejos de dibujo → quién falta.

## Los estados

Los tiempos están en `RITMOS` (`servicios/teclado/animacion.py`), iguales para todos los gatos.

Los de los cuadros. Por movimiento, la vuelta dura lo mismo (en la caricia, 400 ms por pose), y `idle` y `caricia` salen del reposo y vuelven a él solos.

| Estado | Cuadros | Tiempo | Qué hay que contar |
| --- | --- | --- | --- |
| idle | 4-7 | 500 ms, y quieto en el 1 entre vueltas (4-10 s al azar, en Configuración) | algo pequeño y vuelta a la calma. El último debe parecerse al 1. Lienzo de 207, o de 262 si necesita aire por arriba (el 1 se queda en 207) |
| saludar | 4 u 8 | 280 ms | se repite entero hasta 2,2 s: con 8 se ve **una** vez, así que puede tener entrada; con 4, dos |
| despedir | 6-7 | 320 ms | una vez, y **se queda en el último** mientras se apaga: tiene que valer como imagen fija. Al apagar hay 4 s como mucho |
| pensar | 6-8 | 500 ms | **un bucle sin final** (lo pidió el usuario): algo que gira o va en ola. Nunca «da con la idea», porque no se sabe cuánto dura |
| caricia | 4 o 6 | 300 ms | con 4, dos vueltas (mínimo 1,5 s); con 6 se ve una vez y puede contar una historia |
| caminar | 3 + 4 u 8 | 160 ms en su sitio, 120 ms de paseo por la barra | **los 3 primeros son la transformación** de reposo a caminar (`transformar()`); el bucle empieza en el 4 y, al parar, los 3 se ven al revés: no hay que dibujar la vuelta. El bucle, de cuerpo entero y mirando a la derecha; da vueltas enteras hasta llegar, y hacia la izquierda se refleja solo. El de serie es de frente: sirve, pero queda más pobre |
| hablando | 5-7, sin patas | lo pone la barra, por sílabas | boca cerrada, sílabas y un énfasis, con su truco. Ver «Hablar» |
| bailar | 4 u 8 | 2 cuadros por golpe | pares = golpe, arriba; impares = agachado. El balanceo lo añade el QML |

**El saludo es también su entrada** al armarse la barra: empieza en cuanto le toca llegar, sin que se vea antes el reposo. Con menos de 8 cuadros, el gato cae y rebota ya saludando. Con 8 o más se entiende que el saludo cuenta cómo aparece (una trampilla, una estrella) y empieza en su sitio, sin caer. Si aun así su cuadro 1 es algo entero que puede caer (una caja, un huevo, un casco), `cae = True` en la clase: se escribe en `saludar/ajustes.json`.

## Qué va por movimiento y qué por cuadros

Es el estándar desde el 2026-12-27, para todos los gatos; el saludo, desde el 2026-12-29 (a 280 ms por cuadro se veía a saltos en las tarjetas de Configuración). La regla: lo que **se repite o vuelve al reposo**, y el saludo, se mueve; lo que **deforma el dibujo o pasa una vez** va por cuadros.

| Estado | Cómo se ve | Carpeta |
| --- | --- | --- |
| idle, pensar, caricia, bailar, saludar | **por movimiento** | `fluido/<estado>/` (y sus cuadros de respaldo) |
| caminar | el bucle, **por movimiento**; los 3 de transformarse, por cuadros | `fluido/caminar/` y `caminar/` |
| teclear | **por movimiento**, cada pata con su tecla | `patas/` (y `teclear/` de respaldo) |
| hablando | la boca, por cuadros; el rebote y las patas, **por movimiento** | `hablando/` y las patas de `patas/` |
| despedir, transformarse | por cuadros | `despedir/`, `caminar/1-3` |

- **Los cuadros se dibujan igual que siempre**, los de todos los estados: son las poses de las que sale el movimiento, y lo que se ve con las animaciones apagadas. Sin ellos no se cargan las piezas.
- **El movimiento sale solo** de esos cuadros (`anima.py`), al generar el gato. No hay que hacer nada más que mirarlo y corregir. Ver «Estados por movimiento».
- **Excepción: el pixel art** (`isaac.py`), todo por cuadros, que girado o a medio píxel se estropea: `movido = dict.fromkeys((…los seis…))`. Tampoco el pollito (`pollito.py`): sus cuadros son imágenes de vídeo, sin trazos que mover. Un test exige los seis estados a todos los demás.

## Pasos

**Antes de nada: ¿puedo hacer justo el gato que me piden?** Un personaje conocido, sí: es fan art dibujado de cero, y ya hay muchos hechos («Los personajes conocidos sí se dibujan», en la personalidad). Si de verdad no, prohibido hacer otro en su lugar: decirlo en la primera respuesta y parar, sin preguntar la personalidad, dibujar ni crear archivos. Solo se hace una alternativa si el usuario la acepta expresamente. Es una regla del usuario (`RULES.md`, «La IA no debe»).

0. **Preguntar la personalidad** si el usuario no la ha dicho: qué hace en cada estado. Lo que deje libre, inventarlo a partir de lo que es el gato.
1. **Originales en su sitio.** De un zip: `keyboard_standy` → `idle/1.svg`, `keyboard_frame1/2` → `teclear/1.svg` y `2.svg`. No se tocan nunca.
2. **Ver las piezas** (también las de `teclear`, que traen palma, ojos y boca abiertos). El PNG enseña cada una con su número; la última línea da el `marco`:
   `python3 libreto/gatolib.py piezas shell/assets/cat/keyboard/<gato>/idle/1.svg /tmp/piezas.png`
3. **Escribir `libreto/<gato>.py`** con la plantilla de abajo. Las piezas salen de `O('…')`, no se redibujan. Nuevo hay que dibujar poco: palma, ojos y bocas.
4. **Generar en una copia, revisar y mirar**, hasta que quede:
   `python3 libreto/<gato>.py <copia> && python3 libreto/gatolib.py revisar <copia> && python3 libreto/gatolib.py vista <copia> /tmp/hoja.png [estado…]`
   Con las piezas hechas ya salen todos los estados que faltan. Decidir entonces en cuáles merece la pena algo propio.
   Y el movimiento: `python3 libreto/<gato>.py <copia> fluido && python3 libreto/gatolib.py fluido <copia> /tmp/fluido.png`
5. **Subir el script y la carpeta entera del gato**, ya generada: los demás equipos la reciben hecha. Si cambia `gatolib.py`, `anima.py` o `zarpazo.py` hay que generarlos y subirlos todos (hay un test que avisa). La primera línea del script tiene que ser la de los demás (`python3 libreto/<gato>.py shell/assets/cat/keyboard/<gato> [estado…]`): de ahí sale su carpeta.
   **Generar con `python3 libreto/generar.py <gato>`** (también su zarpa), comprobar que git no marca los originales como cambiados y pasar `test_gato_estados.py` y `test_gato_fluido.py`. Jugoo lee los cuadros al elegir el gato: reiniciarlo o cambiar de gato y volver.
6. **Sus patas al teclear** (`patas/`, obligatorio: hay un test que lo exige a cada gato). Ver «Teclear» más abajo.
   `python3 libreto/<gato>.py <copia> patas && python3 libreto/gatolib.py patas <copia> /tmp/patas.png` (la copia necesita su `idle/1.svg`).
7. **Hablando** (`hablando/`, obligatorio, con su test). Ver «Hablar».
   `python3 libreto/<gato>.py <copia> hablando && python3 libreto/gatolib.py vista <copia> /tmp/habla.png hablando && python3 libreto/mirar.py habla <copia> /tmp/vivo.png` (la copia necesita también `patas` e `idle/1.svg`).
   **Su vida en reposo**: su ficha en `catlife.js` (obligatoria, con su test). Ver «Vida en reposo».
8. **Su zarpa** (`zarpazo/1.svg`, la que abre el workspace scratch): `python3 libreto/zarpazo.py shell/assets/cat/keyboard <gato>`. Sale de su `palma` con el brazo largo y las uñas; si se nota la muñeca, añadirlo a `MANGAS`. Sin ella sale la del explorador.
   **Si no tiene garras, que no arañe**: apuntarlo en `ABRE` (`shell/servicios/teclado/gatos.py`) con una apertura de `shell/qt/qml/stage/openings/`, o una nueva que salga de lo que es (un platillo que abduce, una cáscara que se rompe).

```python
from pathlib import Path
from gatolib import *
O = Original(Path(__file__).parents[1]/'shell/assets/cat/keyboard/<gato>/idle/1.svg'); K = '<color del contorno>'
class MiGato(Gato):
    defs, marco, cx = O.defs, O.marco, 172        # cx: centro de la cabeza, en coordenadas de dentro del marco
    borde, color1, color2 = K, '#FFD23F', '#FF4FA0'   # contorno y colores de notas, puntos y estrellas
    alza = 86                                     # cuánto sube la palma
    def cola(self, v): return G(f'rotate({v*6} 290 200)', O('1-3'))        # v de -1 a 1
    def cuerpo(self): return O('0 4')
    def apoyada(self, lado, alza=0): return G(f'translate(0 {-alza})', O('6-7' if lado < 0 else '8-9'))
    def palma(self, lado, alza, giro): ...        # pata levantada; gira desde el codo y llega al suelo (y ≥ 214)
    def cabeza(self, ojo, boca, mira, rubor): ... # ojo: calma abierto grande feliz cerrado · boca: w feliz abierta o
    def caras(self): ...                          # (cuerpo normal, cuerpo con ritmo) sin patas, para teclear; mejor con las caras de los originales de `teclear`
    def hablando(self): ...                       # el cuerpo sin patas: callado, sílabas y énfasis; el de serie usa `figura`
    # opcional: detras(**p) y delante(**p), lo que rodea la cabeza (disco, aura, sombrero)
    # opcional: reposo(), lo de idle/1 hecho con las piezas de aquí, si no es `self.figura()` tal cual
    # opcional: movido = {'pensar': dict(fino=4)}, cómo se mueve cada estado (ver «Estados por movimiento»)
    # opcional: saludar(), despedir()… devuelven la lista de cuadros; caminar() solo el bucle, y transformar() los 3 de antes
if __name__ == '__main__': MiGato.principal()
```

`self.cuadro(*encima, ojo=, boca=, mira=(dx, dy), giro=, x=, y=, izq=, der=, cola=, rubor=)` monta un cuadro entero; `izq`/`der`: número = pata apoyada, `(alza, giro)` = palma, `None` = sin pata. Lo que no conoce (`fase=`…) llega a `detras`/`delante`. `self.svg(…)` es lo mismo con piezas sueltas.

## Teclear: las patas sueltas

Es el estándar desde el 2026-12-27; los brazos por posturas, desde el 2027-01-01. La barra mueve cada pata con las teclas de su mitad del teclado (`shell/qt/qml/bar/CatPaws.qml`: tiempos y alturas, comunes a todos), y no alterna `teclear/1` y `2`, que se quedan de respaldo. En `<gato>/patas/`: `cuerpo` y `frenesi` (sin patas; el segundo sale al escribir con ritmo) y **cada brazo en varias posturas**, de la tecla hacia arriba: `izquierda` (igual que en `idle/1`), `izquierda-1`, `izquierda-2`…, una cada 0,13 de altura; `derecha`, igual.

**La regla: se tiene que ver al personaje moviendo SUS brazos.** El hombro no se mueve de su sitio, la mano no cambia de golpe y de debajo de la barra no sale nada que no saliera ya en reposo. Antes eran dos dibujos, apoyado y en alto, que se cambiaban de golpe (parpadeaba) y el de arriba subía entero desde el suelo: a Tux parecía que le salían otras dos aletas. Con las piezas hechas, `capas_patas` lo saca todo:

- **Brazos con hombro** (personajes): `capas_patas(q, cuerpo, frenesi, alza(brazo, baja, alta, self.apoyada))`, con `baja` y `alta` lo que lleva `brazo(lado, …)` tras el lado: codo, muñeca, giro y mano. Las posturas de en medio salen solas, y la mano se pone de canto justo cuando cambia. Si en reposo es un puño que tapa el brazo (`goku.py`, `julius.py`, `kira.py`, `lobo_oveja.py`), `entera=True`: sube tal cual hasta media altura.
- **Un brazo que solo gira** (`tux.py`): cualquier `pata(lado, u)` vale, con `u` de 0 (apoyado) a 1,3 (lo más alto, con ritmo); en `u=0`, clavado a `idle/1`.
- **Patas que salen del suelo** (los gatos): solo `caras()`. La apoyada es `apoyada`, la levantada `palma(lado, 100, 0)`; `capas_patas(q, cuerpo, frenesi, apoyada, arriba)` junta las puntas y funde el dorso en la palma mientras sube.
- **La palma no se alarga o enseña una raya en la muñeca**: `arriba(lado)` con `con_brazo(palma, color, borde)` (`morado.py`, `serafin.py`, `luchador.py`). La mano, centrada en 0,0.
- **Sin brazos** (`cc.py`): en el sitio de las patas, lo que salga del golpe (salpica abajo, pompas arriba), e `inclina` mayor para que se balancee el cuerpo. `inclina` también baja si el gato es muy ancho y se despega de la barra (`blanco.py`).
- **Patas que salen del cuerpo** (`blanco.py`, tumbado): brazo corto con el hombro hundido en el cuerpo y `recorre` menor (0,6). Con el brazo recto hasta el suelo parecían postes; al usuario le quedaron horribles. `inclina` y `recorre` se escriben solos en `patas/ajustes.json`.
- **Cada pata, un personaje entero** (`pulpitos.py`): `enteras = True`, y en `patas()` las capas `izquierda` y `derecha` son cada uno aplastado contra la tecla, `izquierda-1` y `derecha-1` en el aire (con `sube(lado, PASO, dibujo)`), y `cuerpo` lo que hay detrás (la hebra, con las puntas siempre tapadas). Como taparían al que habla, hablan ellos: `voces(self)` devuelve `izquierda-1`…, `derecha-1`…, tantos como cuadros tenga `hablando()`.
- **Lienzo más alto que 207** (`explorador.py`): vale, siempre que sea el alto de `idle/1` más 92.
- **Qué mirar en la hoja**: la 1.ª y la 2.ª columna, con las patas en el mismo sitio (es el paso del reposo a teclear); la 3.ª y la 4.ª, a medio subir: el brazo sigue saliendo de su hombro y es el mismo; las dos últimas, que al subir del todo no se vea dónde acaba ni se tape la cara.

## Hablar: el cuerpo habla y las patas siguen

Es el estándar desde el 2026-12-31, para todas las mascotas. Se ve mientras dice algo en su globo: el cuerpo es el que habla, y las patas son las mismas de teclear, así que **habla y teclea a la vez**. Se turnan el dibujo (`hablando/`) y la barra (`shell/qt/qml/bar/CatPaws.qml`).

**Lo que se dibuja**: `hablando(self)` devuelve de 5 a 7 cuerpos **sin patas**, con `self.dichos(cuerpo, cuerpo…)`. El orden importa:

| Cuadro | Qué es |
| --- | --- |
| el 1 | callado: la cara de `idle/1`. Sale entre palabras |
| los del medio | sílabas (3 o más). Salen **en cualquier orden** y duran una décima de segundo |
| el último | el énfasis, de vez en cuando: su gesto grande, el que se recuerda |

**Lo que pone la barra**, igual para todas y sin hacer nada: las palabras de una a cuatro sílabas, las pausas, no repetir boca, y **un mini rebote en cada sílaba** (más grande en el énfasis), que se suma al golpe de las teclas. Dura según lo largo del mensaje, y se calla si se cierra el globo.

- **Que hable a su manera**, no solo que abra la boca: el tapón que salta (CC), la hoja que sale (cúter), el cazo que brinca (dave), las orejas (bills), la cabecita de la cola que contesta (mutante). Apuntarlo en «Trucos ya cogidos».
- **Sin boca**: la voz es otra cosa. Una brasa en lo oscuro (átropos), luces dentro de la capucha (mago), el gas (CC).
- **Las sílabas, con los ojos de siempre**: a ese ritmo, unos ojos que cambian parpadean. Lo mismo con los colores. Guardarlo para el énfasis.
- **Que cambie la boca de verdad**: a 51 px se ven una `o`, una boca abierta y unos dientes; no una línea que se curva.
- **Sin rebote en el dibujo**: moverlo con `giro` de 2 o 3 grados y poco más. El énfasis sí puede subir la cabeza (`y=-8`).
- **Hay aire por arriba** (el lienzo es el de los demás estados, 262, más los 92 de debajo del suelo): el rebote estira un 10 %, así que lo más alto del énfasis, a 25 del borde.
- **Con brazos de hombro**, `busto(izq=(), der=())`: la misma llamada de su `patas()`.
- **De píxeles o de imágenes**: `isaac.py` y `pollito.py` escriben los suyos aparte; en el pollito, solo el pico, pintado encima.
- Quien tiene **otra forma** vuelve antes a la suya. Sin `patas/` no hay `hablando`.
- **Su voz**: cada boca que se ve suena (`shell/servicios/audio/voz.py`, sin archivos de sonido). Una mascota nueva ya tiene la suya, sacada de su nombre; para elegirla, una línea en `VOCES`: tono en Hz, garganta (menos de 1, cavernosa; más, chiquita), ronquera de 0 a 1, o `silba=True`. La de su otra forma, `"<carpeta>/otra"`.
- **Su nombre** sale del de la carpeta. Si lleva tilde o su otra forma se llama distinto, apuntarlo en `NOMBRES` (`shell/servicios/teclado/gatos.py`).

## Estados por movimiento (`fluido/`)

Dibujos sueltos que la barra mueve sin saltos (`bar/CatRig.qml`, 30 fps; 60 de paseo, en la caricia y en el saludo si la escena tiene 60 piezas o menos, y siempre en las tarjetas de Configuración). Hay dos maneras de hacerlos.

### La normal: salen de los cuadros

`Gato.fluido` pasa los cuadros de cada estado por `anima.py`: empareja cada trazo con el suyo de la pose siguiente, lo mueve, lo gira o lo escala, y si se deforma cambia de dibujo a medio camino. Ojos y bocas cambian de golpe; lo pequeño que flota (notas, corazones) se funde; las patas y manos que no estaban entran desde fuera. Para que empareje bien:

- **Cada cosa, en su grupo**: un brazo con su mano, una nota, un platillo. Una función que devuelve varios trazos sueltos acaba en `return G('', …)`, que en los cuadros no escribe nada y aquí los mantiene juntos. Sin eso la mano se queda flotando mientras el brazo se va.
- **Una cara que cambia, en su grupo** dentro de la cabeza (`cabecita` en `mutante.py`): si casi todos los trazos cambian, no reconoce la cabeza, y salen dos a la vez.
- **El mismo orden de pintado en todas las poses** y los mismos trazos. Lo que cambia de sitio en la lista se toma por otra cosa y salta. `gatolib.SUELTO` es cierto mientras se hacen piezas, por si el orden tiene que ser otro (los platillos de `simio.py`).
- **`reposo()` igual que `idle/1`**: es de donde salen y adonde vuelven `idle`, `caricia`, `pensar` y `bailar`. El de serie es `self.figura()`; si el original tiene otra cara (`serafin.py` con las alas cerradas, `mutante.py` con un ojillo cerrado), decirlo, o pega un salto.
- **Bucles que giran o andan**: acabar con `return vuelta(q)` en vez de `[q(i) for i in range(8)]`, y poner el estado en `movido` con `fino=4`. Así saca cuatro poses por cuadro y las patas siguen su curva. Entonces `i` llega con decimales: `if int(i) == 5`, `lista[int(i) % 4]`, y `salto(i)` en vez de `i % 2`.
- **`movido = {estado: dict(…)}`**: `fino`, `ms` (la vuelta), `pasos` (muestras), `quieto` (de 0 a 1, lo que se para en cada pose; 0,3), `corre` (no se para), `tolera` (cuánto puede fallar una forma; 5, 7 o 10 según las piezas que salgan). `None`: ese estado, por cuadros.
- **Qué mirar en la hoja**: manos o notas sueltas, algo transparente encima del cuerpo, y que la primera imagen de `idle` sea `idle/1`.

### A mano: `morado.py`

Cuando se quiere algo que los cuadros no cuentan (`fluido`, `vuelo`, `lunatico`, `planeta`, `cosquillas`, `hulahoop`). Se puede mezclar: `return super().fluido() | {'pensar': …}`.

- `fluido(self)` devuelve `{estado: (piezas, ms de una vuelta, muestras, ms de entrada y salida, golpes de música, una)}`; los tres últimos se pueden omitir.
- `Pieza(dibujo, *hijos, eje=(x, y), x=, y=, giro=, sx=, sy=, ve=)`: cada propiedad es un número o una función de `f` (0 a 1 en una vuelta). `grupo(...)` mueve varias juntas. Las coordenadas son las de siempre, de dentro del marco. Primero se pinta lo de detrás.
- Funciones hechas: `onda` (vaivén), `tramo` (va de un valor a otro y se para en cada uno), `curva` (no se para: para lo que vuela), `entre` (sí o no por ratos: ojos y bocas, con `corta=True`), `suave`.
- **`azar=(x, y)`** en una `Pieza`: se va de su sitio a saltos, cada vez a un lado distinto, hasta esa distancia. Lo sortea `CatRig` en cada vuelta y siempre acaba en su sitio (los ojos de `camaleon.py`). En la hoja sale quieta.
- **Los cuadros, fotos de las piezas**: `foto(piezas, f)` dibuja la escena en ese momento; así no hay que dibujar dos veces los estados hechos a mano (`fotos` en `camaleon.py`).
- **Cambiar de color**: la misma parte en varias paletas, una encima de otra, y `ve` en cada una (`piel` en `camaleon.py`). Para tomar el color de la barra no se pinta nada: se deja transparente, y vale con cualquier tema. Al borrarse, de atrás adelante; al volver, al revés, o se ve lo de detrás.
- **La vuelta tiene que cerrar**: el mismo valor en `f=0` y en `f=1` (hay test). Un giro puede acabar en 360, o en un paso exacto del dibujo (los cráteres, 24°).
- **`idle` empieza y acaba en la postura de `idle/1`**, porque se ve una vuelta entre pausas. `quieta=0` es lo que no sale en `idle/1`: aparece creciendo desde su `eje`.
- **`caricia` se ve una vez entera** (2,6 s en morado), aunque lo acaricien otra vez a medias. Para cambiar de postura (panza arriba): aplastar un grupo, cambiarlo por el otro con `corta` en el mismo instante y que rebote al salir.
- **`bailar` sigue el pulso de la música**: el quinto valor son los golpes que dura una vuelta (4). El golpe cae en `f` = 0, 1/4, 2/4…, y en los pares el gato está a la derecha, porque el balanceo lo añade el QML. Cada dos golpes tiene que volver al mismo lado. `ms` solo cuenta sin pulso (680 por golpe).
- **La mano**: brazo largo hacia arriba (hasta -300) y entrar y salir desde -340, o en barras altas se ve cortado.
- **`una`** (el sexto valor): no es un bucle sino una historia, y al acabar se queda en su final. Lo pone `mueve` en los saludos de 8 cuadros o más; los de 4 son un vaivén y dan vueltas.
- **Entrada y salida** (350 ms en `pensar` y `bailar`): se funde con el reposo solo. En los demás, 0.
- `ms` de `caminar`: los de su bucle por cuadros (8 × 120).
- **Pata que se levanta**: con brazo por debajo del suelo, o se ve dónde acaba.
- **Pierna que anda**: gira desde la cadera, y se encoge (`sy`) al ir hacia delante.
- **Que cueste poco**: lo que se mueve igual, en un `grupo` y no pieza a pieza. Montar una escena es ~1 ms por dibujo, y cada paso, ~10 µs por pieza a la vista. Medido en la barra entera, en % de un núcleo al bailar: 8 con 20 piezas (luchador), 10 con 44 (mago), 11 con 118 (cthulhu), 16 con 174 (demonio). `gatolib` intenta quedarse en 80 (`MUCHAS`); el test no deja pasar de 200, o de 300 en el saludo, que se ve de vez en cuando.

## Vida en reposo (`catlife.js`)

Desde el 2027-01-01 nadie se queda de piedra: entre un `idle` y el siguiente respira, parpadea, mira y mueve lo suyo, sin parar. El `idle` sigue siendo su momento; esto es lo que hay de fondo, y se retira solo en cuanto hace cualquier otra cosa.

**No se dibuja nada**: la barra deforma el `1.svg` que ya se ve, como una marioneta (`shell/qt/qml/bar/life.frag`). Solo se escribe su ficha en `shell/qt/qml/bar/catlife.js` (un test la exige a cada mascota, y otra para su otra forma: `"goku/otra"`). Los trajes usan la de la mascota.

- **Hasta 8 partes**: `parte([x, y, radio, radio], [eje], [[ritmo, segundos, {x, y, giro, sx, sy, luz}]])`, en unidades del dibujo (360 de ancho, el suelo en 207; 7 son un píxel de la barra). Los bordes de la parte son blandos, así que no hay costuras: que le sobre aire alrededor y no pise lo que no debe moverse.
- **Ojos**: `ojos(izq, der, rx, ry, piel, cuánto mira x, y, segundos entre parpadeos, entre miradas)`, o `ojo(…)` uno a uno. El párpado se pinta del color `piel`. `brasas(…)`, los que arden.
- **Ritmos**: `respira`, `mece`, `flota`, `late`, `maquina`, `paso`, y al azar `parpadea`, `mira`, `tic`, `golpea`, `levanta`; `cabecea`, el que se duerme. Mismo ritmo y mismos segundos en dos partes = van a la vez (la risa y el pompón). Segundos distintos = nunca se repite igual.
- **Que tenga alma y no moleste**: una sola cosa suya que se reconozca (la cola metrónomo de bauhaus, la cuchilla del cúter, los huesos del silbón) y lo demás, lento y pequeño: 4-6 de desplazamiento, 2-9 grados. Nada rápido que no pare.
- **Pixel art**: entera y de píxel en píxel (`isaac`, `paso` con `y: 7.06` y borde duro).
- **Cuesta** lo mismo para todas, unos 6-7 % de un núcleo entre Qt y el compositor: es un solo dibujo.

## Otra forma (`julius.py`)

Opcional. Un gato que al descansar se convierte en otro y se queda así. Basta con que tenga la carpeta `otra`; el motor (`_forma` en `animacion.py`) hace el resto:

| Carpeta | Qué es |
| --- | --- |
| `idle` | el cambio: se ve una vez, empieza en `idle/1` y **acaba igual que empieza `otra`** |
| `otra` | su reposo: se ve al llegar y luego como cualquier `idle`, quieto un rato (sin la `espera`) y una vuelta |
| `otra_patas` | sus manos de teclear, para teclas y clics: **aplaude**. Si falta, teclear lo devuelve a su forma |
| `otra_caricia` | si el clic es sobre él. Si falta, también lo devuelve |
| `volver` | el regreso, antes de cualquier otro estado. Corto (menos de 1 s): lo que se le pidió está esperando. Acaba en `idle/1` |

- Pasada la mitad de `idle` ya cuenta como la otra forma y vuelve por `volver`; si entonces se teclea, primero acaba de cambiar. Lo que se le pidió (saludo, paseo, despedida) empieza al llegar, entero.
- **Teclear aplaudiendo** (`otra_patas(self)`): cada tecla usa la mano que le toca, con la misma lógica que las patas (`CatPaws.qml`), pero en vez de bajar cruza hasta la otra, que espera quieta. Con las dos a la vez se encuentran en el medio. Devuelve `cuerpo`, `frenesi`, `izquierda` y `derecha` más `chispa` (120×120, lo que salta al chocar), con **las manos dibujadas abiertas, como en `otra/1`**, y sus ajustes: `palmas`, una por mano, con `eje` (el codo), `va` (cuánto se mueve y gira hasta la otra) y `chispa` (dónde suena). Que se paren palma con palma: si llega hasta el mismo sitio la tapa y parece una sola mano.
- **`espera`** (vale para cualquier gato): cuántas veces más que los demás tarda en empezar su `idle`. Multiplica lo de Configuración; va en `idle/ajustes.json` y lo escribe `gatolib`.
- **Que cambie al acariciarlo y no al descansar** (`goku.py`): `cambia = 'caricia'`. Entonces `idle` es un reposo normal y es `caricia` la que empieza en `idle/1` y acaba como empieza `otra`. Sin `otra_caricia`, acariciarlo otra vez solo lo devuelve.
- **Teclear con patas normales en la otra forma** (`goku.py`): `otra_patas` devuelve las seis capas de `capas_patas` y `{}` de ajustes, en el lienzo de 262 + 92.
- **«Cambiar de alma»** sale solo en su menú de clic derecho (`dos_almas` en `gatos.py`), también a los que se turnan; a quien cambia con una caricia, no. Cambia al momento, y si suena música o está pensando se queda en la que se le pidió hasta que acabe.
- En el script son estados como los demás (`otra(self)`…) y pueden ir por piezas: `idle` y `volver` con `una`.
- **Que sea el mismo y no dos**: algo no cambia nunca (la cara) y lo demás cambia por mitades (`relevo_`): el que llega se funde encima del que se va, que solo entonces desaparece, así no se transparenta el fondo. `mitad` dibuja medio contorno sin costura en el centro. La marca de la frente viaja de un lado al otro.

### Dos que se turnan (`santa_y_krampus.py`)

Lo de arriba es uno que cambia un rato y vuelve. Con un estado `cambio` son **dos en un cuerpo, y quien llega se queda**:

- `cambio` va de `idle/1` a `otra/1` y `volver` al revés; los dos con `una`, y aquí `volver` puede durar lo que haga falta. `idle` es un reposo normal. Sin `otra` y `volver`, `cambio` no cuenta.
- `suyos = ('bailar', 'despedir')`: los estados que hace el de la otra forma, de `saludar`, `despedir`, `pensar`, `caminar` y `bailar`; los demás son del primero. Si toca uno del que no está, primero cambia y luego lo hace entero.
- Reposo (`idle`/`otra`), teclear (`patas`/`otra_patas`), caricia (`caricia`/`otra_caricia`) y hablar (`hablando`/`otra_hablando`) los tienen los dos: así se responde al momento, sin cambiar.
- También cambia solo, en reposo, tras un rato o unas teclas y clics al azar (`TURNO_MS` y `TURNO_TOQUES` en `animacion.py`). Cargar una página (menos de `PENSAR_CAMBIA`) no lo hace cambiar.
- Al apagar hay 4,7 s para `cambio` y `despedir` juntos.
- Un método propio no puede llamarse como un estado (`cambio`, `otra`…): `gatolib` lo tomaría por él.

## Un armario (`tux.py`)

Opcional. El mismo gato con cosas puestas, que se va cambiando solo: **en cada `idle` se pone la siguiente**, y tras la última se queda sin nada. Las animaciones se hacen una vez.

- **Añadir una prenda a Tux**: una entrada en `ROPA`, con su dibujo en una percha (`cabeza`, `boca`, `cuello` o `panza`, en las coordenadas de él sentado de frente) y su `centro`. Nada más: sale en todos los estados, al generar. El orden de `ROPA` es el del armario.
- **En otra mascota**: `trajes = ('uno', 'dos')`. `gatolib` la dibuja entera una vez por traje, con `self.traje` diciendo cuál lleva (`''`, ninguno), en `<gato>/trajes/01_uno/`. Las piezas que no cambian con la ropa se leen de la carpeta del gato, así que cada traje ocupa poco.
- **Su `idle`** empieza con `self.traje` y acaba con el siguiente, y el cambio, **antes de la mitad**: si lo cortan pasada la mitad, el motor da por puesto el nuevo.
- Por piezas y a mano: cada prenda es una `Pieza` dentro del grupo que la lleva (`percha`), y la sigue sola. Los cuadros, con `foto`.
- Todos los trajes tienen los mismos estados y duran lo mismo; el que no, el motor lo ignora.
- De cuerpo entero, la misma prenda se recoloca por su `centro` (`lleva` en `panza_abajo`), sin dibujarla otra vez.
- `mirar.py empalmes <gato>/trajes/01_uno` comprueba también que el `idle` acaba como empieza el siguiente.

## Trucos ya cogidos

**Que no salgan del mismo molde.** Antes de dibujar, escribir en una frase el truco de cada estado y compararlo con los de aquí; al acabar, añadir los nuevos.

- **Caricia**: por un momento lo quieren y cierra los ojos; luego se acuerda de quién es y la mano sale con el contrato firmado; de Dante, la mano cabe entre las dos mitades del halo, que se cierra y vuelve a brillar; al irse se rompe y él la busca con la garra (satanas), la mano llega con una tirita, la toma entre las suyas y se va curada (jesus), para la mano con la aleta: sin permiso, nada; la mano vuelve con el carné de root (`#`) y se derrite (tux), la mano se le hunde en la lana, y en la lana se abren más ojos: no es un lobo, es la manada (lobo_oveja), le estiran el carrillo como un chicle y se ríe; le van al sombrero, lo sujeta y mira en serio (luffy), no se inmuta, le arden los ojos y se raya otra marca en el sombrero: te ha apuntado (silbon), encantado, y del saco sale una garra que también quiere la mano y él la mete para dentro; de Krampus, le caza la mano con la lengua y le da tres con las varas (santa_y_krampus), ella lo aparta para que la acaricien, la mano se le lleva un hilo, él se ríe un rato y la baja de un tirón (pulpitos), la mano se le lleva la cara pegada y se la devuelve del revés (rizos), se esconde y se le sube por la manga (biter), el pelo le parpadea en dorado hasta que estalla en Super Saiyan y la mano sale volando (goku), atrapa la mano en una esfera de tiempo parado y se acaricia él solo con ella; de Lucius, una palmada rebobina la mano antes de que lo toque (julius), le pone collar a la mano y le pide la patita (makima), bomba de humo y aparece colgado boca abajo (batman), esconde la hoja para no hacer daño y al irse la mano la saca de golpe (cúter), desaparece, la mano palpa el aire y lo tiene detrás (átropos), arde (serafín), muerde (demonio), se descoloca y acaba en corazón (bauhaus), se aplasta y se estira (blanco), cortocircuito y motor (ciborg), cosquillas panza arriba (morado), contagia la mano (mutante), despioja la mano (simio), convierte la mano en paloma (mago), la agitan y salta el tapón (CC), se traga la mano y deja la manga (cthulhu), deja de llorar y alza el corazón como un objeto recogido (isaac), se disfraza del color de la barra y vuelve colorado (camaleón), el stand convierte la mano en bomba y la detona (kira), le quitan el casco, para el tiempo y posa de espaldas (diego), le dan en el cazo, que suena como una campana (dave), le rascan la oreja, se derrite y luego disimula (bills), se pone roja, se tapa la cara y espía entre los dedos (kobeni), otro humor con cada chispazo (yoruichi), las pupilas se le dilatan hasta ser corazones (íride), su radiación para la mano, la deja en los huesos y la echa chamuscada (garou), le apilan mandarinas en la cabeza y se come una (capibara).
- **Bailar**: heavy: un cabezazo por golpe y cada una de sus tres caras el suyo; al cuarto, las tres, y salta el hielo (satanas), las bodas de Caná: un cántaro por golpe pasa de agua a vino, y al cuarto hay brindis y la oveja sale de uno (jesus), de distro en distro, literalmente: un salto por golpe y cae con otra puesta (tux), chasquea las mandíbulas como castañuelas y le salta la careta; al cuarto golpe se la levanta y le aúlla a la luna (lobo_oveja), Gear 5: pelo de nube, y sus puños contra la barra son los tambores (luffy), joropo de cuerpo entero con cara de entierro, dos huesos por maracas y la calavera de su padre cantando (silbon), pisotones con un pie de hombre y una pezuña, cadenas al aire y un cencerro que suena en cada golpe (santa_y_krampus), cuelgan de sus llaveros y se estrellan, un golpe por compás, hasta que a él se le sale un ojo (pulpitos), el pelo le salta, hace una pirueta y le cae en la cabeza a cada golpe (rizos), toca su caparazón como un grillo, con las patas de arco (biter), flexiones con la tortuga de Roshi encima: a dos manos, a una, a la otra y con palmada (goku), sus brazos son las agujas y marcan una hora por golpe (julius), al Joker, un golpe por compás con su onomatopeya, y al cuarto le basta un «¡BU!» (batman), no mueve un dedo: a la marioneta que mira, salta en sus cadenas (makima), parte en dos una nota en cada golpe (cúter), le da un golpe por compás a un rival con cabeza de bombilla y cuerpo de muelle (átropos), hula-hoop, bongos, robot con láseres, ecualizador, dúo con la cola, concierto de metal, platillos y cuerda (simio), dirige instrumentos que tocan solos (mago), lata bailarina con gafas y auriculares (CC), baila su sombra gigante (cthulhu), moscas en órbita y llanto de aspersor (isaac), un color por golpe y la lengua de matasuegras (camaleón), una pose de JoJo por golpe con su ゴ (kira), un WRYYYY que gana una letra por golpe (diego), girasoles que le hacen los coros (dave), danza egipcia con los brazos en escuadra (bills), llorando en una máquina de baile con sus flechas (kobeni), cambia de sitio en cada golpe y sale su doble de rayo (yoruichi), los ojos son altavoces que sueltan ondas hexagonales (íride), una técnica marcial por golpe: agua, tajos, puño nuclear y rayos gamma (garou), el cuello es un acordeón y la cara ni se entera (capibara).
- **Caminar**: baja una escalera que no se acaba y nunca llega más abajo, con una llama en el dedo (satanas), sobre el agua, con la oveja perdida a hombros y un pez detrás (jesus), de panza por el hielo, con dos crías detrás y la última al revés (tux), a cuatro patas, pegado a una ovejita que no se ha dado cuenta (lobo_oveja), sentado en el mascarón de su barco, con las olas pasando (luffy), más alto que las palmas, a zancadas por encima de los ranchos (silbon), arrastra un saco que patalea para no ir (santa_y_krampus), ella brinca y tira de la hebra, y él llega volando detrás y aterriza de cara (pulpitos), tieso, y el suelo se le va poniendo delante a placas (rizos), de perfil, en trípode, con una cría subida al lomo (biter), dos dedos a la frente, desaparece y de camino no se ve nada (goku), lleva de la mano al niño que fue (julius), las manos a la espalda y dos huskies a su mismo paso, sin correa (makima), planea bajo la capa hecha un ala delta (batman), tumbado, surcando la barra con la hoja por delante (cúter), planea con las alas abiertas y deja polvo (átropos), cuatro patas, juguete con ruedas, botes, patas de araña, sobre un planeta, tentáculos, volar, de liana en liana (simio), alfombra voladora (mago), tumbada y a chorro de espuma (CC), pisotones que agrietan el suelo (cthulhu), disparando lágrimas (isaac), a tirones con el color corriéndole por el lomo (camaleón), paseando con el bocadillo y el stand flotando detrás (kira), de pie en una apisonadora que empuja The World (diego), segando con un cortacésped (dave), detrás de un flan que flota (bills), al volante de su coche (kobeni), gato negro al galope con estela de rayo (yoruichi), a cuatro patas con la mirada clavada mientras anda el cuerpo (íride), cae en picado de un portal al siguiente (garou), montado en un cocodrilo (capibara).
- **Transformarse**: la melena se le enrosca y queda una serpiente abrazada a una manzana mordida (satanas), la barra se vuelve agua, se hunde hasta los ojos y sale de pie encima (jesus), se tira de panza, rebota y la barra se hiela (tux), una bola de lana con cremallera, y dentro dos ojos (lobo_oveja), coge aire y se infla como un globo (luffy), se estira hasta que solo se le ven las piernas, con un rancho entre los pies (silbon), se mete él también en el saco, y el saco echa a andar (santa_y_krampus), se destejen en dos ovillos con ojos (pulpitos), se pliega en un cubo con su cara (rizos), panza arriba con las patas encogidas, como un bicho muerto (biter), se deshace en líneas de luz (goku), la esfera de un reloj se cierra delante y gira como una puerta (julius), su propio ojo lo llena todo (makima), el gancho se lo lleva hacia arriba (batman), un tajo cruza la escena (cúter), se deshace en polillas que se juntan en otra forma (átropos), rayo que lo absorbe (alien), catalejo con ruedas (bauhaus), espagueti (blackhole), bola de masa (blanco), patas que lo izan (ciborg), envuelto en sus alas (demonio), bajo el sombrero (explorador), bíceps y salto (luchador), siesta en un planeta (morado), masa de ojos (mutante), voltereta hecho bola (simio), peonza envuelto en la túnica (mago), caramelo de menta y explosión de espuma (CC), una ola que lo tapa (cthulhu), el pie de mamá lo aplasta (isaac), mancha de pintura (camaleón), detonación con calavera (kira), le cae la apisonadora encima (diego), tira del arranque y lo tapa el humo (dave), la cola lo envuelve como a una momia (bills), su coche se le echa encima de frente (kobeni), le cae un rayo y sale el gato (yoruichi), se cierra un obturador (íride), estallido de luz (serafín), abre un portal en el suelo y se deja caer (garou), se lo come un cocodrilo de un bocado (capibara).
- **Despedir**: se abre una luz arriba, alarga la mano y se le cierra; queda la última pluma blanca (satanas), parte el pan, se vuelve luz y quedan tu mitad, una lámpara y la oveja dormida (jesus), saca el último arenque, se aguanta las ganas y lo deja escrito en la terminal, `$ ><>`: es el que se come al volver (tux), una cordera se le arrima, suena el cencerro y ya no hay cordera; se quita el disfraz, que queda vacío junto al cencerro (lobo_oveja), deja su sombrero en la barra y, de espaldas, alza el brazo con la X (luffy), un perro lo espanta, queda el sombrero solo, la nota se achica y debajo se encienden dos ojos (silbon), apaga una a una las luces que le cuelgan de cuerno a cuerno, se queda en dos ascuas y deja un carbón con moño (santa_y_krampus), el llavero los pesca y quedan colgados de la misma argolla, dormidos uno contra el otro (pulpitos), se desmonta en piezas y queda la cabeza calva guiñando junto a su peluca (rizos), muda la piel, se va blando y pálido y en la cáscara quedan dos ojitos (biter), se va en la nube Kinton y quedan su bastón y la bola de cuatro estrellas (goku), rebobina el atardecer para decir adiós otra vez y queda su mano junto al sol (julius), la abrazan sus perros y vuelve de niña, dormida entre ellos (makima), se va de espaldas y queda en su gárgola frente a la luna (batman), parte su última cuchilla y la deja clavada (cúter), tapa la luz con el ala y queda el farol apagado con una polilla (átropos), infierno, metal fundido con el pulgar, charco, constelación, tres formas, el ojo olvidado, la cáscara de plátano, la túnica vacía con el conejo, botella arrugada con los ojos en el charco (CC), se hunde y quedan los ojos bajo el agua (cthulhu), salta por la trampilla y queda la mosca (isaac), dormido hecho una espiral (camaleón), el tiempo va hacia atrás y queda un reloj con orejas (kira), se va con el tiempo parado y queda el casco entre cuchillos (diego), una mano de zombi lo entierra y brota una planta junto al cazo (dave), lanza una bola de fuego y queda un cráter con su aro (bills), entrega la renuncia y queda la carta con su horquilla (kobeni), se va en un relámpago y quedan sus huellas humeando (yoruichi), fogonazo y queda su foto (íride), enseña el puño del tiempo y se vuelve estatua de sal (garou), la alfombra roja se lo lleva enrollado (capibara).
- **Pensar**: ajedrez contra alguien que no se ve, con el halo entero en su rey: le deshace la jugada silbando, y se la deshacen a él (satanas), dibuja un pez en la arena, el viento se lo borra y de paso se lleva a la oveja (jesus), pesca en un agujero en el hielo: un disquete, una bota, y vuelve a echar la caña (tux), las fases de la luna le dan la vuelta: con la nueva es una oveja muerta y con la llena manda el lobo (lobo_oveja), la cabeza le da cuerda al cuello, se pone rojo, echa humo y se desenrolla de golpe (luffy), cuenta los huesos a silbidos, y el que falta lo muerde la calavera de su padre (silbon), una lista sin fin, bueno, malo, bueno…, y con cada malo le cambia la cara (santa_y_krampus), figuras con la hebra: él hace un corazón y una estrella, y ella los convierte en corazón roto y calavera (pulpitos), una carrera de obstáculos de muñecos que saltan por encima de su pelo (rizos), una cinta transportadora le trae engranajes y circuitos y los mastica (biter), todos levantan la mano y le mandan energía a una genkidama que se va llenando (goku), las hojas de su grimorio sin tapas le dan vueltas y se enciende la que pasa por delante (julius), la cuenta atrás de una película y un abrazo que le saca una lágrima (makima), el batarang da la vuelta y lo caza sin mirar (batman), corta una tira de papel sin fin (cúter), un farol se mece como un péndulo y lo sigue con los ojos (átropos), máquina de escribir de la que salen hojas (simio), libro que pasa hojas con runas alrededor (mago), pajita en corazón (CC), estrellas que casi se alinean (cthulhu), el D6 que tira una y otra vez (isaac), se prueba pieles (camaleón), un tanquecito les da vueltas y lo sigue con la mirada (kira), reloj de arena que se para a media caída y se da la vuelta (diego), palomitas en el cazo (dave), planetas en fila que deshace con la mano (bills), una madeja de nervios da vueltas (kobeni), persigue una espiga a zarpazos (yoruichi), luces desenfocadas en órbita y un ojo se abre cuando el otro se cierra (íride), repasa katas con los ojos cerrados y estelas de estrellas (garou), en su bocadillo solo pasa una planta rodadora (capibara).
- **Hablando**: susurra y la grieta se abre con cada palabra; en la que importa sonríe y sus otras dos caras gritan la verdad por detrás; de Dante, tres bocas que no se ponen de acuerdo (satanas), cada sílaba brota como una semilla y la más fuerte abre un lirio (jesus), con la boca llena: la cola del arenque le aletea en cada sílaba y al final se le escapa entero (tux), habla el lobo por debajo y la oveja ni se entera; al final la careta se abre como una visera (lobo_oveja), la boca se le estira más que la cara, a lo ancho y a lo alto, y al final su risa (luffy), silba: con la nota grande él está lejos y con la chica está encima (silbon), a carcajadas, y en la última se le escapa un ojo del otro; Krampus se traga la lengua para cada palabra (santa_y_krampus), uno empieza la palabra y el otro la termina, la hebra vibra con la voz, y al final se gritan a la vez (pulpitos), solo le brincan el pelo y la calcomanía de la cara, que se le tuerce (rizos), mastica las palabras con cuatro mandíbulas (biter), contento, y más al final, con los ojos cerrados (goku), le brillan los ojos como estrellas (julius), no mueve más que los labios y acaba con los ojos encendidos (makima), entre dientes, y se le escapan murciélagos (batman), la hoja sale un clic con cada sílaba (cúter), una brasa que tiembla en lo oscuro y las antenas (átropos), una boca que también mira, y las alas (serafín), le arde la boca y escupe fuego (demonio), cada sílaba es una forma geométrica (bauhaus), se estira y se aplasta (blanco), le parpadea la antena y se le cruza un cable (ciborg), cada pupila a lo suyo y la estrella de la cola bate el compás (morado), contesta la cabecita de la cola (mutante), uh, uh, ah, ah con las cejas (simio), luces dentro de la capucha (mago), salta el tapón y el gas es la voz (CC), las palabras se abren paso entre los tentáculos (cthulhu), cada sílaba, una lágrima (isaac), un ojo te mira y el otro va por libre, y se pone colorado (camaleón), Killer Queen le hace eco (kira), presume y The World solo abre la boca para el WRYYY (diego), farfulla y el cazo le brinca (dave), hablan las orejas y al final bosteza (bills), tartamudea, suda y rompe a llorar (kobeni), mueve las orejas y guiña (yoruichi), las pupilas son diafragmas que se abren con la voz (íride), frío, y al final los ojos rojos (garou), la cara ni se entera: habla la espiga y se le caen las gafas (capibara), el anillo le sube y baja como un sombrero (alien), el salacot le brinca (explorador), la voz es luz (blackhole), se presenta como en el ring (luchador).

## Para que quede bien

- **Se ve a 51 px de ancho.** Decide la columna derecha de la hoja, no el dibujo grande. Cambian de verdad: ojos, boca abierta, patas levantadas, giro de la cabeza y algo que aparece encima. No se ven: pupilas que se mueven 3 px, detalles de menos de 6 px.
- **Una idea por gato**, sacada de lo que es, y que se repita en varios estados (el agujero negro nace de un punto, se traga una estrella y al irse cae en sí mismo). Eso es lo que lo distingue de las coreografías de serie.
- **Lienzo**: 360×207 en idle/1; en los demás 360×262 (`TOP` = 55 de aire arriba). El suelo es el borde de abajo. Más alto que eso encoge al gato en barras bajas.
- **Bordes**: dentro del marco se ve más o menos de x = -13 a 369. La palma izquierda es lo que antes se sale: giros de -7 a 17, no simétricos.
- **Bucles**: usar `i/n` (y `vuelta(q)`, para que el movimiento saque más poses) para que el último cuadro enlace con el primero. Lo que gira en un aro no puede avanzar más de medio hueco por cuadro o parece que va al revés; una marca más grande que las demás lo evita.
- **Caminar**: la pata va hacia delante en el aire y hacia atrás apoyada (al revés parece que patina), y el suelo se mueve a la velocidad de la pata apoyada. Las cuatro patas, desfasadas un cuarto de vuelta.
- **Transformarse**: `transformar(self)` devuelve justo 3 cuadros. El 1 parte del gato en reposo, el 2 es el truco y el 3 ya es casi el que camina, con algo de rebote. Al salir no se mueve del sitio mientras tanto; al llegar aún avanza durante el 3 y se para justo al salir el 2. **El 1 y el 2 son también cómo se va y cómo llega al cambiarlo por otra mascota** (`CatSwap.qml`): se va 1 → 2 → humo, y llega del humo 2 → 1 → reposo. El 2 tiene que entenderse solo, sin haber visto el resto. Hacia la izquierda se refleja a partir del 2, así que ese tiene que ser el que menos se parezca al reposo: tapa el giro. `dentro(cuadro)` saca el dibujo de un cuadro hecho y `aplasta(sx, sy, …)` lo deforma desde el suelo: el 3 suele salir de `self.caminar()[0]`.
- **Contornos de varias capas**: `capas([d1, d2…], colores, relleno)` pinta todas las formas capa a capa y salen fundidas en una silueta, sin costuras.
- **Al flotar** (nacer, irse, volar) usar solo cabeza y cola: el cuerpo termina en una base plana.
- **Solo SVG sencillo**: Qt no pinta bien filtros, máscaras ni recortes; `revisar` avisa. Para el brillo, degradado radial.
- **Lo que va detrás se pierde**: la cabeza y las alas tapan casi todo el lienzo. Fuego, brazos o auras tienen que asomar por los lados y por arriba, y encoger lo que los tape.
- **Mirar los gestos con malicia**: una mano dibujada con un brazo fino parecía una peineta.
- **Ya hechos en `gatolib`**: `llamas`, `mano` (la que acaricia; con `giro` entra por el lado), `silueta` (un solo color; con `engorda`, el aura de color de los originales: ver `aura` en `demonio_negro.py`), `estrella`, `corazon`, `nota`. El destello está en `serafin.py`; la caminata a cuatro patas, en `blackhole.py` y `demonio_negro.py`.
- **Transformarse en más de 3 cuadros** (`goku.py`): `transicion = 6`, y `transformar()` devuelve esos. Se gira en el penúltimo, que es el que menos se tiene que parecer al reposo. `prisa = 5` cruza la barra cinco veces más deprisa.
- **Un paseo que no se ve** (`invisible` en `goku.py`): cuadros vacíos, y en `fluido` una pieza con `ve=0` (una escena sin piezas no vale).
- **Abrir el scratch con un rayo y no de un zarpazo** (`goku.py`): su color en `RAYO` de `zarpazo.py`, y `zarpa` son las dos manos. La bola y el rayo los pone `qml/stage/Beam.qml`.
- **Brazos que se doblan** (`flexiones` en `goku.py`): se dice dónde están el hombro y la mano y se calcula el codo.
- **Flequillo con contorno** (`PUNTAS` en `goku.py`): el filo, solo en las puntas; si da la vuelta entera, parece un casco.
- **Aplastar y estirar**: `mueve` en `blanco.py` deforma los puntos del trazo y no el dibujo, así el contorno no cambia de grosor.
- **Originales sin marco** (`marco = ''`: bauhaus, morado, mutante) llegan casi al borde: la palma va algo metida hacia dentro y la cola solo se ladea hacia el gato.
- **Sin original** (`simio.py`): `idle()` y `teclear()` devuelven también los cuadros que en los demás no se tocan. `teclear` va en un lienzo de 360×299 con el suelo en 207; `idle/1`, en 360×207.
- **Colgado de algo**: la mano se queda fija en su liana y es el cuerpo el que pasa por debajo; con el brazo de largo constante, el vaivén sale solo. Los brazos, detrás de la cabeza: por delante le cruzan la cara.
- **Manos con dedos y pulgar**: la zarpa usa `manaza` (`gatolib`), que pone cada dedo debajo de su uña; el brazo lo dibuja `zarpa(x, y)` en el script de cada uno, y se apunta en `RAROS` de `zarpazo.py`.
- **Sin cara** (`mago.py`): los gestos los hacen la abertura (se corre, se abre, se cierra), la punta de la capucha y las manos. Lo que asoma de lo negro hace de cara.
- **Ojos que sonríen sin boca** (`ojo` en `cc.py`): el párpado de abajo sube en arco y el lagrimal no baja más que el rabillo (si baja, parece enfadada). Nada de rayitas debajo: en pequeño son bocas tristes; mejor rubor. Las pestañas, claras si el fondo es oscuro.
- **Ojos grandes con el iris a medio tapar** (`ojo` en `iride.py`): como Qt no recorta, lo que el iris se sale del ojo lo tapa un marco del color de la cara con `fill-rule="evenodd"`, y el párpado va encima. La pupila solo se escala y las láminas solo giran, así `anima.py` las mueve sin sacar dibujos de más.
- **Personaje oscuro** (`garou.py`): el contorno, claro, y así se ve en la barra oscura y en la clara; lo que va detrás (hombreras, cintas), con el filo más apagado, o a 51 px compite con la cara.
- **Entrar y salir por portales** (`caida` en `garou.py`): Qt no recorta, así que al salir crece con los pies puestos en el portal, y al entrar avanza por su propio eje y lo tapa el borde de la barra. Dos copias desfasadas cierran el bucle.
- **Una mano que cambia de aspecto a mitad** (`visita` en `garou.py`): la manga siempre igual y la mano en un grupo aparte, o `anima.py` la toma por otra y se va y vuelve.
- **Algo que sale y entra** (la hoja de `cuter.py`): se pinta detrás del cuerpo y solo se desliza; no hace falta recortar y `anima.py` la mueve sin saltos.
- **Una cinta sin fin** (`papel` en `cuter.py`): marcas iguales que recorren todo el camino en una vuelta, cada una con su fase y borrándose en las puntas; si solo avanzan un hueco, no cierran.
- **A oscuras** (`apaga` en `atropos.py`): el mismo dibujo en casi negro con el filo justo, y los ojos encendidos encima.
- **Estatua o piedra** (`sal` en `garou.py`): los mismos colores al revés, por partes con `salado`.
- **Pelo y piel** (`piel` en `julius.py`): pasa por unos puntos y saca el borde a mechones, redondos o en pico. Una sola pieza, sin sumar trazos.
- **Tentáculos** (`tentaculo` en `cthulhu.py`): largo, giro y serpenteo; con `fase=i/n` el bucle enlaza solo.
- **Halos y niebla**: degradados radiales en `defs`, y que no lleguen al borde del lienzo o se ve el corte.
- **Doblar, hinchar o arrugar algo entero**: `pose` en `cc.py`, los puntos pasan por una función y el trazo no cambia de grosor.
- **Zarpa que no es una pata**: apuntarlo en `SIN_UNAS` de `zarpazo.py`; las puntas, en ±40 y ±14, donde se abren los rasgones.
- **Manos cerca de la cara** (bailar de `bills.py`): del mismo color que la piel se pierden; sacar el codo y que apunten hacia fuera.
- **Mano sin uñas en la zarpa**: `manaza` y apuntarlo en `SIN_UNAS` (`kobeni.py`).
- **Un halo detrás de la cabeza** tiene que ser más ancho que el pelo (rx 118 en `halo` de `yoruichi.py`), o no se ve.
- **Galope** (`galope` en `yoruichi.py`): las patas de delante y las de atrás se abren y se juntan a la vez, con el lomo arqueándose; dos zancadas por vuelta.
- **Un dedo levantado** solo, en pequeño, parece una peineta: mejor una varita.
- **Patas largas y rectas hacia arriba parecen dedos**: hacerlas cortas y con almohadillas.
- **Colores para fondo claro y oscuro**: algo casi negro (una silueta, un hilo) desaparece en la barra oscura; mirar las dos franjas de la hoja.
- **Originales con aura**: si las primeras piezas son el dibujo entero en un color, es el aura; las buenas son las de la segunda mitad.
- **Pixel art** (`isaac.py`): rejilla de 51×37, así a 51 px cada píxel del dibujo es uno de la pantalla. El original se saca muestreando el centro de cada celda del PNG. Nada de giros ni escalas suaves: mover por píxeles enteros y `aplasta` propio (vecino más próximo). Qt no respeta `crispEdges`: un fondo oscuro con toda la silueta y un filo fino en cada color tapan las costuras. Sirve para cualquier otro personaje pixelado.
- **Dos personajes** (`kira.py`): el de detrás, más alto y a un lado, con un filo claro de aura para que no se pierda en la barra oscura; al teclear, cada uno lleva una mano. Las cabezas, separadas: a 51 px es lo único que se distingue.
- **Otro dibujo de cuerpo entero a mitad de un estado** (de espaldas, en `pose` de `diego.py`): dos grupos, el de frente y el de espaldas; uno se estrecha (`sx` a 0) y el otro se abre en el mismo instante, y parece que gira sobre sí mismo.
- **El mismo dibujo en gris o en negativo**: `gris` y `negativo` en `diego.py` cambian los colores del SVG ya hecho.
- **Ruedas**: vistas de lado parecen de moto; un rodillo necesita que se le vea lo ancho (`cilindro` en `diego.py`).
- **Brazos que suben desde el suelo al pasar por `anima.py`**: el hombro tiene que empezar por debajo de y = 192 (se miden los puntos, sin el grosor), o aparecen y desaparecen de golpe en vez de subir. Y si `anima.py` toma un brazo por el otro (se va el que estaba quieto), darles nombre: `<g class="brazo-1">` solo con `gatolib.SUELTO`, como `brazo` en `dave.py`. En cuerpo entero, donde el brazo es pequeño y no llega al suelo, se funde y deja uno fantasma: los trazos del brazo sueltos, sin grupo, y la mano en el suyo, cambiando de mano lo menos posible (`bz` en `kobeni.py`).
- **De pie, con pies** (`isaac.py`, `explorador.py`): `idle/1` en el lienzo de 262, y entonces `teclear` y `patas` en el de 354.
- **Teclear sin patas pero con recorrido** (`isaac.py`): `izquierda` es la salpicadura, `izquierda-1` la lágrima, que sube hasta la mejilla, y `recorre` 1,5 (el tope es 2).
- **Ojos sin brillo** (`iris` en `makima.py`): cuatro discos de dos colores muy distintos se leen como anillos a 51 px; más finos se funden. Sin el puntito blanco, la mirada inquieta. La pestaña, fina en el lagrimal: gruesa ahí, parece enfado.
- **Un párpado que se queda a medias al acabar** (`cabeza` en `makima.py`): `anima.py` da por buena la forma de otro ojo parecido. El grupo de los ojos, con el nombre del ojo como `class` (solo con `gatolib.SUELTO`). Lo mismo con dos personajes iguales que se cambian el sitio (`perro`).
- **Ponerle algo a la mano que acaricia** (el collar de `makima.py`): va siempre en su grupo, encogido a 0,01 hasta que toca, y la mano se mueve con `translate` y no cambiando sus puntos.
- **Patas de insecto** (`pata` y `arco` en `biter.py`): si una pata solo cambia de puntos, `anima.py` le despega la uña o la aplasta a medio camino. Si gira mucho, articularla con grupos que giran en la cadera y en la rodilla; si cambia poco, `tolera` más bajo en ese estado.
- **Insecto de frente** (`biter.py`): con las rodillas altas y el caparazón asomando solo por arriba parece una araña; el caparazón, más ancho que la cabeza, y las rodillas por debajo de él.
- **Una cara que da la vuelta a la cabeza** (`gira` en `rizos.py`): la cara entera es un grupo que se corre y se estrecha según los grados, y desaparece al llegar al borde; sin recortes.
- **Algo que es lo mismo en las dos formas** (`mitad_halo` en `satanas.py`): la misma pieza en el mismo sitio de los dos, y solo cambia el filo (cálido o frío). Es lo que dice que son uno.
- **Dos dibujos de la misma cara** (perfiles de `lado_base` en `satanas.py`): en `silueta`, con los ojos y la boca encendidos, valen de sombra de otro sin dibujar nada.
- **Partir algo por la mitad**: dos piezas con el dibujo entero y una `<mask>` cada una (`MASCARA` en `santa_y_krampus.py`), dentro de la propia pieza. `clip-path` no lo pinta QtSvg; las máscaras, desde Qt 6.7.
- **Pelo de cabra** (`mechones`): cada mechón, largo y caído, con dos rayitas de buril, en filas de abajo arriba. Lo oscuro lleva un filo claro por fuera para que se vea en la barra negra.
- **Tejido** (`granos` y `campana` en `pulpitos.py`): cada punto es un trazo corto, inclinado y de punta redonda, en vueltas que se estrechan hacia los lados, sobre un fondo más oscuro. Todos los de un tono van en un solo `path`. Quitando vueltas por arriba queda a medio tejer.
- **Algo que une a dos que se mueven** (`hebra` en `pulpitos.py`): `coronilla` calcula dónde queda la cabeza con ese movimiento, y la hebra gira y se estira entre las dos. Tensa es otro dibujo, recto: aplastando la que cuelga, adelgaza.
- **Personaje de bloques** (`rizos.py`): con todo rígido, `monta` da las piezas en reposo y cada estado solo cambia sus funciones; `idle/1` es `foto` de lo mismo, y los empalmes salen exactos.
- **Filo de dos luces** (`FILO` en `silbon.py`): un degradado `userSpaceOnUse` como color del trazo, morado a un lado y naranja al otro. Vale para lo oscuro en la barra negra, y `anima.py` lo mueve sin problema.
- **Brazos y piernas que llegan a un sitio** (`miembro` en `silbon.py`): se dice dónde está la punta en cada momento y salen los giros de los dos huesos, como piezas. El pie que pisa, a la misma velocidad que el suelo.
- **Que se acerque** (`s` en `busto` de `silbon.py`): crece solo el cuerpo y no lo que lleva a los lados, o se corta en el borde; con un sombrero así de ancho, 1,12 como mucho.
- **Una cabeza que da vueltas con sombrero redondo** (`cavila` en `luffy.py`): el sombrero no se mueve; solo la cara se corre y se estrecha, y detrás está siempre la nuca.
- **Otro aspecto solo en un estado** (`tambores` en `luffy.py`): las mismas piezas con `replace` de colores (`cuerpo`, `orejas`, `puno`) y pelo nuevo. No hace falta otra forma.
- **La mano que acaricia por un lado** (`mano` con `giro`): el brazo sale por donde apunta; entrando por la izquierda, `giro` negativo, o cruza la cara.
- **Una careta encima de otra cara** (`careta` y `lobo` en `lobo_oveja.py`): los agujeros van en el mismo trazo con `fill-rule="evenodd"`, y los ojos son de la cara de debajo; al levantarla se quedan con su dueño. Para abrirla como una visera basta con aplastarla en alto desde la frente.
- **Una mano que se vuelve otra en el mismo brazo** (pezuña y garra en `lobo_oveja.py`): manga idéntica en las dos poses y la mano en pocos trazos (6), o `anima.py` cree que es otro brazo y lo saca desde abajo.
- **Si `mirar.py empalmes` avisa al acabar**, bajar `tolera` en ese estado: `dict(tolera=(2, 3, 5))`.
- **Un grupo vacío** (`G('', '')`) da «pieza vacía» en `fluido` aunque los cuadros salgan bien.
- **Brazo con codo que va donde se le diga** (`brazo` en `jesus.py`): se da la muñeca y salen los dos giros; el contorno de los dos huesos va en una pasada y el relleno en otra, sin costura en el codo. El hombro, por debajo del suelo (y = 238), o en reposo asoma como un aro.
- **Piezas que en reposo no están a giro 0** (un brazo): `reposo={'giro': …}`. Y en `pensar` y `bailar`, los ojos, la boca y las manos de `idle/1` tienen que estar aunque no se vean (`ve=0`), o al volver al reposo falta la cara. `empalmes` no mira esos dos estados.
- **Un halo pegado al pelo son unos auriculares**: disco lleno, más ancho que la melena, y la cruz por dentro del aro.
- **Coste**: cada cuadro se pinta al tamaño de la barra; `revisar` da una idea, y lo normal son 3-10 ms.

Los avisos de recorte son un error salvo que algo entre o salga a propósito (un rayo, un brazo, el viento).
`revisar` no juzga si la animación se entiende ni si el movimiento tiene sentido: eso, mirando la hoja.

## Quién falta

Nadie: todos los gatos tienen sus nueve estados y, menos isaac (pixel art), los cinco que van por movimiento (el goku de antes lo borró el usuario; el de ahora es otro, de cero).
El «pensar» de alien y explorador todavía acaba en una idea; los demás ya son bucles.
