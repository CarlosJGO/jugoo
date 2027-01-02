"""Cómo habla la mascota de la libreta. Los huecos, en ``charla/gramatica.py``."""
from ..charla.frases import _l

GRUPOS = {
    "anotado": _l("""
        Anotado:
        Va a la lista:
        Apuntado:
        Listo,
        A la lista:
    """),
    "lista_mas": _l("""
        [anotado] {que}. {van}.
        [anotado] {que}.
        <otra> [anotado] {que}, en la {lista}. {van}.
    """),
    "lista_ya": _l("""
        {que} ya estaba en la lista.
        Eso ya lo tenía anotado: {que}.
        Ya estaba. Se nota que hace falta: {que}.
    """),
    "lista_menos": _l("""
        Tachado: {que}. {quedan}.
        Fuera de la lista: {que}. {quedan}.
        Una menos: {que}. {quedan}.
    """),
    "lista_fin": _l("""
        Tachado: {que}. ¡Y con eso se acabó la lista!
        {que}, listo. La lista quedó vacía: misión cumplida.
        Era lo último: {que}. Lista en blanco.
    """),
    "lista_ver": _l("""
        En la lista {lista}:
        Esto falta en la lista {lista}:
        Esto hay en la {lista}:
    """),
    "lista_vacia": _l("""
        La lista {lista} está vacía. Dime «agrega leche a la lista» y empezamos.
        No hay nada en la {lista}. O compraste todo, o no me has contado.
    """),
    "lista_vaciada": _l("""
        Lista {lista} en blanco.
        Listo, borré la {lista}.
        La {lista} queda como nueva.
    """),
    "gasto": _l("""
        Anotado: {cuanto} en {que}. {van}
        {cuanto} en {que}, apuntado. {van}
        Listo, {cuanto} de {que}. {van}
        {que}: {cuanto}. Anotado. {van}
    """),
    "gasto_solo": _l("""
        Anotado: {cuanto}. {van}
        {cuanto}, apuntado. {van}
        Van {cuanto} a la libreta. {van}
    """),
    "gastado": _l("""
        {cuando} van {cuanto}.
        {cuanto}, {cuando}.
        Según la libreta, {cuando}: {cuanto}.
    """),
    "gastado_nada": _l("""
        No tengo gastos anotados {cuando}. Dime «gasté 20 mil en almuerzo» y los voy sumando.
        {cuando}, cero en la libreta. O no gastaste, o no me contaste.
    """),
    "habito_nuevo": _l("""
        Hecho: llevo la cuenta de «{que}». Cuando cumplas, me lo dices.
        Me gusta. Cada vez que toque «{que}», cuéntame y yo sumo.
        Trato hecho con «{que}». Hoy empieza la cuenta.
    """),
    "habito_va": _l("""
        ¡Anotado! {racha} [empuje?]
        «{que}», hecho. {racha} [empuje?]
        ¡Eso! {racha} [empuje?]
        Sumado a la cuenta. {racha}
    """),
    "habito_ya": _l("""
        Ese ya te lo había contado. Dos veces también vale, pero suma una.
        Lo tenía anotado de antes. Se nota el orgullo.
    """),
    "empuje": _l("""
        Así se hace una costumbre.
        Se nota.
        Mañana otra.
        Poquito a poco.
        Eso no lo regala nadie.
        Sigue así.
    """),
    "sin_nuevo": _l("""
        Cuento contigo, y los días también: {dias} sin {que}. Pregúntame cuando quieras.
        Llevo la cuenta desde {desde}: {dias} sin {que}. Aquí estoy.
        Anotado, {dias} sin {que}. Un día a la vez.
    """),
    "sin_hoy": _l("""
        Hoy es el día uno sin {que}. Yo llevo la cuenta; tú, solo el de hoy.
        Anotado: desde hoy, sin {que}. Pregúntame cuando quieras.
        Empezamos hoy, sin {que}. Mañana ya serán dos.
    """),
    "sin_va": _l("""
        Llevas {dias} sin {que}. [orgullo]
        {dias} sin {que}. [orgullo]
        Van {dias} sin {que}, desde {desde}. [orgullo]
    """),
    "orgullo": _l("""
        Eso cuesta, y ahí vas.
        Cada uno contó.
        Me alegra llevar esa cuenta.
        El de hoy también suma.
        Nadie te los quita.
    """),
    "recaer": _l("""
        Gracias por contarlo. La cuenta vuelve a empezar, pero lo que aprendiste no. Llevabas {dias}.
        Pasa. Fueron {dias}, y esos los hiciste tú. Empezamos otra vez hoy.
        No borra nada: {dias} son {dias}. Hoy es el primero de los siguientes.
    """),
}

CAMPOS = {"lista_mas": {"que", "van", "lista"}, "lista_ya": {"que"}, "lista_menos": {"que", "quedan"}, "lista_fin": {"que"}, "lista_ver": {"lista"},
          "lista_vacia": {"lista"}, "lista_vaciada": {"lista"}, "gasto": {"cuanto", "que", "van"}, "gasto_solo": {"cuanto", "van"},
          "gastado": {"cuando", "cuanto"}, "gastado_nada": {"cuando"}, "habito_nuevo": {"que"}, "habito_va": {"que", "racha"}, "habito_ya": set(),
          "sin_nuevo": {"que", "dias", "desde"}, "sin_va": {"que", "dias", "desde"}, "sin_hoy": {"que"}, "recaer": {"dias"}}
