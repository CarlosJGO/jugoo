"""Genera los iconos propios de Jugoo: python3 libreto/iconos.py shell/assets/icons

Dos tonos en una sola tinta: trazo (o relleno) opaco y cuerpo al 28 %. El color lo
pone el tema al vuelo, así que aquí todo es blanco. Lienzo de 24, pensados para
verse a 17-28 px. No editar los SVG a mano: cambiar aquí y regenerar.
"""
import math, sys
from pathlib import Path

W = 1.7
def L(d, w=W, o=1): return f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"' + (f' stroke-opacity="{o}"' if o < 1 else '') + '/>'
def F(d, o=1): return f'<path d="{d}" fill="#fff"' + (f' fill-opacity="{o}"' if o < 1 else '') + '/>'
def T(d, w=W, o=.28): return F(d, o) + L(d, w)            # cuerpo suave + contorno
def circ(x, y, r): return f'M{x-r:.2f} {y}a{r} {r} 0 1 0 {2*r:.2f} 0a{r} {r} 0 1 0 {-2*r:.2f} 0z'
def rect(x, y, w, h, r): return f'M{x+r} {y}h{w-2*r}a{r} {r} 0 0 1 {r} {r}v{h-2*r}a{r} {r} 0 0 1 {-r} {r}h{-(w-2*r)}a{r} {r} 0 0 1 {-r} {-r}v{-(h-2*r)}a{r} {r} 0 0 1 {r} {-r}z'
def giro(s, a, x=12, y=12): return f'<g transform="rotate({a} {x} {y})">{s}</g>'
def mueve(s, x, y, k=1): return f'<g transform="translate({x} {y}) scale({k})">{s}</g>'
def P(r, a, x=12, y=12): a = math.radians(a); return f'{x+r*math.cos(a):.2f} {y+r*math.sin(a):.2f}'
def arco(r, a, b, x=12, y=12): return f'M{P(r,a,x,y)}A{r} {r} 0 {int(abs(b-a)>180)} {int(b>a)} {P(r,b,x,y)}'

I = {}

# --- Barra ---------------------------------------------------------------
def engranaje(r1, r2, n=8):
    paso, d = 360 / n, ''
    for i in range(n):
        a = i * paso - 90
        for r, g in ((r1, -.31), (r2, -.19), (r2, .19), (r1, .31)):
            d += ('M' if not d else 'L') + P(r, a + g * paso)
    return d + 'z'
# Ajustes: el engranaje es el planeta y una luna lo orbita.
I['jugoo-settings'] = L(arco(10, -38, 285), 1.300, .55) + F(circ(19.200, 4.900, 1.900)) + T(engranaje(4.700, 6.700), 1.400) + F(circ(12, 12, 1.800))
# Lanzador: cohete.
cohete = 'M12 1.8c3.2 2.5 4.6 5.9 4.6 9.3 0 2-.4 3.9-1.1 5.6h-7c-.7-1.7-1.1-3.6-1.1-5.6 0-3.4 1.4-6.8 4.6-9.3z'
I['jugoo-launcher'] = giro(T(cohete) + F(circ(12, 9.6, 1.9)) + L('M7.5 12.3l-3 3.2v3.6l4-2.4M16.5 12.3l3 3.2v3.6l-4-2.4') + L('M12 19.4v3M9.7 19.4v1.2M14.3 19.4v1.2', 1.5), 42)
pala = 'M12 10.2C9.6 8.7 8.9 5.6 10.6 2.9c3-.6 5.4 1 5.5 3.3.1 1.900-1.700 3.300-4.100 4z'
I['jugoo-fan'] = ''.join(giro(F(pala, .92), a) for a in (0, 90, 180, 270)) + F(circ(12, 12, 2.1))
I['system-shutdown'] = F(circ(12, 12.8, 8.4), .2) + L(arco(8.4, -52, 232, 12, 12.8), 2) + L('M12 2.6v8.6', 2.2)
I['view-list'] = T(rect(3, 2.8, 18, 18.4, 4), 1.6) + L('M6.6 8.6l1.300 1.300 2.300-2.600M6.600 15.300l1.300 1.300 2.300-2.600', 1.7) + L('M13.300 8.800h4.200M13.300 15.500h4.200', 1.8)

# Pasear al gato: su huella.
I['jugoo-paw'] = F('M12 11.600c2.900 0 6 3.200 6 6.200 0 1.900-1.400 3-3 3-1.200 0-1.900-.5-3-.5s-1.800.5-3 .5c-1.600 0-3-1.100-3-3 0-3 3.100-6.200 6-6.200z') + F(circ(4.600, 11.400, 2.100)) + F(circ(9.100, 6.300, 2.300)) + F(circ(14.900, 6.300, 2.300)) + F(circ(19.400, 11.400, 2.100))
I['jugoo-dice'] = T(rect(3.200, 3.200, 17.600, 17.600, 4.500)) + ''.join(F(circ(x, y, 1.700)) for x, y in ((8, 8), (16, 8), (12, 12), (8, 16), (16, 16)))

# --- Sonido --------------------------------------------------------------
bocina = 'M3 9.700c0-.6.4-1 1-1h3.100l4.500-3.900c.6-.5 1.400-.1 1.400.7v13c0 .8-.8 1.200-1.400.7l-4.500-3.900H4c-.6 0-1-.4-1-1z'
ondas = [L(arco(3.700, -48, 48, 13.200, 12)), L(arco(7.700, -48, 48, 13.200, 12))]
apag = [L(arco(7.700, -48, 48, 13.200, 12), o=.3)]
I['audio-speakers'] = I['audio-volume-high'] = T(bocina) + ''.join(ondas)
I['audio-volume-medium'] = T(bocina) + ondas[0] + apag[0]
I['audio-volume-low'] = T(bocina) + L(arco(3.7, -48, 48, 13.2, 12), o=.3) + apag[0]
I['audio-volume-muted'] = T(bocina) + L('M16.600 9.500l5 5M21.600 9.500l-5 5')
casco = L('M4 14.500v-2.200a8 8 0 0 1 16 0v2.200') + T(rect(2.800, 13.300, 4.600, 7, 2)) + T(rect(16.600, 13.300, 4.600, 7, 2))
I['audio-headphones'] = casco
I['audio-headset'] = casco + L('M19 20.300c0 1.200-1.500 2-3.500 2h-2.300')
I['audio-card'] = T(rect(5.500, 2.500, 13, 19, 3)) + L(circ(12, 14.700, 3.400)) + F(circ(12, 7, 1.500))
I['multimedia-player'] = T(rect(5.500, 2.500, 13, 19, 3)) + L('M8.700 6h6.600v4H8.700z', 1.400) + L(circ(12, 16, 2.700), 1.500)
I['media-playback-start'] = T('M7 4.900c0-1.300 1.400-2.100 2.500-1.400l10.200 6.700c1.100.7 1.100 2.300 0 3L9.500 19.900C8.400 20.600 7 19.800 7 18.500z', 1.8, .4)
I['media-playback-pause'] = T(rect(5.200, 3.800, 4.600, 16.400, 1.600), o=.4) + T(rect(14.200, 3.800, 4.600, 16.400, 1.600), o=.4)

# --- Red -----------------------------------------------------------------
# Sin conexión todo va parejo: el tema ya atenúa la tinta de ese estado.
def wifi(n, extra='', apagado=.28):
    s = F(circ(12, 18.700, 1.900), 1 if n else apagado)
    for i, r in enumerate((5.300, 9.700, 14.100)):
        s += L(arco(r, -134, -46, 12, 18.700), 2.100, 1 if n >= i + 2 else apagado)
    return s + extra
for n, nombre in enumerate(('none', 'weak', 'ok', 'good', 'excellent')): I[f'network-wireless-signal-{nombre}'] = wifi(n, apagado=.28 if n else .6)
I['network-wireless-offline'] = wifi(0, apagado=.4) + L('M4 3.500l16 17', 1.900)
# Punto de acceso: una antena que emite a los dos lados.
I['network-wireless-hotspot'] = F(circ(12, 9.500, 2.100)) + L('M12 12v8.500M8.500 20.700h7', 1.900) + ''.join(L(arco(r, a - 42, a + 42, 12, 9.500), 1.900) for r in (5.200, 9.200) for a in (0, 180))
cable = lambda o=.28: T(rect(3, 4, 18, 12.500, 3), o=o) + L('M12 16.500v4M7.500 20.500h9')
pines = L('M8.300 8.300v3.200M12 8.300v3.200M15.700 8.300v3.200')
I['network-wired'] = cable() + pines
I['network-wired-disconnected'] = cable(.08) + L('M9.300 7.600l5.400 5.400M14.700 7.600l-5.400 5.400')
I['network-wired-acquiring'] = cable(.08) + ''.join(F(circ(x, 10.300, 1.200)) for x in (8, 12, 16))
I['network-wired-no-route'] = cable(.08) + L('M12 7.200v3.600') + F(circ(12, 13.300, 1.050))
runa = 'M7 7.500l10 9-5 4.500v-18l5 4.500-10 9'
I['bluetooth'] = L(runa, 1.900)
I['bluetooth-active'] = L(runa, 1.900) + F(circ(3.900, 12, 1.500)) + F(circ(20.100, 12, 1.500))
I['bluetooth-acquiring'] = L(runa, 1.900) + L(arco(9.500, 158, 202), 1.700, .6) + L(arco(9.500, -22, 22), 1.700, .6)
I['bluetooth-disabled'] = I['bluetooth-hardware-disabled'] = L(runa, 1.900, .7) + L('M4 3.500l16 17', 1.900)

# --- Batería -------------------------------------------------------------
rayo = 'M12.300 5.800L7.600 12.700h3.100l-.900 5.500 4.900-7.100h-3.200z'
def bateria(nivel, marca=''):
    ancho = 12.800 * nivel / 100
    s = L(rect(2, 6.300, 17, 11.400, 3.200), 1.600) + F('M20.600 9.900c1 .3 1.500 1 1.500 2.100s-.5 1.800-1.500 2.100z')
    if ancho >= .6: s += F(rect(4.100, 8.400, round(ancho, 2), 7.200, min(1.500, round(ancho / 2, 2))), .38 if marca else .9)
    return s + marca
# Cargando: el rayo va encima de la carga, que se atenúa para que se lea.
for n in range(0, 101, 10):
    I[f'battery-level-{n}'] = bateria(n)
    I[f'battery-level-{n}-charging'] = bateria(n, mueve(F(rayo), -.700, 0))
    I[f'battery-level-{n}-plugged-in'] = bateria(n, L('M8.500 9.700v2.200a2 2 0 0 0 4 0V9.700M10.500 13.900v1.500', 1.500))
I['battery-level-100-charged'] = bateria(100, L('M7.200 12.200l2.300 2.300 4.300-4.700', 1.900))
I['battery-caution'] = bateria(10) + L('M11.500 9v3.300', 1.800) + F(circ(11.500, 14.900, 1.050))
I['power-profile-power-saver'] = T('M4.300 13.500C4.300 7.500 10 4 20 4c.4 9.500-3.300 15.300-9.200 15.300-3.700 0-6.500-2.200-6.500-5.800z') + L('M3.500 21c1.500-4.700 5-8 10-10')
I['power-profile-balanced'] = L('M12 3.300v17.200M7.500 20.500h9M4.500 6.300h15') + T('M1.800 13.500L4.900 6.800 8 13.500a3.100 3.100 0 0 1-6.200 0z', 1.500) + T('M16 13.500l3.100-6.700 3.100 6.700a3.100 3.100 0 0 1-6.200 0z', 1.500)
I['power-profile-performance'] = T('M13.800 2L4.500 13.500c-.4.5-.1 1.200.6 1.200h5.300L9.300 21.400c-.1.9.9 1.300 1.400.6l9-11.700c.4-.5.1-1.200-.6-1.200h-5.200l1.300-6.500c.2-.9-.9-1.300-1.400-.600z')

# --- Clima ---------------------------------------------------------------
def sol(x, y, r, largo=2.200, n=8): return T(circ(x, y, r)) + L(''.join(f'M{P(r+2,i*360/n,x,y)}L{P(r+2+largo,i*360/n,x,y)}' for i in range(n)))
luna = 'M20.500 14.300A8.800 8.800 0 1 1 9.700 3.500a7 7 0 0 0 10.800 10.800z'
nube = 'M7.300 19.500a4.300 4.300 0 0 1-.5-8.570 5.700 5.700 0 0 1 11-1.030A4.850 4.850 0 0 1 17.300 19.500z'
alta = mueve(T(nube), 0, -3.600)
# El astro asoma por detrás: solo el arco que la nube no tapa.
def asoma(): return L(arco(3.700, 150, 348, 15.600, 7.900)) + L(''.join(f'M{P(5.800,a,15.600,7.900)}L{P(7.300,a,15.600,7.900)}' for a in (-150, -100, -50, 0)))
baja = mueve(T(nube), -1.300, 3.300, .92)
I['weather-clear'] = sol(12, 12, 4.300)
I['weather-clear-night'] = T(luna) + F('M17.500 2.500l.75 1.950 1.950.75-1.950.75-.75 1.950-.75-1.950-1.950-.75 1.950-.75z')
I['weather-few-clouds'] = asoma() + baja
I['weather-few-clouds-night'] = L('M12.300 6.500a5 5 0 0 1 4.300-4.600 4.600 4.600 0 0 0 5.600 6.200 5 5 0 0 1-3 3.900') + baja
I['weather-overcast'] = mueve(L('M9 6.200a5 5 0 0 1 9 .9 4.200 4.200 0 0 1 3 6.200', 1.600, .55), .3, -1) + mueve(T(nube), -1, 1.200, .95)
I['weather-fog'] = mueve(T(nube), 0, -5) + L('M4 18.200h12M8 21.500h12')
I['weather-showers-scattered'] = alta + L('M9 18.900l-.900 2.300M15 18.900l-.900 2.300')
I['weather-showers'] = alta + L('M7.600 18.700l-1.200 3M12.600 18.700l-1.200 3M17.600 18.700l-1.200 3')
I['weather-snow'] = alta + ''.join(F(circ(x, y, 1.200)) for x, y in ((7.500, 19), (12, 21.500), (16.500, 19)))
I['weather-storm'] = alta + F('M13 14.800l-4 5h2.600l-.9 3.700 4.200-5.200h-2.700z')

# --- Luces de la barra (no son iconos: se estiran detrás de los bloques) ------
def niebla(tipo, ident, fuerza=1, ejes=''):
    curva = ((0, 1), (.25, .93), (.45, .74), (.62, .46), (.78, .2), (.9, .06), (1, 0))
    return f'<{tipo}Gradient id="{ident}" gradientUnits="userSpaceOnUse" {ejes}>' + ''.join(
        f'<stop offset="{o}" stop-color="#fff" stop-opacity="{round(a*fuerza, 3)}"/>' for o, a in curva) + f'</{tipo}Gradient>'
UNO = 'cx="0" cy="0" r="1"'
I['jugoo-halo-cap'] = niebla('radial', 'h', ejes=UNO) + '<g transform="translate(24 12) scale(24 12)"><rect x="-1" y="-1" width="1" height="2" fill="url(#h)"/></g>'
I['jugoo-halo-mid'] = niebla('radial', 'h', ejes=UNO) + '<g transform="translate(12 12) scale(24000 12)"><rect x="-.0005" y="-1" width=".001" height="2" fill="url(#h)"/></g>'
# Amanecer desde órbita: resplandor que sube desde una línea de luz.
I['jugoo-horizon'] = (niebla('radial', 'h', .5, UNO) + niebla('radial', 'l', 1, UNO)
    + '<g transform="translate(12 23) scale(12 21)"><rect x="-1" y="-1" width="2" height="1" fill="url(#h)"/></g>'
    + '<g transform="translate(12 23) scale(11 1)"><rect x="-1" y="-1" width="2" height="2" fill="url(#l)"/></g>')

# --- Radial de aplicaciones ---------------------------------------------------
I['jugoo-glow'] = niebla('radial', 'h', ejes=UNO) + '<g transform="translate(12 12) scale(12)"><rect x="-1" y="-1" width="2" height="2" fill="url(#h)"/></g>'
def paradas(ident, ejes, lista):
    return f'<radialGradient id="{ident}" gradientUnits="userSpaceOnUse" {ejes}>' + ''.join(f'<stop offset="{o}" stop-color="#fff" stop-opacity="{a}"/>' for o, a in lista) + '</radialGradient>'
# Atmósfera por fuera del disco (que tapa todo lo que queda por dentro del 80 %).
I['jugoo-atmosphere'] = paradas('h', UNO, ((0, 0), (.76, 0), (.8, .8), (.84, .42), (.9, .15), (.96, .03), (1, 0))) + '<g transform="translate(12 12) scale(12)"><rect x="-1" y="-1" width="2" height="2" fill="url(#h)"/></g>'
# Planeta a contraluz: solo se enciende el borde de arriba a la izquierda.
I['jugoo-planet'] = paradas('h', 'cx=".32" cy=".32" r="1.45"', ((0, 0), (.45, .03), (.7, .16), (.88, .5), (1, 1))) + '<g transform="translate(12 12) scale(12)"><circle cx="0" cy="0" r="1" fill="url(#h)"/></g>'

# --- Sesión --------------------------------------------------------------
I['system-lock-screen'] = T(rect(4.500, 10.300, 15, 11, 3)) + L('M8 10.300V7.200a4 4 0 0 1 8 0v3.100') + L('M12 14.600v2.500', 2)
I['system-log-out'] = T('M13.500 3.300H7a3 3 0 0 0-3 3v11.400a3 3 0 0 0 3 3h6.500') + L('M10.500 12h10.700M17.500 8.200l3.700 3.800-3.700 3.800')
I['view-refresh'] = L(arco(8.300, -160, -25)) + L(arco(8.300, 20, 155)) + L('M20.300 3.800v4.900h-4.900M3.700 20.200v-4.900h4.900')
I['system-reboot'] = F(circ(12, 12.300, 8.400), .2) + L(arco(8.400, 8, 310, 12, 12.300) + 'L20.300 8.600', 1.900) + L('M20.300 3.700v4.900h-4.900', 1.900)

# --- Acciones y paneles --------------------------------------------------
I['alarm'] = T(circ(12, 13, 7.600)) + L('M12 9v4.200l2.700 1.800M3 6.300l3-2.800M21 6.300l-3-2.800')
I['document-edit'] = T('M4 20l1-4.500L16.200 4.300a2.300 2.300 0 0 1 3.300 0l.2.200a2.300 2.300 0 0 1 0 3.300L8.500 19z') + L('M14 6.500l3.500 3.500')
I['window-close'] = L('M6 6l12 12M18 6L6 18', 2.200)
I['pan-down'] = L('M6 9.500l6 6 6-6', 2.200)
I['pan-end'] = L('M9.500 6l6 6-6 6', 2.200)
I['list-add'] = L('M12 5v14M5 12h14', 2.200)
I['window-new'] = T(rect(3, 5, 15, 15.500, 3.200)) + L('M10.500 9.700v6M7.500 12.700h6M8.500 2.500H18a3.500 3.500 0 0 1 3.500 3.500v9')
estrella = 'M' + 'L'.join(P(9.300 if i % 2 == 0 else 4.100, -90 + i * 36, 12, 12.700) for i in range(10)) + 'z'
I['starred'] = T(estrella, o=1)
I['non-starred'] = T(estrella, o=.12)
I['view-pin'] = giro(T('M8.500 3h7l-.8 6.500c2 .9 3.300 2.400 3.300 4.500H6c0-2.100 1.300-3.600 3.300-4.500z') + L('M12 14v7.500'), 30)
ojo = 'M2 12c2.300-4.300 5.800-6.500 10-6.500S19.700 7.700 22 12c-2.300 4.300-5.800 6.500-10 6.500S4.300 16.300 2 12z'
I['view-reveal'] = T(ojo) + F(circ(12, 12, 2.900))
I['view-conceal'] = T(ojo, o=.1) + L('M4 3.500l16 17')
I['avatar-default'] = T(circ(12, 7.800, 4.500)) + T('M3.500 21c.5-4.300 3.900-6.500 8.500-6.500s8 2.200 8.500 6.500z')
I['computer'] = T(rect(2.500, 3.500, 19, 13, 3)) + L('M12 16.500v4M7.500 20.700h9')
I['dialog-information'] = T(circ(12, 12, 9)) + L('M12 11.300v5', 2) + F(circ(12, 7.700, 1.250))
I['image-x-generic'] = T(rect(3, 4, 18, 16, 3.500)) + F(circ(8.500, 9.300, 1.700)) + L('M3.800 17.500l5-4 3.200 2.500 4-4.500 4.500 4.500')
I['input-gaming'] = T('M7.500 6.500h9c3 0 4.500 3.500 5 8 .3 2.700-.6 4.300-2.200 4.300-2 0-2.600-3.300-4.800-3.300h-5c-2.200 0-2.800 3.300-4.800 3.300-1.600 0-2.500-1.600-2.200-4.300.5-4.500 2-8 5-8z') + L('M8 9.300v3.400M6.300 11h3.400', 1.500) + F(circ(15.300, 12, 1.050)) + F(circ(17.500, 9.900, 1.050))
I['input-mouse'] = T(rect(6, 2.500, 12, 19, 6)) + L('M12 6v3.500', 2)
I['phone'] = T(rect(6, 2, 12, 20, 3)) + L('M10.500 18.700h3')
I['printer'] = L('M7 8.500V3h10v5.500') + T(rect(2.800, 8.500, 18.400, 9, 2.500)) + T('M7 14h10v7H7z', o=.5)
I['camera-photo'] = T('M4.500 7H7l1.700-2.800h6.600L17 7h2.500A2.500 2.500 0 0 1 22 9.500v8a2.500 2.500 0 0 1-2.500 2.500h-15A2.500 2.500 0 0 1 2 17.500v-8A2.500 2.500 0 0 1 4.500 7z') + L(circ(12, 13, 3.500))
I['camera-video'] = T(rect(2, 6, 13.500, 12, 3)) + T('M15.500 11l6-3.500v9l-6-3.500z')
I['utilities-terminal'] = T(rect(2.500, 4, 19, 16, 3.500)) + L('M7 9l3.200 3L7 15M12.500 15.500h4.500')

if __name__ == '__main__':
    destino = Path(sys.argv[1]); destino.mkdir(parents=True, exist_ok=True)
    for nombre, cuerpo in I.items():
        (destino / f'{nombre}-symbolic.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">{cuerpo}</svg>\n')
    print(len(I), 'iconos en', destino)
