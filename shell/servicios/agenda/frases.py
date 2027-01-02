"""Cómo cuenta la mascota las fechas y los días. Los huecos, en ``charla/gramatica.py``."""
from ..charla.frases import _l

GRUPOS = {
    "mira": _l("""
        A ver…
        Déjame ver…
        Mira.
        Ya revisé la agenda.
        Te cuento.
        Consultado.
        Un segundo… ya.
        Ahí va.
        Listo.
    """),
    "dia_con": _l("""
        [mira?] {cuando} tienes:
        [mira?] Para {cuando}:
        [mira?] Esto hay {cuando}:
        [mira?] Así pinta {cuando}:
        [mira?] {cuando} te espera:
    """),
    "dia_sin": _l("""
        [mira?] {cuando} no tienes nada apuntado. [libre?]
        {cuando}: nada a la vista. [libre?]
        Para {cuando} no hay nada. [libre?]
        [mira] {cuando} está libre. [libre?]
        Nada de nada para {cuando}. [libre?]
    """),
    "libre": _l("""
        Todo tuyo.
        Aprovéchalo.
        Un lujo.
        Ya se llenará solo.
        Buen día para algo que te guste.
        Si quieres, lo llenamos: dime «tarea: …».
        Respira.
        Disfruta el hueco.
    """),
    "semana_con": _l("""
        [mira?] Tu semana:
        [mira?] Lo que viene en siete días:
        [mira?] De aquí a una semana:
        Los próximos siete días:
    """),
    "semana_sin": _l("""
        [mira?] Siete días sin nada apuntado. [libre?]
        Semana despejada. [libre?]
        No veo nada en los próximos siete días. [libre?]
    """),
    "faltan": _l("""
        Faltan {dias} para {que}. [cae] [gana?]
        Para {que} faltan {dias}. [cae] [gana?]
        {dias} y llega {que}. [cae] [gana?]
        Quedan {dias} para {que}. [cae] [gana?]
    """),
    "falta_uno": _l("""
        ¡Es mañana! [cae]
        Mañana mismo es {que}. [gana?]
        Un día y ya: {que}. [cae]
        Nada, un día para {que}. [gana?]
    """),
    "es_hoy": _l("""
        ¡Es hoy! [gana?]
        Hoy mismo es {que}.
        No falta nada: es hoy.
        ¡Ya llegó! Es hoy.
    """),
    "cae": _l("""
        Es el {fecha}.
        Cae el {fecha}.
        Será el {fecha}.
        O sea, el {fecha}.
    """),
    "gana": _l("""
        Se pasa volando.
        Paciencia.
        Ya huele a cerca.
        Yo ya estoy contando.
        Más cerca que ayer.
        Ve haciendo planes.
        Sin prisa, pero viene.
        Cuando menos lo pienses, llega.
    """),
    "pasaron": _l("""
        Ya pasaron {dias} desde {que}. [fue]
        Hace {dias}. [fue]
        {dias} han pasado desde {que}. [fue]
        Van {dias} desde {que}. [fue]
    """),
    "fue": _l("""
        Fue el {fecha}.
        Aquello fue el {fecha}.
        Cayó el {fecha}.
    """),
    "falta_hora": _l("""
        Faltan {dias} para las {hora_dicha}.
        {dias} y son las {hora_dicha}.
        Quedan {dias} para las {hora_dicha}.
        Para las {hora_dicha} faltan {dias}.
    """),
    "cae_en": _l("""
        {Que} es el {fecha}.
        {Que}: el {fecha}.
        {Que} cae el {fecha}.
        [mira?] Toca el {fecha}.
        Si no conté mal, {que} es el {fecha}.
    """),
    "sera": _l("""
        Es {fecha}.
        Ese día es {fecha}.
        Cae en {fecha}.
        Si no conté mal, {fecha}.
        [mira] Es {fecha}.
    """),
    "hoy_es": _l("""
        Hoy es {fecha}.
        Estamos a {fecha}.
        {Fecha}, todo el día.
        Es {fecha}.
        Hoy, {fecha}. [dato_ano?]
        Hoy es {fecha}. [dato_ano?]
    """),
    "dato_ano": _l("""
        Es el día {n} del año.
        Van {n} días de este año.
        Al año le quedan {quedan}.
        Quedan {quedan} para que acabe el año.
    """),
    "son_las": _l("""
        {Son} {hora}.
        Ahora mismo {son} {hora}.
        El reloj dice que {son} {hora}.
        {Son} {hora}. Se va el tiempo.
        Justo {son} {hora}.
        {Son} {hora}, si el reloj no me engaña.
    """),
    "hora_en": _l("""
        En {sitio} {son} {hora}. [diferencia?]
        Allá {son} {hora}. [diferencia?]
        {Son} {hora} en {sitio}. [diferencia?]
    """),
    "diferencia": _l("""
        {desfase}.
        O sea, {desfase}.
    """),
    "llueve_si": _l("""
        Sí: {lluvia}. [paraguas?]
        Parece que sí: {lluvia}. [paraguas?]
        Va a mojarse la cosa: {lluvia}. [paraguas?]
        El cielo dice que sí: {lluvia}. [paraguas?]
    """),
    "paraguas": _l("""
        Lleva sombrilla.
        La sombrilla no sobra.
        Ni se te ocurra tender ropa.
        Buen plan quedarse bajo techo.
        Avisado quedas.
    """),
    "llueve_no": _l("""
        {cuando} no se espera lluvia. [seco?]
        No parece: {cuando} sale seco. [seco?]
        Nada de lluvia {cuando}. [seco?]
        Por lo que veo, {cuando} no llueve. [seco?]
    """),
    "seco": _l("""
        Deja la sombrilla en casa.
        Puedes tender la ropa.
        Buen momento para salir.
        El cielo se porta bien.
        Si me equivoco, échale la culpa a las nubes.
    """),
    "clima_dia": _l("""
        {cuando}: {cielo}, de {min} a {max}. [lluvia_dia]
        {cuando}, {cielo}, entre {min} y {max}. [lluvia_dia]
        Para {cuando}: {cielo}, mínima {min} y máxima {max}. [lluvia_dia]
    """),
    "clima_ahora": _l("""
        Ahora hay {temp} y el cielo está {cielo}. [resto_dia]
        {temp} ahora mismo, {cielo}. [resto_dia]
        Tenemos {temp}, {cielo}. [resto_dia]
    """),
    "resto_dia": _l("""
        Hoy va de {min} a {max}. [lluvia_dia]
        Hoy, mínima {min} y máxima {max}. [lluvia_dia]
    """),
    "lluvia_dia": _l("""
        Ojo: {lluvia}.
        Y {lluvia}.
        Además, {lluvia}.
        <!lluvia> Sin lluvia a la vista.
        <!lluvia> Nada de lluvia.
        <!lluvia> Seco.
    """),
}

CAMPOS = {tema: set(campos.split()) for tema, campos in {
    "dia_con": "cuando", "dia_sin": "cuando", "semana_con": "", "semana_sin": "", "faltan": "dias que fecha", "falta_uno": "que fecha", "es_hoy": "que",
    "pasaron": "dias que fecha", "falta_hora": "dias hora_dicha", "cae_en": "que Que fecha", "sera": "fecha", "hoy_es": "fecha Fecha n quedan", "son_las": "Son son hora",
    "hora_en": "Son son hora sitio desfase", "llueve_si": "lluvia", "llueve_no": "cuando", "clima_dia": "cuando cielo min max lluvia",
    "clima_ahora": "temp cielo min max lluvia",
}.items()}
