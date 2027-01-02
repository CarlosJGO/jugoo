"""Cómo lo dice la mascota cuando recuerda. Los huecos, en ``charla/gramatica.py``.

{que} es lo contado, vuelto hacia quien escucha; {Que}, lo mismo para abrir frase.
"""
from ..charla.frases import _l

GRUPOS = {
    "listo": _l("""
        Listo.
        Hecho.
        Guardado.
        Anotado.
        Apuntado.
        ¡Listo!
        ¡Anotado!
        Entendido.
        Vale.
        Queda guardado.
        Ya lo tengo.
        Me lo quedo.
    """),
    "promesa": _l("""
        No se me olvida.
        Pregúntame cuando quieras.
        Cuando lo necesites, me preguntas.
        Aquí lo tengo para cuando haga falta.
        Una cosa menos en tu cabeza.
        Tú olvídalo tranquilo, que yo lo recuerdo.
        Lo cuido yo.
        Eso ya no se pierde.
        Cuenta con ello.
        Ya no tienes que recordarlo.
    """),
    "guardado": _l("""
        [listo] {Que}. [promesa?]
        Me lo apunto: {que}. [promesa?]
        [listo] Recordaré que {que}.
        Entonces {que}. [promesa]
        Bueno saberlo: {que}. [promesa?]
        Lo guardo tal cual: {que}. [promesa?]
    """),
    "guardado_fecha": _l("""
        [listo] {Que}. [aviso_fecha]
        Me lo apunto: {que}. [aviso_fecha]
        Entonces {que}. [aviso_fecha]
        Bueno saberlo: {que}. [aviso_fecha]
    """),
    "aviso_fecha": _l("""
        Te aviso el día antes y ese mismo día.
        Cuando se acerque, te digo.
        Yo me encargo de avisarte a tiempo.
        La víspera te lo recuerdo.
        Lo tengo en la agenda: te aviso.
        No dejo que se te pase.
        Ese día lo primero que te digo es eso.
    """),
    "cambiado": _l("""
        [listo] Ahora {que}. Antes tenía: {antes}.
        Cambio lo que sabía: {que}. Antes: {antes}.
        Actualizado: {que}. Borro lo de antes ({antes}).
        Corregido. {Que}. Lo viejo era: {antes}.
        Me quedo con lo nuevo: {que}. Lo anterior era: {antes}.
    """),
    "ya_lo_sabia": _l("""
        Eso ya lo sabía: {que}.
        Ya me lo habías contado: {que}.
        Lo tengo desde antes: {que}.
        Sí, sí, ya lo tenía: {que}.
        Repetido, pero bienvenido: {que}.
    """),
    "segun": _l("""
        Me dijiste que
        Según me contaste,
        Si no recuerdo mal,
        Lo tengo apuntado:
        Claro:
        A ver… sí:
        Eso me lo sé:
        De memoria:
        Aquí está:
        Tengo esto:
        Lo recuerdo bien:
        Esa me la sé:
    """),
    "recuerdo": _l("""
        {Que}.
        [segun] {que}.
        [segun] {que}.
    """),
    "varios": _l("""
        Tengo varias cosas de eso:
        Hay más de una:
        Esto es lo que sé de eso:
        Me suenan estas:
        De eso me contaste varias:
    """),
    "todo": _l("""
        Esto es lo que me has contado:
        Lo que sé de ti, por ti:
        Mi libreta dice:
        Lo que llevo apuntado:
        Aquí está todo lo que recuerdo:
    """),
    "nada": _l("""
        Todavía no me has contado nada. Prueba: «mi talla de camisa es M».
        Mi libreta está vacía. Cuéntame algo: «la placa del carro es ABC123».
        Nada por ahora. Dime «anota que…» y lo que quieras.
    """),
    "olvidado": _l("""
        Olvidado: {que}.
        Ya no sé nada de eso ({que}).
        Borrado de mi libreta: {que}.
        Listo, como si no me lo hubieras dicho: {que}.
        Hecho. Se fue: {que}.
    """),
    "ojo_hoy": _l("""
        ¡Ojo, que es hoy!
        ¡Llegó el día!
        Hoy toca algo importante.
        Que no se te pase hoy:
        Lo que me pediste no olvidar es hoy.
        Hoy es el día:
        ¡Es hoy, es hoy!
        Primera noticia de hoy:
    """),
    "es_hoy": _l("""
        [ojo_hoy] {Que}.
    """),
    "ojo_manana": _l("""
        Para que no te coja por sorpresa, es mañana:
        Mañana es el día.
        Aviso con tiempo: es mañana.
        Falta un día para algo que me contaste.
        Ve preparándote, que es mañana.
        Ojo a lo de mañana:
        Un día y llega:
        Mañana no se te puede pasar esto:
    """),
    "es_manana": _l("""
        [ojo_manana] {Que}.
    """),
}

CAMPOS = {"guardado": {"que", "Que"}, "guardado_fecha": {"que", "Que"}, "cambiado": {"que", "Que", "antes"}, "ya_lo_sabia": {"que"},
          "recuerdo": {"que", "Que"}, "varios": set(), "todo": set(), "nada": set(), "olvidado": {"que"},
          "es_hoy": {"Que"}, "es_manana": {"Que"}}
