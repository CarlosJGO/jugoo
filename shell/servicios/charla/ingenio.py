"""Lo que la mascota contesta pensando un poco: juegos, azar, elegir, letras, números y capitales.

Las frases están en ``repertorio.py``. Un juego a medias se acuerda durante diez minutos.
"""
from __future__ import annotations

import calendar
import random
import re
import secrets
from datetime import datetime, timedelta
from typing import Any, Callable

from ..hilo.entender import dedazos
from ..portapapeles.servicio import copy_text
from ..recordatorios.entender import _MESES, _N, _numero, llano
from .repertorio import SERIO, limpiar

_DURA = timedelta(minutes=10)
_LETRAS_CLAVE = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789-_.!"  # sin las que se confunden

ADIVINANZAS = (  # (lo que pregunta, respuestas que valen; la primera es la que enseña)
    ("oro parece, plata no es. ¿Qué es?", "el plátano", "banano"),
    ("blanco por dentro, verde por fuera. Si quieres que te lo diga, espera.", "la pera"),
    ("tiene agujas, pero no cose.", "el reloj"),
    ("tiene dientes y no come.", "el peine", "peinilla"),
    ("cuanto más le quitas, más grande se hace.", "un hueco", "hoyo", "agujero"),
    ("cuanto más seca, más se moja.", "la toalla"),
    ("tiene ciudades sin casas y ríos sin agua.", "un mapa"),
    ("sube y baja, pero nunca se mueve.", "la escalera", "escaleras"),
    ("tiene cuello y no tiene cabeza.", "una botella", "camisa"),
    ("te sigue todo el día y se va cuando apagas la luz.", "la sombra"),
    ("vuela sin alas y llora sin ojos.", "una nube"),
    ("es tuyo, pero los demás lo usan más que tú.", "tu nombre"),
    ("si me nombras, desaparezco.", "el silencio"),
    ("tiene hojas y no es árbol, tiene lomo y no es caballo.", "un libro", "cuaderno"),
    ("siempre corre y nunca camina, tiene boca y nunca habla.", "el río"),
    ("tiene patas y no camina, sostiene la comida y no la prueba.", "la mesa"),
    ("una cajita blanca como la cal: todos la saben abrir, nadie la sabe cerrar.", "el huevo"),
    ("lleva la casa al hombro, camina sin una pata y deja un hilito de plata.", "el caracol"),
    ("tiene teclas y no es piano; le pegas todo el día y no se queja.", "el teclado"),
    ("se rompe sin que nadie la toque, solo con no cumplirla.", "una promesa"),
    ("está una vez en un minuto, dos en un momento y ninguna en cien años.", "la letra m", "m"),
    ("¿qué pesa más: un kilo de plumas o un kilo de hierro?", "pesan igual", "lo mismo", "iguales", "ninguno"),
    ("el papá de Ana tiene cinco hijas: Nana, Nene, Nini, Nono y…", "Ana"),
    ("tiene ojos y no ve, vive bajo tierra y acaba en la sopa.", "la papa", "patata"),
    ("le quitas la ropa y quien llora eres tú.", "la cebolla"),
    ("redonda como un queso, y nadie puede darle un beso.", "la luna"),
    ("habla todos los idiomas y nunca fue a la escuela.", "el eco"),
    ("tiene cinco dedos, pero ni carne ni hueso.", "un guante", "guantes"),
    ("cuanto más hay, menos se ve.", "la oscuridad", "niebla"),
    ("se atrapa con facilidad, pero nadie la puede lanzar.", "la gripa", "gripe", "resfriado"),
)
TRIVIA = (
    ("¿cuál es el planeta más grande del sistema solar?", "Júpiter"), ("¿cuál es el planeta más cercano al Sol?", "Mercurio"),
    ("¿cuántos huesos tiene una persona adulta?", "206"), ("¿cuántos lados tiene un hexágono?", "6"), ("¿cuál es el océano más grande?", "el Pacífico"),
    ("¿qué gas del aire necesitamos para vivir?", "el oxígeno"), ("¿quién pintó la Mona Lisa?", "Leonardo da Vinci", "da vinci", "leonardo"),
    ("¿quién escribió «Cien años de soledad»?", "Gabriel García Márquez", "garcia marquez", "gabo"), ("¿en qué año llegó el ser humano a la Luna?", "1969"),
    ("¿cuál es el animal terrestre más rápido?", "el guepardo", "chita"), ("¿cuál es el animal más alto?", "la jirafa"),
    ("¿cuántos jugadores tiene en la cancha un equipo de fútbol?", "11"), ("¿cuántas patas tiene una araña?", "8"), ("¿qué país tiene forma de bota?", "Italia"),
    ("¿cuántos corazones tiene un pulpo?", "3"), ("¿cómo se llama el pingüino de Linux?", "Tux"), ("¿cuántos bits tiene un byte?", "8"),
    ("¿quién escribió «Don Quijote»?", "Miguel de Cervantes", "cervantes"), ("¿qué instrumento tiene 88 teclas?", "el piano"),
    ("¿qué metal es líquido a temperatura ambiente?", "el mercurio"), ("¿qué río colombiano desemboca junto a Barranquilla?", "el Magdalena"),
    ("¿en qué continente está Egipto?", "África"), ("¿cuántos minutos dura un partido de fútbol, sin alargue?", "90"), ("¿cuántos colores tiene el arcoíris?", "7"),
    ("¿cuál es el hueso más largo del cuerpo?", "el fémur"), ("¿qué fruta lleva el guacamole?", "el aguacate", "palta"),
    ("¿cuántas cuerdas tiene una guitarra normal?", "6"), ("¿qué órgano bombea la sangre?", "el corazón"), ("¿de qué color es la caja negra de un avión?", "naranja"),
    ("¿cuántos días tiene un año bisiesto?", "366"), ("¿qué animal es el más grande del mundo?", "la ballena azul", "ballena"),
)
CAPITALES = {pais: ciudad for par in (
    "Colombia:Bogotá|Venezuela:Caracas|Ecuador:Quito|Perú:Lima|Brasil:Brasilia|Chile:Santiago|Argentina:Buenos Aires|Uruguay:Montevideo|Paraguay:Asunción|Panamá:Ciudad de Panamá|"
    "Costa Rica:San José|Nicaragua:Managua|Honduras:Tegucigalpa|El Salvador:San Salvador|Guatemala:Ciudad de Guatemala|México:Ciudad de México|Cuba:La Habana|Haití:Puerto Príncipe|"
    "República Dominicana:Santo Domingo|Puerto Rico:San Juan|Jamaica:Kingston|Estados Unidos:Washington|Canadá:Ottawa|España:Madrid|Portugal:Lisboa|Francia:París|Italia:Roma|"
    "Alemania:Berlín|Reino Unido:Londres|Inglaterra:Londres|Escocia:Edimburgo|Irlanda:Dublín|Bélgica:Bruselas|Países Bajos:Ámsterdam|Holanda:Ámsterdam|Suiza:Berna|Austria:Viena|"
    "Grecia:Atenas|Turquía:Ankara|Rusia:Moscú|Ucrania:Kiev|Polonia:Varsovia|República Checa:Praga|Hungría:Budapest|Rumania:Bucarest|Bulgaria:Sofía|Croacia:Zagreb|Serbia:Belgrado|"
    "Suecia:Estocolmo|Noruega:Oslo|Dinamarca:Copenhague|Finlandia:Helsinki|Islandia:Reikiavik|China:Pekín|Japón:Tokio|Corea del Sur:Seúl|Corea del Norte:Pionyang|India:Nueva Delhi|"
    "Pakistán:Islamabad|Tailandia:Bangkok|Vietnam:Hanói|Filipinas:Manila|Mongolia:Ulán Bator|Irán:Teherán|Irak:Bagdad|Arabia Saudita:Riad|Líbano:Beirut|Siria:Damasco|"
    "Egipto:El Cairo|Marruecos:Rabat|Argelia:Argel|Túnez:Túnez|Nigeria:Abuya|Kenia:Nairobi|Etiopía:Adís Abeba|Senegal:Dakar|Ghana:Acra|Cabo Verde:Praia|"
    "Australia:Canberra|Nueva Zelanda:Wellington|Bolivia:Sucre, aunque el gobierno está en La Paz").split("|") for pais, ciudad in (par.split(":"),)}
_PAISES = {llano(pais): pais for pais in CAPITALES}
_PREGUNTABLES = [p for p in CAPITALES if p not in {"Bolivia", "Holanda", "Inglaterra"} and llano(p) not in llano(CAPITALES[p])]

_MONEDA = re.compile(r"(?:(?:lanza|tira|echa|lanzame|tirame) )?(?:una |la )?moneda(?: al aire)?|cara o (?:sello|cruz)|(?:echalo |echemoslo )?a (?:la )?suerte")
_DADOS = re.compile(rf"(?:(?:lanza|tira|echa|lanzame|tirame|rueda) )?(?:(?:el |los )?(?P<n>{_N}) )?(?:el |los )?dados?(?: de (?P<caras>\d+)(?: caras| lados)?)?|(?P<n2>\d{{1,2}})?d(?P<caras2>\d{{1,3}})")
_NUMERO = re.compile(r"(?:(?:dame|di|dime|escoge|elige|saca) )?(?:un |otro )?numero(?: (?:al azar|aleatorio|random|cualquiera|de la suerte))?(?: (?:del|entre|de|desde) (?:el )?(?P<a>\d{1,9}) (?:al|a|y|hasta) (?:el )?(?P<b>\d{1,9}))?")
_ELIGE = re.compile(r"\W*(?:oye\W+)?(?:(?:ayudame a )?(?:elige|elegir|escoge|escoger|decide|decidir)(?:me)?(?: (?:entre|tu|uno|una))*|(?:que|cual) (?:elijo|escojo|prefieres|es mejor|hago|como|me pongo|compro|pido|veo|uso|te gusta mas)|"
                    r"que (?:es )?mejor|prefieres|no se si|dudo entre|me (?:pongo|llevo|compro|como|quedo con|pido))\b\W*(?P<que>.+?\W*(?:,|\b(?:o|u|vs|y)\b).+)")
_SUELTAS = re.compile(r"\W*(?P<que>(?!(?:que|cual|como|cuando|donde|quien|cuant\w+|va|hay|si|abre|busca|recuerda\w*)\b)[\w ]{2,30}?\b(?:o|u|vs)\b[\w ]{2,30})\?\W*")
_DOS = re.compile(r"(?P<que>(?!(?:que|cual|como|cuando|donde|quien|va|hay|si|no|abre|busca|mas|uno|dos)\b)\w+(?: \w+)? o \w+(?: \w+)?)")
_SEPARA = re.compile(r"\s*,\s*(?:(?:o|u|y)\s+)?|\s+(?:o|u|vs\.?)\s+", re.IGNORECASE)
_BOLA = re.compile(r"(?:(?:crees|piensas|te parece|sera|dime si|tu) que |tu crees que )?(?:(?:me )?(?:deberia|debo|conviene|podre|lograre|vale la pena|es buena idea|es mala idea|hago bien en)|sera que|crees que|(?:voy|va|vamos|van) a|si o no|bola (?:magica|8)|tendre|saldra)(?: .+)?")
_BOLA_SEGURA = re.compile(r"(?:me )?(?:deberia|debo|conviene)|sera que|si o no|bola (?:magica|8)|crees que")  # sin «¿?» también se sabe que preguntan
_PPT = ("piedra", "papel", "tijera")
_CLAVE = re.compile(r"(?:(?:genera|crea|dame|hazme|haz|inventa|inventate|generame|creame|necesito|quiero)(?:me)? )(?:una |otra )?(?:nueva )?(?:clave|contrasena|password)(?: (?:nueva|segura|fuerte|aleatoria|al azar))*(?: (?:de|con) (?P<n>\d{1,3})(?: (?:letras|caracteres|digitos))?)?")
_ADIVINA = re.compile(r"(?:(?:juguemos|jugar|vamos a jugar|quiero jugar) (?:a )?)?(?:adivin\w+ (?:un |el )(?:numero)|piensa (?:en )?(?:un|otro) numero)")
_ACERTIJO = re.compile(r"(?:(?:dime|dame|ponme|cuentame|echame|hazme|di|sabes|quiero|a ver) )?(?:(?:una|otra|un|otro|alguna?) )?(?:adivinanzas?|acertijos?)")
_TRIVIA = re.compile(r"(?:(?:hazme|ponme|dame|dime|juguemos|quiero|jugar|a ver) )?(?:(?:una|otra|a|la) )?(?:pregunta de )?(?:trivia|quiz|cultura general)|ponme a prueba|juguemos(?: (?:algo|a algo|un rato))?|quiero jugar(?: \w+)?|jugamos|a que jugamos")
_MENTAL = re.compile(r"(?:(?:ponme|hazme|dame|quiero) )?(?:(?:una|otra) )?(?:multiplicacion|cuenta mental|cuenta dificil|reto mental|operacion)|practiquemos(?: las)? (?:tablas|matematicas)|preguntame las tablas")
_OTRA = re.compile(r"(?:y |dame |dime |ponme |venga |dale )?(?:otr[oa]|la siguiente|siguiente|una mas)(?: mas)?")
_RINDO = re.compile(r"(?:me rindo|no se|ni idea|no lo se|no tengo idea|(?:dime |cual es |cual era |di )?(?:la )?(?:respuesta|solucion)|cual es|cual era|que es|paso|dime(?:la|lo)?|me doy|no me la se)")
_PISTA = re.compile(r"(?:(?:dame|quiero|una|otra|dime) )*(?:pista|ayudita)")
_INTENTO = re.compile(r"(?:(?:es|son|sera|era|creo que(?: es)?|puede ser|tal vez|quizas?) )?(?:(?:el|la|los|las|un|una|unos|unas|mi|tu|lo|de) )?\w+(?: \w+)?")
_CAPITAL = re.compile(r"(?:(?:cual|como) (?:es|se llama) )?(?:la )?capital del? (?:la |el |los )?(?P<pais>.+)")
_DE_QUIEN = re.compile(r"(?:de )?(?:que|cual) pais(?: es)?(?: (?:tiene|con))?(?: (?:de|la|por))* capital (?:es )?(?P<ciudad>.+)|(?P<ciudad2>.+) es (?:la )?capital de (?:que|cual)(?: pais)?")
_LETRAS = re.compile(r"\W*(?:cuantas (?P<que>letras|palabras|vocales) (?:tiene|hay en|son)(?: la (?:palabra|frase))?)\s+(?P<t>.+)")
_REVES = re.compile(r"\W*(?:(?:escribe|pon|di|como (?:es|se escribe|se dice)|voltea)\s+)?(?P<t>.+?)\s+al reves\W*")
_DELETREA = re.compile(r"\W*(?:deletrea(?:me)?|como se deletrea)\s+(?P<t>.+)")
_CAJA = re.compile(r"\W*(?:(?:escribe|pon|pasa)\s+)?(?P<t>.+?)\s+(?:en|a) (?P<c>mayusculas?|minusculas?)\W*")
_PALINDROMO = re.compile(r"\W*(?:es\s+)?(?P<t>.+?)\s+(?:es\s+)?(?:un )?palindromo\W*")
_BASES = re.compile(r"(?:(?:cuanto es|como es|como se escribe|pasa|escribe|convierte) )?(?:el )?(?P<n>\d{1,9}) (?:en|a) (?:numeros? )?(?P<base>romanos?|binario|hexadecimal|hexa|octal)")
_TABLA = re.compile(rf"(?:(?:dime|dame|recuerdame|cual es) )?(?:la )?tabla del? (?P<n>{_N})")
_HASTA = re.compile(rf"cuenta (?:(?:de|desde) 1 )?hasta (?:el )?(?P<n>{_N}|cien|mil|infinito|\d+)")
_PRIMO = re.compile(r"(?:(?:el )?(?P<n>\d{1,9}) es|es (?:el )?(?P<n2>\d{1,9})) (?:un )?(?:numero )?primo")
_BISIESTO = re.compile(r"(?:(?:el )?(?P<a>\d{4}) (?:es|fue|sera)|(?:es|fue|sera) (?:el )?(?P<a2>\d{4})|(?P<este>este ano) es|es (?:este ano )?) ?bisiesto")
_DIAS_MES = re.compile(r"cuantos dias (?:tiene|trae) (?P<mes>" + "|".join(_MESES) + r"|este mes)(?: de (?P<a>\d{4}))?")
_EDAD = re.compile(r"(?:(?:cuantos anos|que edad) (?:tengo|tiene|cumplo|tendria)(?: (?:alguien|una persona))?(?: (?:si|que|quien))* (?:naci|nacio)(?: en)?(?: el(?: ano)?)?|si naci en) (?P<a>(?:19|20)\d\d)(?: .{0,20})?")


def romano(n: int) -> str:
    texto = ""
    for valor, letra in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        texto += letra * (n // valor)
        n %= valor
    return texto


def opciones(texto: str) -> list[str]:
    """«pizza, arepa o sushi» → las tres."""
    partes = [p.strip(" ¿?¡!.«»\"'") for p in _SEPARA.split(texto)]
    if len(partes) == 1:
        partes = [p.strip(" ¿?¡!.") for p in re.split(r"\s+y\s+", texto)]
    return [p for p in partes if p]


class Ingenio:
    def __init__(self, frase: Callable[..., str], reloj: Callable[[], datetime], copiar: Callable[[str], bool] = copy_text) -> None:
        self._frase, self._reloj, self._copiar = frase, reloj, copiar
        self._juego: dict[str, Any] = {}  # {"clase", "es": respuestas, "hasta": cuándo se olvida…}
        self._puestas: list[str] = []

    def contestar(self, frase: str) -> str:
        """Lo que responde, o "" si no va de esto."""
        texto = " ".join(frase.split())
        plano = llano(texto)
        limpio = limpiar(plano)
        return (self._jugando(limpio) or self._empezar(limpio) or self._azar(limpio, plano, texto)
                or self._letras(texto, plano) or self._numeros(limpio) or self._lugares(limpio))

    # ── juegos ──
    def _empezar(self, limpio: str) -> str:
        if _ACERTIJO.fullmatch(limpio):
            return self._preguntar("acertijo")
        if _TRIVIA.fullmatch(limpio):
            return self._preguntar("trivia")
        if _MENTAL.fullmatch(limpio):
            return self._preguntar("mental")
        if _ADIVINA.fullmatch(limpio):
            self._juego = {"clase": "numero", "es": random.randint(1, 100), "van": 0, "hasta": self._reloj() + _DURA}
            return self._frase("adivina_empieza")
        return ""

    def _preguntar(self, clase: str) -> str:
        if clase == "mental":
            a, b, c = random.randint(3, 12), random.randint(3, 12), random.randint(2, 30)
            que, *valen = random.choice(((f"¿cuánto es {a} × {b}?", str(a * b)), (f"¿cuánto es {a} × {b} + {c}?", str(a * b + c)),
                                         (f"¿cuánto es {a * b} ÷ {a}?", str(b)), (f"¿cuánto es {a * 10 + c} − {c + b}?", str(a * 10 - b))))
        elif clase == "trivia" and random.random() < 0.4:
            pais = random.choice(_PREGUNTABLES)
            que, *valen = f"¿cuál es la capital de {pais}?", CAPITALES[pais]
        else:
            todas = ADIVINANZAS if clase == "acertijo" else TRIVIA
            quedan = [una for una in todas if una[0] not in self._puestas]
            if not quedan:
                self._puestas, quedan = [], list(todas)
            que, *valen = random.choice(quedan)
            self._puestas.append(que)
        self._juego = {"clase": clase, "es": valen, "hasta": self._reloj() + _DURA}
        return self._frase("acertijo", eso=que)

    def _jugando(self, limpio: str) -> str:
        juego = self._juego
        if not juego or self._reloj() > juego["hasta"]:
            self._juego = {}
            return ""
        if juego["clase"] == "hecho":  # acabado, pero «otra» todavía se entiende
            return self._preguntar(juego["otra"]) if _OTRA.fullmatch(limpio) else ""
        if juego["clase"] == "numero":
            return self._tanteo(limpio, juego)
        valen = juego["es"]
        if _acierta(limpio, valen):
            return self._acabar("acierto", valen[0], juego["clase"])
        if _RINDO.fullmatch(limpio):
            return self._acabar("solucion", valen[0], juego["clase"])
        if _PISTA.fullmatch(limpio):
            if valen[0].isdigit():
                n = int(valen[0])
                return self._frase("pista_numero", desde=max(0, n - random.randint(1, 5)), hasta=n + random.randint(1, 5))
            nombre = re.sub(r"^(?:el|la|los|las|un|una|tu) ", "", valen[0])
            return self._frase("pista", letra=nombre[0].upper(), n=sum(c.isalpha() for c in nombre))
        if _OTRA.fullmatch(limpio):
            return self._preguntar(juego["clase"])
        # Solo lo que puede ser una respuesta: lo demás le toca a quien sepa.
        suena = limpio.isdigit() if valen[0].isdigit() else re.match(r"(?:es|sera|creo|el|la|los|las|un|una|lo) ", limpio) and _INTENTO.fullmatch(limpio)
        return self._frase("fallo") if suena else ""

    def _tanteo(self, limpio: str, juego: dict[str, Any]) -> str:
        if _RINDO.fullmatch(limpio):
            self._juego = {}
            return self._frase("solucion", eso=juego["es"])
        dicho = re.fullmatch(rf"(?:(?:es|sera|el|creo que|y) )*(?P<n>{_N})", limpio)
        if not dicho:
            return ""
        n, es = _numero(dicho["n"]), juego["es"]
        juego["van"] += 1
        van = f"{juego['van']} intento{'s' if juego['van'] > 1 else ''}"
        if n == es:
            self._juego = {}
            return self._frase("adivina_ya", eso=es, n=van, pocos=juego["van"] <= 5)
        if abs(n - es) <= 3:
            return self._frase("adivina_cerca", sube=n < es)
        return self._frase("adivina_mas" if n < es else "adivina_menos", eso=n, n=van)

    def _acabar(self, tema: str, era: str, clase: str) -> str:
        self._juego = {"clase": "hecho", "otra": clase, "hasta": self._reloj() + _DURA}
        return self._frase(tema, eso=era)

    # ── azar ──
    def _azar(self, limpio: str, plano: str, texto: str) -> str:
        if _MONEDA.fullmatch(limpio):
            return self._frase("moneda", eso=random.choice(("cara", "sello")))
        if dados := _DADOS.fullmatch(limpio):
            n, caras = _numero(dados["n"] or dados["n2"] or "1"), int(dados["caras"] or dados["caras2"] or 6)
            if not 1 <= n <= 20 or not 2 <= caras <= 1000:
                return "Me caben hasta 20 dados, de 2 a 1000 caras."
            tiros = [random.randint(1, caras) for _ in range(n)]
            return self._frase("dado", eso=" + ".join(map(str, tiros)) + (f" = {sum(tiros)}" if n > 1 else ""))
        if (numero := _NUMERO.fullmatch(limpio)) and limpio != "numero":
            a, b = sorted((int(numero["a"] or 1), int(numero["b"] or 100)))
            return self._frase("numero", eso=random.randint(a, b))
        if clave := _CLAVE.fullmatch(limpio):
            n = int(clave["n"] or 16)
            if not 8 <= n <= 64:
                return "Entre 8 y 64 caracteres: con menos la adivinan, y con más no te la reciben."
            nueva = "".join(secrets.choice(_LETRAS_CLAVE) for _ in range(n))
            return self._frase("clave_lista" if self._copiar(nueva) else "clave_sin_copiar", que=nueva)
        if re.fullmatch(r"(?:(?:juguemos|jugar|jugamos|vamos) )?(?:a )?piedra papel (?:o |y )?tijeras?", limpio):
            return self._frase("ppt_empieza")
        if limpio.rstrip("s") in _PPT:
            suyo, mio = _PPT.index(limpio.rstrip("s")), secrets.randbelow(3)
            return self._frase(("ppt_empate", "ppt_gana", "ppt_pierde")[(suyo - mio) % 3], mio=_PPT[mio])
        elige = _ELIGE.fullmatch(plano) or _SUELTAS.fullmatch(plano)
        if elige and len(partes := opciones(texto[elige.start("que"):elige.end("que")])) > 1 and max(map(len, partes)) <= 60:
            return self._frase("bola_serio") if SERIO.search(plano) else self._frase("elijo", eso=random.choice(partes))
        if _BOLA.fullmatch(limpio) and ("?" in texto or _BOLA_SEGURA.match(limpio)):
            return self._frase("bola_serio" if SERIO.search(plano) else "bola")
        return ""

    def entre_dos(self, frase: str) -> str:
        """«pizza o arepa», sin más. Va después de los temas: «messi o cristiano» es uno."""
        dos = _DOS.fullmatch(llano(frase).strip(" .!¿?"))
        return self._frase("elijo", eso=random.choice(dos["que"].split(" o "))) if dos else ""

    # ── letras y números ──
    def _letras(self, texto: str, plano: str) -> str:
        def suyo(pieza: re.Match) -> str:
            return texto[pieza.start("t"):pieza.end("t")].strip(" ¿?¡!.,«»\"'")
        if (pide := _LETRAS.fullmatch(plano)) and (t := suyo(pide)):
            n = len(t.split()) if pide["que"] == "palabras" else sum(c.isalpha() for c in t) if pide["que"] == "letras" else sum(c in "aeiou" for c in llano(t))
            return f"«{t}» tiene {n} {pide['que'] if n != 1 else pide['que'].removesuffix('es') if pide['que'] == 'vocales' else pide['que'][:-1]}."
        if (pide := _DELETREA.fullmatch(plano)) and (t := suyo(pide)):
            return " · ".join(t.upper().replace(" ", "␣"))
        if (pide := _REVES.fullmatch(plano)) and (t := suyo(pide)):
            return f"«{t[::-1]}»"
        if (pide := _CAJA.fullmatch(plano)) and (t := suyo(pide)):
            return t.upper() if pide["c"].startswith("may") else t.lower()
        if (pide := _PALINDROMO.fullmatch(plano)) and (t := suyo(pide)):
            letras = re.sub(r"\W", "", llano(t))
            return f"Sí: «{t}» se lee igual al derecho y al revés." if letras == letras[::-1] else f"No: al revés sería «{t[::-1]}»."
        return ""

    def _numeros(self, limpio: str) -> str:
        if pide := _BASES.fullmatch(limpio):
            n, base = int(pide["n"]), pide["base"]
            if base.startswith("romano"):
                return f"{n} en romanos es {romano(n)}." if 1 <= n <= 3999 else "En romanos solo sé del 1 al 3999."
            return f"{n} en {base} es {format(n, {'b': 'b', 'h': 'X', 'o': 'o'}[base[0]])}."
        if pide := _TABLA.fullmatch(limpio):
            n = _numero(pide["n"])
            return "\n".join(f"{n} × {i} = {n * i}" for i in range(1, 11))
        if pide := _HASTA.fullmatch(limpio):
            n = _numero(pide["n"]) if re.fullmatch(_N, pide["n"]) else 9999
            return ", ".join(map(str, range(1, n + 1))) + ". ¡Listo!" if 1 <= n <= 30 else "1, 2, 3… me dio sueño. Hasta 30 te cuento."
        if pide := _PRIMO.fullmatch(limpio):
            n = int(pide["n"] or pide["n2"])
            divisor = next((d for d in range(2, int(n ** 0.5) + 1) if n % d == 0), 0)
            return f"Sí, {n} es primo." if n > 1 and not divisor else f"No: {n} es {divisor} × {n // divisor}." if divisor else f"No, el {n} no cuenta como primo."
        if pide := _BISIESTO.fullmatch(limpio):
            año = int(pide["a"] or pide["a2"] or self._reloj().year)
            es = lambda a: a % 4 == 0 and (a % 100 != 0 or a % 400 == 0)
            return f"Sí, {año} es bisiesto: tiene 29 de febrero." if es(año) else f"No, {año} no es bisiesto. El siguiente es {next(a for a in range(año + 1, año + 9) if es(a))}."
        if pide := _DIAS_MES.fullmatch(limpio):
            hoy = self._reloj()
            año, mes = int(pide["a"] or hoy.year), hoy.month if pide["mes"] == "este mes" else _MESES.index(pide["mes"]) + 1
            return f"{_MESES[mes - 1].capitalize()} de {año} tiene {calendar.monthrange(año, mes)[1]} días."
        if pide := _EDAD.fullmatch(limpio):
            n = self._reloj().year - int(pide["a"])
            return f"Este año, {n}. Si todavía no ha sido el cumpleaños, {n - 1}." if n > 0 else "¿Del futuro? Bienvenida la visita."
        return ""

    def _lugares(self, limpio: str) -> str:
        if pide := _DE_QUIEN.fullmatch(limpio):
            ciudad = pide["ciudad"] or pide["ciudad2"]
            pais = next((p for p, c in CAPITALES.items() if llano(c).split(",")[0] == ciudad), "")
            return self._frase("capital", pais=pais, que=CAPITALES[pais]) if pais else ""
        if pide := _CAPITAL.fullmatch(limpio):
            pais = _PAISES.get(pide["pais"], "")
            return self._frase("capital", pais=pais, que=CAPITALES[pais]) if pais else self._frase("capital_no", pais=pide["pais"].title())
        return ""


def _acierta(limpio: str, valen: list[str]) -> bool:
    """Con un dedazo también vale, y sin artículo."""
    palabras = limpio.split()
    if len(palabras) > 7:
        return False
    if valen[0].isdigit():
        ultimo = re.search(rf"\b(\d+|{_N})$", limpio)
        return bool(ultimo) and _numero(ultimo[1]) == int(valen[0])
    for vale in valen:
        suyas = re.sub(r"^(?:el|la|los|las|un|una|tu|lo|pesan) ", "", llano(vale)).split()
        for i in range(len(palabras) - len(suyas) + 1):
            if all(a == b or len(b) >= 5 and dedazos(a, b) <= 1 for a, b in zip(palabras[i:], suyas)):
                return True
    return False
