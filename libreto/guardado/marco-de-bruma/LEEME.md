# Marco de bruma en el borde de la barra

Franja de nebulosa densa, recta y quieta sobre el borde inferior de la barra: 5 px dentro y 8 sobre las ventanas, sin moverlas. Retirada el 2027-01-02.

Para recuperarla, desde la raíz de Jugoo, y reiniciar Jugoo después:

```sh
cp libreto/guardado/marco-de-bruma/{Mist.qml,mist.frag,mist.frag.qsb} shell/qt/qml/bar/
git apply libreto/guardado/marco-de-bruma/barra.patch
```

- `barra.patch`: la capa en `BarWindow.qml` y su test.
- Grosor: `inside` y `outside`, en `BarWindow.qml`. Densidad: el `0.95` de `mist.frag` (recompilar con la orden que lleva dentro).
