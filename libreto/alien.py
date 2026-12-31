"""Dibuja los estados del gato alien: python3 libreto/alien.py shell/assets/cat/keyboard/alien_svg [estado…]

No genera idle/1 ni teclear/1-2: son los dibujos originales, y de ellos salen
las piezas (cabeza, anillo, planeta, manos) que se reutilizan aquí."""
import math, sys
from gatolib import Original, aplasta, capas_patas, dentro, escribe_fluido, silueta
from pathlib import Path
K='#0E1430'; V='#B9F227'; LILA='#A98BFF'; ROSA='#FF7AB8'; ORO='#FFE07A'; CIAN='#7FF0FF'
W=360; SUELO=207; TOP=55                     # aire de más por arriba; el suelo no cambia
DEFS='''<defs>
<radialGradient id="h" gradientUnits="userSpaceOnUse" cx="145" cy="60" r="170"><stop offset="0" stop-color="#F3FFA0"/><stop offset=".4" stop-color="#B9F227"/><stop offset=".8" stop-color="#6CC41E"/><stop offset="1" stop-color="#2F8A3A"/></radialGradient>
<linearGradient id="b" gradientUnits="userSpaceOnUse" x1="0" y1="150" x2="0" y2="213"><stop offset="0" stop-color="#9B6BFF"/><stop offset="1" stop-color="#4B2BA8"/></linearGradient>
<radialGradient id="pl" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#FFD9A0"/><stop offset=".5" stop-color="#FF7A9C"/><stop offset="1" stop-color="#B02C8E"/></radialGradient>
<radialGradient id="e" cx=".4" cy=".75" r=".8"><stop offset="0" stop-color="#3A2A7A"/><stop offset=".55" stop-color="#0C0A22"/><stop offset="1" stop-color="#05040F"/></radialGradient>
<linearGradient id="n" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#D9CCFF"/><stop offset=".5" stop-color="#9B7BF0"/><stop offset="1" stop-color="#4B2BA8"/></linearGradient>
</defs>'''
def P(d,fill='none',s=K,w=7,x=''): return f'<path d="{d}" fill="{fill}"'+(f' stroke="{s}" stroke-width="{w}"' if s else '')+f'{x}/>'
def C(x,y,rx,ry,fill,s=None,w=6,x_=''): return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}"'+(f' stroke="{s}" stroke-width="{w}"' if s else '')+f'{x_}/>'
def G(t,*c): return f'<g transform="{t}">'+''.join(c)+'</g>' if t or 'fluido' in sys.argv else ''.join(c)
def L(d,c,w=8,borde=8): return P(d,s=K,w=w+borde)+P(d,s=c,w=w)      # línea con contorno
def espejo(d): return G('translate(360 0) scale(-1 1)',d)

# ---- cabeza
def ojos(tipo,dx=0,dy=0):
    alm='M80 88 C100 70 152 92 166 134 C166 162 122 172 96 150 C78 134 68 104 80 88 Z' if tipo=='grande' else 'M84 96 C102 82 150 98 166 138 C162 162 124 170 102 150 C86 136 76 112 84 96 Z'
    if tipo=='feliz': d=P('M88 128 C98 84 138 82 158 128',w=13); r=d+espejo(d)
    elif tipo=='cerrado': d=P('M90 108 C98 142 134 148 158 130',w=12); r=d+espejo(d)
    else:
        d=P(alm,'url(#e)'); r=d+espejo(d)
        if tipo=='calma':
            d=P('M84 98 C102 84 146 98 165 134 C140 112 110 103 87 111 C83 106 82 101 84 98 Z','#A6E522'); r+=d+espejo(d)
        g=1.35 if tipo=='grande' else 1.1
        for x in (120,232): r+=C(x+dx,126+dy,8*g,6*g,'#fff',x_=f' transform="rotate(-20 {x+dx} {126+dy})"')+C(x+dx+16,142+dy*.5,3.5*g,3*g,'#C9B8FF')
    return G('translate(180 126) scale(.9 .88) translate(-180 -114)',r)
def boca(t):
    return {'sonrisa':P('M164 176 C170 182 190 182 198 174'),
     'feliz':P('M154 172 C164 186 196 186 206 172',w=8),
     'abierta':P('M140 168 C158 160 202 160 220 168 C221 190 204 203 180 203 C156 203 139 190 140 168 Z','#3A0F5C',w=8)+P('M158 191 C162 177 198 177 202 191 C194 201 166 201 158 191 Z',ROSA,None)+P('M150 166 L156 177 L163 164 Z M197 164 L204 177 L210 166 Z','#fff',None),
     'o':C(180,180,11,10,'#3A0F5C',K,7)}[t]
def cabeza(t='',ojo='calma',b='sonrisa',dx=0,dy=0,rubor=False):
    return G(t,P('M180 16 C246 16 294 58 292 108 C290 148 250 166 226 184 C210 197 196 201 180 201 C164 201 150 197 134 184 C110 166 70 148 68 108 C66 58 114 16 180 16 Z','url(#h)',w=9),
      C(136,44,24,9,'#fff',x_=' fill-opacity=".65" transform="rotate(-24 136 44)"'),C(250,72,9,7,'#5BB01F'),C(266,92,5,4,'#5BB01F'),C(96,84,6,5,'#5BB01F'),C(232,54,4,3.5,'#5BB01F'),
      P('M198 26 L206 42 L200 54 M196 40 L212 36 M196 52 L208 50',s='#3F8F22',w=4.5),
      ojos(ojo,dx,dy),(C(111,152,14,9,ROSA)+C(249,152,14,9,ROSA)) if rubor else '',boca(b),C(173,160,3,4.5,K),C(187,160,3,4.5,K))
def planeta(x,y,giro=-18,s=1.0):
    a='M-31 0 A31 9 0 0 {} 31 0'
    return G(f'translate({x:.1f} {y:.1f}) rotate({giro}) scale({s})',L(a.format(1),ORO,5,7),C(0,0,20,20,'url(#pl)',K,7),C(-6,8,5,3.5,'#8E1F7A'),C(-6,-8,5,3.5,'#fff'),L(a.format(0),ORO,5,7))
def con_anillo(cab,giro=-7,orbita=22,alza=0,dx=0,luna=True):
    """La cabeza dentro del anillo; el planeta pasa por detrás o por delante."""
    o=math.radians(orbita); g=math.radians(giro); a,b=146*math.cos(o),19*math.sin(o)
    x=180+dx+a*math.cos(g)-b*math.sin(g); y=48-alza+a*math.sin(g)+b*math.cos(g)
    pl=planeta(x,y,giro-11,round(1+.12*math.sin(o),2)) if luna else ''
    def arco(f): return G(f'translate({dx} {-alza}) rotate({giro} 180 48)',L(f'M34 48 A146 19 0 0 {f} 326 48',LILA,5,7))
    atras=math.sin(o)<0
    return arco(1)+(pl if atras else '')+cab+arco(0)+('' if atras else pl)

# ---- cuerpo
def cuerpo(t=''): return G(t,P('M96 213 C94 182 126 164 180 164 C234 164 266 182 264 213 Z','url(#b)',w=8))
def trazos(ls,gordo,c=V): return ''.join(P(d,s=K,w=w+gordo) for d,w in ls)+''.join(P(d,s=c,w=w) for d,w in ls)
def apoyada(x,y=0): return G(f'translate({x-58} {y})',trazos([('M58 184 V216',38),('M50 196 L33 210',18),('M66 196 L83 210',18)],17),P('M47 198 L45 206 M69 198 L71 206',w=6))
def abierta(x,y,giro=0,largo=60):
    """Mano abierta con la palma en (x, y); el giro es desde el codo."""
    return G(f'rotate({giro} {x} {y+largo})',trazos([(f'M{x} {y} V{y+largo}',34),(f'M{x} {y-4} L{x-24} {y-28}',21),(f'M{x} {y-6} V{y-39}',21),(f'M{x} {y-4} L{x+24} {y-28}',21)],17),
      C(x-24,y-28,6.5,6.5,ROSA),C(x,y-39,6.5,6.5,ROSA),C(x+24,y-28,6.5,6.5,ROSA),C(x,y,11,9,ROSA))

# ---- cosas sueltas
def corazon(x,y,s): return G(f'translate({x} {y}) scale({s})',P('M0 14 C-26 -4 -14 -24 0 -10 C14 -24 26 -4 0 14 Z','#FF5FA2',w=6))
def nota(x,y,c): return G('',L(f'M{x} {y} V{y-34} L{x+20} {y-40} V{y-8}',c,6,8)+C(x-6,y,9,7,c,K,5)+C(x+14,y-7,9,7,c,K,5)+P(f'M{x} {y-6} V{y-34} L{x+20} {y-40} V{y-12}',s=c,w=6))
def estrella(x,y,r,c=ORO,w=5):
    q=r*.28; return P(f'M{x} {y-r} L{x+q:.1f} {y-q:.1f} L{x+r} {y} L{x+q:.1f} {y+q:.1f} L{x} {y+r} L{x-q:.1f} {y+q:.1f} L{x-r} {y} L{x-q:.1f} {y-q:.1f} Z',c,K if w else None,w)

def svg(*c,top=TOP,bajo=0):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{SUELO+top+bajo}" viewBox="0 0 {W} {SUELO+top+bajo}">{DEFS}'
      f'<g transform="translate({180-180*.94:.1f} {top+SUELO-SUELO*.94:.2f}) scale(.94)" stroke-linejoin="round" stroke-linecap="round">'+''.join(c)+'</g></svg>\n')
def pose(dx=0,dy=0,giro=0): return f'translate({dx} {dy}) rotate({giro} 180 200)'

F={}
# idle: el planeta da una vuelta entera, lo sigue con la mirada y parpadea (el 1 es el original)
def reposo(orbita,ojo='calma',dx=0,dy=0): return svg(cuerpo(),con_anillo(cabeza(ojo=ojo,dx=dx,dy=dy),orbita=orbita),apoyada(58),apoyada(302),top=0)
F['idle']={2:reposo(68,'abierto',8,-6),3:reposo(112,'abierto',-4,-8),4:reposo(158,'abierto',-10,-4),5:reposo(222,'cerrado'),6:reposo(318)}
# saludar: se levanta el anillo como un sombrero y agita la mano
def saluda(alza,mano,ojo,b,g):
    x=46-alza*.1
    return svg(cuerpo(),con_anillo(cabeza(pose(0,4,g),ojo,b,rubor=alza>20),giro=-7-alza*.25,alza=alza,orbita=22),
        trazos([(f'M50 214 C30 170 26 130 {x:.0f} {76-alza*.75:.0f}',28)],17),P(f'M{x-7:.0f} {68-alza*.75:.0f} v10 M{x+7:.0f} {68-alza*.75:.0f} v10',w=5),abierta(306,128,mano,86))
F['saludar']=[saluda(10,-14,'grande','sonrisa',0),saluda(30,14,'feliz','abierta',-2),saluda(38,-14,'feliz','abierta',2),saluda(30,14,'feliz','abierta',-2)]
# despedir: dice adiós y su platillo se lo lleva a casa
def platillo(x,y,s,dentro=False,luz=0):
    cupula=P('M-46 -8 C-46 -88 46 -88 46 -8 Z' if dentro else 'M-46 -8 C-46 -66 46 -66 46 -8 Z',CIAN,K,8,' fill-opacity=".9"')
    pas=G('translate(-45 -63) scale(.25)',cabeza(ojo='feliz',b='feliz')) if dentro else ''
    return G(f'translate({x} {y}) scale({s})',cupula,pas,'' if dentro else P('M-26 -34 C-20 -46 -10 -49 -2 -49',s='#fff',w=6),P('M-112 6 C-84 -20 84 -20 112 6 C84 38 -84 38 -112 6 Z','url(#n)',w=8),
      *[C(a,b,8,7,(ORO,ROSA)[(i+luz)%2],K,5) for i,(a,b) in enumerate([(-70,8),(-25,15),(25,15),(70,8)])])
def rayo(y,ancho): return P(f'M130 {y} L{180-ancho} 214 H{180+ancho} L230 {y} Z','#F6FF9A',None,x=' fill-opacity=".45"')+P(f'M130 {y} L{180-ancho} 214 M230 {y} L{180+ancho} 214',s='#F6FF9A',w=5)
def entero(ojo,b,m,orbita=22): return cuerpo()+con_anillo(cabeza(ojo=ojo,b=b),orbita=orbita)+apoyada(58)+abierta(306,128,m,70)
def flota(cy,s,ojo,b,m):
    return G(f'translate(180 {cy}) scale({s}) translate(-180 -110)',P('M112 206 C116 262 244 262 248 206 Z','#4B2BA8',w=9),entero(ojo,b,m))
F['despedir']=[svg(entero('abierto','sonrisa',-14)),svg(entero('feliz','abierta',14)),
    svg(rayo(-10,150),G('translate(0 16)',cuerpo(),con_anillo(cabeza(ojo='grande',b='o',dy=-12)),apoyada(58),abierta(306,128,-10,70)),platillo(180,-16,.86)),
    svg(rayo(2,130),flota(124,.6,'feliz','abierta',14),platillo(180,-10,.95,luz=1)),
    svg(rayo(4,110),flota(76,.33,'feliz','abierta',-14),platillo(180,-6,1.08)),
    svg(estrella(48,20,17),estrella(312,-12,13,CIAN),estrella(300,150,17,ORO),estrella(70,150,12,CIAN),L('M104 134 Q112 160 100 182 M180 146 V190 M256 134 Q248 160 260 182',LILA,7),platillo(180,88,1.4,dentro=True,luz=1))]
# pensar: une una constelación en un holograma hasta que da con ella
EST=[(92,194),(130,172),(170,194),(212,170),(262,190)]
def holograma(n):
    m=P('M44 152 H316 L302 214 H58 Z','#123A6B',K,16)+P('M44 152 H316 L302 214 H58 Z','#1B5C93',CIAN,6)
    if n>1: m+=P('M'+' L'.join(f'{a} {b}' for a,b in EST[:n]),s=CIAN,w=7)
    return m+''.join(estrella(a,b,15 if i<n else 9,(ORO if i<n else '#5FA9D6'),0) for i,(a,b) in enumerate(EST))
def piensa(n,orbita,ojo,b,dx,g,extra=''):
    return svg(cuerpo(),con_anillo(cabeza(pose(0,-26,g),ojo,b,dx=dx,dy=10 if n<5 else 0),orbita=orbita,alza=24),holograma(n),apoyada(38,4),apoyada(322,4),extra)
F['pensar']=[piensa(1,22,'abierto','sonrisa',-12,-3),piensa(2,112,'abierto','sonrisa',-6,2),piensa(3,202,'cerrado','sonrisa',0,-2),
    piensa(4,292,'abierto','sonrisa',8,3),piensa(5,382,'grande','sonrisa',6,0,estrella(38,-18,20)+estrella(322,-22,15,CIAN))]
# caricia: se derrite de gusto y suelta corazones
def mimo(g,orbita,*h): return svg(cuerpo(),con_anillo(cabeza(pose(g*1.5,3,g*1.6),'feliz','feliz',rubor=True),giro=-7-g*2,orbita=orbita),apoyada(58),apoyada(302),*h)
F['caricia']=[mimo(-3,22,corazon(36,104,1)),mimo(3,22,corazon(28,72,1.25),corazon(326,122,.9)),mimo(-3,22,corazon(36,16,1.4),corazon(332,92,1.15)),mimo(3,22,corazon(40,-22,1.1),corazon(322,134,.9))]
# caminar: de cuerpo entero, paseando a su planeta con correa
def camina(i):
    paso=[(30,-30),(8,-6),(-30,30),(-6,8)][i]; sube=[0,-8,0,-8][i]; cy=158+sube
    def pierna(d,levanta,lejos):
        x=140+d; y=199-levanta
        return L(f'M140 {cy} Q{140+d*.5+7:.0f} {(cy+y)//2} {x} {y-8}','#4F9E22' if lejos else V,15,16)+P(f'M{x-14} {y-17} H{x+9} Q{x+29} {y-11} {x+27} {y+6} H{x-14} Z','#5B34B8' if lejos else '#9B6BFF',w=7)
    def brazo(x,y,lejos): return L(f'M140 {120+sube} Q{(140+x)//2} {140+sube} {x} {y+sube}','#4F9E22' if lejos else V,13,15)
    py=[78,66,74,84][i]; px=[306,310,306,302][i]; mano=(206,126)
    correa=L(f'M{mano[0]} {mano[1]+sube} Q{262} {150+sube} {px-8} {py+20}',ORO,4,7)
    return svg(pierna(paso[1],14 if i==3 else 0,True),brazo([92,112,150,112][i],150,True),pierna(paso[0],14 if i==1 else 0,False),
      G(f'translate(0 {sube})',P('M104 166 C100 124 118 98 140 98 C162 98 180 124 176 166 Z','url(#n)',w=8),P('M106 148 H174',s=ORO,w=6)),
      correa,brazo(*mano,False),planeta(px,py,[-18,-8,2,-8][i],1.3),
      G(f'translate(29 {-32+sube}) rotate({[-2,1,3,1][i]} 111 110) scale(.62)',con_anillo(cabeza(ojo='abierto' if i!=1 else 'calma',b='abierta' if i%2==0 else 'sonrisa',dx=9),giro=[-9,-4,1,-4][i],luna=False)),
      L(f'M{140+min(paso)-30} 198 h-10 M{140+min(paso)-34} 182 h-5',LILA,5,7) if i%2==0 else '')
# los 3 primeros, de reposo a caminar (al parar se ven al revés): un rayo lo absorbe grande y lo deja de cuerpo entero
def haz(a,b,o): return P(f'M{180-a} -70 L{180-b} 214 H{180+b} L{180+a} -70 Z',CIAN,None,x=f' fill-opacity="{o}"')+P(f'M{180-a} -70 L{180-b} 214 M{180+a} -70 L{180+b} 214',s='#E9FFFF',w=5)
def aros(b,*ys): return ''.join(C(180,y,b*(y+260)/470,9,'none','#E9FFFF',6) for y in ys)
def grande(ojo='grande',b='o'): return cuerpo()+con_anillo(cabeza(ojo=ojo,b=b),orbita=22)+abierta(48,120,-8,90)+abierta(312,120,8,90)
sombra=cuerpo()+con_anillo(cabeza(),luna=False)
F['caminar']=[svg(haz(70,176,.4),aplasta(.92,1.04,grande(),y=-10),aros(150,196)),
    svg(haz(60,130,.55),aplasta(.5,1.16,silueta(sombra,'#5B34B8',22)+silueta(sombra,'#F3FFA0')+P('M84 92 C110 84 150 104 164 142 C130 150 92 134 84 92 Z M276 92 C250 84 210 104 196 142 C230 150 268 134 276 92 Z','#2A1A5E',None),y=-6),aros(112,20,110,200)),
    svg(haz(46,104,.4),aplasta(.94,.94,dentro(camina(0)),cx=150,y=-22),aros(86,204))]+[camina(i) for i in range(4)]
# bailar: una mano arriba por turnos, con el anillo haciendo de hula-hoop
def baila(i):
    d=[-1,0,1,0][i]; y=[0,9,0,9][i]
    izq=abierta(42,92,-6,120) if d<0 else apoyada(52,-6 if d else 0); der=abierta(318,92,6,120) if d>0 else apoyada(308,-6 if d else 0)
    n=[nota(312,14,CIAN),'',nota(26,14,ORO),''][i]
    return svg(cuerpo(pose(d*8,y)),con_anillo(cabeza(pose(d*12,y,d*7),'feliz' if d else 'abierto','abierta' if d else 'feliz',rubor=True),giro=[14,0,-14,0][i],orbita=[150,250,30,290][i],dx=d*8,alza=-y),izq,der,n)
F['bailar']=[baila(i) for i in range(4)]

# teclear por capas: la cabeza y la cara de los originales, derechas
def furia(n,giro,orbita):
    o=Original(Path(__file__).parents[1]/f'shell/assets/cat/keyboard/alien_svg/teclear/{n}.svg')
    return cuerpo()+con_anillo(o('2.0-11' if n==1 else '2.0-12'),giro=giro,orbita=orbita)
F['patas']=capas_patas(lambda *c: svg(*c,top=0,bajo=92),furia(1,-7,22),furia(2,7,158),lambda l: apoyada(58 if l<0 else 302),lambda l: abierta(56,100,0,190))

# hablar, sin patas: el anillo le sube y le baja con cada sílaba, como un sombrero
def habla(ojo,b,alza=0,giro=-7,g=0,orbita=22,**p): return svg(cuerpo(),con_anillo(cabeza(pose(0,0,g) if g else '',ojo,b,**p),giro=giro,alza=alza,orbita=orbita),bajo=92)
F['hablando']=[habla('calma','sonrisa'),habla('calma','o',5,-9),habla('calma','abierta',13,-4,2),habla('calma','feliz',3,-10),habla('calma','abierta',9,-11,-2),habla('feliz','abierta',34,-17,4,40,rubor=True)]

if __name__=='__main__':
    out=Path(sys.argv[1])
    if 'fluido' in sys.argv: escribe_fluido(out,F,reposo(22),F['caminar'][3:],DEFS,'translate(10.8 12.42) scale(.94)'); sys.exit()
    for e,l in F.items():
        (out/e).mkdir(parents=True,exist_ok=True)
        for i,s in (l.items() if isinstance(l,dict) else enumerate(l,1)): (out/e/f'{i}.svg').write_text(s)
    import subprocess; subprocess.run([sys.executable,__file__,out,'fluido'],check=True)     # aparte: G() dibuja distinto
