# GATOS — cómo crear un gato o sus estados

`gatolib.py` pone el lienzo, las coreografías de los estados, la hoja de vista y el revisor. De cada gato solo se escriben sus **piezas** y los estados donde quiera personalidad propia. Ejemplos: `luchador.py` (el mínimo, solo piezas) y, con personalidad propia, `blackhole.py`, `serafin.py`, `demonio_negro.py`, `bauhaus.py` (plano y sin contornos), `blanco.py` (original en PNG, redibujado), `ciborg.py`, `morado.py` y `mutante.py`. (`alien.py` y `explorador.py` son anteriores y llevan todo dentro: no copiar de ahí.)

## Pasos

0. **Preguntar la personalidad** si el usuario no la ha dicho: qué hace en cada estado. Lo que deje libre, inventarlo a partir de lo que es el gato.
1. **Originales en su sitio.** De un zip: `keyboard_standy` → `idle/1.svg`, `keyboard_frame1/2` → `teclear/1.svg` y `2.svg`. No se tocan nunca.
2. **Ver las piezas** (también las de `teclear`, que traen palma, ojos y boca abiertos). El PNG enseña cada una con su número; la última línea da el `marco`:
   `python3 libreto/gatolib.py piezas shell/assets/cat/keyboard/<gato>/idle/1.svg /tmp/piezas.png`
3. **Escribir `libreto/<gato>.py`** con la plantilla de abajo. Las piezas salen de `O('…')`, no se redibujan. Nuevo hay que dibujar poco: palma, ojos y bocas.
4. **Generar en una copia, revisar y mirar**, hasta que quede:
   `python3 libreto/<gato>.py <copia> && python3 libreto/gatolib.py revisar <copia> && python3 libreto/gatolib.py vista <copia> /tmp/hoja.png [estado…]`
   Con las piezas hechas ya salen todos los estados que faltan. Decidir entonces en cuáles merece la pena algo propio.
5. **Generar en `shell/assets/cat/keyboard/<gato>`**, comprobar que git no marca los originales como cambiados y pasar `test_gato_estados.py`. Jugoo lee los cuadros al elegir el gato: reiniciarlo o cambiar de gato y volver.
6. **Su zarpa** (`zarpazo/1.svg`, la que abre el workspace scratch): `python3 libreto/zarpazo.py shell/assets/cat/keyboard <gato>`. Sale de su `palma` con el brazo largo y las uñas; si se nota la muñeca, añadirlo a `MANGAS`. Sin ella sale la del explorador.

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
    # opcional: detras(**p) y delante(**p), lo que rodea la cabeza (disco, aura, sombrero)
    # opcional: saludar(), despedir()… devuelven la lista de cuadros; caminar() solo el bucle, y transformar() los 3 de antes
if __name__ == '__main__': MiGato.principal()
```

`self.cuadro(*encima, ojo=, boca=, mira=(dx, dy), giro=, x=, y=, izq=, der=, cola=, rubor=)` monta un cuadro entero; `izq`/`der`: número = pata apoyada, `(alza, giro)` = palma, `None` = sin pata. Lo que no conoce (`fase=`…) llega a `detras`/`delante`. `self.svg(…)` es lo mismo con piezas sueltas.

## Los estados

Los tiempos están en `RITMOS` (`servicios/teclado/animacion.py`), iguales para todos los gatos.

| Estado | Cuadros | Tiempo | Qué hay que contar |
| --- | --- | --- | --- |
| idle | 4-7 | 500 ms, y 4 s quieto en el 1 | algo pequeño y vuelta a la calma. El último debe parecerse al 1. Lienzo de 207, o de 262 si necesita aire por arriba (el 1 se queda en 207) |
| saludar | 4 u 8 | 280 ms | se repite entero hasta 2,2 s: con 8 se ve **una** vez, así que puede tener entrada; con 4, dos |
| despedir | 6-7 | 320 ms | una vez, y **se queda en el último** mientras se apaga: tiene que valer como imagen fija. Al apagar hay 4 s como mucho |
| pensar | 6-8 | 500 ms | **un bucle sin final** (lo pidió el usuario): algo que gira o va en ola. Nunca «da con la idea», porque no se sabe cuánto dura |
| caricia | 4 o 6 | 300 ms | con 4, dos vueltas (mínimo 1,5 s); con 6 se ve una vez y puede contar una historia |
| caminar | 3 + 4 u 8 | 160 ms en su sitio, 120 ms de paseo por la barra | **los 3 primeros son la transformación** de reposo a caminar (`transformar()`); el bucle empieza en el 4 y, al parar, los 3 se ven al revés: no hay que dibujar la vuelta. El bucle, de cuerpo entero y mirando a la derecha; da vueltas enteras hasta llegar, y hacia la izquierda se refleja solo. El de serie es de frente: sirve, pero queda más pobre |
| bailar | 4 u 8 | 2 cuadros por golpe | pares = golpe, arriba; impares = agachado. El balanceo lo añade el QML |

## Para que quede bien

- **Se ve a 51 px de ancho.** Decide la columna derecha de la hoja, no el dibujo grande. Cambian de verdad: ojos, boca abierta, patas levantadas, giro de la cabeza y algo que aparece encima. No se ven: pupilas que se mueven 3 px, detalles de menos de 6 px.
- **Una idea por gato**, sacada de lo que es, y que se repita en varios estados (el agujero negro nace de un punto, se traga una estrella y al irse cae en sí mismo). Eso es lo que lo distingue de las coreografías de serie.
- **Que no salgan del mismo molde.** Antes de dibujar, escribir en una frase el truco de cada estado y compararlo con los que ya hay. Cogidos: *caricia*: arde (serafín), muerde (demonio), se descoloca y acaba en corazón (bauhaus), se aplasta y se estira (blanco), cortocircuito y motor (ciborg), cosquillas panza arriba (morado), contagia la mano (mutante). *Bailar*: hula-hoop, bongos, robot con láseres, ecualizador, dúo con la cola, concierto de metal. *Caminar*: cuatro patas, juguete con ruedas, botes, patas de araña, sobre un planeta, tentáculos, volar. *Transformarse*: rayo que lo absorbe (alien), catalejo con ruedas (bauhaus), espagueti (blackhole), bola de masa (blanco), patas que lo izan (ciborg), envuelto en sus alas (demonio), bajo el sombrero (explorador), bíceps y salto (luchador), siesta en un planeta (morado), masa de ojos (mutante), estallido de luz (serafín). *Despedir*: infierno, metal fundido con el pulgar, charco, constelación, tres formas, el ojo olvidado.
- **Lienzo**: 360×207 en idle/1; en los demás 360×262 (`TOP` = 55 de aire arriba). El suelo es el borde de abajo. Más alto que eso encoge al gato en barras bajas.
- **Bordes**: dentro del marco se ve más o menos de x = -13 a 369. La palma izquierda es lo que antes se sale: giros de -7 a 17, no simétricos.
- **Bucles**: usar `i/n` para que el último cuadro enlace con el primero. Lo que gira en un aro no puede avanzar más de medio hueco por cuadro o parece que va al revés; una marca más grande que las demás lo evita.
- **Caminar**: la pata va hacia delante en el aire y hacia atrás apoyada (al revés parece que patina), y el suelo se mueve a la velocidad de la pata apoyada. Las cuatro patas, desfasadas un cuarto de vuelta.
- **Transformarse**: `transformar(self)` devuelve justo 3 cuadros. El 1 parte del gato en reposo, el 2 es el truco y el 3 ya es casi el que camina, con algo de rebote. No se mueve del sitio mientras tanto. Hacia la izquierda se refleja a partir del 2, así que ese tiene que ser el que menos se parezca al reposo: tapa el giro. `dentro(cuadro)` saca el dibujo de un cuadro hecho y `aplasta(sx, sy, …)` lo deforma desde el suelo: el 3 suele salir de `self.caminar()[0]`.
- **Contornos de varias capas**: `capas([d1, d2…], colores, relleno)` pinta todas las formas capa a capa y salen fundidas en una silueta, sin costuras.
- **Al flotar** (nacer, irse, volar) usar solo cabeza y cola: el cuerpo termina en una base plana.
- **Solo SVG sencillo**: Qt no pinta bien filtros, máscaras ni recortes; `revisar` avisa. Para el brillo, degradado radial.
- **Lo que va detrás se pierde**: la cabeza y las alas tapan casi todo el lienzo. Fuego, brazos o auras tienen que asomar por los lados y por arriba, y encoger lo que los tape.
- **Mirar los gestos con malicia**: una mano dibujada con un brazo fino parecía una peineta.
- **Ya hechos en `gatolib`**: `llamas`, `mano` (la que acaricia; con `giro` entra por el lado), `silueta` (un solo color; con `engorda`, el aura de color de los originales: ver `aura` en `demonio_negro.py`), `estrella`, `corazon`, `nota`. El destello está en `serafin.py`; la caminata a cuatro patas, en `blackhole.py` y `demonio_negro.py`.
- **Aplastar y estirar**: `mueve` en `blanco.py` deforma los puntos del trazo y no el dibujo, así el contorno no cambia de grosor.
- **Originales sin marco** (`marco = ''`: bauhaus, morado, mutante) llegan casi al borde: la palma va algo metida hacia dentro y la cola solo se ladea hacia el gato.
- **Patas largas y rectas hacia arriba parecen dedos**: hacerlas cortas y con almohadillas.
- **Colores para fondo claro y oscuro**: algo casi negro (una silueta, un hilo) desaparece en la barra oscura; mirar las dos franjas de la hoja.
- **Originales con aura**: si las primeras piezas son el dibujo entero en un color, es el aura; las buenas son las de la segunda mitad.
- **Coste**: cada cuadro se pinta al tamaño de la barra; `revisar` da una idea, y lo normal son 3-10 ms.

Los avisos de recorte son un error salvo que algo entre o salga a propósito (un rayo, un brazo, el viento).
`revisar` no juzga si la animación se entiende ni si el movimiento tiene sentido: eso, mirando la hoja.

## Quién falta

Nadie: todos los gatos tienen sus ocho estados (goku lo borró el usuario).
El «pensar» de alien y explorador todavía acaba en una idea; los demás ya son bucles.
