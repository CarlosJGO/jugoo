# CURSORES — cómo crear un cursor

Un cursor es una carpeta de `shell/assets/cursors/`. No hay que tocar código: al aparecer la carpeta sale en Configuración → Cursores, con el nombre de la carpeta (`mi_espada` → «Mi espada»).

`cursorlib.py` pone el lienzo, las insignias, los nombres de las formas y escribe el paquete. De cada cursor solo se escribe un script con sus **dibujos**; el ejemplo es `cuchillo.py`.

Hace falta `hyprcursor-util` (paquete `hyprcursor` en Arch, `hyprcursor-util` en Debian) solo para crear, no para usar.

## Pasos

1. **Guardar el original** en `libreto/<nombre>.png`.
2. **Recuperar sus píxeles.** Casi todos los sprites que circulan están ampliados, borrosos y a veces girados. Mira cuántos grados está inclinado y:

   ```sh
   python3 libreto/cursorlib.py pixeles libreto/cuchillo.png 35
   ```

   Da el paso de la rejilla, el tamaño de verdad (el cuchillo: 11×28) y el color de cada píxel. Si el tamaño sale raro, el ángulo no es ese: prueba de medio en medio grado. Con una imagen que no sea pixel art, este paso no sirve: dibuja sus formas con cairo dentro del cuadro (`l.c`).
3. **Pasarlo a texto**, de pie y con una letra por color (`CUCHILLO` en `cuchillo.py`). De ahí salen todas las variantes: se inclina, se gira o se mancha, y nunca se emborrona.
4. **Escribir las formas** en `FORMAS`: `nombre: (punto de clic, [un dibujo por cuadro], ms por cuadro)`. Más de un cuadro es una animación. Obligatoria solo `default`; las que falten salen con el cursor normal.
5. **Generar y mirar** (unos 10 s):

   ```sh
   python3 libreto/cuchillo.py shell/assets/cursors/cuchillo
   python3 libreto/cursorlib.py hoja shell/assets/cursors/cuchillo /tmp/hoja.png
   ```

   La hoja enseña todas las formas sobre oscuro y claro, con el punto de clic en rojo.
6. **Probarlo:** elegirlo en Configuración → Cursores. Si ya estaba elegido y lo has regenerado: `hyprctl setcursor jugoo-<nombre> 24`.
7. `test_cursores.py` comprueba solo cada cursor nuevo.

## Qué formas hacer

| Forma | Cuándo sale | En el cuchillo |
| --- | --- | --- |
| `default` | siempre | inclinado, la punta es el clic |
| `pointer` | sobre algo que se pulsa | la hoja manchada de sangre |
| `text`, `vertical-text` | sobre texto | un cuchillo tan fino que cabe entre dos letras |
| `wait` | esperando | gira |
| `progress` | trabajando, pero se puede seguir | el normal y uno pequeño que gira |
| `grab`, `grabbing` | arrastrar | punta abajo; clavado, con charco |
| `*-resize`, `move` | cambiar de tamaño, mover | hojas de dos y de cuatro puntas |
| `crosshair`, `cell` | selección precisa, celdas | cuatro hojas finas; una cruz |
| `help`, `copy`, `alias`, `not-allowed`, `context-menu`, `zoom-in`, `zoom-out` | lo que dicen | el normal con una insignia de `cursorlib` |

Que cada forma salga de lo que **es** el objeto (el cuchillo se mancha, se clava), no de pegarle un icono. Las insignias son para las que casi nunca se ven.

## Lo que hay que saber

- El lienzo mide 32×32 unidades y el tamaño normal es 24: ahí **una unidad es un píxel**. Lo que no va girado debe caer en unidades enteras o sale borroso: un dibujo de ancho impar se centra en 16,5 (`MEDIO`), no en 16.
- Contorno oscuro siempre: sin él no se ve sobre fondos claros. `contorno()` lo añade.
- El punto de clic de `default` y `pointer` tiene que ser el mismo, o el cursor salta al pasar por un botón.
- `FORMAS` de `cursorlib.py` lleva los otros nombres de cada forma. Si una app enseña el cursor normal donde no toca, falta ahí el nombre que pide.
- El paquete lleva cada forma dos veces: `hyprcursors/` para Hyprland y `cursors/` (XCursor) para las apps que pintan el suyo. XCursor va sin comprimir; por eso solo lleva cuatro tamaños.
- En `cursors/` los otros nombres son enlaces simbólicos: copiar la carpeta con `cp -a`.

## Cómo lo aplica Jugoo

`shell/servicios/escritorio/cursores.py`. Enlaza la carpeta como `~/.local/share/icons/jugoo-<nombre>`, lanza `setcursor` y avisa a GTK (`gsettings`) y a X11 (`xrdb`).

Solo se enlaza el elegido, y no es un capricho: sin `HYPRCURSOR_THEME`, Hyprland carga al arrancar el primer paquete hyprcursor que encuentra. Con el enlace puesto, el elegido sale desde el primer momento; sin él, «Hyprland» es de verdad el cursor base.
