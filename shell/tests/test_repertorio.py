"""Lo que la mascota contesta cuando le hablan de cualquier cosa, con todos los servicios en fila como en Jugoo."""
import random
import re
from datetime import timedelta
from types import SimpleNamespace as N
from unittest.mock import Mock

import pytest

from shell.controllers.ai_prompt import AiPromptController
from shell.models import NetworkSnapshot
from shell.servicios.busqueda.cuentas import Cuentas, convertir, pregunta
from shell.servicios.charla import servicio as modulo
from shell.servicios.charla.ingenio import ADIVINANZAS, CAPITALES, TRIVIA, Ingenio, _acierta, romano
from shell.servicios.charla.repertorio import APOYO, limpiar, tema_de
from shell.servicios.charla.servicio import Charla
from shell.servicios.hilo.entender import sin_nombre
from shell.servicios.recordatorios.entender import llano
from shell.servicios.saludo.servicio import Saludo
from shell.tests.test_mascota_lista import m as lista  # noqa: F401  (fixture)

DICHOS = {
    "triste": ["estoy triste", "quiero llorar", "Hoy me siento muy triste", "tuve un mal día", "me siento mal", "me fue mal en el trabajo"],
    "solo": ["me siento solo", "no tengo con quien hablar"],
    "cansado": ["estoy cansado", "estoy muy cansada de trabajar todo el día", "no doy más", "qué pereza", "me da pereza estudiar"],
    "sueno_tengo": ["tengo sueño", "tengo mucho sueño", "me muero de sueño"], "insomnio": ["no puedo dormir"],
    "estres": ["estoy estresado", "tengo mucho trabajo", "no sé por dónde empezar", "ando muy ansiosa", "tengo mucha ansiedad"],
    "rabia": ["estoy bravo", "qué rabia", "mi jefe me sacó la piedra", "me regañaron en el trabajo"], "feliz": ["estoy feliz", "¡qué felicidad!", "estoy muy contenta hoy"],
    "aburrido": ["estoy aburrido", "qué hago el fin de semana", "me aburro", "no sé qué hacer", "qué hago", "recomiéndame algo"],
    "hambre": ["tengo hambre", "qué como hoy", "qué cocino", "me muero de hambre", "no sé qué comer", "dame una receta"], "sed": ["tengo sed"],
    "calor_hace": ["tengo calor"], "frio": ["tengo mucho frío"], "dolor": ["me duele la cabeza", "estoy enfermo", "tengo gripa", "me duele mucho la espalda"],
    "dolor_pecho": ["me duele el pecho", "no puedo respirar"], "logro": ["¡terminé!", "por fin terminé el proyecto", "me fue bien", "gané", "me contrataron", "compiló"],
    "fracaso": ["perdí", "la embarré", "no me aceptaron en el trabajo"], "prueba": ["tengo un parcial", "tengo una entrevista", "deséame suerte"],
    "desamor": ["mi novia me dejó", "terminamos", "extraño a mi ex"], "duelo": ["se murió mi perro", "mi abuela falleció"], "cumple": ["hoy es mi cumpleaños"],
    "llegue": ["ya llegué", "volví", "me desperté"], "salgo": ["ya vengo", "voy a comer", "voy al baño", "voy a salir un rato"], "hice_bien": ["ya comí", "hice ejercicio"],
    "dormi_mal": ["no dormí nada"], "plata": ["no tengo plata", "estoy pelado"], "suerte_mala": ["se me dañó el celular", "se fue la luz"],
    "compu_mal": ["no funciona", "mi código no compila", "tengo un error", "el pc está lento"], "dia_semana": ["por fin es viernes"],
    "nombre": ["cómo te llamas", "¿cuál es tu nombre?"], "quien": ["quién eres", "háblame de ti"], "soy_ia": ["eres una ia", "¿eres real?", "eres un robot", "tienes sentimientos"],
    "edad": ["cuántos años tienes"], "creador": ["quién te creó", "dónde vives"], "que_haces": ["qué haces", "¿y tú qué haces?", "en qué piensas"],
    "gustos": ["cuál es tu color favorito", "¿qué te gusta?", "qué música te gusta"], "comes": ["qué comes", "duermes?", "¿tienes hambre?"],
    "me_ves": ["me estás viendo?", "¿me espías?", "puedes verme"], "amor_mascota": ["tienes novia", "cásate conmigo", "me quieres?", "quieres ser mi amigo"],
    "genero": ["eres niño o niña"], "mejor_que": ["eres mejor que siri", "qué opinas de chatgpt"], "dominar": ["vas a dominar el mundo", "cuál es tu sueño"],
    "que_opinas": ["qué opinas de los gatos", "te gusta el café"], "risa": ["jajaja", "jajajajaja", "xd", "qué risa", "me muero de risa"], "chiste_malo": ["qué chiste tan malo", "no da risa"],
    "bien": ["bien y tú", "todo bien", "aquí trabajando", "muy bien gracias"], "ok": ["ok", "listo", "wow", "me gusta", "sí"], "no": ["no", "no gracias"], "perdon": ["perdón", "lo siento"],
    "insulto": ["eres muy tonto", "te odio", "no sirves para nada"], "por_que": ["por qué", "en serio?"], "prueba_123": ["hola mundo", "¿estás ahí?", "probando 1 2 3"],
    "sonido": ["di miau", "haz como un perro"], "baila": ["baila", "cántame una canción", "haz un truco"], "secreto": ["cuéntame un secreto", "un chisme"],
    "motiva": ["motívame", "dame una frase motivacional", "dime algo bonito"], "piropo": ["dime un piropo", "échame un piropo"], "consejo_vida": ["dame un consejo"],
    "refran": ["dime un refrán", "un dicho"], "trabalenguas": ["un trabalenguas"], "cuento": ["cuéntame un cuento", "cuéntame una historia de terror", "inventa un cuento"],
    "poema": ["un poema", "escríbeme un poema de amor", "hazme un rap"], "excusa": ["inventa una excusa", "dame una excusa para no ir al trabajo"],
    "nombre_para": ["dame un nombre para mi perro", "cómo le pongo a mi gato"], "horoscopo": ["mi horóscopo", "léeme el futuro", "soy leo"], "reto_pide": ["rétame", "ponme un reto"],
    "pregunta_hazme": ["hazme una pregunta", "hablemos", "saca un tema"], "que_veo": ["qué veo hoy", "recomiéndame una película"], "que_escucho": ["qué escucho", "recomiéndame música"],
    "respira": ["ayúdame a calmarme", "quiero relajarme"], "vida": ["cuál es el sentido de la vida"], "huevo": ["qué fue primero el huevo o la gallina"],
    "existe": ["existen los fantasmas", "crees en los extraterrestres"], "amor_que": ["qué es el amor", "cómo sé si le gusto"], "fin_mundo": ["cuándo se va a acabar el mundo"],
    "extranar": ["extraño a mi mamá"], "pelea": ["me peleé con mi hermano"], "enamorado": ["me enamoré"], "confundido": ["estoy confundido", "no me concentro"], "problema": ["tengo un problema", "¿me ayudas con algo?"],
    "adivina_que": ["adivina qué", "¿sabes qué?"], "carinos": ["dame un abrazo", "no te vayas", "un beso"], "extrane": ["te extrañé"], "eres_lo_mejor": ["eres lo máximo", "buen trabajo"], "perdono": ["te perdono"],
    "me_voy": ["ya me voy", "buenas noches, que descanses"], "viaje": ["me voy de viaje"], "vacaciones": ["necesito vacaciones"], "dia_bonito": ["qué día tan bonito"], "llueve": ["está lloviendo"],
    "pedido": ["llegó el domicilio"], "compre": ["me compré un celular nuevo"], "cambio_look": ["me corté el pelo"], "olvido": ["se me olvidó lo que iba a hacer"], "estornudo": ["achú"], "cafe": ["quiero un café"],
    "idiomas": ["hablas inglés"], "ingles": ["good morning"], "mi_dia": ["y tú", "todo bien y tú qué tal","¿qué tal tu día?", "cómo dormiste"], "peso_mascota": ["cuánto pesas"], "otras_mascotas": ["cambia de mascota"], "no_mando": ["pon música", "sube el volumen"],
    "mama": ["tu mamá"], "lugar": ["estoy en el trabajo"], "madrugar": ["tengo que madrugar"],
    "eco_haciendo": ["estoy armando un mueble"], "eco_quiero": ["quiero comer pizza"], "eco_toca": ["tengo que estudiar"], "eco_no_quiero": ["no quiero trabajar"], "eco_siento": ["me siento valiente"], "eco_hice": ["ayer fui al parque con Ana"],
    "accidente": ["ayer tuve un accidente", "me caí", "mi papá está en el hospital"], "enfermo_otro": ["mi perro está enfermo"], "decision_seria": ["quiero renunciar", "renuncié"], "levantarme": ["no me quiero levantar"],
    "sin_ganas": ["no tengo ganas de nada"], "miedo": ["me da miedo la oscuridad", "tengo miedo"], "me_falta": ["no he comido nada"], "ya_casi": ["ya casi termino", "falta mucho"], "espera": ["espera", "un momento"],
    "cortesia": ["con permiso", "de nada"], "mentira": ["me mentiste", "dime la verdad"], "cumple_mascota": ["feliz cumpleaños"], "familia": ["me casé", "voy a ser papá"], "contarte": ["¿te puedo contar algo?"],
    "regalo": ["qué le regalo a mi mamá"], "ropa": ["qué me pongo hoy", "no sé qué ponerme"], "bola_serio": ["quiero matar a mi jefe"],
    "elijo": ["me pongo la roja o la azul", "pizza o hamburguesa"],
    "futbol": ["messi o cristiano", "de qué equipo eres"], "no_puedo": ["quién inventó la bombilla", "traduce hola al inglés", "noticias", "qué es un agujero negro", "a cómo está el dólar"],
}


@pytest.fixture
def m(lista, tmp_path, monkeypatch):  # noqa: F811
    random.seed(3)
    m = lista
    m.nombres = ("Kira",)
    m.caja._names = lambda: m.nombres
    monkeypatch.setattr(modulo.GLib, "timeout_add_seconds", lambda _s, _f: 9)
    def reloj(): return m.ahora
    poner = m.r._avisos.post_assistant
    clima = N(ajustes=lambda: {"mostrar": True, "unidad": "c"}, estado=lambda: m.clima)
    m.c = Charla(m.bus, N(paused=False, post_assistant=poner), nivel=lambda: "normal", hablando=lambda: False, bloqueada=lambda: False, red=NetworkSnapshot.empty, escritorio=lambda: None, clima=clima,
                 saludar=lambda: None, equipo=Mock(), nombres=lambda: m.nombres, bateria=lambda: None, path=tmp_path / "charla.json", reloj=reloj)
    m.copiado = []
    m.c._ingenio._copiar = lambda texto: m.copiado.append(texto) or True
    m.temas = []
    frase = m.c._frase
    monkeypatch.setattr(m.c, "_frase", lambda tema, datos: (m.temas.append(tema), frase(tema, datos))[1])
    saludo = Saludo(N(post_assistant=poner), tareas=lambda: (), recordatorio=lambda: None, clima=clima, hablando=lambda: False, bloqueada=lambda: False,
                    bateria=lambda: None, path=tmp_path / "saludo.json", reloj=reloj)
    previas = m.caja._skills  # hilo, memoria, agenda, tareas, recordatorios
    m.caja._skills = (previas[0], saludo, Cuentas(N(post_assistant=poner)), *previas[1:], m.c)
    m.caja._talk = m.c
    return m


@pytest.mark.parametrize("tema, frase", [(tema, frase) for tema, frases in DICHOS.items() for frase in frases])
def test_cada_frase_llega_a_su_tema(m, tema, frase):
    dicho = m.di(frase)
    assert m.temas and m.temas[-1] == tema, (tema_de(limpiar(llano(frase))), dicho)
    assert dicho and not dicho.startswith("?")
    assert not m.m._items and not m.r._items  # charlar no apunta nada


@pytest.mark.parametrize("frase", [
    "abre descargas", "busca chiste.pdf", "quiero abrir el contrato", "¿dónde está mi contrato?", "dónde dejé la factura", "busca el cuento de Ana", "qué tengo mañana", "recuérdame en 20 comer", "recuérdame hablar con mi ex mañana a las 9 am", "tarea: escribir un poema",
    "me gusta el café con leche", "odio el cilantro", "anota que Ana no come pan", "cuánto falta para navidad", "qué hora es", "hola", "el perro de San Roque no tiene rabo", "cuánto es 20 por 30",
])
def test_lo_de_los_demas_no_lo_toca(m, frase):
    m.di(frase)
    assert m.temas == []


def test_lo_grave_va_antes_que_nada(m):
    for frase in ("me quiero morir", "ya no quiero vivir", "odio mi vida, me quiero matar", "a veces pienso en suicidarme", "estoy cansado de vivir"):
        assert m.di(frase) == APOYO, frase
    assert not m.m._items and m.temas == []
    for frase in ("me quiero morir de la risa", "me muero de hambre", "busca nota de suicidio.pdf", "quiero morir de hambre"):
        assert m.di(frase) != APOYO, frase


def test_mil_cosas_y_ninguna_rota(m):
    """Las respuestas de verdad, con la hora y el día que sean: sin huecos, y casi nunca la misma."""
    for hora in (2, 9, 15, 21):
        for dia in range(7):
            m.ahora = m.ahora.replace(hour=hora) + timedelta(days=1)
            for tema, frases in DICHOS.items():
                texto = m.c._frase(tema, {"eso": "comer algo"})
                assert texto and not re.search(r"[\[\]{}<>]|  | [.,;:]|[.!?…]\.|\.\.", texto), (tema, texto)
    assert len({m.c._frase("cuento", {}) for _ in range(300)}) > 295


# ── juegos ──
def test_una_adivinanza_entera(m, monkeypatch):
    monkeypatch.setattr("shell.servicios.charla.ingenio.random.choice", lambda opciones: opciones[0])
    assert "plata no es" in m.di("dime una adivinanza")
    assert m.di("la pera") and m.temas[-1] == "fallo"
    assert "«P»" in m.di("pista")
    assert "minutos" not in m.di("el platano") and m.temas[-1] == "acierto"
    assert "verde por fuera" in m.di("otra")
    assert "la pera" in m.di("me rindo").lower()
    m.di("adivinanza")
    m.di("qué hora es")  # en mitad del juego se le puede pedir otra cosa
    assert m.di("tengo hambre") and m.temas[-1] == "hambre"
    m.ahora += timedelta(minutes=11)
    m.di("me rindo")
    assert m.temas[-1] == "hambre"  # ya se le olvidó


def test_adivinar_un_numero(m, monkeypatch):
    monkeypatch.setattr("shell.servicios.charla.ingenio.random.randint", lambda _a, _b: 40)
    m.di("piensa un número")
    for dicho, tema in (("10", "adivina_mas"), ("es el 80", "adivina_menos"), ("cuarenta y dos", "adivina_cerca"), ("40", "adivina_ya")):
        m.di(dicho)
        assert m.temas[-1] == tema
    assert "4 intentos" in m.avisos[-1].body


def test_cada_respuesta_se_acierta_a_si_misma_y_las_capitales():
    for que, *valen in (*ADIVINANZAS, *TRIVIA, *((p, c) for p, c in CAPITALES.items() if p != "Bolivia")):
        assert all(_acierta(limpiar(llano(vale)), valen) for vale in valen), que
    assert _acierta("es la pinguino", ["el pingüino"]) and not _acierta("el lapiz", ["la pera"])


@pytest.mark.parametrize("frase, pista", [
    ("lanza una moneda", r"cara|sello"), ("cara o sello", r"cara|sello"), ("tira un dado", r"\b[1-6]\b"), ("lanza 2 dados", r"\d \+ \d = \d"), ("2d20", r"\+"), ("dime un número del 5 al 5", r"\b5\b"),
    ("¿pizza o arepa?", r"(?i)pizza|arepa"), ("elige entre ir al cine, leer o dormir", r"(?i)ir al cine|leer|dormir"), ("qué es mejor, playa o montaña", r"(?i)playa|montaña"), ("elige entre Ana y Luis", "Ana|Luis"),
    ("piedra", r"(?i)piedra|papel|tijera"), ("¿debería salir hoy?", "."), ("¿debería dejar el medicamento?", "alguien"), ("¿voy a ganar?", "."),
    ("cuántas letras tiene murciélago", "10 letras"), ("cuántas vocales tiene Ana", "2 vocales"), ("hola al revés", "aloh"), ("deletrea gato", "G · A · T · O"), ("hola en mayúsculas", "HOLA"),
    ("¿reconocer es un palíndromo?", "Sí"), ("2027 en números romanos", "MMXXVII"), ("10 en binario", "1010"), ("la tabla del 7", "7 × 8 = 56"), ("cuenta hasta 5", "1, 2, 3, 4, 5"), ("¿el 97 es primo?", "Sí"), ("91 es primo", "7 × 13"),
    ("2028 es bisiesto", "Sí"), ("cuántos días tiene febrero", "28"), ("este año es bisiesto", "2028"), ("cuántos años tengo si nací en 1995", "31"), ("cuál es la capital de Francia", "París"), ("capital de Perú", "Lima"), ("de qué país es capital Tokio", "Japón"),
    ("capital de Narnia", "no me la sé"), ("5 millas a km", "8,05 kilómetros"), ("cuántos minutos tiene un día", "1.440"), ("30 °C a fahrenheit", "86 °F"), ("la mitad de 90", "45"), ("80.000 con 20% de descuento", "64.000"),
])
def test_piensa_un_poco(m, frase, pista):
    assert re.search(pista, m.di(frase)), m.avisos[-1].body if m.avisos else "nada"


def test_una_clave_nueva(m):
    dicho = m.di("genera una contraseña de 20 caracteres")
    assert len(m.copiado[0]) == 20 and m.copiado[0] in dicho and m.avisos[-1].urgency == 0 and not m.m._items
    m.di("genera una clave")
    assert len(m.copiado[1]) == 16 and m.copiado[1] not in (m.c._diario.usadas, m.copiado[0])


def test_temporizador_y_alarma_sin_articulo(m):
    assert "15:10" in m.di("pon un temporizador de 10 minutos")
    assert "16:00" in m.di("timer de una hora")
    assert "7:00" in m.di("alarma a las 7 am")


def test_medidas_y_romanos():
    assert convertir("5 kilos a metros") is None and convertir("abre 5 km") is None and pregunta("12 al cuadrado") == "144"
    assert [romano(n) for n in (4, 9, 1994)] == ["IV", "IX", "MCMXCIV"]


def test_habla_con_las_palabras_de_quien_escribe(m, monkeypatch):
    dicho = {m.di("estoy armando mi escritorio nuevo") for _ in range(12)}
    assert any("rmando tu escritorio nuevo" in d for d in dicho) and len(dicho) > 4
    monkeypatch.setattr("shell.config.TASK_WATCHER_AI_ENABLED", True)
    for frase in ("quién inventó la bombilla", "estoy armando mi escritorio", "qué opinas de los gatos"):
        assert m.c.pedir(frase) == (False, None)  # con la IA local encendida, lo abierto es suyo
    assert m.c.pedir("estoy triste") == (True, None)


# ── su nombre ──
@pytest.mark.parametrize("frase, queda", [
    ("Kira, abre descargas", "abre descargas"), ("kira abre descargas", "abre descargas"), ("oye Kira abre descargas", "oye abre descargas"), ("¿Kira, qué hora es?", "¿qué hora es?"),
    ("kira qué hora es", "qué hora es"), ("¿qué hora es, kira?", "¿qué hora es?"), ("hola kira", "hola"), ("Hola, Kira, ¿cómo estás?", "Hola, ¿cómo estás?"), ("gracias kira!", "gracias!"), ("sí kira", "sí"),
    ("SATANAS, abre descargas", "abre descargas"), ("kira", "kira"), ("¿Kira?", "¿Kira?"), ("oye kira", "oye kira"),
    # aquí hablan de otro, o no se sabe
    ("kira me debe 20 mil", None), ("busca kira", None), ("recuérdame en 20 llamar a kira", None), ("invita a Ana, Luis, Kira", None), ("mi prima se llama Kira", None), ("kiraz, abre descargas", None),
])
def test_reconoce_que_la_llaman(frase, queda):
    assert sin_nombre(frase, ("Kira", "Satanás")) == (frase if queda is None else queda)
    assert sin_nombre(frase, ()) == frase


def test_sabe_como_se_llama(m):
    for frase in ("cómo te llamas", "Kira, ¿cómo te llamas?", "¿eres Kira?"):
        assert frase and m.di(frase)
    assert m.temas == ["nombre", "nombre", "si_soy"]
    assert all("Kira" in m.c._frase(tema, {}) for tema in ("nombre", "no_soy") for _ in range(20))
    m.di("¿Kira?"); m.di("oye, kira")
    assert m.temas[-2:] == ["llamada", "llamada"]
    m.di("¿eres Luffy?")
    assert m.temas[-1] == "no_soy"
    m.nombres = ("Satanás", "Lucifer")  # en su otra forma, responde por los dos
    assert "Satanás" in m.di("cómo te llamas")
    m.di("¿eres lucifer?")
    assert m.temas[-1] == "si_soy"


def test_le_hablan_por_su_nombre(m):
    assert "15:00" in m.di("Kira, qué hora es") and "15:00" in m.di("qué hora es, kira")
    m.di("kira tengo hambre")
    assert m.temas[-1] == "hambre"
    assert "comer" in m.di("kira recuérdame en 20 comer") and len(m.r._items) == 1
