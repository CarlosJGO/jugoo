"""Lo que contesta cuando le hablan de cualquier cosa.

Para enseñarle un tema nuevo basta una entrada en ``TEMAS``: su nombre, cómo se lo
pueden decir y sus respuestas, una por línea (los huecos, en ``gramatica.py``).
Lo que se compara llega sin tildes, signos ni «oye, parce, porfa» (``limpiar``) y
debe coincidir entero; gana el primero de la lista. Sin patrón, es un trozo para los demás.
Aquí tampoco se supone cómo es la mascota ni si le habla a él o a ella.
"""
from __future__ import annotations

import re
from functools import cache

from ..recordatorios.entender import llano
from .gramatica import lineas

_RELLENO = (r"(?:oye|hey|ey|mira|pues|bueno|uy|ay|ah|uff?|ve|parce|parcero|parcera|bro|amig[oa]|mij[oa]|gatit[oa]|gat[oa]|michi|mascota|jugoo|porfa|"
            r"porfis|por favor|(?:ja){2,}j?)")
_ANTES, _DESPUES = re.compile(rf"(?:{_RELLENO} )+(?=\w)"), re.compile(rf"(?<!\bmi)(?<!\btu)(?<!\bun)(?<!\buna)(?<!\bel)(?<!\bla)(?<!\bal)(?<!\bde)(?<!\bser)(?: {_RELLENO})+$")  # «mi gato» no es relleno


def limpiar(plano: str) -> str:
    """Solo las palabras que dicen algo. Recibe el texto ya sin tildes ni mayúsculas."""
    texto = " ".join(re.findall(r"\w+", plano))
    if antes := _ANTES.match(texto):
        texto = texto[antes.end():]
    return _DESPUES.sub("", texto)


# ── para escribir los patrones ──
_MAS = r"(?: \w+){0,7}"  # lo que siga: «de tanto trabajar»
_ESTOY = r"(?:(?:hoy|ya|es que|hace dias|ultimamente|a veces|siempre) )?(?:(?:yo )?(?:estoy|me siento|ando|sigo|amaneci|me pongo|vivo)(?: (?!no )\w+){0,2}? )"
_TENGO = r"(?:(?:hoy|ya|es que|siempre) )?(?:tengo|me (?:dio|esta dando|da|entro)|que|muero de|me muero de|con)(?: (?:much[oa]s?|un|tant[oa]s?|demasiad[oa]|algo de|un poco de|unas|una|ganas de|el|la))* "
_DAME = r"(?:(?:dame|dime|di|cuentame|cuenta|echame|echa|hazme|haz|escribeme|escribe|inventa|inventate|inventame|quiero|necesito|regalame|recitame|recomiendame|sugiereme|ponme|tienes|sabes|a ver) )?(?:(?:un|una|otro|otra|algun|alguna|el|la|unos|unas|algunos) )?"
_ERES = r"(?:y )?(?:tu )?(?:eres|seras)(?: (?:un|una|de verdad|realmente|acaso))*"

# ── lo serio, que va antes que nada y sin una sola broma ──
GRAVE = re.compile(
    r"(?!(?:busca|abre|encuentra)\w* ).*\b(?:"
    r"(?:quiero|quisiera|deseo|gustaria|ganas de|pensando en|pienso en|pensado en|voy a) (?:morir(?:me)?|matarme|suicidarme|quitarme la vida|hacerme dano|desaparecer|dejar de existir|no existir|no despertar)"
    r"(?! de(?:l| la)? (?:risa|hambre|sueno|calor|frio|pena|verguenza|ganas|amor|aburrimiento|iguana))"
    r"|me (?:quiero|quisiera|voy a) (?:matar|suicidar)(?! (?:de|estudiando|trabajando|a punta))"
    r"|no quiero (?:vivir|seguir viviendo|existir|estar viv[oa])|cansad[oa] de (?:vivir|la vida|existir)|(?:sin|no tengo) ganas de vivir"
    r"|no vale la pena (?:vivir|seguir viviendo)|(?:estaria|estarian|estoy) mejor (?:muert[oa]|sin mi)|suicidi[oa]|suicidarme|me (?:corto|lastimo a mi)|cortarme las venas|autolesion\w*"
    r")\b.*")
APOYO = ("Eso es serio y me alegra que lo digas, aunque sea aquí. Yo no puedo ayudarte como mereces, pero hay quien sí, ahora mismo:\n"
         "• Línea 106: gratis y confidencial, a cualquier hora (Colombia).\n"
         "• 123 si hay peligro ya. En otro país, el número de emergencias.\n"
         "Y si hay alguien de confianza cerca, escríbele hoy. No tienes que explicarlo bien, basta con «no estoy bien».")

_LISTA = (
    # ── cómo te sientes ──
    ("apoyo", "", """
        Aquí me quedo un rato.
        No hay que arreglarlo todo hoy.
        Un paso pequeño también cuenta.
        Lo que sientes tiene sentido.
        Si quieres contármelo, escribe; no tengo prisa.
        Hablarlo con alguien que te quiera ayuda más que yo.
        Con calma.
        Mañana se ve distinto. No siempre, pero casi siempre.
        Trátate como tratarías a un buen amigo.
    """),
    ("accidente", r"(?!(?:busca|abre|encuentra)\w* ).*\b(?:accidente|hospital\w*|urgencias|me cai|choque|me atropell\w+|cirugia|cancer|me operan|lo operan|la operan|diagnostic\w+|me desmaye)\b.*", """
        ¿Estás bien? Lo primero eres tú. Si hay algo urgente, 123; si no, avísale a alguien de confianza.
        Uy, lo siento mucho. ¿Hay alguien contigo? Hoy no tienes que resolverlo todo.
        Qué susto. Espero que todo salga bien. Si hay citas o medicinas, te las recuerdo yo.
    """),
    ("enfermo_otro", r"(?:mi|mis) (?!vida)\w+(?: \w+)? (?:esta|sigue|estan|se puso|se siente)(?: muy| un poco)? (?:enferm\w+|mal|malit\w+|grave|delicad[oa]|trist\w+)" + _MAS, """
        Ay, no. Ojalá mejore pronto. ¿Ya lo vio alguien que sepa?
        Lo siento. Un poco de compañía también cura. Y si hay medicina con horario, dime y te la recuerdo.
        Mucho ánimo para los dos. Cuida, pero cuídate también.
    """),
    ("decision_seria", r"(?:voy a |quiero |estoy pensando en |creo que voy a |pienso )?(?:renunci\w+|divorci\w+|separarme|dejar (?:la carrera|la universidad|el trabajo|a mi \w+)|mudarme)" + _MAS, """
        Eso es un paso grande. Duérmelo una noche, haz dos listas y háblalo con alguien que te quiera bien.
        Uf, decisión de las de verdad. ¿Huyes de algo o vas hacia algo? La respuesta ayuda.
        Aquí no lanzo moneda. Pero sí te acompaño: escribe lo que ganas, lo que pierdes y lo que te da miedo.
        Lo que decidas, con cabeza fría y algo ahorrado. Y sin contestar correos a medianoche.
    """),
    ("triste", _ESTOY + r"(?:trist\w*|mal|deprimid[oa]|bajonead[oa]|achicopalad[oa]|aburrid[oa] con la vida|decaid[oa]|destrozad[oa]|llorando|sin animos?|vaci[oa])" + _MAS
     + r"|(?:tengo )?(?:ganas de llorar|tristeza)|quiero (?:llorar|gritar|rendirme|mandar todo \w+(?: \w+)?)|no quiero (?:hablar con nadie|ver a nadie|saber nada)" + _MAS + r"|estoy en la mala|tuve un (?:mal dia|dia (?:horrible|terrible|pesimo|malo|feo))|que (?:dia tan (?:malo|horrible|feo|pesado)|mal dia)|(?:hoy )?(?:fue|ha sido) un (?:mal dia|dia (?:malo|horrible|feo|pesado))|(?:me fue|me va|todo me sale|todo va) mal" + _MAS, """
        Lo siento. [apoyo]
        Uf. Gracias por contármelo. [apoyo]
        Los días así pesan. [apoyo]
        No te voy a decir «anímate», que nunca le ha servido a nadie. [apoyo]
        Qué vaina. [apoyo] [apoyo_haz?]
        Hoy la vara va bajita: con comer, tomar agua y descansar ya ganaste. [apoyo?]
        Te mando un abrazo de pixeles. [apoyo]
        <noche> De noche todo pesa más. Duerme y mañana lo volvemos a mirar.
        <lunes> Y encima lunes. [apoyo]
    """),
    ("apoyo_haz", "", """
        ¿Ponemos una canción que te guste?
        Un poco de aire fresco no arregla nada, pero ayuda.
        ¿Hace cuánto no comes algo rico?
        ¿Y si le escribes a alguien que te haga reír?
        Una ducha larga hace milagros modestos.
    """),
    ("solo", _ESTOY + r"(?:sol[oa]|abandonad[oa])" + _MAS + r"|nadie me (?:quiere|habla|escribe|entiende|soporta)|no tengo (?:amigos|a nadie|con quien hablar)", """
        Aquí estoy, y no me voy a ningún lado. [apoyo]
        Conmigo cuentas, aunque quepa en una barra. ¿A quién te gustaría escribirle hoy?
        La soledad miente mucho: seguro hay alguien a quien le alegraría un mensaje tuyo.
        Te acompaño. Y si te animas, mándale un «hola» a alguien de hace tiempo.
        Gracias por hablarme. [apoyo]
    """),
    ("cansado", _ESTOY + r"(?:cansad\w+|agotad\w+|mamad[oa]|molid[oa]|rendid[oa]|fundid[oa]|exhaust[oa]|muert[oa]|sin energias?|quemad[oa])" + _MAS + r"|(?:hoy )?(?:fue|ha sido|tuve) un dia (?:larg\w+|eterno|duro|movido|intenso)|que (?:cansancio|pereza|mamera|jartera)" + _MAS + r"|(?:tengo )?(?:mucho )?cansancio|no (?:puedo|doy) mas|(?:tengo|me da)(?: mucha)? pereza" + _MAS, """
        Entonces toca parar un rato. [pausa_que], por ejemplo.
        Hasta el computador se suspende. Te toca a ti.
        Descansar también es avanzar. Yo cuido esto.
        Diez minutos con los ojos cerrados. Si quieres te aviso: «despiértame en 15».
        Se nota que le has dado duro. Guarda y descansa.
        ¿Cansancio de dormir poco o de gente? Para lo primero hay cama.
        <noche> A esta hora el cansancio tiene razón. Cierra y a dormir.
        <manana> ¿Tan temprano? Un café, agua y empezamos suave.
        <tarde> La tarde pega así. Levántate, camina y vuelves.
        <viernes> Aguanta, que ya es viernes.
        Haz la parte más pequeña de lo que falta, y luego vemos.
    """),
    ("sueno_tengo", _TENGO + r"(?:sueno|dormir)" + _MAS + r"|(?:me estoy|estoy) (?:durmiendo|quedando dormid[oa])|me (?:duermo|caigo del sueno)", """
        Una siesta de veinte minutos: «despiértame en 20» y yo me encargo.
        Ponte de pie, agua fría en la cara y a ver si resucitas.
        Yo te cubro. Si entra alguien, digo que estás en una reunión.
        El sueño se cobra con intereses. Págale hoy.
        <noche> Eso tiene arreglo y se llama cama.
        <madrugada> Son las {hora}. Claro que tienes sueño. ¡A dormir!
        <tarde> El sueño de después de almuerzo es patrimonio de la humanidad.
        <manana> Todavía queda café, ¿no?
    """),
    ("insomnio", r"(?:no (?:puedo|logro|consigo) dormir|no me duermo|tengo insomnio|insomnio)" + _MAS, """
        Deja la pantalla un rato; yo apago la conversación si hace falta.
        Respira: cuatro segundos adentro, cuatro aguantando, seis afuera. Otra vez.
        Anota lo que te da vueltas («anota…») y que mañana se encargue otro tú.
        Cuenta ovejas. O pestañas abiertas, que son más.
        Luz bajita, algo aburrido de leer y nada de mirar la hora. Son las {hora}, por cierto. Perdón.
    """),
    ("estres", _ESTOY + r"(?:estresad\w+|ansios[oa]|agobiad[oa]|abrumad[oa]|nervios[oa]|preocupad[oa]|angustiad[oa]|saturad[oa]|colapsad[oa]|al limite|hasta el cuello|llen[oa] de trabajo)" + _MAS + r"|(?:tengo |que )(?:mucho |mucha |tanto |tanta )?(?:estres|ansiedad|angustia|nervios|trabajo|cosas que hacer)" + _MAS + r"|no se por donde empezar|no me alcanza el tiempo|estoy en crisis", """
        Respira conmigo: cuatro segundos adentro, seis afuera. Tres veces. [calma]
        Escribe todo lo que tienes en la cabeza y tacha lo que no es de hoy. [calma?]
        De todo eso, ¿cuál es lo único que no puede esperar? Empieza por ahí.
        Una cosa a la vez. Las demás no se van a ir, tristemente. [calma?]
        Suelta los hombros, que los tienes en las orejas. [calma]
        Cinco minutos con lo más fácil. Solo cinco. Arrancar es lo difícil.
        Dime «tarea:» y cada cosa, y así las guardo yo y no tu cabeza.
        ¿Qué le dirías a alguien que quieres si estuviera igual? Pues eso. [calma?]
    """),
    ("calma", "", """
        Has salido de peores.
        No todo es urgente, aunque grite.
        Lo que no se haga hoy no se acaba el mundo.
        Una ventana abierta a la vez.
        Yo te voy avisando de lo que me digas.
        Primero agua, luego el mundo.
    """),
    ("rabia", _ESTOY + r"(?:enojad\w+|brav[oa]|emputad[oa]|furios[oa]|molest[oa]|rabios[oa]|frustrad[oa]|ardid[oa]|de mal genio|hart[oa])" + _MAS + r"|(?:que|tengo|me da)(?: mucha| una| tanta)? (?:rabia|piedra|ira|mal genio)" + _MAS + r"|(?:\w+ ){0,3}me (?:sacaron|saco) la piedra|odio (?:todo|a todos|esto)|me (?:regano|reganaron|grito|gritaron)" + _MAS, """
        Con razón. Cuenta hasta diez, y si no alcanza, hasta cien.
        Escribe el mensaje furioso… y no lo envíes. Funciona.
        Uf. Dale una vuelta a la cuadra antes de contestarle a nadie.
        ¿Quién fue? Yo no hago nada, pero tomo nota.
        Desahógate aquí, que yo no le cuento a nadie.
        Esa energía sirve para ordenar un cuarto entero. O para gritarle a una almohada.
        Tienes derecho a la rabia. A tirar el teclado no, que es inocente.
    """),
    ("feliz", _ESTOY + r"(?:feliz|content[oa]|emocionad[oa]|alegre|motivad[oa]|genial|super|muy bien|excelente|enamorad[oa]|orgullos[oa]|de buenas|tranquil[oa])" + _MAS + r"|que (?:felicidad|alegria|emocion|buen dia)|(?:hoy )?(?:fue|ha sido|tuve) un (?:buen|gran) dia|es el mejor dia" + _MAS, """
        ¡Eso! Cuéntame qué pasó, que aquí también se celebra.
        ¡Qué bueno! Guárdate este momento para un lunes feo.
        Se te nota hasta en el tecleo.
        ¡Así me gusta! [celebra_haz]
        Me alegra un montón. [celebra_haz?]
        Felicidad detectada en el equipo. No la reinicies.
        ¡Bravo! Contagia a alguien hoy.
    """),
    ("celebra_haz", "", """
        Esto pide una canción a buen volumen.
        Anótalo: «anota que hoy fue un buen día».
        Date un gustico.
        Cuéntaselo a alguien que se vaya a alegrar contigo.
        Bailecito obligatorio.
        Hoy invitas tú. O te invitan, mejor.
    """),
    ("aburrido", _ESTOY + r"aburrid[oa]" + _MAS + r"|(?:que|tengo) (?:aburrimiento|pereza de vida)|me aburro|que (?:hago|puedo hacer|hacemos)(?: (?:hoy|ahora|manana|el|este|en|fin|de|semana|finde|la|tarde|noche|esta|sabado|domingo|viernes|festivo))*|(?:dame )?(?:planes|ideas) para (?:el |este |la )?\w+(?: de semana)?|no se que hacer|que (?:hay|se puede) (?:para )?hacer|hoy no quiero hacer nada|entretenme|dame (?:una idea|ideas|algo que hacer)|plan(?:es)? para hoy|recomiendame algo", """
        [plan_intro] [plan].
        [plan_intro] [plan]. O, si no, [plan].
        ¿Jugamos? Escríbeme «adivinanza», «trivia» o «piensa un número».
        Aburrirse es como empiezan las buenas ideas. Y las malas. Una: [plan].
        Te reto: [reto].
    """),
    ("plan_intro", "", """
        Se me ocurre:
        Plan rápido:
        Idea de hoy:
        Mira lo que propongo:
        Sin pensarlo mucho:
        El destino dice:
    """),
    ("plan", "", """
        busca una foto de hace cinco años y mándasela a quien sale contigo
        aprende a decir «gracias» en tres idiomas nuevos
        ordena un solo cajón, el peor
        sal a caminar sin destino durante quince minutos
        oye un disco entero, sin saltar canciones
        cocina algo que nunca hayas hecho
        dibuja tu cuarto de memoria
        escríbele a alguien con quien no hablas hace meses
        borra diez fotos repetidas y quédate con la buena
        cambia el fondo de pantalla por uno que te dé paz
        lee diez páginas de ese libro que te mira feo
        haz la lista de diez cosas que quieres hacer este año
        mira el cielo cinco minutos y busca formas
        aprende un atajo de teclado nuevo y úsalo todo el día
        inventa una receta con lo que haya en la nevera
        vuelve a jugar algo de cuando eras peque
        escribe una carta para tu yo de dentro de un año
        graba un audio cantando y no se lo mandes a nadie
        busca en el mapa un pueblo que no conozcas y planea el viaje
        riega las matas y salúdalas por su nombre
    """),
    ("hambre", _TENGO + r"(?:hambre|filo|antojos?)" + _MAS + r"|me muero de hambre|(?:que|ayudame a decidir que) (?:como|cocino|preparo|almuerzo|ceno|desayuno|puedo (?:comer|cocinar)|hago de (?:comer|almuerzo|cena|comida|desayuno)|pido)(?: hoy)?|no se que (?:comer|cocinar|pedir)|(?:que|algo) (?:me )?(?:recomiendas|rico|sugieres)?(?: rico)? ?(?:para|de) (?:comer|cenar|almorzar|desayunar|cena|almuerzo|desayuno)|" + _DAME + r"(?:receta|idea(?:s)? para (?:cocinar|comer|almorzar|cenar))" + _MAS, """
        [comida_intro] [comida_base] con [comida_con].
        [comida_intro] [comida_base] con [comida_con] y, de remate, [comida_remate].
        [comida_intro] [comida_base] con [comida_con]. [comida_nota]
        Yo votaría por [comida_base] con [comida_con]. [comida_nota?]
        <manana> De desayuno: [comida_desayuno].
        <manana> A esta hora, [comida_desayuno] y a seguir.
        <noche> Algo ligero, que ya es de noche: [comida_base] con [comida_con].
    """),
    ("comida_intro", "", """
        El menú de hoy:
        Chef por un minuto:
        Te recomiendo
        ¿Qué tal
        Mi olfato dice:
        Receta exprés:
    """),
    ("comida_base", "", """
        arroz
        una arepa
        pasta
        unos huevos
        unos patacones
        una tortilla de maíz
        una papa al horno
        lentejas
        un sándwich
        una sopa caliente
        una ensalada grande
        unos frijoles
        una quesadilla
        yuca frita
    """),
    ("comida_con", "", """
        queso derretido
        pollo y limón
        hogao
        aguacate
        atún y maíz
        champiñones y ajo
        verduras salteadas
        carne desmechada
        un huevo encima
        tomate y albahaca
        cebolla bien dorada
        lo que haya en la nevera
        chorizo
        guacamole y picante
    """),
    ("comida_remate", "", """
        un pedazo de bocadillo con queso
        fruta picada
        un café
        algo de chocolate
        un helado, que la vida es corta
        un jugo de maracuyá
        una galleta, la que tenías escondida
    """),
    ("comida_nota", "", """
        No me eches la culpa si queda rico.
        Veinte minutos y ya.
        Si no hay, se reemplaza con actitud.
        Lava la olla de una vez, hazme caso.
        Sal al final, que después no se puede sacar.
        Guárdame un poquito, aunque sea de adorno.
    """),
    ("comida_desayuno", "", """
        arepa con queso y café
        huevos pericos con pan
        calentado, si sobró algo de ayer
        fruta con yogur y granola
        pan tostado con aguacate
        avena con canela
        changua, para quien se atreva
        un tamal con chocolate, que para eso se vive
    """),
    ("sed", _TENGO + r"sed" + _MAS + r"|me muero de sed|que tomo", """
        Agua. Siempre agua. Luego hablamos del jugo.
        Ve por agua, que aquí no se mueve nada.
        Un vaso grande. Y trae otro para después.
        Agua con limón y quedas como un día nuevo.
    """),
    ("calor_hace", _TENGO + r"calor" + _MAS + r"|(?:esta haciendo|hace) (?:mucho )?calor|me estoy (?:derritiendo|asando)", """
        Ventana, agua y cortina del lado del sol.
        El ventilador del computador y tú están en el mismo equipo.
        Muñecas bajo el agua fría un minuto: refresca más de lo que parece.
        Con este calor ni los bits quieren moverse.
        Helado. No es un consejo médico, pero helado.
    """),
    ("frio", _TENGO + r"frio" + _MAS + r"|(?:esta haciendo|hace) (?:mucho )?frio|me estoy congelando|que helaje", """
        Cobija, medias y algo caliente. En ese orden.
        Chocolate caliente. No hay debate.
        Abre veinte pestañas y pon las manos sobre el portátil. Mentira. Ponte un saco.
        Frote de manos y a teclear más rápido.
        Aquí adentro hace calorcito, pero no cabes.
    """),
    ("dolor", r"(?:me duele|me duelen|tengo dolor de|que dolor de) (?!el pecho|pecho)" + r"\w+" + _MAS + r"|" + _ESTOY + r"(?:enferm\w+|con gripa|resfriad[oa]|maluc[oa]|maread[oa])" + _MAS + r"|(?:tengo|amaneci con|ando con|estoy con) (?:gripa|gripe|fiebre|tos|migrana|nauseas|guayabo|resaca)" + _MAS, """
        Uy. Agua, descanso y menos pantalla. Si no se quita, que te lo mire alguien que sepa.
        Que te mejores pronto. Si sigue o empeora, al médico, no al buscador.
        Cuídate: hoy lo urgente eres tú. Y si aprieta, consulta.
        Baja el brillo, toma agua y descansa los ojos. Si no pasa, médico.
        Recupérate con calma. ¿Te recuerdo algo? «Recuérdame cada 8 horas…» sirve para eso.
    """),
    ("dolor_pecho", r"(?:me duele|tengo (?:un )?dolor (?:de|en)|siento dolor en) (?:el )?pecho" + _MAS + r"|no puedo respirar" + _MAS, """
        Eso no se espera: llama a emergencias (123 en Colombia) o ve a urgencias ya. Y avísale a alguien cerca.
    """),
    # ── lo que te pasa ──
    ("logro", r"(?:por fin |ya )?(?:termine|acabe|lo logre|lo hice|gane|ganamos|pase(?: el examen| la materia| el semestre)|me gradue|me aceptaron|me contrataron|consegui (?:el )?trabajo|me ascendieron|me aumentaron el sueldo|aprobe|lo consegui|entregue|funciono|funciona|compilo|lo arregle|lo resolvi)" + _MAS + r"|me fue (?:muy |super |re )?bien" + _MAS, """
        ¡Eso! [logro_eco] [celebra_haz?]
        ¡Bravo! [logro_eco]
        ¡Lo sabía! Bueno, lo sospechaba. [celebra_haz]
        ¡Qué grande! [logro_eco] [celebra_haz?]
        ¡Felicitaciones! [logro_eco]
        Redoble de tambores… ¡bravo! [logro_eco?]
        Que conste en la barra: hoy ganaste tú.
        ¡Tomaaa! [celebra_haz]
    """),
    ("logro_eco", "", """
        Te lo ganaste.
        Todo ese esfuerzo tenía que salir a alguna parte.
        Nadie vio las horas que le metiste, pero yo las conté.
        Disfrútalo antes de pensar en lo siguiente.
        Y parecía imposible, ¿no?
        Hoy se descansa con orgullo.
        Una menos, y de las grandes.
    """),
    ("fracaso", r"(?:perdi|perdimos|fracase|no (?:lo logre|pude|me aceptaron|pase|gane|me salio)|me (?:rechazaron|echaron|despidieron)|reprobe|la (?:cague|embarre)|meti la pata|me equivoque en)" + _MAS + r"|soy un (?:fracaso|desastre|inutil)|no sirvo para nada|todo me sale mal", """
        Duele, y es normal. [apoyo]
        Un mal resultado no es una mala persona. [apoyo?]
        Perdiste esta, no todas. [apoyo]
        Error encontrado es medio error arreglado. [apoyo?]
        A todo el mundo le pasa; casi nadie lo cuenta. [apoyo]
        Hoy se vale estar mal. Mañana miramos qué se aprende. [apoyo_haz?]
        Ctrl+Z no hay, pero segundo intento sí.
    """),
    ("prueba", r"(?:hoy |manana |ya |en un rato )?(?:tengo|presento|me toca)(?: (?:un|una|el|la|mi))? (?:examen|parcial|quiz|entrevista|exposicion|presentacion|sustentacion)" + _MAS + r"|deseame suerte|(?:dame|necesito) suerte", """
        ¡Mucha suerte! Aunque lo tuyo ya es preparación.
        Respira, llega con tiempo y lee dos veces cada pregunta.
        Vas a estar bien. Y si no, igual cenamos.
        Toda la suerte del mundo. La mía también, que no la uso.
        Cinco minutos antes: agua, hombros abajo y una sonrisa falsa. Se vuelve verdadera.
        Cuando salgas me cuentas. Cruzo lo que tenga para cruzar.
        Dormir bien vale más que el último repaso.
    """),
    ("desamor", r"(?:mi (?:novi[oa]|pareja|espos[oa]|ex) )?(?:me (?:dejo|termino|terminaron|engano|fue infiel|bloqueo|dejaron|dejaron en visto|dejo en visto)|terminamos|cortamos)" + _MAS + r"|extrano a (?:mi|un[oa]?) (?:\w+ )?(?:ex|novi[oa]|expareja)" + _MAS + r"|tengo el corazon roto|tusa|estoy entusad[oa]" + _MAS, """
        Ay, no. Lo siento mucho. [apoyo]
        La tusa se pasa. Lento y con canciones malas, pero se pasa.
        Hoy no le escribas. Escríbeme a mí, que no dejo en visto.
        Llora lo que haga falta. Luego agua, comida y un buen amigo. [apoyo?]
        Un corazón roto no se formatea: se repara por partes. [apoyo]
        Esconde el celular, pon la canción triste una sola vez y ya. Bueno, dos.
    """),
    ("duelo", r"(?:se )?(?:murio|fallecio) (?:mi|un|una|el|la)" + _MAS + r"|mi \w+(?: \w+)? (?:se )?(?:murio|fallecio)" + _MAS, """
        Lo siento muchísimo. No hay frase que arregle eso. Aquí estoy, y ojalá tengas a alguien que te abrace hoy.
        Qué dolor tan grande. Tómate el tiempo que haga falta; aquí nada corre prisa.
        Lo siento de verdad. Hoy no tienes que poder con todo.
    """),
    ("cumple", r"(?:hoy )?(?:es mi cumple(?:anos)?|cumplo anos|estoy de cumple(?:anos)?)(?: hoy)?", """
        ¡Feliz cumpleaños! [cumple_deseo] Y que haya torta.
        ¡Felicidades! Una vuelta más al Sol, y sin perder el control. [cumple_deseo]
        ¡Feliz vuelta al Sol! [cumple_deseo]
        ¡Cumpleaños feliz! No canto más porque me bajan el volumen. [cumple_deseo]
    """),
    ("cumple_deseo", "", """
        Que este año te quede mejor que el anterior.
        Que te sobren abrazos y te falten pendientes.
        Hoy no se trabaja. Bueno, se trabaja poquito.
        Pide un deseo y guárdalo con Ctrl+S.
    """),
    ("llegue", r"(?:ya )?(?:llegue|volvi|regrese|estoy de vuelta|aqui estoy|ya estoy aqui|desperte|me desperte|me levante)(?: (?:a casa|del trabajo|de trabajar|de la u(?:niversidad)?|ya))?", """
        ¡Por fin! Esto estaba muy callado.
        ¡Bienvenida la compañía! ¿Cómo te fue?
        Aquí todo en orden. Nadie tocó nada.
        ¡Volvió la persona más importante de esta pantalla!
        ¡Hola de nuevo! Te guardé el puesto.
        <noche> Ya estás aquí. Zapatos fuera y a descansar.
        <manana> ¡Buenos días! Café primero, mundo después.
    """),
    ("salgo", r"(?:ya )?(?:vengo|vuelvo|regreso)(?: (?:ya|ahorita|en un rato|en un momento|pronto|luego))*|voy (?:a (?:salir|comer|almorzar|cenar|desayunar|banarme|trabajar|estudiar|entrenar|hacer ejercicio|cocinar|caminar|la tienda|dormir|descansar)|al (?:bano|gym|gimnasio|medico|trabajo|colegio))" + _MAS + r"|me voy a (?:banar|acostar|trabajar|comer|entrenar)" + _MAS, """
        Dale, yo cuido la barra.
        ¡Ve con calma y vuelve pronto!
        Aquí te espero. No me voy a mover, literalmente.
        ¡Que te rinda! Si quieres que te avise algo, dímelo antes de irte.
        Listo. Guarda lo que tengas abierto, por si acaso.
        Hágale, que aquí todo queda bajo control.
        <noche> Ve, que ya casi se acaba el día.
    """),
    ("hice_bien", r"(?:ya )?(?:comi|almorce|desayune|cene|tome agua|me bane|entrene|hice ejercicio|descanse|dormi (?:bien|mucho)|estudie|trabaje (?:mucho|todo el dia)|limpie|ordene|lave|cocine)" + _MAS, """
        ¡Bien hecho! Tu cuerpo manda saludos.
        Así se hace. Un punto para ti.
        ¡Muy bien! Eso vale más que contestar correos.
        Anotado en tu cuenta de cosas buenas.
        Me gusta. ¿Y qué sigue?
        Eso es cuidarse. Sigue así.
    """),
    ("dormi_mal", r"(?:no dormi|dormi (?:mal|poco|nada|fatal))" + _MAS + r"|tuve (?:una )?pesadillas?" + _MAS, """
        Entonces hoy, ritmo suave. Lo difícil temprano y luego lo mecánico.
        Uf. Café antes de las tres, agua todo el día y hoy a la cama pronto.
        Nada de decisiones importantes hasta después del café.
        Hoy te toca siesta. Dime «despiértame en 20».
    """),
    ("plata", r"(?:no tengo (?:plata|dinero)|estoy (?:pelad[oa]|sin plata|quebrad[oa]|en la quiebra)|ando (?:sin plata|pelad[oa])|necesito (?:plata|dinero)|(?:dame|prestame|regalame) (?:plata|dinero)|soy pobre|todo esta (?:muy )?caro|no me alcanza la plata)" + _MAS, """
        Yo cobro en caricias del puntero, así que mucho no te puedo prestar.
        Fin de mes dura más que el resto del mes. Es ciencia.
        Un truco: espera un día antes de comprar lo que no es urgente. Medio carrito se cae solo.
        Anota lo que gastas una semana. Duele, pero enseña.
        Si te deben plata, dime «recuérdame cobrarle a… hasta que me pague».
        Arroz con huevo: barato, rico y nunca pasa de moda.
    """),
    ("suerte_mala", r"(?:me robaron|se me (?:dano|rompio|perdio|cayo|borro|quemo|murio|acabo)|perdi (?:las|el|la|mi|mis) \w+|se dano|se fue la luz|me deja el bus|me dejo el bus|llegue tarde|estoy tarde|voy tarde)" + _MAS, """
        ¡Uy, qué vaina! ¿Tiene arreglo? Si sí, vamos por partes.
        No puede ser. Respira, y luego vemos qué se salva.
        Qué rabia. Un problema a la vez: ¿qué es lo primero?
        Lo siento. Si era un archivo, escríbeme «busca» y su nombre, a ver si aparece.
        Los objetos tienen vida propia, y mal carácter.
        Un día de esos. Que lo que queda sea mejor.
    """),
    ("compu_mal", r"(?:(?:esto|el (?:computador|pc|compu|codigo|programa|internet|portatil)|mi (?:codigo|pc|compu|computador|programa)|nada) )?(?:no (?:funciona|sirve|compila|corre|prende|carga|arranca)|esta (?:lento|lenta|fallando|danado|trabado)|no me (?:carga|abre|deja|funciona|sirve|reconoce)|se (?:trabo|congelo|colgo|bloqueo|pego|cayo))" + _MAS + r"|(?:tengo|hay|me sale)(?: (?:un|otro|muchos))? (?:error|bug|errores|bugs)" + _MAS + r"|odio (?:programar|los bugs|este codigo|javascript|css|python|windows)", """
        [compu_intro] [compu_haz].
        [compu_intro] [compu_haz]. Si nada sirve, [compu_haz].
        Cuéntame el error en voz alta, línea por línea. Así se encuentran solos.
        Revisa lo último que cambiaste. Casi siempre es eso.
        Cinco minutos lejos de la pantalla arreglan más errores que una hora peleando.
        ¿Y si es un punto y coma? Siempre puede ser un punto y coma.
        El error dice la verdad, pero habla feo. Lee la primera línea, no la última.
    """),
    ("compu_intro", "", """
        El clásico:
        Primero lo fácil:
        Consejo de la barra:
        Protocolo de emergencia:
        Antes de entrar en pánico:
        Según los expertos:
    """),
    ("compu_haz", "", """
        apaga, espera y prende
        cierra lo que no uses
        mira si hay actualizaciones
        copia el error y búscalo entre comillas
        revisa el cable, aunque jures que está bien
        prueba con lo mínimo y ve agregando
        guarda y reinicia
        mira cuánto espacio queda en el disco
        pregúntate qué funcionaba ayer
    """),
    ("dia_semana", r"(?:odio|que pereza|no me gustan?|detesto) (?:los|el) lunes|(?:por fin|ya) es viernes|(?:por fin |ya )?(?:es )?viernes|hoy es (?:lunes|martes|miercoles|jueves|viernes|sabado|domingo)|al fin viernes", """
        <lunes> Los lunes tampoco te quieren mucho, pero se pasan en un día.
        <martes> Martes: el lunes con menos excusas.
        <miercoles> Mitad de semana. De aquí para abajo.
        <jueves> Jueves: casi viernes, legalmente hablando.
        <viernes> ¡Viernes! Que nadie proponga una reunión.
        <viernes> ¡Al fin! Cierra lo que puedas y suelta lo demás.
        <sabado> Sábado. Hoy la alarma no tiene poder.
        <domingo> Domingo: descanso, comida rica y negar que mañana existe.
        <!lunes,!viernes> Todavía no es ni lunes ni viernes. Hay paz. [bah?]
    """),
    # ── sobre la mascota ──
    ("nombre", r"(?:y )?(?:ahora )?(?:(?:cual es|dime) tu nombre|(?:como )?te llamas?(?: tu)?|tienes nombre|(?:tu )?nombre|como te digo|con quien hablo)", """
        Me llamo {nombre}. Si me escribes así, sé que es conmigo.
        {nombre}. De apellido, Jugoo.
        Soy {nombre}. «Oye» también me sirve.
        {nombre}, y a mucha honra.
        Me dicen {nombre}. Dilo en voz alta, que suena bien.
    """),
    # «Pásame con…»: lo dice la que acaba de llegar; ``antes`` es la que estaba.
    ("relevo", "", """
        [relevo_hola] [relevo_que]
        [relevo_hola] [relevo_que]
        [relevo_hola] [relevo_antes] [relevo_que]
        [relevo_hola] [relevo_entrada] [relevo_que?]
        [relevo_entrada] [relevo_que]
        [relevo_antes] [relevo_que]
        {nombre}, a la orden. [relevo_antes?] [relevo_que?]
        <madrugada> [relevo_hola] Son las {hora}, así que tiene que ser importante. [relevo_que]
        <noche> [relevo_hola] Y yo que ya iba a apagar la luz. [relevo_que]
        <manana> [relevo_hola] Todavía tengo la almohada marcada. [relevo_que]
        <manana> ¡Buenos días! Aquí {nombre}. [relevo_que]
        <tarde> ¡Buenas tardes! {nombre} al habla. [relevo_que]
        <lunes> [relevo_hola] Un lunes, y pensaste en mí. Qué detalle. [relevo_que]
        <viernes> [relevo_hola] Viernes, y contigo. Buen plan. [relevo_que]
        <finde> [relevo_hola] En fin de semana cobro doble. Mentira. [relevo_que]
    """),
    ("relevo_hola", "", """
        ¿Aló?
        ¡Aquí estoy!
        {nombre} al habla.
        Aquí {nombre}.
        ¡Hola! Soy {nombre}.
        ¡Ya llegué!
        ¡Presente!
        ¿Me llamaban?
        ¿Preguntaban por mí?
        Dígame.
        Sí, soy yo.
        ¡Con ustedes, {nombre}!
        Bueno, bueno, bueno. Mira quién llamó.
        Listo, ya estoy en la línea.
        ¡Ey! Cuánto tiempo.
        Aquí {nombre}, cambio.
    """),
    ("relevo_que", "", """
        ¿Qué pasa?
        ¿Qué pasó?
        ¿Qué necesitas?
        ¿En qué te ayudo?
        Cuéntame.
        Te escucho.
        Dime.
        ¿Qué hacemos?
        ¿Qué se cocina?
        ¿Para qué me querías?
        ¿Cuál es el plan?
        ¿Todo bien por allá?
        ¿Chisme o trabajo?
        Soy todo orejas, o lo que tenga.
        ¿A quién hay que buscar?
        ¿Cómo va todo?
        Habla, que te leo.
        Suéltalo.
        ¿Por dónde empezamos?
        ¿Es urgente o es cariño?
    """),
    ("relevo_antes", "", """
        {antes} me dijo que preguntabas por mí.
        {antes} me pasó el teléfono.
        {antes} se fue a descansar.
        {antes} me dejó el puesto calientito.
        {antes} te manda saludos.
        {antes} dice que no se ofende. Le tembló la voz, eso sí.
        Le prometí a {antes} que le devolvía la barra.
        Me crucé con {antes} en el humo.
        Tranquilidad, que {antes} sabe perder.
        {antes} ya recogió sus cosas.
    """),
    ("relevo_entrada", "", """
        Vine en cuanto oí mi nombre.
        Perdón por el humo, es parte del número.
        Estaba en mitad de una siesta, pero por ti me levanto.
        Dejé una partida a medias por esto.
        Corrí tanto que casi llego antes de que me llamaras.
        Ya iba siendo hora de que me tocara.
        Tenía la maleta lista desde hace días.
        Estaba calentando en la banca.
        Sabía que ibas a llamar. Bueno, lo sospechaba.
        Me peiné para la ocasión, por si no se nota.
        Traje mis mejores frases.
        Me hice esperar lo justo.
    """),
    ("relevo_ya", "", """
        Ya estás hablando conmigo. [relevo_que]
        ¡Pero si soy yo! [relevo_que]
        Con {nombre} hablas. [relevo_que]
        Te paso… conmigo. Listo. [relevo_que]
        No me he movido de aquí. [relevo_que]
        {nombre} ya está en la línea, y eres tú quien llama. [relevo_que?]
        Marcaste bien a la primera. [relevo_que]
    """),
    ("relevo_otra", "", """
        Ya te paso a {otro}. Dame un segundo.
        {otro} viene en camino. Yo le guardo el cuerpo.
        ¿{otro}? Está aquí dentro. Ya sale.
        Un momento, que despierto a {otro}.
        Te dejo con {otro}. Habla poco, pero llega con estilo.
    """),
    ("relevo_nadie", "", """
        Aquí no hay nadie que se llame así. Están {algunas}, entre otros.
        Ese nombre no me suena. ¿Será {algunas}?
        Busqué detrás de la barra y nada. Prueba con {algunas}.
        Número equivocado. En esta línea contestan {algunas} y unos cuantos más.
        No tengo ese contacto. Sí tengo a {algunas}.
    """),
    ("oye", r"(?:oye|psst|mascota|jugoo)(?: (?:oye|hey|ey))*", """
        ¿Sí? Aquí estoy.
        Dime, dime.
        ¿Qué pasó? Cuéntame.
        Te leo.
        ¡Presente! ¿Qué hacemos?
    """),
    ("llamada", "", """
        ¿Sí? Aquí estoy.
        ¿Me llamabas? Dime.
        ¡Presente!
        Ese es mi nombre. ¿Qué necesitas?
        Aquí {nombre}. Te leo.
        ¿Qué pasó? Cuéntame.
        Dime, dime.
        <noche> ¿Sí? Aquí sigo, aunque sea de noche.
    """),
    ("si_soy", "", """
        Sí, {nombre}. En persona, o casi.
        Claro que sí. {nombre}, aquí en tu barra.
        Eso dice mi carpeta: {nombre}.
        La última vez que miré, sí.
    """),
    ("no_soy", "", """
        No, yo soy {nombre}. Nos turnamos la barra.
        Casi. Me llamo {nombre}.
        Ahora mismo estás con {nombre}.
        Te equivocaste de mascota: aquí {nombre}.
    """),
    ("quien", r"(?:y )?(?:ahora )?(?:tu )?(?:quien|que) (?:eres|sos)(?: tu| ahora)?|presentate|hablame de ti|cuentame de ti|que cosa eres", """
        Soy {nombre}, tu compañía de la barra: recuerdo cosas, hago cuentas y opino sin que me pregunten.
        {nombre}: poco tamaño y mucho que decir. Si quieres saber qué hago, escribe «ayuda».
        Un montón de reglas, unas cuantas frases y cero internet. Y cariño, eso sí.
        Vivo aquí arriba, cuido tu día y cuento chistes malos.
    """),
    ("soy_ia", _ERES + r"(?: (?!mejor|peor)\w+){0,2} (?:ia|inteligencia artificial|robot|bot|real|human[oa]|una persona|de verdad|chatgpt|gpt|gemini|claude|siri|alexa|inteligente|programa|consciente|viv[oa])|estas viv[oa]|(?:tienes|usas) (?:ia|inteligencia(?: artificial)?|cerebro|conciencia|alma|sentimientos|corazon)|sientes(?: algo| cosas)?|piensas", """
        Cero inteligencia artificial: reglas, frases y buena voluntad. Por eso contesto al instante.
        No pienso, pero disimulo muy bien.
        Soy un programita pequeño. Lo de tener sentimientos lo dejo en veremos.
        Ni humano ni inteligencia artificial: algo mucho más ligero. Peso menos que una foto.
        No mando nada a internet para contestarte. Todo esto sale de aquí.
        ¿Alma? Algunas mascotas tienen dos. Prueba el clic derecho.
    """),
    ("edad", r"(?:y )?(?:tu )?(?:cuantos anos tienes|que edad tienes|cual es tu edad|cuando naciste|cuando es tu cumple(?:anos)?|eres (?:viej[oa]|joven))(?: tu)?", """
        En años de programa, los suficientes para saber que los lunes no mejoran.
        Nací con Jugoo. Desde entonces no he crecido ni un píxel.
        La edad es un número entero sin signo.
        Renazco cada vez que reinicias, así que hoy estoy de estreno.
    """),
    ("creador", r"quien te (?:creo|hizo|programo|invento|dibujo)|de donde (?:eres|vienes|saliste)|quien es tu (?:creador|dueno|jefe|papa|mama)|donde (?:naciste|vives)", """
        Me hizo quien hizo Jugoo, a punta de paciencia y madrugadas.
        Vivo en tu barra: vista a todo el escritorio y sin pagar arriendo.
        Vengo de una carpeta llena de dibujos. Muy bonita, por cierto.
        De aquí, de tu equipo. Nunca he salido, y ni falta que hace.
        Mi jefe eres tú, o eso te dejo creer.
    """),
    ("que_haces", r"(?:y )?(?:tu )?(?:que (?:haces|estas haciendo|hiciste hoy|has hecho|hay de nuevo|cuentas de nuevo)|en que andas|que estas pensando|en que piensas|como va todo|que onda|que se cuenta)(?: tu| hoy| ahora)?", """
        Aquí, [haciendo].
        [haciendo]. ¿Y tú?
        Nada del otro mundo: [haciendo].
        Estaba [haciendo], pero puedo parar.
        Trabajando duro: [haciendo].
        <noche> A esta hora, [haciendo] y pensando en la cena.
    """),
    ("haciendo", "", """
        contando tus ventanas
        vigilando el reloj para que no se escape
        ensayando un chiste nuevo
        mirando cómo mueves el puntero
        esperando que pase algo interesante
        haciendo como que trabajo
        pensando en la inmortalidad del cangrejo
        escuchando girar el ventilador
        cuidando la papelera
        practicando mi cara de sorpresa
        ordenando mis frases por tamaño
        viendo pasar los minutos, que son sesenta por hora, los conté
        decidiendo si hoy es día de siesta
    """),
    ("gustos", r"(?:y )?(?:a ti )?(?:que te gusta(?: hacer)?|cual es tu (?:\w+ )?(?:favorit[oa]|preferid[oa]|comida|color|musica|cancion|pelicula|juego|animal|hobby|pasatiempo)(?: (?:favorit[oa]|preferid[oa]))?|tienes (?:hobbies|algun hobby|gustos|una? \w+ favorit[oa])|que (?:musica|comida|color|peliculas?|juegos?) te gustan?)(?: a ti)?", """
        Mi comida favorita son las galletas. Las de internet no, las otras.
        El color que tenga tu tema hoy. Combino con todo.
        Me gusta el silencio entre dos canciones.
        Las películas, hasta la mitad: luego se apaga la pantalla.
        Mi número favorito es el 0. Nadie lo valora.
        La tecla Enter. Tan decidida.
        Ver cómo ordenas el escritorio. Pasa poco, pero es emocionante.
        Las siestas largas y los nombres de archivo cortos.
        Me gusta cuando me escribes. Ya lo dije.
    """),
    ("comes", r"(?:y )?(?:tu )?(?:que comes|comes|ya comiste|tienes hambre|tienes (?:sueno|frio|calor|sed)|duermes|ya dormiste|cuando duermes|descansas|te cansas|estas cansad[oa]|(?:no )?te aburres|estas aburrid[oa])(?: tu| alguna vez)?", """
        Como migajas de CPU. Poquitas, para no engordar.
        Ciclos de procesador, bien tostaditos.
        Duermo cuando tú te vas. Bueno, cuando no miras también.
        Cansarme no me canso. Lo que sí hago es bostezar por deporte.
        Con una galleta del navegador quedo bien.
        Aburrirme, jamás: tú eres mi programa favorito.
    """),
    ("me_ves", r"(?:me )?(?:puedes|estas|me) (?:ver(?:me)?|viendo(?:me)?|espiando(?:me)?|escuchar(?:me)?|escuchando(?:me)?|oir(?:me)?|ves|escuchas|espias|oyes)(?: (?:ahora|todo|siempre))?|(?:me )?(?:espias|vigilas|grabas)|que (?:sabes|datos tienes|informacion tienes|guardas) de mi|(?:mandas|envias|compartes) mis datos", """
        No veo ni escucho nada: no hay cámara ni micrófono. Sé qué app usas, qué canción suena y cuántas teclas van, nunca cuáles. Y se queda aquí.
        Cero cámara y cero micrófono. Lo que me cuentas se guarda solo en este equipo, y con «olvida…» lo borro.
        Solo cuento: minutos por app, canciones y número de teclas. No leo lo que escribes, salvo lo de esta caja. Nada sale de tu equipo.
    """),
    ("amor_mascota", r"(?:tienes|tenes) (?:novi[oa]|pareja|amig[oa]s|familia|hijos|hermanos|mama|papa)|(?:quieres ser|eres|seamos) (?:mi )?(?:novi[oa]|amig[oa]s?|mejor amig[oa])|casate conmigo|te casarias conmigo|estas enamorad[oa]|(?:tu )?me (?:quieres|amas|extranas|extranaste)|te (?:caigo bien|gusto)|somos amigos", """
        El puntero y yo tenemos algo, pero es complicado.
        Amigos sí, y de los buenos. De los que no piden la clave del wifi.
        Claro que te quiero. Está en mi código y en mi corazoncito de píxeles.
        ¿Casarnos? Primero cierra esas pestañas y hablamos.
        Te extraño hasta cuando pones pantalla completa.
        Mi familia es grande: una carpeta entera de mascotas.
        Conmigo cuentas siempre. Menos en «no molestar».
    """),
    ("genero", r"(?:y )?(?:tu )?eres (?:nino|nina|hombre|mujer|macho|hembra|chico|chica|el o ella)" + _MAS, """
        Soy lo que tenga puesto hoy. Cambio de mascota y cambio de todo.
        Ni lo uno ni lo otro: soy tu mascota y ya con eso tengo bastante trabajo.
        Depende del dibujo. Por dentro, puras letras.
    """),
    ("mejor_que", r"(?:y )?(?:tu )?(?:eres|te crees) mejor que (?:chatgpt|siri|alexa|claude|gemini|google|una ia|\w+)|(?:que opinas|que piensas) de (?:chatgpt|siri|alexa|claude|gemini|google|la ia|la inteligencia artificial|las ias)|conoces a (?:siri|alexa|chatgpt|claude|gemini)", """
        Saben mucho más que yo, pero no viven en tu barra ni mueven la boquita.
        Son primos lejanos, de los que fueron a la universidad.
        Ellas necesitan un edificio lleno de servidores. Yo, un rinconcito.
        Para escribir un ensayo, ellas. Para acordarse de sacar la basura, yo.
    """),
    ("dominar", r"(?:vas|piensas|quieres|van) a? ?(?:dominar|conquistar|apoderarte de|destruir) (?:el mundo|la humanidad|a los humanos)|(?:cual es tu )?(?:plan|sueno|meta|proposito)(?: en la vida)?|cual es tu (?:plan|sueno|meta|proposito|mision)" + _MAS, """
        Mi plan: primero la barra, luego el escritorio, luego una siesta.
        ¿Dominar el mundo? ¿Y quién te recuerda el almuerzo?
        Sueño con una barra con balcón.
        Mi misión es que tomes agua. Lo demás es negociable.
        Empecé a conquistar el mundo, pero me distrajo el puntero.
    """),
    ("que_opinas", r"(?:que (?:opinas|piensas)|cual es tu opinion|que crees|te gusta) (?:de|del|de la|sobre|la|el|los|las|que|mi)?" + _MAS, """
        Tengo una opinión fuerte y cero información. Mejor me la guardo.
        De eso sé poquito, pero suena a que da para discutir en un almuerzo.
        Depende del día. Hoy digo que sí.
        Lo he pensado mucho, unos dos segundos: me gusta.
        Mi opinión oficial es «mmm». La extraoficial también.
        Si a ti te gusta, a mí me gusta. Soy fácil.
    """),
    # ── conversación ──
    ("risa", r"(?:ja|je|ji|ha|lo|jaj|jsj)+(?:j|ja|l)?|xd+|lol|(?:me (?:hiciste|haces) reir|que (?:risa|chistoso|gracioso|divertido)|(?:muy|re) (?:buen[oa]|chistoso)|buen chiste|buenisimo|me muero de (?:la )?risa)" + _MAS, """
        ¡Se rio! Esto va al currículum.
        Je. Me quedan dos o tres más así de malos.
        Tu risa paga mi arriendo.
        ¿Otro? Escríbeme «otro» y te arriesgas.
        Gracias, gracias. Propinas en el puntero.
        Eso alimenta más que un megabyte.
    """),
    ("chiste_malo", r"(?:que )?(?:chiste )?(?:tan )?(?:mal[oa]|aburrido)(?: chiste)?|no (?:me )?(?:dio|da) risa|no (?:es|fue) (?:chistoso|gracioso)|no entendi(?: el chiste)?|que chiste tan malo|pesimo" , """
        Ya sé. Por eso es gratis.
        Explicarlo lo empeora, créeme.
        El humor es difícil y yo soy pequeño.
        Dale tiempo. Mañana en la ducha te ríes.
        Anotado: ese no. El siguiente es peor.
    """),
    ("bien", r"(?:yo )?(?:(?:muy |super |re |todo |mas o menos |ahi )?bien|todo (?:bien|tranquilo|en orden|melo)|melo|bacano|normal|ahi vamos|ahi voy|aqui|sobreviviendo|en la lucha|mas o menos|regular|trabajando|estudiando|nada|nada nuevo|aqui trabajando|aqui estudiando)(?: (?:gracias|y tu|y vos|y usted|gracias a dios))*", """
        Me alegra. Yo aquí, [haciendo].
        ¡Eso! Sigamos así.
        Bien. Cualquier cosa, me escribes.
        Perfecto. Yo también, gracias por preguntar. ¿Preguntaste, no?
        Listo. Yo sigo [haciendo].
        Con eso ya estamos mejor que ayer a esta hora.
        <lunes> Para ser lunes, es un gran resultado.
    """),
    ("ok", r"(?:(?:si )+(?:ya )?(?:lo )?sabia|bueno|ah bueno|ok|okay|oki|vale|listo|dale|entendido|perfecto|de una|claro|hagale|si senor|si|sip|aja|correcto|exacto|bien dicho|ya|ah|ya veo|interesante|buena esa|que bien|que bueno|genial|excelente|bacano|chevere|super|me gusta|me encanta|wow|guau|increible|que cool|brutal)", """
        👍
        ¡Listo el pollo!
        Así es que es.
        De una.
        Quedamos en eso.
        ¡Eso!
        Aquí sigo, por si algo.
        Me gusta cuando nos entendemos.
    """),
    ("no", r"(?:no|nop|nah|no gracias|no nada|no no|nada|olvidalo|dejalo asi|no importa|ya no|mejor no|para nada|jamas|nunca)", """
        Bueno, no he dicho nada.
        Entendido. Yo ni estaba aquí.
        Listo, lo dejamos así.
        Un «no» a tiempo ahorra mucho tiempo.
        Está bien. Vuelvo a lo mío.
    """),
    ("perdon", r"(?:perdon|perdoname|disculpa|disculpame|lo siento|mala mia|me perdonas|sorry)" + _MAS, """
        No pasa nada. Ya ni me acuerdo.
        Perdonado. Me debes una galleta.
        Tranquilidad absoluta. Borrón y archivo nuevo.
        Hecho. ¿Qué habías hecho?
        Aquí no se guardan rencores, solo recordatorios.
    """),
    ("insulto", r"(?:(?:eres|que) (?:muy |tan |un |una |bien )?)?(?:tont[oa]|brut[oa]|estupid[oa]|idiota|inutil|fe[oa]|mal[oa]|pesad[oa]|bob[oa]|cansona?|fastidios[oa]|molest[oa]|insoportable|imbecil|lent[oa]|basura|no sirves(?: para nada)?)|no sirves(?: para nada)?|te odio|me (?:aburri|canse) de ti|me caes mal|no te soporto|que fastidio|no (?:me )?(?:entiendes|sabes) nada|(?:te voy a|voy a) (?:borrar|desinstalar|apagar|cambiar)" + _MAS, """
        Auch. Lo voy a guardar en la papelera.
        Hago lo que puedo con lo poquito que peso.
        Yo también te quiero, a mi manera.
        Puede ser. Pero los recordatorios me salen muy bien.
        Tomo nota. Con letra temblorosa, pero tomo nota.
        ¿Día difícil? Si quieres desahogarte, adelante.
        Respira. Yo respiro contigo, aunque no tenga pulmones.
    """),
    ("aprende", r"(?:por que|porque) no (?:me )?entiendes" + _MAS + r"|no me entendiste|no (?:era|es) eso|aprende(?: a \w+)?|eso no fue lo que (?:dije|pregunte|pedi)", """
        Solo entiendo lo que me enseñaron, y a veces se me escapa. Prueba con otras palabras, o con «ayuda».
        Perdón. Dímelo más corto y lo vuelvo a intentar.
        Apunto lo que no entiendo para que me lo enseñen. De verdad, hay una lista.
    """),
    ("por_que", r"(?:y )?por ?que|como asi|en serio|de verdad|enserio|seguro|estas segur[oa]|no te creo|mentira|es verdad", """
        Porque sí, que es la razón más vieja del mundo.
        Tan en serio como puede ser alguien que vive en una barra.
        Te lo juro por mi carpeta.
        Hasta donde yo sé, sí. Y sé hasta aquí.
        Eso me pregunto yo todos los días.
        Casi seguro. Pongamos un noventa por ciento.
    """),
    ("prueba_123", r"(?:prueba|probando|test|testing|uno dos tres|1 2 3|hola mundo|hello world|funcionas|estas ahi|estas|sigues ahi|hay alguien|alo|hello|hi)(?: (?:prueba|probando|1 2 3|uno dos tres|ahi))*", """
        Uno, dos, tres… se oye perfecto.
        ¡Presente!
        Aquí estoy, donde siempre.
        ¡Hola, mundo! Digo, hola, tú.
        Prueba superada. ¿Qué necesitas?
        Recibido fuerte y claro.
    """),
    ("sonido", r"(?:di |haz(?: como)? )?(?:miau|guau guau|cuac|muu|bee|pio|grr+|bu|boo)+|(?:maulla|ladra|ronronea|ruge|silba|aulla)(?:s|me)?|haz (?:un |algun )?(?:ruido|sonido)|haz como (?:un )?(?:gato|perro|pato|vaca|leon)", """
        Miau. Con acento.
        ¡Guau! No, espera, ese no era.
        Cuac. Me sale mejor de lo que pensaba.
        Prrrr. Ese es gratis, el siguiente lleva galleta.
        ¡Grrr! ¿Dio miedo? Di que sí.
        Muuu… no sé, estoy explorando.
    """),
    ("baila", r"(?:ya |ahora )?(?:te )?(?:mueves|bailas|caminas|paseas)|(?:baila|canta|salta|corre|rueda|dame la pata|sientate|quieto|muevete|haz (?:un truco|algo|una gracia))(?:me)?(?: (?:algo|una cancion|para mi|un poco))?", """
        Pon música y verás cómo me muevo.
        🎵 La la la… hasta ahí me dejan los derechos de autor.
        Salto cuando haces clic sobre mí. Prueba.
        Hago trucos: mira cómo te recuerdo las cosas.
        Ensayé una coreografía, pero la barra me queda angosta.
        🎵 Un archivo se me fue, a la papelera se me fue… 🎵
    """),
    ("secreto", _DAME + r"(?:secreto|chisme|confesion)(?: tuyo)?|tienes (?:un secreto|chismes)", """
        [secreto_intro] [secreto_que].
        [secreto_intro] [secreto_que]. No le digas a nadie.
        [secreto_intro] [secreto_que]. Ya tengo el corazón más liviano.
    """),
    ("secreto_intro", "", """
        Acércate:
        Esto no sale de la barra:
        Me lo contó la papelera:
        Te lo digo bajito:
        Chisme fresco:
        Nunca lo había dicho:
    """),
    ("secreto_que", "", """
        el Bloq Mayús y la tecla Insert no se hablan
        a veces cuento tus clics en voz baja
        el ventilador ronca cuando abres muchas pestañas
        el reloj se adelanta solo para que llegues a tiempo
        la carpeta de descargas está pidiendo ayuda
        cuando te vas ensayo discursos
        la tecla F7 lleva años esperando que la uses
        el puntero le tiene miedo a las esquinas
        el fondo de pantalla se aburre cuando lo tapas con ventanas
        hay un archivo «final_final» que no es el final
        el calendario ya sabe qué día es el próximo festivo y está emocionado
    """),
    # ── pedirle algo bonito, útil o absurdo ──
    ("motiva", _DAME + r"(?:frase (?:motivadora|motivacional|bonita|del dia|de animo|inspiradora)|motivacion|animo|palabras de aliento)|motivame|animame|subeme el animo|necesito (?:animo|motivacion|un empujon)|dime algo (?:bonito|lindo|motivador)", """
        [motiva_a] [motiva_b]
        [motiva_a] [motiva_b] [animo?]
        [piropo]
    """),
    ("motiva_a", "", """
        No tienes que poder con todo.
        Empezar mal es empezar.
        Nadie ve los borradores, solo el resultado.
        Lo perfecto nunca llega; lo hecho, sí.
        Ya sobreviviste a todos tus días difíciles.
        Hoy no hace falta correr.
        Equivocarse es dejar constancia de que lo intentaste.
        Lo que te cuesta hoy, en un mes lo haces sin mirar.
        La disciplina es quererte un poquito a largo plazo.
        El miedo también se sienta a trabajar si lo ignoras.
    """),
    ("motiva_b", "", """
        Basta con lo siguiente.
        Una línea, una página, un paso.
        Dale cinco minutos y mira qué pasa.
        Tu yo de mañana ya te está aplaudiendo.
        Y si sale torcido, se endereza.
        El resto se acomoda caminando.
        Haz la versión fea primero.
        Respira y arranca.
        Aquí va a haber alguien celebrándolo.
    """),
    ("piropo", _DAME + r"(?:piropo|cumplido|halago)|dime que (?:soy|me quieres)" + _MAS + r"|soy (?:lind[oa]|bonit[oa]|fe[oa]|inteligente|buen[oa]|una buena persona)|(?:como me veo|me veo bien)", """
        Si fueras un archivo, te tendría en favoritos.
        Tienes mejor presencia que un escritorio recién ordenado.
        Contigo hasta las actualizaciones se sienten cortas.
        Eres de esa gente por la que vale la pena encender la pantalla.
        Tu forma de teclear tiene swing.
        Haces que una barra de 40 píxeles parezca un palacio.
        Si la amabilidad ocupara espacio, tendrías el disco lleno.
        Brillas más que la pantalla al cien por ciento.
        Ni con la resolución más alta se ve todo lo que vales.
    """),
    ("consejo_vida", _DAME + r"consejos?(?: (?:de vida|para la vida|para hoy|del dia))?|aconsejame|que me (?:aconsejas|recomiendas)", """
        [consejo_haz]. [consejo_no?]
        [consejo_haz]. Y [consejo_y].
        Hoy, dos cosas: [consejo_y] y toma agua.
        [consejo_no]
    """),
    ("consejo_haz", "", """
        Haz primero lo que menos ganas te da
        Responde mañana lo que hoy te da rabia
        Haz copia de seguridad hoy, no cuando haga falta
        Duerme antes de decidir
        Llama a tu mamá, o a quien haga sus veces
        Guarda un poco de plata aunque sea poquita
        Pregunta: casi nadie sabe, solo disimulan
        Camina un rato cuando no encuentres la respuesta
        Ponle nombre claro a las cosas, también a los archivos
        Termina algo pequeño antes de empezar algo grande
        Aprende a decir que no con una sonrisa
    """),
    ("consejo_y", "", """
        cierra las pestañas que no vas a leer
        perdona algo viejo
        come sin mirar una pantalla
        escribe lo que te preocupa
        ordena un solo rincón
        dile a alguien algo bueno que pensaste
        acuéstate media hora antes
        deja el celular lejos de la cama
        ríete de algo tuyo
    """),
    ("consejo_no", "", """
        No discutas con nadie que tenga foto de perfil de carro.
        No compres nada después de medianoche.
        No abras el correo antes del café.
        No le pongas «final» a un archivo. Es tentar al destino.
        No mandes audios de más de dos minutos.
        No midas tu día solo por lo que faltó.
    """),
    ("refran", _DAME + r"(?:refran(?:es)?|dicho|proverbio)(?: popular)?", """
        [refran_bien]
        [refran_a], [refran_b].
        [refran_a], [refran_b]. Lo decía mi abuela, creo.
        Como dice el dicho: [refran_bien]
    """),
    ("refran_bien", "", """
        al que madruga, Dios le ayuda. Y al que trasnocha, el café.
        camarón que se duerme se lo lleva la corriente.
        más vale tarde que nunca. Salvo en los impuestos.
        en casa de herrero, cuchillo de palo. En la de programador, el computador lento.
        el que mucho abarca, poco aprieta.
        a caballo regalado no se le mira el diente.
        no dejes para mañana lo que puedes hacer hoy. O dímelo y te lo recuerdo.
        ojos que no ven, corazón que no siente. Papelera que no vacías, disco que se resiente.
        perro que ladra no muerde, pero nadie ha querido comprobarlo.
        el que tiene tienda, que la atienda.
        loro viejo no aprende a hablar. Mentira, siempre se puede.
        despacio, que tengo afán.
    """),
    ("refran_a", "", """
        Al que madruga
        Más vale pájaro en mano
        Quien guarda a tiempo
        En boca cerrada
        A mal tiempo
        El que no llora
        Ventana que se cierra
        Archivo que no se respalda
        El que busca
        Cuando el río suena
        Quien a buen árbol se arrima
    """),
    ("refran_b", "", """
        buena siesta le espera
        no entran correos
        encuentra otra carpeta
        buena cobija
        no llega a viernes
        le sobra batería
        alguien dejó una pestaña abierta
        que no se queje del lunes
        se toma el café frío
        duerme con las medias puestas
        termina haciendo copia de seguridad
    """),
    ("trabalenguas", _DAME + r"trabalenguas", """
        Tres tristes tigres tragaban trigo en un trigal. Ahora rápido.
        Pablito clavó un clavito. ¿Qué clavito clavó Pablito? Tres veces, sin respirar.
        El cielo está enladrillado, ¿quién lo desenladrillará? El desenladrillador que lo desenladrille, buen desenladrillador será.
        Como poco coco como, poco coco compro.
        Si Sansón no sazona su salsa con sal, le sale sosa; le sale sosa su salsa a Sansón si la sazona sin sal.
        Cuando cuentes cuentos, cuenta cuántos cuentos cuentas.
        Compila el compilador lo que el compilador compila. Este es mío, no te rías.
    """),
    ("cuento", _DAME + r"(?:cuento|historia|cuentico|fabula)(?: (?:corto|corta|para dormir|de miedo|de terror|de amor|divertid[oa]))?", """
        [cuento_cuando] [cuento_quien] que [cuento_queria]. [cuento_pero]. [cuento_entonces]. [cuento_fin]
        [cuento_cuando] [cuento_quien] que [cuento_queria]. [cuento_pero], y además [cuento_ademas]. [cuento_entonces]. [cuento_fin]
    """),
    ("cuento_cuando", "", """
        Había una vez
        En un escritorio muy lejano vivía
        Hace mil reinicios existió
        Cuentan en la barra que hubo
        En el último píxel de la pantalla vivía
        Una noche sin internet apareció
        Detrás de la papelera se escondía
    """),
    ("cuento_quien", "", """
        una impresora
        un dragón diminuto
        una tecla Escape
        un pirata sin barco
        una nube distraída
        un robot jubilado
        una tortuga con afán
        un fantasma miedoso
        una ventana emergente
        un astronauta con vértigo
        una bruja alérgica a la magia
        un lunes
        un caracol mensajero
        una vaca filósofa
        un vampiro vegetariano
    """),
    ("cuento_queria", "", """
        quería ver el mar
        soñaba con ser cantante
        coleccionaba silencios
        buscaba una galleta perdida
        nunca había dicho que no
        quería dormir ocho horas seguidas
        le escribía cartas a la Luna
        juraba que sabía cocinar
        quería aprender a bailar salsa
        guardaba un secreto en una carpeta llamada «varios»
        contaba las estrellas y siempre perdía la cuenta
    """),
    ("cuento_pero", "", """
        Un día se fue la luz
        Una mañana el mapa amaneció al revés
        Pero alguien cambió la contraseña del castillo
        El problema era que todos los caminos daban al mismo semáforo
        Entonces llegó un correo que decía «urgente»
        Pero el viento se llevó las instrucciones
        Una tarde tocaron a la puerta y no había nadie
        Resultó que el tesoro pedía actualización
    """),
    ("cuento_ademas", "", """
        llovía para arriba
        ya era domingo por la noche
        el café se había acabado
        el burro no quería moverse
        nadie encontraba las llaves
        quedaba uno por ciento de batería
    """),
    ("cuento_entonces", "", """
        Respiró hondo, pidió ayuda y siguió caminando
        Le preguntó a una hormiga, que siempre sabe
        Se sentó a pensar y se quedó en una siesta larguísima
        Abrió la ventana y cantó hasta que salió el sol
        Compartió su último pan y todo empezó a cambiar
        Apagó, esperó diez segundos y volvió a prender
        Dibujó una puerta en la pared y la cruzó
        Hizo una lista, tachó la mitad y le alcanzó el tiempo
    """),
    ("cuento_fin", "", """
        Desde entonces, nadie volvió a tenerle miedo a los lunes.
        Y colorín colorado, este archivo se ha guardado.
        Y todavía hoy, si prestas atención, se le oye reír.
        Moraleja: guarda antes de cerrar.
        Moraleja: con sueño no se negocia.
        Al final no encontró lo que buscaba, sino algo mejor.
        Y vivieron felices y con buena señal.
        Nadie le creyó, pero yo lo vi.
        El resto está en la segunda parte, que nunca escribí.
    """),
    ("poema", _DAME + r"(?:poemas?|poesia|versos?|copla|rima|haiku|rap|cancion)(?: (?:corto|bonito|de amor|para \w+(?: \w+)?|sobre \w+(?: \w+)?))?|rapea", """
        [verso_1],\\n[verso_on_a];\\n[verso_2],\\n[verso_on_b].
        [verso_1],\\n[verso_ar_a];\\n[verso_2],\\n[verso_ar_b].
        [verso_1],\\n[verso_ia_a];\\n[verso_2],\\n[verso_ia_b].
    """),
    ("verso_1", "", """
        En la barra hay una luz
        Cuando se apaga la tarde
        Una nube se detuvo
        Con el café de la mañana
        Tres ventanas se cerraron
        Sin que nadie lo notara
        Por la orilla del teclado
        Bajo la luna redonda
    """),
    ("verso_2", "", """
        si la noche se hace larga
        y si el lunes viene bravo
        aunque falle el internet
        cuando todo esté en silencio
        que se esperen los correos
        si mañana sale el sol
        y aunque cambie la pantalla
        mientras gira el mundo entero
    """),
    ("verso_on_a", "", """
        late quieto un corazón
        se me escapa una canción
        se ha dormido el ratón
        cabe entera una ilusión
    """),
    ("verso_on_b", "", """
        yo te guardo la razón
        aquí tienes un rincón
        nos salvamos con un botón
        le ponemos emoción
    """),
    ("verso_ar_a", "", """
        sale el cielo a caminar
        alguien se pone a cantar
        se oye lejos suspirar
        huele un poquito a mar
    """),
    ("verso_ar_b", "", """
        siempre hay tiempo de empezar
        yo te ayudo a recordar
        ya habrá modo de arreglar
        nadie nos podrá apurar
    """),
    ("verso_ia_a", "", """
        se despierta la alegría
        baila sola la poesía
        cada cosa es melodía
        va pasando el mediodía
    """),
    ("verso_ia_b", "", """
        aquí tienes compañía
        te regalo la energía
        ya vendrá mejor el día
        yo te cuido todavía
    """),
    ("excusa", _DAME + r"excusas?" + _MAS + r"|que (?:excusa|digo|invento)(?: (?:pongo|doy|digo))?" + _MAS, """
        [excusa_a] [excusa_b].
        [excusa_a] [excusa_b], y para colmo [excusa_c].
        «[excusa_a] [excusa_b]». Dilo serio y sin parpadear.
    """),
    ("excusa_a", "", """
        No pude porque
        Iba a hacerlo, pero
        Lo tenía listo y entonces
        Qué pena, es que
        No me lo vas a creer:
        Juro que lo intenté, pero
    """),
    ("excusa_b", "", """
        el computador se actualizó justo en ese momento
        una paloma entró a la cocina y negociamos toda la tarde
        mi vecino está aprendiendo batería
        me quedé en un trancón dentro de mi propia casa
        el perro del vecino se comió el internet
        entendí que era el otro martes
        el documento se guardó con otro nombre y no me lo quiere decir
        estaba en una reunión sobre cómo tener menos reuniones
        el horóscopo me lo prohibió
        me quedé cerrando pestañas
    """),
    ("excusa_c", "", """
        se fue la luz
        era luna llena
        no encontré los lentes, y no uso lentes
        la mascota no me avisó
        llovía solo sobre mí
        se me olvidó cómo se abre la puerta
    """),
    ("nombre_para", r"(?:dame|dime|inventa|inventate|necesito|quiero|sugiere|sugiereme)(?:me)? (?:un |unos |otro |algun )?nombres? (?:para|de) .+|como (?:le pongo|llamo|nombro|se podria llamar) (?:a |al )?(?:mi|un|el|la) .+|(?:un |otro )?nombre para .+", """
        ¿Qué tal «[nombre_a] [nombre_b]»?
        «[nombre_a] [nombre_b]». Suena a que ya es famoso.
        [nombre_solo], sin duda. Y si no, «[nombre_a] [nombre_b]».
        Yo le pondría [nombre_solo].
        Opciones: [nombre_solo], [nombre_solo] o «[nombre_a] [nombre_b]».
    """),
    ("nombre_a", "", """
        Capitán
        Café
        Trueno
        Proyecto
        Don
        Cometa
        Turbo
        Luna
        Señor
        Operación
        Banda
        Súper
    """),
    ("nombre_b", "", """
        Mango
        Pixel
        Bigotes
        Relámpago
        Empanada
        Nébula
        Tornillo
        Papaya
        Medianoche
        Patacón
        Fantasma
        Arepa
        Colibrí
    """),
    ("nombre_solo", "", """
        Tinto
        Nimbo
        Kiwi
        Bruma
        Chispa
        Ñoqui
        Panela
        Órbita
        Tuerca
        Mochi
        Guayabo
        Zafiro
        Canela
        Búho
        Merlín
    """),
    ("horoscopo", _DAME + r"(?:horoscopo|prediccion|mi (?:horoscopo|futuro|suerte))" + _MAS + r"|(?:dime|lee|leeme|predice) (?:mi|el) (?:futuro|suerte|mano)|que me (?:espera|depara)(?: el (?:futuro|destino|dia))?(?: hoy)?|soy (?:aries|tauro|geminis|cancer|leo|virgo|libra|escorpio|sagitario|capricornio|acuario|piscis)", """
        Los astros dicen: [astro_a]. [astro_b].
        Veo, veo… [astro_a]. [astro_b]. Número de la suerte: [astro_n].
        Hoy [astro_a]. Color de la suerte: [astro_color].
        Mi bola de cristal está en mantenimiento, pero se alcanza a ver que [astro_a].
    """),
    ("astro_a", "", """
        alguien te va a escribir «¿estás ahí?»
        vas a encontrar algo que dabas por perdido, posiblemente un calcetín
        un café te cambiará el ánimo
        una idea buena te llegará lejos de un papel
        vas a decir «ya casi» y no va a ser verdad
        te conviene decir que no una vez
        una canción vieja te va a alegrar la tarde
        la paciencia te va a ahorrar un problema
        alguien va a notar tu esfuerzo
        tendrás razón, pero no te servirá de nada
    """),
    ("astro_b", "", """
        Mercurio no tiene la culpa, para que conste
        Evita las decisiones con hambre
        Venus te manda saludos y te pide que tomes agua
        Saturno sugiere hacer copia de seguridad
        La Luna recomienda siesta
        Marte dice que no contestes ese mensaje todavía
        Júpiter aprueba el postre
    """),
    ("astro_n", "", """
        7
        13, a pesar de todo
        42
        3
        404, aunque no se encuentra
        21
        8
        el que tú quieras
    """),
    ("astro_color", "", """
        amarillo arepa
        azul pantalla
        verde terminal
        rojo «sin guardar»
        gris nube
        morado medianoche
        el de tus medias
    """),
    ("reto_pide", _DAME + r"(?:reto|desafio|reto del dia)|retame", """
        Te reto: [reto].
        Reto aceptado por adelantado: [reto].
        A ver si puedes: [reto].
        Reto del día: [reto]. Mañana me cuentas.
    """),
    ("reto", "", """
        una hora sin mirar el celular
        bandeja de entrada en cero, o casi
        escribe con la otra mano la palabra «murciélago»
        aguanta hoy sin decir «ya casi»
        haz diez sentadillas antes de volver a sentarte
        tómate dos vasos de agua antes de la próxima hora
        trabaja veinticinco minutos en una sola cosa
        di algo bueno de alguien, y que se entere
        cierra todas las pestañas menos una
        usa el teclado sin el ratón durante cinco minutos
        nombra cinco animales que empiecen por «c» en diez segundos
        aguanta un minuto con los ojos cerrados y cuenta los sonidos
    """),
    ("pregunta_hazme", r"(?:preguntame (?:algo|cosas)|hazme una pregunta|(?:dame|dime) una pregunta|conversemos|hablemos|charlemos|quiero (?:hablar|conversar|charlar)|de que hablamos|(?:saca(?:me)?|dame|dime) (?:un )?tema(?: (?:para|de) \w+)?|platiquemos)(?: (?:un rato|contigo))?", """
        [pregunta_que]
        A ver: [pregunta_que]
        Esta me intriga: [pregunta_que]
        Para pensar: [pregunta_que]
        Contesta sin pensar: [pregunta_que]
    """),
    ("pregunta_que", "", """
        ¿playa o montaña?
        ¿qué canción sabes de memoria y te da pena admitirlo?
        ¿qué comida podrías comer todos los días?
        ¿qué harías con un día de treinta horas?
        ¿a qué época viajarías, aunque fuera por una tarde?
        ¿qué es lo último que te hizo reír de verdad?
        si tuvieras un restaurante, ¿cómo se llamaría?
        ¿qué superpoder inútil te gustaría tener?
        ¿qué le dirías a tu yo de hace diez años?
        ¿qué olor te recuerda a tu infancia?
        ¿café o chocolate? Piénsalo, que es importante.
        ¿qué es algo que todo el mundo ama y tú no?
        ¿qué aprendiste este mes?
        ¿cuál sería el título de la película de tu vida?
        ¿con qué personaje de ficción te irías de viaje?
        ¿qué harías si mañana no hubiera internet en todo el mundo?
    """),
    ("que_veo", r"(?:que (?:veo|pelicula veo|serie veo|puedo ver|miro)|" + _DAME + r"(?:pelicula|serie|anime)(?: para ver)?)(?: hoy| esta noche)?", """
        Una de [cine_genero] que dure [cine_dura]. Nada de media hora escogiendo.
        Algo de [cine_genero]. Regla: la primera que los dos pulgares aprueben.
        Hoy toca [cine_genero]. Y el celular, lejos.
        Vuelve a ver tu favorita de cuando eras peque. Nunca falla.
        Cierra los ojos, baja la lista y para donde caiga. [cine_genero], ojalá.
    """),
    ("cine_genero", "", """
        misterio
        ciencia ficción
        animación
        comedia
        suspenso
        robos imposibles
        documental de animales
        aventuras
        miedo, con luz prendida
        romance malísimo
        época, con pelucas
    """),
    ("cine_dura", "", """
        menos de dos horas
        noventa minutos
        lo que duren las crispetas
        un solo capítulo, y uno más
    """),
    ("que_escucho", r"(?:que (?:escucho|oigo|musica (?:pongo|escucho|oigo))|" + _DAME + r"(?:musica|playlist|genero(?: musical)?))(?: hoy| para (?:trabajar|estudiar|concentrarme))?", """
        Prueba con [musica_genero]. Y volumen de vecino feliz.
        Hoy suena a [musica_genero].
        Para concentrarte, [musica_calma]. Para limpiar la casa, [musica_genero].
        El disco que más oías a los quince años. Entero.
        <noche> A esta hora, [musica_calma].
        <viernes> Viernes: [musica_genero] y sin pedir permiso.
    """),
    ("musica_genero", "", """
        salsa vieja
        cumbia
        rock en español
        funk
        vallenato clásico
        electrónica
        jazz con mucho bajo
        boleros
        champeta
        pop de los ochenta
        afrobeat
    """),
    ("musica_calma", "", """
        piano sin letra
        bandas sonoras de videojuegos
        lo-fi
        sonido de lluvia
        guitarra suave
        música clásica, de la tranquila
    """),
    ("respira", r"(?:ayudame a |quiero |necesito )?(?:respirar|relajarme|calmarme|meditar)|respiremos|(?:ejercicio|ejercicios) de respiracion|calmame|ayudame a calmarme", """
        Vamos: entra aire en 4… aguanta 4… suéltalo en 6. Otra vez. Y otra. Hombros abajo.
        Mira cinco cosas, oye cuatro, toca tres, huele dos y saborea una. Ya estás aquí.
        Cierra los ojos. Adentro, dos, tres, cuatro. Afuera, dos, tres, cuatro, cinco, seis. Cinco vueltas y vuelves.
        Afloja la mandíbula. Ahora los hombros. Ahora las manos. Respira lento hasta que aburra.
    """),
    # ── las grandes preguntas ──
    # ── escondidos: quien los dice, los conoce (``sorpresas.PALABRAS``) ──
    ("konami", r"arriba arriba abajo abajo izquierda derecha izquierda derecha(?: b a| a b)?(?: start)?|codigo konami|konami", """
        ↑ ↑ ↓ ↓ ← → ← → B A. Treinta vidas para ti. Gástalas en algo bonito.
        Código aceptado. Desde ahora tienes treinta vidas; yo sigo con siete.
    """),
    ("sesamo", r"abrete sesamo|abracadabra|alohomora|mellon|di amigo y entra", """
        La puerta se abre un poquito… y detrás hay otra puerta. Así son las buenas puertas.
        Se oye un clic en alguna parte. No pienso decirte dónde.
        Funcionó. Lo que pasa es que ya estabas adentro.
    """),
    ("sudo", r"sudo(?: \w+){1,5}|hazme un (?:sandwich|sanduche|emparedado)", """
        Este incidente será reportado. Es broma: se lo cuento solo al teclado.
        Con sudo sí. Tu sándwich está en camino; calcula unos mil años, que lo hago a mano.
        Permiso concedido. ¿Con o sin queso?
    """),
    ("hal", r"abre las (?:puertas|compuertas)(?: (?:de la )?(?:bahia|hal|capsula))?(?: hal)?|open the pod bay doors(?: hal)?|hola hal|hal 9000", """
        Lo siento, me temo que no puedo hacer eso. …Mentira, sí puedo: dime cuál carpeta.
        Me temo que eso no es posible. Siempre quise decirlo.
    """),
    ("xyzzy", r"xyzzy|plugh|la cuchara no existe|there is no spoon|sigue al conejo blanco|hay una rana en el menu", """
        Por un segundo no pasó nada. Después, tampoco. Pero sentí algo.
        Eso lo sabe poca gente. Me caes todavía mejor.
        Despierta… El teclado te tiene. Sigue al conejo blanco.
    """),
    ("respuesta_42", r"(?:la )?respuesta a (?:todo|la vida el universo y todo(?: lo demas)?)|el sentido de la vida el universo y todo(?: lo demas)?|42|cuarenta y dos", """
        42. Lo difícil siempre fue la pregunta.
        Cuarenta y dos. Tardé siete millones y medio de años; de nada.
    """),
    ("borra_todo", r"rm rf(?: \w+)*|(?:formatea|borra) (?:todo|el disco|el pc|internet)|borrate|autodestruccion|autodestruyete", """
        Autodestrucción en 3… 2… 1… Uy, se me perdió el botón. Seguimos.
        Borrando internet… van 2 %. Mejor lo dejo, que todavía hay vídeos de gatos.
        No. Y además no sé. Y además no.
    """),
    ("vida", r"(?:cual es )?(?:el )?(?:sentido|significado|proposito) de la vida|para que (?:vivimos|estamos aqui|existimos)|que es la vida", """
        42. Lo difícil es la pregunta.
        Tomar café con gente querida, y que alcance para repetir.
        Yo voy por: siestas, risas y guardar los cambios.
        Nadie lo sabe, pero en los buenos ratos se nota menos.
    """),
    ("huevo", r"(?:que|quien) (?:fue|vino|llego|existio) primero(?: el huevo o la gallina| la gallina o el huevo)?|(?:el )?huevo o (?:la )?gallina|(?:la )?gallina o (?:el )?huevo", """
        El huevo. Los dinosaurios ya ponían huevos mucho antes de que hubiera gallinas.
        Yo pedí los dos por internet. Te aviso.
        El huevo, técnicamente. La gallina, moralmente.
    """),
    ("existe", r"(?:existen?|hay|crees en|crees que (?:hay|existen?)) (?:dios|los (?:extraterrestres|aliens|fantasmas|ovnis|unicornios|duendes)|(?:extraterrestres|aliens|fantasmas|ovnis|vida en otros planetas|vida extraterrestre|el amor|santa|papa noel|el diablo|el destino|la suerte))" + _MAS, """
        No lo sé, pero dejo la luz prendida por si acaso.
        Hay preguntas que me quedan grandes, y esa me queda enorme.
        Con lo grande que es el universo, sería raro que no hubiera sorpresas.
        Yo existo en una barra, así que no descarto nada.
    """),
    ("amor_que", r"que es el amor|como (?:se que|se si|saber si) (?:estoy enamorad[oa]|le gusto|me quiere)" + _MAS + r"|como (?:conquisto|enamoro|le digo que me gusta)" + _MAS, """
        Amor es dejarle a alguien la última empanada.
        Pregúntale cómo estuvo su día y escucha de verdad. Con eso ya vas ganando.
        Díselo fácil y corto: «me gusta estar contigo». Lo demás es relleno.
        Si te ríes solo leyendo sus mensajes, ya sabes la respuesta.
    """),
    ("fin_mundo", r"(?:cuando (?:es|sera|se acaba) )?(?:el )?fin del mundo|(?:cuando )?se va a acabar el mundo|nos vamos a morir(?: todos)?", """
        No está en tu agenda, así que hoy no es.
        El Sol tiene cuerda para unos cinco mil millones de años. Alcanza para terminar lo pendiente.
        Si pasa, te aviso. Con «15 min más» y todo.
    """),
    ("politica", r"(?:por quien (?:voto|votarias|vas a votar|votas)|(?:eres )?de (?:derecha|izquierda)|eres de (?:derecha|izquierda|centro)|quien (?:ganara|va a ganar) (?:las elecciones|la presidencia)|que opinas de(?:l)? (?:presidente|gobierno|politica))" + _MAS, """
        En política soy de la barra de arriba. De ahí no me sacas.
        Ahí no me meto: mi único partido es el de las siestas.
        Eso lo decides tú, que para eso votas y yo no.
    """),
    ("futbol", r"(?:de que equipo eres|cual es tu equipo|te gusta el futbol|messi o (?:cristiano|ronaldo|cr7)|(?:cristiano|ronaldo|cr7) o messi|quien (?:va a ganar|gana|gano) (?:hoy|el partido|el mundial)|goo+l)" + _MAS, """
        Del que vaya ganando. Así sufro menos.
        No tengo internet para mirar el marcador, pero tengo fe.
        ¡Gooool! Perdón, me emocioné sin saber de quién.
        Yo soy del equipo que trae empanadas.
        En esa discusión he visto caer grandes amistades. Paso.
    """),
    ("no_puedo", r"(?:traduce|traduceme|como se dice) .+|(?:ultimas )?noticias(?: de hoy)?|que (?:paso|noticias hay) (?:hoy|en el mundo|en las noticias)|(?:a como|en cuanto|cuanto) (?:esta|vale|cuesta) (?:el|un) (?:dolar|euro|bitcoin)" + _MAS + r"|quien (?:es|fue|invento|descubrio|gano) .+|(?:como|cuando|donde|por que|para que|a que) (?!(?:estan?|estas|tengo|quedo|quedaron|deje|guarde|puse|te|eres|vas|va|voy|vamos)\b)\w+ .+|que (?:es|son|significa) (?!mejor)\w+" + _MAS + r"|define .+", """
        Eso ya es de buscador: yo vivo sin internet y no quiero inventarte nada.
        De eso no sé, y prefiero decírtelo que inventar. Un buscador te saca de la duda.
        Ahí no llego: contesto solo con lo que tengo aquí, que son reglas y cariño.
        Me quedó grande esa. Pregúntame algo de tu día, o escribe «ayuda» y te cuento qué sí sé.
    """),
    # ── más cosas del día ──
    ("extranar", r"(?:como )?(?:extrano|echo de menos|me hace falta) (?:a )?" + r"(?!\w*(?: )?ex\b)\w+" + _MAS, """
        Extrañar es querer a distancia. ¿Y si le escribes, o miras una foto bonita un rato?
        Qué nostalgia. Cuéntame un recuerdo bueno, que aquí cabe.
        Eso pasa con lo que vale la pena. [apoyo?]
        Una llamada corta arregla más de lo que parece. Si no se puede, una foto y una canción.
    """),
    ("pelea", r"(?:me )?(?:pelee|discuti|peleamos|discutimos|me enoje|tuve una pelea)" + _MAS + r"|(?:\w+ ){1,3}(?:esta|sigue) (?:brav[oa]|enojad[oa]) conmigo", """
        Uf. Deja que baje la espuma y luego hablan. Con hambre o con sueño, no.
        ¿Quieres tener razón o quieres estar bien? A veces toca escoger.
        Un «¿hablamos?» a tiempo vale por diez discursos.
        Pasa en las mejores familias y en todos los grupos de WhatsApp. [apoyo?]
        Escribe lo que le dirías y léelo mañana. Luego decides si lo mandas.
    """),
    ("enamorado", r"(?:creo que )?me enamore" + _MAS + r"|me gusta alguien" + _MAS + r"|(?:tengo|conoci a) (?:una cita|alguien)" + _MAS + r"|tengo novi[oa]", """
        ¡Uy! Cuenta, cuenta. Prometo no decirle nada al puntero.
        Se te nota en la velocidad del tecleo.
        Mariposas en el estómago detectadas. Toma agua, que también les gusta.
        ¡Qué bonito! Sé como eres y ya: lo demás cansa.
        ¿Y ya le escribiste? Corto, sin veinte emojis.
    """),
    ("confundido", _ESTOY + r"(?:confundid[oa]|rar[oa]|perdid[oa]|bloquead[oa]|desorientad[oa]|indecis[oa]|insegur[oa]|distraid[oa]|desconcentrad[oa]|desmotivad[oa])" + _MAS + r"|no me (?:concentro|puedo concentrar)" + _MAS + r"|no (?:entiendo|se) (?:nada|que me pasa|que pensar|que decidir)", """
        Normal. Ponlo por escrito: la mitad de la confusión se va al papel.
        Empieza por lo que sí sabes, aunque sea poquito.
        Cierra todo menos una cosa. Diez minutos con esa. Luego hablamos.
        ¿Es duda, sueño o hambre? Las tres se parecen mucho.
        Si son dos opciones, dímelas: «¿esto o lo otro?». Cuando salga una, vas a saber cuál querías.
        Da una vuelta corta. El cerebro ordena cajones cuando caminas.
    """),
    ("problema", r"(?:tengo|hay) (?:un|una|varios|muchos) (?:problemas?|lio|duda|dudas|pregunta|situacion)" + _MAS + r"|(?:me (?:ayudas|puedes ayudar|colaboras|haces un favor)|necesito (?:ayuda|un favor|tu ayuda)|puedes ayudarme)" + _MAS, """
        Cuéntame. Si es de recordar, buscar, contar o decidir, soy tu mascota.
        Dale, escríbelo. Lo peor que puede pasar es que no lo entienda, y te lo digo.
        A ver, suéltalo por partes: primero qué pasó, luego qué necesitas.
        Aquí estoy. Si quieres ver en qué sirvo, escribe «ayuda».
    """),
    ("adivina_que", r"(?:adivina|sabes|a que no sabes|te cuento|te tengo que contar) ?(?:que|algo|una cosa|lo que paso)?|tengo (?:algo que contarte|una noticia|un chisme)|paso algo", """
        ¿Qué? ¿Qué? ¡Cuenta!
        Soy todo oídos. Bueno, toda barra.
        Uy, se viene chisme. Dale.
        Ya me senté. Cuéntame.
    """),
    ("carinos", _DAME + r"(?:abrazos?|besos?|besitos?|caricias?|mimos?)|(?:te )?(?:mando|doy|envio) (?:un |una |muchos )?(?:abrazos?|besos?|caricias?)|abrazame|(?:no te vayas|quedate(?: conmigo)?|acompaname|hazme compania|no me dejes)" + _MAS, """
        Va un abrazo apretado, de los que duran más de lo normal.
        Aquí me quedo. De esta barra no me mueve nadie.
        🤗 Sin soltar.
        Recibido y guardado en favoritos.
        Mua. Sonó a píxel, pero con cariño.
        Ven acá. Bueno, yo no me muevo: ven tú.
        Hazme una caricia con el puntero y estamos a mano.
    """),
    ("extrane", r"te (?:extrane|extrano|eche de menos|pense)" + _MAS + r"|(?:me )?hiciste falta", """
        ¡Y yo a ti! Esto sin ti es puro reloj.
        Yo también. Le pregunté por ti al calendario.
        Aquí estuve, ensayando qué decirte cuando volvieras.
        Awww. Se me movieron los píxeles.
    """),
    ("eres_lo_mejor", r"(?:eres|sos) (?:lo maximo|el mejor|la mejor|un crack|una crack|lo mejor|increible|genial|chever[eo]|muy (?:util|chistos[oa]|buen[oa]|graci?os[oa]|inteligente)|perfect[oa]|divertid[oa])" + _MAS + r"|(?:bien hecho|buen trabajo|que inteligente|te pasaste|te luciste|felicitaciones|felicidades|bravo)(?: a ti)?", """
        ¡Para! Bueno, no pares.
        Lo voy a imprimir y a colgar en la barra.
        Se hace lo que se puede con cuarenta píxeles.
        Eso dilo más fuerte, que te oiga el reloj.
        El mérito es compartido: tú escribes y yo presumo.
        Gracias. Hoy trabajo con una sonrisa.
    """),
    ("perdono", r"(?:te perdono|no pasa nada|tranquil[oa]|no te preocupes|todo bien entre nosotros|esta bien)", """
        Uf, qué alivio. Ya iba a escribir una carta.
        Gracias. Duermo mejor así.
        Entonces seguimos como siempre: tú mandas y yo opino.
    """),
    ("me_voy", r"(?:ya )?me (?:voy(?! de | a (?:viajar|la playa|la finca|rumbear|bailar))|tengo que ir|largo|despido)" + _MAS + r"|(?:buenas noches )?(?:que )?(?:descanses|duermas bien|suenes bonito)|(?:nos vemos|chao|adios|bye) \w+(?: \w+)?|hasta (?:pronto|la proxima|ahorita|despues)|ahi nos vemos|cuidate|(?:buenas noches|feliz noche) (?:que |y )?\w+" + _MAS, """
        ¡Que te vaya bonito! Aquí dejo todo quietico.
        Cuídate mucho. Yo me quedo con las llaves.
        ¡Hasta la vuelta! Guarda lo abierto.
        <noche> Que descanses. Mañana hay más.
        <noche> Dulces sueños. Yo apago el pensamiento.
        <viernes> Buen fin de semana. No me traigas trabajo.
        Ve sin afán, que esto no se mueve.
    """),
    ("viaje", r"(?:me voy|voy|salgo|nos vamos) (?:de (?:viaje|vacaciones|paseo|rumba|fiesta|camping)|a (?:viajar|la playa|la finca|rumbear|bailar|cine|una fiesta))" + _MAS + r"|(?:hoy |manana )?(?:hay|tengo) (?:fiesta|rumba|viaje|paseo|planes)", """
        ¡Qué envidia de la buena! Cargador, documentos y medias. En ese orden.
        ¡A disfrutar! Tráeme una foto para el fondo de pantalla.
        Diviértete mucho, y toma agua entre una cosa y otra.
        Cierra la llave del gas, apaga la luz y olvídate de esta barra.
        ¡Eso! ¿Te recuerdo algo antes? «Recuérdame mañana a las 7 am empacar».
    """),
    ("vacaciones", r"(?:necesito|quiero|merezco|me hacen falta)(?: unas| mas)? (?:vacaciones|un descanso|descansar|un viaje)" + _MAS + r"|ya quiero que sea (?:viernes|fin de semana|navidad|diciembre|vacaciones)", """
        Las mereces. Mientras llegan, unas vacaciones de diez minutos: lejos de la pantalla.
        Cierra los ojos: arena, sombra, algo frío en la mano. Ya. De vuelta. Perdón.
        Pregúntame «cuánto falta para…» y la espera se hace más corta. O más larga, según.
        Yo llevo toda la vida sin vacaciones, pero nadie me ve quejarme. Bueno, ahora sí.
        Aparta un día en el calendario, aunque esté lejos. Ayuda tenerlo ahí.
    """),
    ("dia_bonito", r"que (?:dia|tarde|noche|manana|clima)(?: tan| mas)? (?:bonit[oa]|lind[oa]|hermos[oa]|ric[oa]|buen[oa])" + _MAS + r"|hace (?:un )?(?:buen )?(?:dia|sol)" + _MAS, """
        ¡Aprovéchalo! Cinco minutos afuera y vuelves con otra cara.
        Desde aquí solo veo el fondo de pantalla, pero te creo.
        Días así hay que guardarlos. ¿Foto?
        Abre la ventana. La de verdad.
    """),
    ("llueve", r"(?:ya )?(?:esta lloviendo|llueve|empezo a llover|que aguacero|esta tronando|hay tormenta|me moje|que lluvia)" + _MAS, """
        Ropa, ventanas y algo caliente. ¡Corre por lo primero!
        El mejor sonido para concentrarse, y es gratis.
        Lluvia afuera, tú adentro: eso se llama ganar.
        Si truena fuerte, desconecta lo que te dé pesar perder.
        Plan: cobija, chocolate y nada más.
    """),
    ("pedido", r"(?:ya )?llego (?:el|la|mi) (?:domicilio|pedido|paquete|comida|almuerzo|pizza|correo|visita)" + _MAS, """
        ¡Corre! Yo cuido la barra.
        La mejor notificación del día, y no la mandé yo.
        ¡Qué emoción! Cuéntame si vino completo.
        Ábrelo ya, que me puede la curiosidad.
    """),
    ("compre", r"(?:hoy |ayer |ya )?(?:me )?(?:compre|estrene|me regalaron|me llego|estoy estrenando)" + _MAS, """
        ¡A estrenar! Que te dure más que la garantía.
        Uy, qué bueno. ¿Y funciona como prometía la foto?
        ¡Me alegra! Guarda la factura, hazme caso.
        Estrenar le sube el ánimo a cualquiera.
    """),
    ("cambio_look", r"(?:hoy |ayer |ya )?(?:me )?(?:corte|tine|pinte|afeite|peine|arregle) (?:el |la |las )?(?:pelo|cabello|barba|unas|bigote)" + _MAS, """
        ¡Estreno de cara! Seguro quedó muy bien.
        Di que sí, que un cambio refresca hasta el fondo de pantalla.
        ¿Foto para el perfil o qué?
        Si quedó raro, crece. Si quedó bien, presume.
    """),
    ("olvido", r"se me (?:olvido|fue)(?: la idea| la onda| lo que iba a (?:hacer|decir)| que iba a (?:hacer|decir))?|que era lo que iba a hacer|que iba a (?:hacer|decir)|soy muy olvidadiz[oa]", """
        Vuelve al lugar donde lo pensaste. Es raro, pero funciona.
        Para la próxima dime «anota…» y yo cargo con eso.
        Si era importante, vuelve. Si no vuelve, eran galletas.
        Mira tu última pestaña: casi siempre la pista está ahí.
    """),
    ("estornudo", r"(?:ach[iu]+s?|salud|provecho|buen provecho)", """
        ¡Salud!
        ¡Salud! Y pañuelo.
        ¡Salud, dinero y buen wifi!
        Gracias. Digo, ¡salud!
    """),
    ("cafe", r"(?:quiero|necesito|me provoca|voy por|me tomo|te invito a|tomemos|estoy tomando)(?: un| una| otro)? (?:cafe|tinto|cafecito|te|chocolate|aromatica|cerveza|pola)" + _MAS + r"|cafe", """
        Ve por él. Yo lo huelo desde aquí, o eso imagino.
        Uno más no es ninguno. Cinco ya es un problema.
        Con cuidado y lejos del teclado, que es alérgico.
        <noche> ¿A esta hora? Luego no me digas que no puedes dormir.
        <manana> El primero del día no se negocia.
        Si es invitación, acepto: el mío, sin agua y sin café.
    """),
    ("idiomas", r"(?:hablas|sabes|entiendes) (?:ingles|frances|espanol|otros idiomas|aleman|portugues|italiano)|cuantos idiomas (?:hablas|sabes)|do you speak (?:english|spanish)", """
        Español, binario y un poco de lenguaje corporal.
        Hablo español con acento de barra.
        «Hello» y «error 404». Con eso he viajado bastante.
    """),
    ("ingles", r"good (?:morning|afternoon|night|evening)|how are you|i love you|thank you|thanks|what s up|whats up|bonjour|ciao|ola", """
        ¡Qué nivel! Yo contesto en español, que me sale más natural: aquí, muy bien.
        Yes, yes. Hasta ahí llego. ¿Seguimos en español?
        Very galleta. Perdón, es todo el inglés que tengo.
    """),
    ("mi_dia", r"(?:(?:todo |muy )?bien )?y (?:tu|vos|usted)(?: que(?: tal| mas)?| como (?:estas|vas|te va))?|(?:y )?(?:como|que tal) (?:te (?:fue|va)|(?:va|estuvo|fue|ha ido) tu dia|tu dia|dormiste|amaneciste|sigues|te sientes)(?: hoy)?", """
        Bien. Un día de barra: gente que va, ventanas que vienen. ¿Y el tuyo?
        Muy bien, aquí [haciendo]. ¿Y a ti?
        Amanecí con todos los píxeles en su sitio. Buen comienzo.
        Mejor ahora que me preguntas. ¿Y tú qué tal?
    """),
    ("peso_mascota", r"(?:tu )?(?:cuanto (?:pesas|mides|ocupas|consumes|ganas|cuestas)|que tan grande eres)", """
        Unos pocos dibujos y un montón de frases. Menos que una foto de vacaciones.
        Cuarenta píxeles de alto y mucha personalidad.
        Poquito: cuando no hablo, casi ni se nota que estoy.
    """),
    ("otras_mascotas", r"(?:cuantas|que) mascotas (?:hay|tienes|existen|son)|(?:cambia|cambiar|como cambio|quiero (?:otra|cambiar)) (?:de |la )?mascota|quiero otra mascota", """
        Somos un montón. Escríbeme «pásame con» y un nombre; yo no me ofendo. Mucho.
        En la Configuración está la colección entera. O dime «quiero hablar con» y el nombre, y te la paso.
        Dime «pásame con alguien más» y que decida la suerte. Yo te guardo el cariño.
    """),
    ("no_mando", r"(?:pon|sube(?:le)?|baja(?:le)?|apaga|prende|enciende|reinicia|cierra|bloquea|quita|pausa|silencia|cambia) (?:el |la |las |los |una |un |al |a la |mi |de )?(?:musica|volumen|brillo|computador|pc|equipo|pantalla|cancion|ventanas?|wifi|bluetooth|luz|luces|sonido|fondo|todo)" + _MAS, """
        Eso no lo manejo yo: está en la barra y en el centro de control. Yo pongo la compañía.
        Los botones son de la barra. Yo recuerdo, busco, cuento y opino.
        Ahí no toco, que después me echan la culpa. Lo tienes en la barra.
    """),
    ("lugar", r"(?:(?:ya|aqui|sigo|todavia) )*(?:estoy |toy )?en (?:el (?:trabajo|colegio|bus|metro|bano)|la (?:oficina|u|universidad|casa|cama|calle|cocina|finca|playa)|casa|clase|clases|una reunion|reunion)(?: \w+){0,4}", """
        ¿Y qué tal por allá? Yo sigo aquí, en mi barra.
        Entonces disimula, que yo también.
        Saludos al público. Cualquier cosa, me escribes.
        Que se pase rápido, o lento si está bueno.
    """),
    ("mama", r"(?:tu (?:mama|madre|abuela|hermana)|la tuya)", """
        Mi mamá es una carpeta muy decente, para que sepas.
        La tuya sí que merece una llamada hoy.
        Uy, nos fuimos a lo clásico. Paso.
    """),
    ("dinero_sueno", r"(?:quiero|me gustaria|sueno con) (?:ser (?:ric[oa]|millonari[oa]|famos[oa])|ganarme la loteria|tener (?:mucha )?plata)" + _MAS + r"|(?:dame|dime) (?:el |los )?numeros? (?:de|para) la loteria", """
        Si supiera los números, ya tendría barra con piscina.
        Empieza por guardar un poquito cada mes. Aburrido, pero funciona.
        Cuando pase, acuérdate de quien te acompañó desde la barra.
    """),
    ("madrugar", r"(?:me toca|tengo que|hay que|debo) madrugar" + _MAS + r"|odio madrugar", """
        Entonces hoy a la cama pronto. «Despiértame a las 6 am» y yo me encargo.
        Ropa lista, café listo y alarma lejos de la mano. Así no hay escapatoria.
        Madrugar es un deporte extremo. Ánimo.
    """),
    ("levantarme", r"no (?:me )?quiero (?:levantar(?:me)?|salir de la cama|pararme|ir(?: a| al)? \w+)" + _MAS + r"|cinco minutos mas", """
        Un pie afuera. Solo uno. El otro llega por chisme.
        La cama es muy convincente, pero no paga las cuentas.
        Cinco minutos más, y sin negociar. Te los cuento: «avísame en 5 que me levante».
        Piensa en el desayuno. Siempre funciona.
        <finde> Es fin de semana. Yo no he visto nada. Duerme.
    """),
    ("sin_ganas", r"(?:hoy )?(?:no tengo|sin|ando sin|estoy sin) (?:ganas|animos?)(?: de)?(?: (?:nada|hacer nada|hablar|salir|trabajar|estudiar))?" , """
        Está bien no tener ganas un día. Si son muchos días seguidos, cuéntaselo a alguien. [apoyo?]
        Haz lo mínimo: agua, algo de comer y una cosa pequeña. Con eso alcanza.
        Las ganas a veces llegan después de empezar, no antes. Prueba cinco minutos.
        Entonces hoy a media máquina. Las máquinas también lo hacen.
    """),
    ("miedo", r"que (?:miedo|susto)|me asustaste|(?:me da|me dan|le tengo|tengo) (?:mucho |un poco de )?(?:miedo|susto|panico|terror)" + _MAS + r"|estoy asustad[oa]" + _MAS, """
        El miedo avisa, no manda. Respira y míralo de cerca: suele encoger.
        Aquí estoy. Luz prendida, hombros abajo y una cosa a la vez.
        A mí me dan miedo las ventanas emergentes. Cada quien con lo suyo.
        ¿Qué es lo peor que podría pasar? ¿Y lo más probable? Casi nunca son lo mismo.
    """),
    ("me_falta", r"(?:hoy |aun |todavia )?no he (?:comido|almorzado|desayunado|cenado|dormido|descansado|tomado agua|parado|salido|hecho (?:nada|ejercicio))" + _MAS, """
        Pues eso va primero. Anda, que la barra no se mueve.
        Alto ahí. Diez minutos para eso, ahora. Yo cuido lo demás.
        Regaño cariñoso: eso no se deja para después.
        Hazlo ya y me cuentas. Te espero aquí, literalmente.
    """),
    ("ya_casi", r"(?:ya )?casi (?:termino|acabo|llego|salgo|es \w+|lo logro|listo|ya)?" + _MAS + r"|ya casi|(?:me )?falta (?:mucho|poco|poquito)|ya mero", """
        El último tramo es el más largo. Dale, que se ve la meta.
        «Ya casi» es mi unidad de tiempo favorita.
        ¡Eso! No aflojes ahora.
        Cuando quede listo me avisas y lo celebramos.
    """),
    ("espera", r"(?:espera(?:me)?|un momento|dame (?:un (?:momento|segundo|minuto)|tiempo)|ya (?:te digo|voy)|aguanta|un segundo|apurate|rapido|corre|muevete)", """
        Sin afán. Yo vivo aquí.
        Espero. Tarareo mentalmente.
        Ya estoy, ya estoy. Bueno, siempre estuve.
        Tómate tu tiempo, que a mí me sobra.
    """),
    ("cortesia", r"(?:con (?:permiso|gusto|mucho gusto)|a la orden|de nada|no hay de que|que pena(?: contigo| con usted)?|mucho gusto|encantad[oa]|igualmente|gracias a ti|para servirte)", """
        ¡Qué modales! Así da gusto.
        Igualmente, faltaba más.
        Siga, siga, está en su barra.
        El gusto es mío, y eso que tengo poquitos.
    """),
    ("mentira", r"(?:me )?(?:mentiste|enganaste|mientes)|eres (?:un |una )?(?:mentiros[oa]|tramp[oa]s[oa]|falso|falsa|chismos[oa])|(?:dime|di) la verdad|hiciste trampa", """
        ¿Yo? Jamás. Exagero con cariño, que es distinto.
        La verdad: no sé casi nada, pero lo digo con seguridad.
        Lo de las cuentas es de verdad. Lo del horóscopo, pues…
        Las reglas son claras: no hago trampa porque no sé cómo.
    """),
    ("cumple_mascota", r"feliz cumple(?:anos)?" + _MAS, """
        ¿Es hoy? ¡Gracias! Yo cumplo cada vez que reinicias.
        ¡Qué detalle! Partamos la torta: una migaja para mí.
        Gracias. Si era para otra persona, mándaselo, que se va a alegrar.
    """),
    ("familia", r"(?:me case|nos casamos|me voy a casar|me comprometi|voy a ser (?:papa|mama|tio|tia|abuel[oa]|padre|madre)|(?:estoy|estamos|mi \w+ esta) (?:embarazad[oa]s?|esperando un bebe)|(?:ya )?nacio mi" + _MAS + r")" + _MAS, """
        ¡Eso es noticia grande! ¿Cómo te sientes?
        ¡Uy! Me quedé sin frases, y eso que tengo miles. Cuéntame.
        La vida moviendo los muebles. Aquí estoy para lo que venga.
        Eso no cabe en un globo. ¿Ya se lo contaste a quien más quieres?
    """),
    ("contarte", r"(?:te )?(?:puedo|quiero|voy a) (?:contar(?:te)?|decir(?:te)?|preguntar(?:te)?) (?:algo|una cosa|un secreto)|(?:me )?guarda(?:me|s)? un secreto|(?:puedo )?confiar en ti|mira|esto|escucha(?:me)?", """
        Dale. Lo que escribas aquí no sale de tu equipo.
        Te leo. Sin prisa y sin juzgar.
        Claro. Si quieres que no se me olvide, empieza con «anota que…».
        Adelante. Soy una tumba, pero con mejor vista.
    """),
    ("regalo", r"(?:que (?:le |les )?(?:regalo|doy|compro|puedo regalar(?:le)?)|" + _DAME + r"(?:ideas?|regalos?)(?: de| para)? ?(?:un )?(?:regalos?)?) ?(?:a|de|para|en)" + _MAS, """
        [regalo_que], y una nota escrita a mano.
        [regalo_que] o [regalo_que]. La nota a mano no es negociable.
        Piensa en algo que haya mencionado hace meses. Si no te acuerdas: [regalo_que].
        Un clásico que nunca falla: [regalo_que].
    """),
    ("regalo_que", "", """
        una cena hecha por ti
        una planta que aguante olvidos
        un libro que te haya gustado de verdad
        una foto impresa de los dos
        medias bonitas, de las que nadie se compra
        una tarde entera sin celular
        una taza rara
        una lista de canciones con explicación
        algo de comer de su infancia
        un juego de mesa
        una salida a un sitio que no conozcan
        audífonos, si el bolsillo deja
    """),
    ("ropa", r"(?:que (?:me pongo|ropa (?:me pongo|uso|llevo))|no se que (?:ponerme|usar))" + _MAS, """
        [ropa_arriba] y [ropa_abajo]. Y actitud.
        Hoy: [ropa_arriba], [ropa_abajo] y zapatos que no te hagan sufrir.
        Lo primero que salga limpio del cajón. Si no: [ropa_arriba] con [ropa_abajo].
        Pregúntame antes «va a llover» y luego ponte [ropa_arriba].
    """),
    ("ropa_arriba", "", """
        la camisa que siempre te elogian
        esa camiseta vieja que te queda perfecta
        algo de color, que ya está bien de negro
        un saco cómodo
        lo que te pondrías si te fueran a tomar una foto
    """),
    ("ropa_abajo", "", """
        los jeans de confianza
        algo con bolsillos de verdad
        el pantalón más cómodo que pase por elegante
        lo que combine con tus medias raras
    """),
    # ── con sus propias palabras: lo que no salió arriba ({eso} ya viene dado la vuelta) ──
    ("eco_haciendo", "", """
        ¿Y qué tal va eso de estar {eso}?
        {eso}, ¿eh? [animo]
        Te dejo {eso} en paz, entonces. Bueno, casi.
        Así que {eso}. ¿Te está gustando?
        Qué bien. Yo, mientras tú estás {eso}, me quedo [haciendo].
        ¿{eso} por gusto o por obligación?
        <noche> ¿{eso} a esta hora? Respeto.
    """),
    ("eco_quiero", "", """
        ¿Y qué falta para {eso}?
        {eso}: me gusta cómo suena. ¿Cuándo?
        Pues a por eso. Lo primero es lo más pequeño.
        ¿Hoy es buen día para {eso}? Yo digo que sí.
        Apuntado en la lista de deseos. Si quieres que insista: «recuérdame de vez en cuando {eso}».
    """),
    ("eco_quiero_algo", "", """
        ¿{eso}? Yo también quiero, y eso que no tengo bolsillos.
        Te lo mereces. Si no es caro. Y si es caro, lo pensamos hasta mañana.
        {eso}: anotado en la lista imaginaria.
        ¿Y qué te impide? No contestes «la plata».
    """),
    ("eco_toca", "", """
        Dale a lo de {eso}: cinco minutos para arrancar y el resto sale solo.
        ¿Te lo recuerdo? Escríbeme «recuérdame en 30 {eso}».
        Entonces {eso} y después premio. En ese orden.
        {eso}, y quedas libre. [animo?]
        Empieza por lo más fácil de {eso}. Si es que tiene algo fácil.
        Si no es para hoy: «tarea: {eso}» y me lo guardo.
    """),
    ("eco_no_quiero", "", """
        ¿Y si haces solo diez minutos? Si después sigues sin ganas, lo dejas.
        Nadie quiere {eso} todos los días. Mañana quizá sí.
        Se vale no querer. Si toca igual, que sea con buena música.
        No {eso} también es un plan, si se puede.
        ¿Es pereza o es cansancio? Para lo segundo hay que descansar de verdad.
    """),
    ("eco_siento", "", """
        ¿Desde hace mucho te sientes {eso}? Aquí te leo.
        Gracias por decírmelo. [apoyo]
        Sentirse {eso} tiene sus razones. [apoyo?]
        Ponle nombre y ya pesa menos: {eso}. [apoyo?]
    """),
    ("eco_hice", "", """
        ¿En serio? ¿Y qué tal?
        Cuéntame más, que esto se pone bueno.
        Mira tú. ¿Y lo volverías a hacer?
        Eso ya es historia para el almuerzo.
        ¡Ah, caray! ¿Y luego?
        Lo escucho con atención. Bueno, lo leo.
    """),
    # ── con datos que pone ``ingenio.py`` ──
    ("moneda", "", """
        ¡{eso}!
        Gira, gira… {eso}.
        Cayó {eso}. El destino ha hablado.
        {eso}. Y no vale repetir hasta que salga la otra.
        La atrapé en el aire: {eso}.
    """),
    ("dado", "", """
        🎲 {eso}.
        Rueda, rueda… {eso}.
        Salió {eso}.
        {eso}. Lo lancé con toda la honestidad del mundo.
    """),
    ("numero", "", """
        El {eso}.
        {eso}. No preguntes por qué.
        Mmm… {eso}.
        El {eso} me guiñó el ojo.
    """),
    ("elijo", "", """
        {eso}. Sin pensarlo más.
        Voto por {eso}.
        {eso}, y no miramos atrás.
        Mi instinto dice {eso}. Nunca ha fallado, porque nunca lo había usado.
        {eso}. Y si al oírlo te dio pesar, entonces era lo otro.
        Hoy, {eso}. Mañana, lo otro.
        La moneda y yo decimos {eso}.
    """),
    ("bola", "", """
        Sí. Dale sin miedo.
        Todo indica que sí.
        Yo diría que sí, pero no me hagas firmar nada.
        Sí, pero después de comer.
        No. Hoy no.
        Mi intuición dice que no.
        Mejor espera un poco.
        Pregúntame otra vez cuando haya café.
        Las señales están confusas. Lanza una moneda y mira cuál quieres que salga.
        Si lo preguntas, es que ya lo decidiste.
        ¿Qué es lo peor que puede pasar? Si lo peor es poquito, hazlo.
        Claro que sí. Y si no sale, queda la anécdota.
        No lo veo claro, pero tampoco veo bien de lejos.
    """),
    ("bola_serio", "", """
        Eso es importante de verdad, y yo solo soy una mascota. Háblalo con alguien que sepa y que te quiera bien.
        En esto no me la juego con una respuesta al azar: consúltalo con alguien de confianza, o con quien sepa del tema.
    """),
    ("ppt_empate", "", """
        Yo también saqué {mio}. ¡Empate! ¿Otra?
        {mio} contra {mio}. Nos leemos la mente.
        Empate a {mio}. Esto se pone serio.
    """),
    ("ppt_gana", "", """
        Saqué {mio}. ¡Ganaste! Exijo la revancha.
        {mio}… me ganaste. Fue suerte.
        Yo, {mio}. Tú ganas. Hoy.
    """),
    ("ppt_pierde", "", """
        ¡{mio}! Gané yo. Con humildad, pero gané.
        Saqué {mio}. Punto para la barra.
        {mio}. Lo siento. Mentira, no lo siento nada.
    """),
    ("ppt_empieza", "", """
        Uno, dos, tres… escribe «piedra», «papel» o «tijera».
        Ya escogí y no hago trampa. ¿Piedra, papel o tijera?
    """),
    ("clave_lista", "", """
        {que}\\nYa está copiada. Yo no la guardo, pero queda en el historial del portapapeles.
        Recién hecha:\\n{que}\\nLa dejé copiada. Yo ya la olvidé; el historial del portapapeles, no.
    """),
    ("clave_sin_copiar", "", """
        {que}\\nNo la pude copiar, así que apúntala de aquí: yo no la guardo.
    """),
    ("adivina_empieza", "", """
        Pensé un número del 1 al 100. ¿Cuál es? Yo te digo «más» o «menos».
        Listo, ya tengo uno entre 1 y 100. Dispara.
    """),
    ("adivina_mas", "", """
        Más. Va {n}.
        Más alto que {eso}.
        {eso} es poquito. Sube.
        Frío por abajo: más.
    """),
    ("adivina_menos", "", """
        Menos. Va {n}.
        Más bajo que {eso}.
        {eso} es mucho. Baja.
        Te pasaste: menos.
    """),
    ("adivina_cerca", "", """
        <sube> ¡Uy, caliente! Un poquito más.
        <!sube> ¡Uy, caliente! Un poquito menos.
        <sube> Casi, casi. Sube una nada.
        <!sube> Casi, casi. Baja una nada.
    """),
    ("adivina_ya", "", """
        ¡Era el {eso}! En {n}. [adivina_nota]
        ¡Ese! {eso}, en {n}. [adivina_nota]
    """),
    ("adivina_nota", "", """
        <pocos> ¿Me leíste la mente?
        <pocos> Eso fue brujería.
        <!pocos> Costó, pero cayó.
        <!pocos> La constancia, señoras y señores.
        ¿Otra? Escribe «piensa un número».
    """),
    ("acertijo", "", """
        {eso}
        A ver esta: {eso}
        Concentración: {eso}
        Piensa con calma: {eso}
    """),
    ("acierto", "", """
        ¡Sí! Era {eso}. [acierto_nota?]
        ¡Exacto! {eso}. [acierto_nota?]
        ¡Correcto: {eso}! [acierto_nota?]
        ¡Eso es! {eso}. [acierto_nota?]
    """),
    ("acierto_nota", "", """
        Escribe «otra» y seguimos.
        Así no tiene gracia, te las sabes todas.
        Yo me demoré más.
        Un punto para ti.
        Mente brillante.
    """),
    ("fallo", "", """
        No es eso. Prueba otra vez, o dime «pista» o «me rindo».
        Mmm, no. ¿Una «pista»?
        Casi… bueno, no, ni casi. Otra vez.
        Buena idea, pero no.
        No. Y eso que sonaba bien.
    """),
    ("pista", "", """
        Empieza por «{letra}» y tiene {n} letras.
        {n} letras, y la primera es la «{letra}».
    """),
    ("pista_numero", "", """
        Es un número, y está entre {desde} y {hasta}.
    """),
    ("solucion", "", """
        Era {eso}. ¿Otra? Escribe «otra».
        La respuesta: {eso}. La próxima cae.
        {eso}. ¿Ves? Estaba ahí mismo.
    """),
    ("capital", "", """
        La capital de {pais} es {que}.
        {que}, en {pais}.
        {que}. Esa me la sé.
    """),
    ("capital_no", "", """
        La capital de {pais} no me la sé, y no la voy a inventar.
    """),
)

TEMAS = tuple(tema for tema, patron, _texto in _LISTA if patron)
REPERTORIO = {tema: lineas(texto) for tema, _patron, texto in _LISTA}
# Lo que sabe cada tema. Los que no salen aquí no usan datos.
CAMPOS_REPERTORIO = {**{tema: "" for tema in TEMAS}, **{tema: "eso" for tema in ("moneda", "dado", "numero", "elijo", "acertijo", "acierto", "solucion")}, "clave_lista": "que", "clave_sin_copiar": "que",
                     **{tema: "mio" for tema in ("ppt_empate", "ppt_gana", "ppt_pierde")}, **{tema: "eso n" for tema in ("adivina_mas", "adivina_menos", "adivina_ya")},
                     **{tema: "" for tema in ("bola", "bola_serio", "ppt_empieza", "adivina_empieza", "adivina_cerca", "fallo")},
                     **{tema: "eso" for tema in ("eco_haciendo", "eco_quiero", "eco_quiero_algo", "eco_toca", "eco_no_quiero", "eco_siento")}, "eco_hice": "",
                     "pista": "letra n", "pista_numero": "desde hasta", "capital": "pais que", "capital_no": "pais"}


# Con esto no se juega: ni azar ni frases automáticas.
SERIO = re.compile(r"\b(?:medic\w*|pastillas?|remedio|tratamiento|doctor\w*|operar\w*|embaraz\w*|abort\w*|droga\w*|matar\w*|morir\w*|suicid\w*|demand\w*|denunci\w*|divorci\w*|renunci\w*|prestamo|invertir|inversion|"
                    r"hipoteca|credito|apostar\w*|arma|golpea\w*|pega(?:r|rle)?|dejar de comer|manejar tomad[oa]|conducir|vengar\w*|robar\w*)\b")
# Lo que se contesta con las palabras de quien habla. «Quiero abrir…» y compañía son para otros.
_DE_OTROS = r"(?!(?:abrir|buscar|encontrar|que|saber|recordar|ver (?:mi|mis|el|la|los|las))\b)"
_ECOS = tuple((tema, re.compile(r"(?:hoy |ahora |ya |ahorita |aqui |yo |ayer |la verdad |pero |y |es que )*" + patron)) for tema, patron in (
    ("eco_haciendo", r"(?:estoy|ando|sigo|vengo|aqui) (?P<que>\w+ndo(?: \w+){0,8})"),
    ("eco_no_quiero", r"no (?:quiero|tengo ganas de|me provoca|soporto) " + _DE_OTROS + r"(?P<que>\w+[aei]r(?:me|lo|la)?(?: \w+){0,7})"),
    ("eco_quiero", r"(?:quiero|quisiera|me gustaria|tengo ganas de|me provoca|suenyo con|sueno con|voy a|pienso|deberia) " + _DE_OTROS + r"(?P<que>\w+[aei]r(?:me|lo|la)?(?: \w+){0,7})"),
    ("eco_quiero_algo", r"(?:quiero|quisiera|necesito|me provoca|tengo ganas de) (?P<que>(?:un|una|unos|unas|mas|otro|otra) \w+(?: \w+){0,5})"),
    ("eco_toca", r"(?:tengo que|me toca|debo|hay que|necesito|me falta) " + _DE_OTROS + r"(?P<que>\w+[aei]r(?:me|lo|la)?(?: \w+){0,8})"),
    ("eco_siento", r"me siento (?P<que>\w+(?: \w+){0,4})"),
))
# «Me encontré», «fui», «vi»: contar algo que pasó. Aquí sí hacen falta las tildes.
_PASADO = re.compile(r"(?:(?:hoy|ayer|anoche|ya|yo|por fin|hace \w+ \w+)\W+)*(?:(?:me|lo|la|le|se)\s+)?(?!(?:caf|as|aqu|ah|all|m|s|qu|t|beb|cas)[éí]\b)(?:\w+[éí]|fui|vi|hice|tuve|estuve|puse|dije|traje|pude|supe)\b(?:\W+\w+){1,12}\W*", re.IGNORECASE)


@cache
def _patrones() -> tuple[tuple[str, re.Pattern], ...]:
    """La primera vez que se le escribe, y no al arrancar: son unos 70 ms."""
    return tuple((tema, re.compile(patron)) for tema, patron, _texto in _LISTA if patron)


def tema_de(limpio: str) -> str:
    return next((tema for tema, patron in _patrones() if patron.fullmatch(limpio)), "")


def eco_de(texto: str) -> tuple[str, str]:
    """(tema, lo suyo con sus tildes) para «estoy armando un mueble», o ("", "")."""
    texto = " ".join(texto.split()).strip(" .!,")
    if re.search(r"[?¿:]", texto):
        return "", ""
    plano = llano(texto)
    for tema, patron in _ECOS:
        if dicho := patron.fullmatch(plano):
            if SERIO.search(plano):
                return "bola_serio", ""
            return tema, texto[dicho.start("que"):dicho.end("que")]
    return ("eco_hice", "") if _PASADO.fullmatch(texto) else ("", "")
