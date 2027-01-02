"""Qué se le dicta a la libreta: «agrega leche y pan a la lista», «gasté 20 mil en almuerzo», «dejé de fumar ayer»."""
from __future__ import annotations

import re
from datetime import date, timedelta
from typing import NamedTuple

from ..memoria.entender import claves
from ..recordatorios.entender import _DENTRO, _DIA, _HORA, _N, _numero, llano

_OYE = r"\W*(?:(?:oye|ey|hey|mira|porfa|por favor)\W+)?"

# ── listas ──
MERCADO = "mercado"
_COMPRAS = {"mercado", "compra", "compras", "super", "supermercado", "tienda", "mandado", "mandados", "despensa"}
# De estas se encargan otros.
_LISTA = r"(?:la |mi |una |tu )?lista\b(?! (?:de |del )?(?:reproduccion|tareas?|recordatorios?|canciones|archivos))(?: (?:de |del |de la |de las |de los |para )(?:el |la |las |los |mi |mis )?(?P<lista>\w+(?: \w+)?))?"
_AGREGA = r"(?:agrega|anade|apunta|anota|pon|mete|suma|escribe|incluye)(?:r|me|le|los|las)?"
_MAS = re.compile(_OYE + rf"{_AGREGA}\s+(?P<que>.+?)\s+(?:a|en|para) {_LISTA}\W*")
_MAS_2 = re.compile(_OYE + rf"(?:{_AGREGA}\s+)?(?:a|en|para) {_LISTA}\s*[:,]\s*(?:{_AGREGA}\s+)?(?P<que>.+)")
_MAS_3 = re.compile(_OYE + rf"{_LISTA}\s*:\s*(?P<que>.+)")
_COMPRAR = re.compile(_OYE + r"(?:(?:hay que|tengo que|toca|debo|falta|necesito|me falta) comprar|se (?:acabo|acabaron|esta acabando|estan acabando)|ya no (?:hay|queda|quedan)|no (?:queda|quedan))\s+(?P<que>\w+(?:,? \w+){0,8})\W*")
_NO_ES_COMPRA = re.compile(r"\b(?:tiempo|bateria|internet|luz|dia|ano|semana|plata|dinero|paciencia|ganas|memoria|espacio|energia|fiesta|vacaciones|amor|nada|nadie|algo|regalos?|juego|agua caliente|mundo|pelicula|serie|temporada|partido|clases?|examen|mes|recreo|descanso|trabajo|tema|discusion|todo|eso|esto)\b")
_VER = re.compile(_OYE + rf"(?:(?:que (?:hay|tengo|falta|dice|llevo|tiene|va)(?: (?:en|de|por comprar))?|muestra(?:me)?|ver|dime|lee(?:me)?|ensena(?:me)?|dame|abre|cual es|como va) )?{_LISTA}\W*")
_VER_COMPRA = re.compile(_OYE + r"(?:que (?:compro|hay que comprar|falta comprar|tengo que comprar|falta por comprar|me falta comprar|toca comprar))(?: (?:hoy|en el (?:mercado|super)|del? mercado))?\W*")
_LISTAS = re.compile(_OYE + r"(?:(?:que|cuales|muestra(?:me)?|ver|cuantas) )?(?:(?:son )?(?:mis|las) )?listas(?: (?:tengo|hay|tienes))?\W*")
_MENOS = re.compile(_OYE + rf"(?:tacha|quita|borra|saca|elimina|retira)(?:me|le)?\s+(?P<que>.+?)\s+(?:de|en) {_LISTA}\W*")
_COMPRE = re.compile(_OYE + r"(?:tacha|ya (?:compre|tengo|hay|traje|consegui)|(?:compre|traje))\s+(?P<que>.+?)\W*")
_VACIA = re.compile(_OYE + rf"(?:vacia|borra|limpia|elimina|quita|bota)(?:me)?\s+(?:tod[oa]s? )?{_LISTA}\W*")
_COMPRE_TODO = re.compile(_OYE + r"ya (?:compre|traje|tengo) todo\W*|" + _OYE + r"ya (?:hice|fui a hacer) (?:el mercado|la compra|las compras)\W*")
_ARTICULO = re.compile(r"(?:el|la|los|las|lo|unos|unas|mas|tambien)\s+", re.IGNORECASE)


class DeLista(NamedTuple):
    hace: str  # "mas", "menos", "ver", "vaciar", "listas"
    lista: str = ""  # "": la de la última vez
    cosas: tuple[str, ...] = ()
    seguro: bool = True  # si no, solo vale si esas cosas están en la lista


def _nombre(pide: re.Match, texto: str) -> str:
    if not pide["lista"]:
        return ""
    return MERCADO if pide["lista"].split()[0] in _COMPRAS else texto[pide.start("lista"):pide.end("lista")].lower()


def cosas(texto: str) -> tuple[str, ...]:
    """«leche, 2 panes y huevos» → las tres. «Mac y queso» también son dos: no se puede saber."""
    partes = re.split(r"\s*[,;]\s*(?:y\s+)?|\s+[ye]\s+(?=\w)", texto.strip(" .,;:¡!"))
    return tuple(dict.fromkeys(limpia for p in partes if (limpia := _ARTICULO.sub("", p.strip(), count=1) if _ARTICULO.match(llano(p.strip())) else p.strip())))


def de_lista(frase: str) -> DeLista | None:
    texto = " ".join(frase.split())
    plano = llano(texto)
    if _LISTAS.fullmatch(plano):
        return DeLista("listas")
    if _VER_COMPRA.fullmatch(plano):
        return DeLista("ver", MERCADO)
    for patron in (_MAS, _MAS_2, _MAS_3):
        if mas := patron.fullmatch(plano):
            return DeLista("mas", _nombre(mas, texto), cosas(texto[mas.start("que"):mas.end("que")]))
    if vacia := _VACIA.fullmatch(plano):
        return DeLista("vaciar", _nombre(vacia, texto))
    if _COMPRE_TODO.fullmatch(plano):
        return DeLista("vaciar", MERCADO, seguro=False)
    if menos := _MENOS.fullmatch(plano):
        return DeLista("menos", _nombre(menos, texto), cosas(texto[menos.start("que"):menos.end("que")]))
    if ver := _VER.fullmatch(plano):
        return DeLista("ver", _nombre(ver, texto))
    if "?" in texto or _DIA.search(plano) or _HORA.search(plano) or _DENTRO.search(plano):
        return None  # «tengo que comprar pan mañana» es un recordatorio
    if (falta := _COMPRAR.fullmatch(plano)) and not _NO_ES_COMPRA.search(falta["que"]):
        return DeLista("mas", MERCADO, cosas(texto[falta.start("que"):falta.end("que")]))
    if compre := _COMPRE.fullmatch(plano):
        return DeLista("menos", "", cosas(texto[compre.start("que"):compre.end("que")]), seguro=plano.lstrip(" ¡").startswith("tacha"))
    return None


def misma(una: str, otra: str) -> bool:
    """«la leche» y «leche deslactosada» son la misma cosa; «pan» y «panela», no."""
    suyas, otras = set(claves(una)), set(claves(otra))
    return llano(una) == llano(otra) or bool(suyas and otras) and (suyas <= otras or otras <= suyas)


# ── gastos ──
_CANTIDAD = (rf"\$? ?(?:(?P<n>\d{{1,3}}(?:[.,]\d{{3}})+|\d+(?:[.,]\d{{1,2}})?)(?: ?(?P<u>mil|k|lucas?|lukas?|barras?|millon(?:es)?|palos?))?|(?P<p>{_N}) (?P<up>mil|lucas?|lukas?|barras?|millon(?:es)?|palos?)|(?P<mil>mil))"
             r"(?P<medio> y medio)?(?: (?:de )?pesos)?(?! ?(?:horas?|minutos?|dias?|semanas?|meses|anos?|segundos?|gb|megas|gigas|kilos?|km|veces|%|por ciento)\b)(?![\w.,]*\d)")
_CUANDO = r"(?:(?:hoy|ayer|antier|anoche|(?:el )?(?:lunes|martes|miercoles|jueves|viernes|sabado|domingo)(?: pasado)?)\W+)?"
_GASTE = re.compile(_OYE + rf"(?:(?:anota|apunta|registra|agrega)(?:me)?\W+(?:que\s+|(?:un |el )?gasto(?: de)?\W+)?)?{_CUANDO}(?:me\s+|le\s+|ya\s+)*(?:gaste|pague|se me fueron|di|inverti)\s+{_CANTIDAD}(?:\s+(?:en|por|de|para|a|del)\s+(?P<que>.+?))?\W*")
_ANOTA_GASTO = re.compile(_OYE + rf"(?:(?:anota|apunta|registra|agrega)(?:me)?\W+(?:un |el )?)?gastos?(?: de)?\W+{_CANTIDAD}(?:\s+(?:(?:en|por|de|para)\s+)?(?P<que>.+?))?\W*")
_PAGUE_QUE = re.compile(_OYE + rf"{_CUANDO}(?:me\s+|ya\s+)*(?:pague|compre|gaste en|comi|almorce)\s+(?P<que>.+?)\s+(?:por|en|a|y (?:me )?(?:costo|salio(?: en)?|valio|pague|fueron|gaste))\s+{_CANTIDAD}\W*")
_COSTO = re.compile(_OYE + rf"(?P<que>(?:el|la|los|las|un|una|mi)\s+.+?)\s+(?:me )?(?:costo|salio en|valio|costaron|salieron en)\s+{_CANTIDAD}\W*")
_VECES = {"mil": 1000, "k": 1000, "luca": 1000, "luka": 1000, "barra": 1000, "millon": 1_000_000, "millone": 1_000_000, "palo": 1_000_000}

_PERIODO = (r"(?P<cuando>hoy|ayer|(?:en |del? |durante )?(?:la semana pasada|esta semana|la semana|(?:el )?mes pasado|este mes|el mes|este ano|el ano)|en total)")
_CUANTO = re.compile(_OYE + rf"(?:en |y )?(?:{_PERIODO.replace('cuando', 'antes')} )?(?:cuant[oa]s?(?: (?:plata|dinero))? (?:he gastado|gaste|llevo gastad[oa]|llevo gastando|va gastad[oa]|gasto|se me (?:ha ido|fue)|llevo)|(?:mis|los|ver(?: mis)?|muestrame (?:mis|los)) gastos|gastos|(?:en )?que (?:he gastado|gaste|gasto mas)|(?:en que|a donde|para donde) se me (?:va|fue|ha ido) (?:la plata|el dinero|tanta plata))"
                     rf"(?: {_PERIODO})?(?: (?:en|de|por) (?!(?:la semana|el mes|el ano)\b)(?P<que>.+?))?(?: {_PERIODO.replace('cuando', 'luego')})?\W*")
_QUITA_GASTO = re.compile(_OYE + r"(?:borra|quita|elimina|deshaz)(?:me)? (?:el |ese |mi )?(?:ultimo )?gasto\W*")


def _pesos(c: re.Match) -> int:
    if c["mil"]:
        return 1500 if c["medio"] else 1000
    unidad = _VECES.get((c["u"] or c["up"] or "").rstrip("s"), 1)
    if c["p"]:
        n = float(_numero(c["p"]))
    elif re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", c["n"]):
        n = float(re.sub(r"[.,]", "", c["n"]))
    else:
        n = float(c["n"].replace(",", "."))
    return round((n + (0.5 if c["medio"] else 0)) * unidad)


class Gasto(NamedTuple):
    cuanto: int
    que: str
    dia: date


def gasto(frase: str, hoy: date) -> Gasto | None:
    texto = " ".join(frase.split())
    plano = llano(texto)
    if "?" in texto or "¿" in texto:
        return None
    dicho = next((c for patron in (_ANOTA_GASTO, _GASTE, _PAGUE_QUE, _COSTO) if (c := patron.fullmatch(plano))), None)
    if dicho is None or not (cuanto := _pesos(dicho)):
        return None
    desde, hasta = dicho.span("que")
    que, dia = (texto[desde:hasta], hoy) if desde >= 0 else ("", hoy)
    # El día puede ir delante o detrás: «gasté 20 mil en almuerzo ayer».
    if cuando := re.search(r"\b(?:(?P<ayer>ayer|anoche)|(?P<antier>antier|anteayer)|hoy|(?:el )?(?P<dia>lunes|martes|miercoles|jueves|viernes|sabado|domingo)(?: pasado)?)\b", plano):
        if cuando["ayer"] or cuando["antier"]:
            dia = hoy - timedelta(days=1 if cuando["ayer"] else 2)
        elif cuando["dia"]:
            semana = ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo").index(cuando["dia"])
            dia = hoy - timedelta(days=(hoy.weekday() - semana) % 7)
        if desde >= 0 and cuando.start() >= desde:
            que = texto[desde:cuando.start()]
    return Gasto(cuanto, re.sub(r"^(?:el|la|los|las|un|una|mi)\s+", "", que.strip(" .,")).lower()[:60], dia)


class Consulta(NamedTuple):
    periodo: str  # "hoy", "ayer", "semana", "semana pasada", "mes", "mes pasado", "ano" o "total"
    que: str = ""


def consulta_gastos(frase: str) -> Consulta | None:
    plano = llano(" ".join(frase.split()))
    pide = _CUANTO.fullmatch(plano)
    # «Cuánto llevo en Firefox» es tiempo, no plata.
    if pide is None or not re.search(r"gast|plata|dinero", plano):
        return None
    dicho = re.sub(r"^(?:en|del?|durante) ", "", pide["antes"] or pide["cuando"] or pide["luego"] or "")
    periodo = {"": "mes", "esta semana": "semana", "la semana": "semana", "la semana pasada": "semana pasada", "este mes": "mes", "el mes": "mes",
               "este ano": "ano", "el ano": "ano", }.get(dicho, dicho.removeprefix("el "))
    return Consulta(periodo, re.sub(r"^(?:el|la|los|las|mi|mis) ", "", pide["que"] or ""))


def quita_gasto(frase: str) -> bool:
    return bool(_QUITA_GASTO.fullmatch(llano(" ".join(frase.split()))))


# ── hábitos ──
_LLEVA = re.compile(_OYE + r"(?:(?:quiero |ayudame a |necesito )?(?:llevar?|lleva(?:me)?|cuenta(?:me)?|sigue(?:me)?) la cuenta (?:de(?:l)?|de cuando|de las veces que|de los dias que)|(?:quiero |voy a )?(?:crear|empezar|tener|hacer|coger)(?: con)? el habito de|(?:nuevo )?habito\s*(?::|de)|cuenta (?:los dias|las veces)(?: (?:que|de))?)\s+(?P<que>.+?)\W*")
# Solo lo que se suele querer dejar: «dejé de trabajar» no es un logro, ni «dejé de comer».
_VICIOS = (r"(?:fumar|vapear|beber|apostar|trasnochar|procrastinar|jugar|morderme las unas|comprar|pelear|"
           r"(?:tomar|comer|consumir|ver|usar|mirar)(?: \w+){1,4})")
_NO_SE_CUENTA = re.compile(r"\b(?:dormir|respirar|medic\w*|pastillas?|remedios?|tratamiento|antidepresivos?|insulina|agua|nada|verl[oae]|comida|proteinas?|desayun\w*|almor\w*|cen(?:ar|a))\b")
_DEJE = re.compile(_OYE + rf"(?:(?:hoy|ayer|ya|por fin)\s+)?(?:deje|deje por fin|dejo|voy a dejar|quiero dejar) de (?P<que>{_VICIOS}?)(?:\s+(?P<cuando>desde hoy|hoy|ayer|desde ayer|hace .+|el .+))?\W*")
_SIN = re.compile(_OYE + rf"(?:ya )?(?:llevo|voy|van|cumplo|cumpli) (?P<n>{_N}|\d{{1,4}}) (?P<u>dias?|semanas?|mes(?:es)?|anos?) sin (?P<que>\w+(?: \w+){{0,4}})\W*")
_HACE = re.compile(rf"hace (?:unos |unas )?(?P<n>{_N}|\d{{1,4}}) (?P<u>dias?|semanas?|mes(?:es)?|anos?)")
_RECAI = re.compile(_OYE + r"(?:hoy |ayer |ya )?(?:recai|volvi a (?P<que>\w+(?: \w+){0,4})|rompi la racha)(?: (?:con|en) (?P<con>\w+(?: \w+){0,3}))?\W*")
_CUANTOS_SIN = re.compile(_OYE + r"(?:hace )?(?:cuant[oa]s?(?: (?:dias?|tiempo|semanas|meses))?|como) (?:llevo|voy|van|hace que estoy)(?: (?:con|en))? (?:sin|lo de (?:no|dejar de)) (?P<que>.+?)\W*")
_COMO_VOY = re.compile(_OYE + r"(?:como (?:voy|vamos|va) con|cuantas veces(?: (?:he hecho|hice|llevo|he ido a|fui a|he))?|cuantos dias (?:llevo|he)|que racha (?:llevo|tengo) (?:de|con|en)|(?:mi )?racha de) (?:el |la |lo de |mi )?(?P<que>.+?)(?: (?:esta semana|este mes|hoy))?\W*")
_HABITOS = re.compile(_OYE + r"(?:(?:que|cuales|ver|muestra(?:me)?|como van) )?(?:(?:son )?(?:mis|los) )?(?:habitos|rachas)(?: (?:tengo|llevo|van))?\W*")
_SUELTA = re.compile(_OYE + r"(?:ya no (?:lleves|cuentes)|deja de (?:llevar|contar)|no (?:lleves|cuentes) mas|borra|quita|olvida) (?:la cuenta (?:de(?:l)?|sin)|el habito (?:de(?:l)?)|la racha de|lo de) (?P<que>.+?)\W*")
_HECHO = re.compile(r"\W*(?:(?:hoy|ya|ayer|por fin|acabo de|esta (?:manana|tarde|noche)|anoche|si)\W+)*(?:(?:me|lo)\s+)?(?P<que>\w+(?:\s+\w+){0,5})\W*")
_LIGEROS = {"hacer", "ir", "tomar", "salir", "practicar", "tener", "dar", "mi", "mis", "un", "una", "a", "al", "el", "la", "de", "los", "las", "cada", "dia", "todos", "dias", "mas", "algo", "poco"}


class Habito(NamedTuple):
    hace: str  # "crear", "sin", "recaer", "ver", "ver_sin", "todos", "borrar"
    que: str = ""
    desde: date | None = None


def _hace_tanto(n: str, unidad: str) -> timedelta:
    cuantos = int(n) if n.isdigit() else _numero(n)
    return timedelta(days=cuantos * {"d": 1, "s": 7, "m": 30, "a": 365}[unidad[0]])


def de_habito(frase: str, hoy: date) -> Habito | None:
    texto = " ".join(frase.split())
    plano = llano(texto)

    def suyo(c: re.Match, cual: str = "que") -> str:
        return texto[c.start(cual):c.end(cual)].lower()
    if _HABITOS.fullmatch(plano):
        return Habito("todos")
    if suelta := _SUELTA.fullmatch(plano):
        return Habito("borrar", suyo(suelta).removeprefix("sin "))
    if sin := _CUANTOS_SIN.fullmatch(plano):
        return Habito("ver_sin", suyo(sin))
    if _NO_SE_CUENTA.search(plano):
        return None
    if sin := _SIN.fullmatch(plano):
        try:
            return Habito("sin", suyo(sin), hoy - _hace_tanto(sin["n"], sin["u"]))
        except OverflowError:
            return None
    if deje := _DEJE.fullmatch(plano):
        cuando, desde = deje["cuando"] or "", hoy
        if "ayer" in cuando or not cuando and re.match(r"\W*ayer\b", plano):
            desde = hoy - timedelta(days=1)
        elif hace := _HACE.match(cuando):
            desde = hoy - _hace_tanto(hace["n"], hace["u"])
        elif cuando.startswith("el "):
            from ..agenda.fechas import que_dia
            desde, _nombre, _resto = que_dia(cuando, hoy, pasado=True)
            if desde is None or desde > hoy:
                return None
        return Habito("sin", suyo(deje), desde)
    if recai := _RECAI.fullmatch(plano):
        cual = "que" if recai["que"] else "con" if recai["con"] else ""
        return Habito("recaer", suyo(recai, cual) if cual else "")
    if lleva := _LLEVA.fullmatch(plano):
        que = re.sub(r"^(?:los |cuantos )?d[ií]as (?:que llevo )?(?=sin )", "", suyo(lleva))
        return Habito("sin", re.sub(r"^sin ", "", que), hoy) if que.startswith("sin ") else Habito("crear", que)
    if como := _COMO_VOY.fullmatch(plano):
        return Habito("ver", suyo(como))
    return None


def _raiz(palabra: str) -> str:
    """«leer» → lo que tienen «leí» y «leído»."""
    if infinitivo := re.fullmatch(r"(\w{2,})([aei]r)(?:me|se)?", palabra):
        return rf"\b{infinitivo[1][:-1] + '[' + infinitivo[1][-1] + 'cqgu]+' if len(infinitivo[1]) > 2 else infinitivo[1]}(?:e|i|o|ado|ido|ando|iendo|yendo|amos|imos|ar|er|ir)(?:me|lo|la)?\b"
    return rf"\b{re.escape(palabra[:-1] if len(palabra) > 4 and palabra[-1] == 's' else palabra)}"


def lo_hizo(frase: str, habito: str) -> bool:
    """Si «hoy hice ejercicio» es cumplir con «hacer ejercicio»."""
    plano = llano(" ".join(frase.split()))
    if "?" in frase or re.match(r"\W*(?:no|que|como|cuant|quiero|tengo|voy|hay|debo|si no)\b", plano) or not _HECHO.fullmatch(plano):
        return False
    palabras = [p for p in re.findall(r"\w+", llano(habito)) if p not in _LIGEROS]
    suelta = re.fullmatch(r"\W*(?:hoy|ya|si)?\W*" + re.escape(llano(habito)) + r"\W*", plano)
    pasado = re.search(r"\b(?:hice|fui|sali|tome|tuve|practique|di|hecho|ido|ya|hoy|ayer|acabo|anoche)\b|\b\w{2,}(?:e|i)\b", plano)
    return bool(suelta or pasado and palabras and all(re.search(_raiz(p), plano) for p in palabras))
