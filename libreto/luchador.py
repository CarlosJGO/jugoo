"""Dibuja los estados del gato luchador: python3 libreto/luchador.py shell/assets/cat/keyboard/luchador_svg [estado…]

idle/1 y teclear/1-2 son los originales. Usa las coreografías de serie de gatolib:
es el ejemplo mínimo, solo piezas.
"""
from pathlib import Path
from gatolib import C, G, Gato, Original, P, aplasta, capas, con_brazo, espejo

O = Original(Path(__file__).parents[1]/'shell/assets/cat/keyboard/luchador_svg/idle/1.svg'); K = '#1B0B26'
F, Q = (Original(Path(__file__).parents[1]/f'shell/assets/cat/keyboard/luchador_svg/teclear/{i}.svg') for i in (1,2))
class Luchador(Gato):
    defs,marco,cx=O.defs,O.marco,172
    borde,color1,color2=K,'#FFD23F','#FF4FA0'
    def cola(self,v): return G(f'rotate({v*6} 290 200)',O('1-3'))
    def cuerpo(self): return O('0 4')
    def apoyada(self,l,alza=0): return G(f'translate(0 {-alza})',O('6-7' if l<0 else '8-9'))
    def palma(self,l,alza,g):
        x,y=172+l*122,178-alza
        return G(f'rotate({g} {x} 214)',P(f'M{x-20} 218 V{y+20} C{x-44} {y-6} {x-26} {y-34} {x} {y-32} C{x+26} {y-34} {x+44} {y-6} {x+20} {y+20} V218 Z','url(#p)',K,8),C(x,y+4,12,9,'#FF8FA8'),*[C(x+a,y+b,5.5,6,'#FF8FA8') for a,b in ((-16,-10),(0,-17),(16,-10))])
    def cabeza(self,ojo,boca,mira,rubor):
        dx,dy=mira
        if ojo=='calma': o=O('5.10-15')
        elif ojo in('feliz','cerrado'):
            d='M84 126 Q108 96 132 126' if ojo=='feliz' else 'M84 116 Q108 138 132 118'; d=P(d,s=K,w=9); o=d+espejo(d,160)
        else:
            r=15 if ojo=='grande' else 11; o=''.join(C(x+dx,120+dy*.6,r,r+1,K)+C(x+dx-4,115+dy*.6,4,4,'#fff') for x in(112,208))
        b={'w':O('5.18-19'),'feliz':P('M130 160 Q160 188 190 160',s=K,w=8),'o':C(160,167,10,9,'#7A1238',K,6),'abierta':P('M128 156 Q160 164 192 156 Q190 186 160 186 Q130 186 128 156 Z','#7A1238',K,7)+C(160,179,14,5,'#FF8FA8')}[boca]
        return G(O.t('5'),O('5.0-9'),o,O('5.16-17'),b,O('5.20'))

    # ---- teclear por capas: furioso y a puñetazos, como en los originales
    def hablando(self):                 # se presenta como en el ring; el final es el grito de guerra
        q = lambda ojo, boca, **p: self.figura(ojo=ojo, boca=boca, izq=None, der=None, **p)
        return self.dichos(q('calma', 'w'), q('calma', 'o', giro=-2), q('calma', 'abierta', giro=3), q('calma', 'feliz'), q('calma', 'abierta', giro=-3), self.caras()[1])
    def caras(self):
        q=lambda o,t: o('0-3 5')+G(O.t('5'),o('6.0-20' if t else '6.0-17'))
        return q(F,1),q(Q,0)
    def arriba(self,l): return con_brazo(F('7.0-3'),'#B98A7C',K,24,74,8)

    def _biceps(self,l):                 # el brazo sale del hombro, dobla en el codo y cierra el puño junto a la oreja
        x=lambda a:172+l*a
        return capas([f'M{x(84)} 206 Q{x(132)} 214 {x(150)} 178 L{x(140)} 118'],[(K,58),('#F3D9B8',42)])+C(x(122),176,20,15,'#F3D9B8')+P(f'M{x(106)} 172 Q{x(122)} 152 {x(138)} 164',s=K,w=7)+C(x(138),104,28,26,'url(#p)',K,8)+P(f'M{x(128)} 96 V112 M{x(142)} 96 V112',s=K,w=6)
    def transformar(self):              # coge impulso, saca bíceps y cae al ring
        brazos=self._biceps(-1)+self._biceps(1)
        golpe=''.join(P(f'M{180+l*a} {b} L{180+l*c} {d}',s='#FFD23F',w=9) for l in (-1,1) for a,b,c,d in ((146,150,170,132),(152,176,182,172)))
        return [self.cuadro(ojo='cerrado',y=26,izq=None,der=None),self.svg(self.figura(ojo='abierto',boca='abierta',y=-14,izq=None,der=None),brazos),
            self.svg(golpe,aplasta(1.06,.86,self.figura(ojo='feliz',boca='abierta')))]
if __name__ == '__main__': Luchador.principal()
