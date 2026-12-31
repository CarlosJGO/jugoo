"""Todo lo que la mascota sabe decir durante el día. Una opción por línea.

Para enseñarle más, añade líneas. Cómo se escriben los huecos: ``gramatica.py``.
Qué campos hay en cada tema: ``CAMPOS``. En cualquiera valen {hora} y {dia}, y las
condiciones manana, tarde, noche, madrugada, finde y los días (lunes, martes…).
Nada que suponga cómo es la mascota (patas, pelo) ni si le habla a él o a ella.
"""


def _l(texto: str) -> tuple[str, ...]:
    return tuple(linea.strip() for linea in texto.strip().splitlines() if linea.strip())


# ── trozos que comparten los temas ──
TROZOS = {
    "oye": _l("""
        Oye,
        Ey,
        Mira,
        Psst,
        Una cosita:
        Te cuento:
        Por cierto,
        Así de paso:
        Ojo,
        Atención:
        Reporte rápido:
        Dato del momento:
    """),
    "celebra": _l("""
        ¡Listo!
        ¡Eso!
        ¡Bien!
        ¡Ya está!
        ¡Buenas noticias!
        ¡Llegó!
        ¡Tarea cumplida!
        ¡Por fin!
        ¡Ahí está!
    """),
    "animo": _l("""
        Vas bien.
        Tú puedes.
        Eso va saliendo.
        Se nota el trabajo.
        Con calma se llega.
        Así se hace.
        No aflojes.
        Un pasito más.
        Me gusta ese ritmo.
        <noche> Ya casi cierra el día.
        <viernes> Y es viernes, así que vale doble.
        <lunes> Y siendo lunes, más mérito.
        <finde> Y en fin de semana, con más mérito.
    """),
    "pausa_que": _l("""
        estira la espalda
        levántate un momento
        mira algo que esté lejos
        ve por agua
        suelta los hombros
        mueve el cuello despacio
        camina hasta la cocina y vuelve
        parpadea varias veces
        estira las muñecas
        asómate a la ventana
        respira hondo tres veces
        afloja la mandíbula
        ponte de pie y estira los brazos
        dale un descanso a los ojos
        abre y cierra las manos un rato
    """),
    "pausa_por": _l("""
        que el cuerpo no es de reemplazo
        que la silla no se va a ir
        que los ojos también se cansan
        y vuelves con la cabeza más fresca
        y aquí te guardo el puesto
        que son dos minutos
        y seguimos
        que yo cuido la ventana
        y verás que rinde más
        que tu espalda te lo va a agradecer
        y nadie se entera
    """),
    "vigila": _l("""
        Yo vigilo mientras tanto.
        Aquí no se mueve nada.
        Te aviso si pasa algo.
        No toco nada, lo prometo.
        Yo me quedo de guardia.
        Prometo no leerte los correos.
    """),
    "asombro": _l("""
        Nada mal.
        Vaya, vaya.
        Impresionante.
        Ahí queda.
        Lo anoto.
        Y se dice fácil.
        Quién lo diría.
        Para que conste.
        Yo solo llevo la cuenta.
        Se dice rápido.
    """),
    "duda": _l("""
        ¿Todo bien?
        ¿Va saliendo?
        ¿Cómo va eso?
        ¿Te estás divirtiendo, al menos?
        ¿Y qué tal?
        ¿Vamos ganando?
    """),
    "agua": _l("""
        ¿Hace cuánto no tomas agua?
        Un vaso de agua no te vendría mal.
        Agua. Solo digo eso.
        Lo del agua va en serio.
        El café no cuenta como agua. Casi.
    """),
    "bah": _l("""
        Eso era todo.
        Ya, sigo en lo mío.
        Bueno, sigue.
        Fin del comunicado.
        Cambio y fuera.
        Nada más, gracias por su atención.
        No te quito más tiempo.
        Con permiso.
        Ya puedes seguir.
    """),
    "sabias": _l("""
        ¿Sabías que
        Dato curioso: ¿sabías que
        A ver si esta te la sabes: ¿sabías que
        Hoy me acordé de algo: ¿sabías que
        Para que lo sueltes en una reunión: ¿sabías que
        Me quedé pensando en esto: ¿sabías que
        Dato inútil pero bonito: ¿sabías que
    """),
    "reaccion": _l("""
        Yo tampoco lo creía.
        Me dejó pensando.
        De nada.
        Guárdalo, algún día sirve.
        Y uno preocupado por el correo.
        Qué mundo este.
        Eso no te lo enseñan en la oficina.
        Ya tienes tema para el almuerzo.
        Hay que ver.
        Me encanta.
    """),
    "chistoso": _l("""
        Perdón. No lo vuelvo a hacer. Mentira.
        Guarda el aplauso.
        Me quedan peores.
        Lo ensayé toda la mañana.
        Ya, ya, sigue trabajando.
        Me reí yo, con eso basta.
        Estoy aquí toda la semana.
        Es malo, pero es mío.
        Tu cara lo dice todo.
    """),
    "pienso": _l("""
        A veces pienso:
        Me quedé pensando:
        Pregunta seria:
        Una duda que tengo:
        Reflexión de barra:
        Pensamiento del día:
        Estaba pensando:
    """),
}

# ── avisos: pasó algo que conviene saber ──
AVISOS = {
    "descarga": _l("""
        [celebra] Ya bajó {que}.
        [celebra] Terminó la descarga de {que}.
        {que} ya está en tus descargas.
        [celebra] {que}, completo y sin raspones.
        Ya puedes abrir {que}.
        [oye] ya terminó de bajar {que}.
        {que}: descargado. [bah?]
        Llegó {que}. Si no lo ves, escríbeme «busca» y su nombre.
        <noche> Bajó {que} justo antes de dormir.
        {que} tardó {tiempo}, pero ya está.
        [celebra] {que}, en {tiempo}.
    """),
    "descargas": _l("""
        [celebra] Bajaron {n} archivos.
        Terminaron las {n} descargas. [bah?]
        [oye] ya están las {n} descargas.
        {n} descargas y ninguna se quedó en el camino.
        Ya bajó todo: {n} archivos.
    """),
    "actualizado": _l("""
        [celebra] {que} terminó de instalar.
        {que} ya acabó lo suyo. [bah?]
        [oye] {que} ya terminó.
        Sistema con ropa nueva: {que} terminó.
        {que} terminó en {tiempo}. [asombro?]
        Instalación lista, cortesía de {que}.
        {que} acabó. Si tocó el kernel, un reinicio cuando puedas.
    """),
    "sin_internet": _l("""
        [oye] se cayó el internet.
        Nos quedamos sin internet. No fui yo.
        Sin internet. Vuelve la era de los juegos sin conexión.
        Se fue el internet. ¿Miras el router o lo miro yo?
        El internet salió un momento. Ojalá vuelva pronto.
        No hay internet. Buen momento para [pausa_un].
        <noche> Se cayó el internet. ¿Será una señal para dormir?
        <manana> Se cayó el internet, y tan temprano.
    """),
    "pausa_un": _l("""
        un café
        estirar un poco
        ordenar el escritorio
        leer algo de papel
        mirar por la ventana
        borrar archivos viejos
    """),
    "internet": _l("""
        [celebra] Volvió el internet.
        Ya hay internet otra vez. Fueron {tiempo} de paz.
        Regresó el internet después de {tiempo}. [bah?]
        El internet volvió como si nada.
        [oye] ya tenemos internet de nuevo.
        {tiempo} sin internet y sobrevivimos.
        Internet de vuelta. Que no se diga que no esperamos.
    """),
    "aparato": _l("""
        Se conectó {aparato}.
        {aparato} ya está con nosotros.
        [oye] entró {aparato}.
        {aparato} conectado y con {nivel} % de batería.
        Hola, {aparato}. [bah?]
        {aparato} llegó con {nivel} % de batería.
        Bienvenida la compañía: {aparato}.
        Reconocí a {aparato} a la primera.
    """),
    "aparato_bajo": _l("""
        A {aparato} le queda {nivel} % de batería.
        [oye] {aparato} va por el {nivel} %. Ponlo a cargar.
        {aparato} pide cargador: {nivel} %.
        {nivel} % en {aparato}. Yo que tú lo cargaba ya.
        {aparato} está en las últimas: {nivel} %.
    """),
    "cargada": _l("""
        Batería llena. Ya puedes desconectar.
        [celebra] Batería al {nivel} %.
        {nivel} % de batería. Ya te puedes ir lejos del enchufe.
        [oye] la batería ya está llena.
        Batería a tope. Si quieres cuidarla, desconecta el cargador.
        Llena la batería. Ojalá todo se recargara así.
        <noche> Batería llena. Ahora te toca recargar a ti.
    """),
    "bateria_baja": _l("""
        [oye] queda {nivel} % de batería. Conecta el cargador.
        {nivel} % de batería. ¿Dónde quedó el cargador?
        La batería va por el {nivel} %. Mejor conecta ya.
        {nivel} % de batería, más o menos {tiempo}. Busca el cable.
        Nos queda {nivel} %. No quiero apagarme a mitad de frase.
        Batería al {nivel} %: alcanza para {tiempo}, no para confiarse.
        Se me está yendo la energía: {nivel} %. El cargador, por favor.
    """),
    "temporizador": _l("""
        [celebra] Se acabó el tiempo: {tiempo}.
        ¡Tiempo! Eran {tiempo}.
        ¡Ring! {tiempo}, ni un segundo más.
        Temporizador cumplido: {tiempo}.
        ¡Tiempo cumplido! {tiempo}, como pediste.
        {tiempo}, listo. Si era la comida, corre.
        Se cumplió el tiempo ({tiempo}). ¿Qué seguía?
    """),
    "alarma": _l("""
        ¡Alarma! Son las {que}.
        Son las {que}. Tú me dijiste.
        ¡Ya es la hora! Las {que}.
        Las {que}, como quedamos.
        ¡Ring, ring! Son las {que}.
        <manana> ¡Arriba! Son las {que}.
    """),
    "lluvia_pronto": _l("""
        Va a llover como a las {que}. Si vas a salir, sal ya.
        Dicen que llueve hacia las {que}. ¿Hay ropa afuera?
        [oye] a eso de las {que} se viene el agua.
        Lluvia en camino, sobre las {que}. Ventanas, ropa, paraguas.
        Hacia las {que} llueve. Plan perfecto para quedarse.
    """),
    "volviste": _l("""
        ¡Volviste! Fueron {tiempo}. Todo sigue igual.
        Te fuiste {tiempo}. No toqué nada.
        ¡Hola otra vez! {tiempo} de descanso, bien merecidos.
        Ya se te extrañaba. Bueno, a los {tiempo} se empieza a notar.
        De vuelta después de {tiempo}. ¿En qué íbamos?
        ¡Epa! {tiempo} sin tocar una tecla. Récord de paz.
        {tiempo} fuera. ¿Trajiste algo de comer?
        <tarde> De vuelta. ¿Qué tal estuvo el almuerzo?
        <noche> De vuelta, {tiempo} después. ¿Seguimos o cerramos?
        Aquí estuve los {tiempo}, sin moverme. [duda?]
        <manana> De vuelta. ¿Eso fue desayuno o segunda siesta?
    """),
}

# ── cuidarte ──
CUIDARTE = {
    "pausa": _l("""
        Llevas {tiempo} sin parar. [pausa_haz]
        {tiempo} de corrido frente a la pantalla. [pausa_haz]
        [oye] van {tiempo} de corrido. [pausa_haz]
        {tiempo} sin levantarte. [pausa_haz] [vigila?]
        Vas por {tiempo} sin parar. [animo?] Pero [pausa_que].
        <largo> {tiempo} sin parar es mucho. En serio: [pausa_que].
        <largo> {tiempo}. Ya no es trabajar, es echar raíces. [pausa_haz]
        <madrugada> {tiempo} sin parar, y de madrugada. La cama sigue ahí.
        <finde> {tiempo} de corrido en {dia}. [pausa_haz]
        Pausa corta: [pausa_que], [pausa_que2], y seguimos.
        [agua] Llevas {tiempo} de corrido.
        {tiempo} con {app} y sin pausa. [pausa_haz]
    """),
    "pausa_haz": _l("""
        [pausa_que], [pausa_por].
        ¿Y si [pausa_quieres]? [vigila?]
        Hora de una pausa: [pausa_que].
        Hazme caso y [pausa_que].
        Dos minutos: [pausa_que].
        Anda, [pausa_que], [pausa_por].
        [agua] Y [pausa_que2].
    """),
    "pausa_que2": _l("""
        estira un poco las piernas
        deja descansar los ojos
        dale una vuelta al cuarto
        endereza la espalda
        baja los hombros
        toma aire
    """),
    "pausa_quieres": _l("""
        te levantas un ratico
        estiras las piernas
        le das un descanso a los ojos
        vas por algo de tomar
        miras por la ventana un minuto
        caminas un poquito
        cierras los ojos medio minuto
    """),
    "almuerzo": _l("""
        Son las {hora}. ¿Ya almorzaste?
        [oye] ¿y el almuerzo?
        {hora}: hora oficial de comer algo.
        No es por meterme, pero son las {hora} y no has parado.
        El almuerzo no se come solo. Son las {hora}.
        Con hambre se escribe peor. Ve a almorzar. [vigila?]
        ¿Qué hay de almuerzo? Pregunto por interés científico.
        <finde> {dia} y almorzando frente a la pantalla no, ¿cierto?
        <viernes> Es viernes, date un buen almuerzo.
    """),
    "cena": _l("""
        Son las {hora}. ¿Ya comiste?
        [oye] algo de cena no te vendría mal.
        La cena, que son las {hora}. [vigila?]
        ¿Cenamos? Bueno, cenas tú y yo miro.
        {hora} y no te he visto levantarte a comer.
        <finde> Fin de semana: cena de la buena, ¿no?
    """),
    "tarde_noche": _l("""
        Ya son las {hora}. Ve cerrando de a poco.
        {hora}. ¿Qué tal si lo que falta queda para mañana?
        Se está haciendo tarde: {hora}. [animo?]
        [oye] son las {hora}. Guarda todo por si te da sueño.
        Las {hora}. Tu yo de mañana agradece si duermes.
        {hora}. Lo urgente ya se hizo; lo otro espera.
        <domingo> {hora} de un domingo. Mañana hay que madrugar.
        <viernes> {hora}, pero es viernes. No digo nada.
        <sabado> {hora} de sábado. Hoy no hay toque de queda.
        <largo> {hora} y llevas {tiempo} sin parar. Suficiente por hoy.
    """),
    "madrugada": _l("""
        Son las {hora}. Hasta las pantallas duermen.
        {hora}. Lo que escribas ahora, revísalo mañana.
        Las {hora}. Si es urgente, dale. Si no, a la cama.
        A las {hora} todo parece buena idea. Cuidado.
        [oye] son las {hora}. Un ratico más y ya, ¿sí?
        {hora}. Yo aguanto, ¿y tú?
        Las {hora}: el café ya no ayuda, ayuda la almohada.
        Son las {hora}. Guarda, cierra y duerme. En ese orden.
        <largo> {hora} y {tiempo} sin parar. No me hagas ir por la cobija.
        <finde> {hora} de fin de semana. Bueno, por hoy paso.
        {hora}. Prometo recordarte dónde ibas. Mentira, anótalo.
    """),
    "agua_sola": _l("""
        [agua]
        [oye] recreo de agua.
        [agua] [bah?]
        Hidratación: tarea pendiente desde hace rato.
        Si la planta toma agua, tú también.
    """),
}

# ── lo que estás haciendo: {tiempo} es lo que llevas en eso, {total} lo de hoy en esa app ──
HACIENDO = {
    "terminal": _l("""
        {tiempo} en la terminal. [asombro?]
        Llevas {tiempo} entre comandos. [duda]
        [oye] {tiempo} de terminal. Pareces de película.
        Tanta letra verde y no me has dicho qué hackeamos.
        {tiempo} en {app}. Lee dos veces lo que empiece por «rm».
        En {app} otra vez. Tu ratón se siente solo.
        Si no compila, el culpable suele ser un punto y coma. O yo.
        {tiempo} de consola. El que inventó el botón estaría triste.
        ¿Ya probaste con la flecha hacia arriba? Seguro lo escribiste hace poco.
        <noche> Terminal de noche: nivel experto.
        <madrugada> Terminal a las {hora}. Nada de comandos peligrosos a esta hora.
        <largo> {tiempo} de terminal. [pausa_haz]
        Hoy vas por {total} en {app}. [animo?]
    """),
    "codigo": _l("""
        {tiempo} programando. [animo]
        [oye] {tiempo} de código. ¿Ya guardaste?
        ¿Ya hiciste commit? No es presión. Bueno, un poquito.
        Van {tiempo} de código. Si se atasca, explícamelo a mí.
        Cuéntame el error en voz alta. A veces sale solo.
        Ese código no se va a comentar solo.
        {tiempo} en {app}. [duda]
        Funciona o no funciona, pero que se entienda.
        El mejor código es el que se borra. Lo leí por ahí.
        Si funcionó a la primera, desconfía.
        <viernes> Viernes: no subas nada importante hoy. Tradición.
        <noche> Programar de noche rinde. Entenderlo mañana es otra cosa.
        <madrugada> Código de madrugada: mañana no vas a saber qué quisiste hacer. Coméntalo.
        <largo> {tiempo} de código sin parar. [pausa_haz]
        Hoy van {total} en {app}. [asombro?]
    """),
    "navegador": _l("""
        {tiempo} navegando. ¿Encontraste lo que buscabas?
        ¿Cuántas pestañas van? No contestes.
        [oye] {tiempo} en {app}. ¿Te acuerdas qué ibas a buscar?
        Cada pestaña abierta es una promesa.
        {tiempo} de internet. El fondo no existe, ya lo busqué.
        Si llevas tres videos relacionados, ya no estás investigando.
        Las pestañas también necesitan que las dejes ir.
        <noche> {tiempo} en {app}, y de noche. Así empiezan los agujeros negros.
        <lunes> {tiempo} navegando un lunes. Investigación, claro.
        <largo> {tiempo} de {app}. [pausa_haz]
        Hoy {app} se lleva {total}. [asombro?]
    """),
    "video": _l("""
        ¿Está buena? Yo desde aquí no veo bien.
        {tiempo} de video. ¿Hay crispetas?
        No me cuentes el final.
        [oye] {tiempo} viendo cosas. ¿Capítulo final o «uno más»?
        El «uno más y ya» nunca es uno más.
        Si quieres, bajo la voz.
        <noche> Plan de noche: aprobado.
        <madrugada> ¿Otro capítulo? Son las {hora}.
        <finde> Fin de semana de pantalla y cobija. Lo apruebo.
        <largo> {tiempo} de corrido. ¿La temporada entera?
    """),
    "juego": _l("""
        {tiempo} de {app}. ¿Vamos ganando?
        [oye] ¿una más y ya? Llevas {tiempo}.
        {tiempo} jugando. [agua]
        Si pierdes, fue el lag. Yo te respaldo.
        ¿Guardaste la partida?
        {app} va por {tiempo}. [asombro?]
        <noche> Partida nocturna, con el volumen razonable.
        <madrugada> {app} a las {hora}. La última, ¿sí?
        <finde> {dia} de {app}. Como debe ser.
        <largo> {tiempo} de {app}. [pausa_haz]
    """),
    "chat": _l("""
        {tiempo} en {app}. ¿Hay chisme?
        [oye] {tiempo} conversando. ¿De mí no hablan?
        Mándales saludos de mi parte.
        {tiempo} de {app}. Tus dedos hacen cardio.
        Si es una discusión, respira antes de darle Enter.
        Relee antes de enviar. Consejo gratis.
        <noche> Charla de noche: las mejores y las peores.
        <largo> {tiempo} en {app}. Eso ya era una llamada.
        ¿Audio de tres minutos? Ánimo.
    """),
    "oficina": _l("""
        {tiempo} en {app}. [animo]
        [oye] ¿ya guardaste? Llevas {tiempo}.
        Ctrl+S. No pregunto, solo digo.
        «Final», «final2», «final_ahora_si». Sé cómo termina esto.
        {tiempo} de documento. [animo]
        Un título claro arregla medio documento.
        Escribe primero, corrige después.
        <viernes> Documento de viernes: corto y al grano.
        <lunes> Papeleo de lunes. Lo peor primero y ya.
        <largo> {tiempo} en {app}. [pausa_haz]
        Hoy van {total} en {app}. [asombro?]
    """),
    "notas": _l("""
        {tiempo} tomando notas. Tu yo del futuro te quiere.
        [oye] qué orden el de {app}. Bueno, eso espero.
        Nota escrita, cabeza más liviana.
        {tiempo} en {app}. ¿Diario, plan o las dos?
        Anota también lo que salió bien.
        Una idea sin anotar dura como un minuto.
        <noche> Notas de noche. Cierras el día con todo en su sitio.
    """),
    "diseno": _l("""
        {tiempo} en {app}. ¿Me lo dejas ver?
        [oye] {tiempo} creando. Guarda una copia.
        Un poco más a la izquierda. No, un poco menos.
        {tiempo} de {app}. [animo]
        Aléjate de la pantalla y míralo de lejos. Funciona.
        ¿Ese color o el otro? El otro.
        Si dudas entre dos, el más simple.
        <largo> {tiempo} en {app}. Los ojos piden pausa: [pausa_que].
    """),
    "archivos": _l("""
        ¿Ordenando carpetas? Me encanta.
        ¿Buscas algo? Escríbeme «busca» y el nombre.
        {tiempo} entre carpetas. Yo encuentro más rápido, solo digo.
        Hay una carpeta «varios», ¿verdad? Siempre hay una.
        Lo que lleva un año sin abrirse, puede irse.
        <finde> Limpieza de carpetas en {dia}. Qué disciplina.
    """),
    "musica": _l("""
        {tiempo} en {app}. ¿Armando lista?
        Buena selección, por lo que alcanzo a oír.
        ¿Le subimos?
        Si buscas algo para concentrarte, sin letra funciona mejor.
    """),
    "otra": _l("""
        {tiempo} en {app}. [duda]
        [oye] {tiempo} con {app}. [animo]
        Hoy {app} se ha llevado {total}. [asombro?]
        {app} y tú, {tiempo} de corrido. [duda]
        Van {tiempo} de {app}. [bah?]
    """),
    "saltos": _l("""
        {n} cambios de ventana en cinco minutos. ¿Se te perdió algo?
        Vas de ventana en ventana. Respira: una a la vez.
        [oye] tanto cambio de ventana marea. {n} en cinco minutos.
        ¿Buscas algo? Van {n} saltos de ventana.
        Modo turbo: {n} cambios de ventana. [duda]
        Una ventana, una cosa. Luego la otra.
    """),
    "ventanas": _l("""
        Hay {n} ventanas abiertas. ¿Cerramos alguna?
        [oye] {n} ventanas. Alguna ya cumplió su misión.
        {n} ventanas abiertas. Esto parece edificio.
        Conté {n} ventanas. Dos veces, por si acaso.
        {n} ventanas. No juzgo, solo cuento.
    """),
    "tecleo": _l("""
        ¡Qué velocidad! El teclado está echando humo.
        [oye] le estás dando duro al teclado. [animo]
        Escribes como si te persiguieran.
        Así se teclea. [duda]
        Tus vecinos creen que está lloviendo.
        Eso es inspiración o es rabia. [duda]
    """),
    "fin_juego": _l("""
        {tiempo} de {juego}. ¿Ganamos?
        Se acabó {juego} por ahora: {tiempo}. [asombro?]
        [oye] ¿qué tal {juego}? Fueron {tiempo}.
        {tiempo} de {juego}. Ahora estira los dedos.
        Buena partida. {tiempo} de {juego}.
        <madrugada> {tiempo} de {juego}. Ahora sí, a dormir.
        <lunes> {juego} un lunes. Así se empieza la semana.
    """),
}

# ── música ──
MUSICA = {
    "artista": _l("""
        Van {n} seguidas de {artista}. Buen gusto.
        [oye] {n} de {artista}. ¿Estamos en concierto?
        {artista}, otra vez. No me quejo.
        Hoy es día de {artista}, por lo visto.
        {n} canciones de {artista}. Ya me sé el coro.
        <noche> {artista} de noche queda perfecto.
        <manana> {artista} por la mañana. Buena manera de arrancar.
        {artista} al frente, {n} seguidas. [asombro?]
    """),
    "repetida": _l("""
        «{cancion}» otra vez. Ya va por {n}.
        Te gustó «{cancion}», ¿no? Van {n}.
        [oye] «{cancion}» por {n}.ª vez. Ya me la sé.
        «{cancion}» en repetición. Hay canciones así.
        {n} veces «{cancion}». ¿Todo bien en casa?
    """),
    "suena": _l("""
        Buena esa de {artista}.
        «{cancion}». Me gusta para este rato.
        ¿Le subimos a {artista}?
        [oye] ¿{artista}? Aprobado.
        «{cancion}» y a lo nuestro.
        <noche> «{cancion}» a esta hora suena mejor.
        <viernes> Con {artista} ya empezó el fin de semana.
        <finde> {artista} en {dia}. Todo bien.
    """),
    "artista_semana": _l("""
        Tu semana ha sonado sobre todo a {artista}: {tiempo}.
        Si esta semana tuviera banda sonora, sería {artista}.
        [oye] {artista} lleva {tiempo} esta semana. [asombro?]
        Premio a lo más oído de la semana: {artista}.
    """),
}

# ── el equipo ──
EQUIPO = {
    "memoria": _l("""
        La memoria va por el {nivel} %. ¿Cerramos algo?
        [oye] {nivel} % de memoria ocupada. Esto se va a poner lento.
        Estamos apretados: {nivel} % de memoria. Yo no soy, peso poquito.
        {nivel} % de memoria. Las pestañas son las sospechosas de siempre.
        Memoria al {nivel} %. Una ventana menos y respiramos.
    """),
    "calor": _l("""
        El procesador está a {nivel} °C. ¿Le da aire?
        [oye] {nivel} °C ahí adentro. Que no tenga tapada la salida de aire.
        Esto está calientico: {nivel} °C.
        {nivel} °C. Sirve para calentar el café, pero no lo recomiendo.
        A {nivel} °C ya se merece un descanso el procesador.
    """),
}

# ── lo que recuerda de tus días ──
RECUERDOS = {
    "teclas": _l("""
        Van {n} teclas y clics hoy. [asombro?]
        [oye] {n} pulsaciones hoy. [asombro]
        {n} teclas y clics. Tus dedos piden aumento.
        Ya pasaste de {n} pulsaciones hoy. [animo?]
        Conté {n} pulsaciones hoy. Me aburro, sí.
        {n} hoy, entre teclas y clics. Eso ya es una novela corta.
    """),
    "record": _l("""
        Hoy es tu día más largo de la semana: {tiempo}.
        Récord de la semana: {tiempo} por aquí. ¿Lo dejamos así?
        [oye] van {tiempo} hoy, más que cualquier otro día de la semana.
        {tiempo} hoy. Ningún día de esta semana te aguantó tanto.
        <noche> {tiempo} hoy, el máximo de la semana. Ya te ganaste el descanso.
    """),
    "racha": _l("""
        {n} días seguidos viéndonos. [asombro?]
        [oye] van {n} días seguidos. Ya somos costumbre.
        {n} días sin faltar. Yo tampoco he faltado.
        Llevamos {n} días seguidos. ¿Un día de aire libre?
        <finde> {n} días seguidos y también en {dia}. Date un respiro.
    """),
    "ayer_menos": _l("""
        Ayer fueron {ayer}; hoy ya vas por {tiempo}.
        Hoy le ganaste a ayer: {tiempo} contra {ayer}.
        [oye] hoy ya pasaste lo de ayer, que fueron {ayer}.
    """),
    "app_hoy": _l("""
        Hoy lo tuyo es {app}: {tiempo}.
        [oye] {app} se ha llevado {tiempo} de tu día.
        Si hoy fuera una app, sería {app}. {tiempo}.
        {tiempo} de {app} hoy. [asombro?]
        Lo más usado de hoy: {app}, con {tiempo}. [asombro?]
        El {porcentaje} % de tu día ha sido {app}.
    """),
    "app_semana": _l("""
        En siete días, {app} se llevó {tiempo}. [asombro?]
        Tu app de la semana es {app}: {tiempo}.
        [oye] esta semana van {tiempo} de {app}. Casi que vives ahí.
        {app}, {tiempo} en la semana. Ya debería pagar arriendo.
        <domingo> Balance del domingo: {app} ganó la semana con {tiempo}.
        <viernes> Cierre de semana: {tiempo} de {app}.
    """),
    "novedad": _l("""
        ¿{app}? Esa es nueva por aquí.
        Primera vez que te veo usar {app}. [duda]
        [oye] {app} no la conocía. ¿Qué tal?
        Tenemos app nueva: {app}. Bienvenida.
        Anotado: hoy conocimos {app}.
    """),
}

# ── cuando no pasa nada en especial ──
PORQUE_SI = {
    "curioso": _l("""
        [sabias] [hecho]? [reaccion?]
        [sabias] [hecho_compu]? [reaccion?]
    """),
    "hecho": _l("""
        los pulpos tienen tres corazones y la sangre azul
        la miel bien guardada casi no se daña
        el banano es una baya y la fresa no
        un día en Venus dura más que un año en Venus
        los tiburones existen desde antes que los árboles
        la luz del Sol tarda unos ocho minutos en llegar
        el wombat hace popó en forma de cubo
        las nutrias a veces duermen agarradas de la mano
        los colibríes pueden volar hacia atrás
        en los caballitos de mar, el embarazo lo lleva el macho
        Colombia es el país con más especies de aves del mundo
        la huella de la nariz de cada perro es única
        los gatos no perciben el sabor dulce
        los gatos duermen entre doce y dieciséis horas al día
        la Universidad de Oxford es más antigua que el Imperio azteca
        Cleopatra vivió más cerca de la llegada a la Luna que de la construcción de la Gran Pirámide
        el corazón de una ballena azul pesa más que muchas personas
        las vacas tienen mejores amigas
        el café es la semilla de una fruta
        los koalas tienen huellas digitales muy parecidas a las nuestras
        el monte más alto conocido de los planetas está en Marte y mide más del doble que el Everest
        Saturno es menos denso que el agua
        los flamencos son rosados por lo que comen
        la piña no crece en un árbol, sino a ras de suelo
        el corazón de un colibrí puede pasar de mil latidos por minuto
        los cuervos recuerdan caras
        en Júpiter hay una tormenta que lleva siglos girando
        hay más formas de barajar un mazo que átomos en la Tierra
        las abejas se dicen dónde hay flores bailando
        el bambú puede crecer casi un metro en un solo día
        los pingüinos de Adelia regalan piedritas para conquistar
        la Torre Eiffel crece unos centímetros con el calor
        los elefantes se reconocen en un espejo
        las estrellas de mar no tienen cerebro
        en la Estación Espacial amanece unas dieciséis veces al día
    """),
    "hecho_compu": _l("""
        el primer «bug» que pegaron en un cuaderno era una polilla de verdad, en 1947
        el primer ratón de computador era de madera
        la primera webcam vigilaba una cafetera
        Bluetooth se llama así por un rey vikingo
        Python se llama así por los Monty Python, no por la serpiente
        el primer mensaje entre dos computadores de ARPANET fue «LO», porque se cayó a mitad de «LOGIN»
        Linux empezó en 1991 como pasatiempo de un estudiante
        el correo electrónico es más viejo que la web
        Nintendo empezó en 1889 haciendo cartas para jugar
        el creeper de Minecraft nació de un cerdo mal hecho
        la palabra «robot» viene del checo y de una obra de teatro
        Tetris nació en la Unión Soviética en 1984
        los computadores cuentan el tiempo desde el 1 de enero de 1970
        en 2038 muchos relojes de computador viejos se van a confundir
        «Wi-Fi» no es la sigla de nada
        el pingüino de Linux se llama Tux
        el primer programa de la historia lo escribió Ada Lovelace en el siglo XIX, antes de que hubiera computadores
        el computador que ayudó a llegar a la Luna tenía unos 4 KB de memoria de trabajo
        la arroba del correo la escogió Ray Tomlinson en 1971
        el copiar y pegar que usas viene de los años setenta
        Git lo escribió el mismo que empezó Linux, y en pocos días ya funcionaba
        el código QR lo inventaron para seguir piezas de carros
        el primer disco duro ocupaba lo de un armario y guardaba unos 5 MB
        el teclado QWERTY viene de las máquinas de escribir del siglo XIX
    """),
    "chiste": _l("""
        [chiste_uno] [chistoso?]
    """),
    "chiste_uno": _l("""
        ¿Qué hace una abeja en el gimnasio? ¡Zumba!
        ¿Cuál es el café más peligroso? El ex-preso.
        Hay 10 tipos de personas: las que saben binario y las que no.
        ¿Qué le dice un bit a otro? Nos vemos en el bus.
        ¿Qué hace un pez? Nada.
        ¿Qué le dijo un techo a otro? Techo de menos.
        ¿Qué le dice el 0 al 8? Bonito cinturón.
        ¿Por qué el libro de matemáticas está triste? Por tantos problemas.
        Mi contraseña es «incorrecta». Así, si la olvido, el computador me la recuerda.
        ¿Por qué confunden Halloween con Navidad los que programan? Porque OCT 31 es DEC 25.
        ¿Cómo se despiden los químicos? Ácido un placer.
        ¿Qué hace un computador en la playa? Navegar.
        ¿Qué le dice una impresora a otra? ¿Esa hoja es tuya o es impresión mía?
        Le conté un chiste de UDP a alguien. No sé si le llegó.
        ¿Por qué el computador fue al médico? Tenía un virus.
        ¿Cuál es el colmo de un electricista? Que no le sigan la corriente.
        ¿Qué le dice un semáforo a otro? No me mires, que me estoy cambiando.
        ¿Qué le dice un gusano a otro? Me voy a dar una vuelta a la manzana.
        Entra un paréntesis a un bar (y nunca más sale.
        ¿Qué es un terapeuta? 1024 gigapeutas.
        ¿Por qué lloraba el teclado? Había perdido el control.
        ¿Qué hace un programador en la ducha? Lee el champú: aplicar, enjuagar, repetir. Sigue ahí.
        ¿Cuál es la fruta más paciente? Es-pera.
        ¿Cómo se queda un mago después de comer? Magordito.
        Quería contar un chiste sobre memoria, pero se me olvidó.
        ¿Qué le dijo una pared a otra? Nos vemos en la esquina.
    """),
    "ocurrencia": _l("""
        [pienso] [idea]
        [pienso] [idea] [bah?]
    """),
    "idea": _l("""
        si cierro los ojos, ¿la barra sigue ahí?
        el puntero nunca descansa, pobre.
        ¿a dónde van las ventanas cuando las cierras?
        el lunes y el domingo están muy cerca para ser tan distintos.
        una carpeta «nueva carpeta (3)» esconde una historia.
        si duermo la siesta en la barra, ¿eso es dormir en el trabajo?
        el reloj está siempre a mi lado y nunca me habla.
        la papelera sabe demasiado.
        el modo oscuro es lo más cercano a una siesta con los ojos abiertos.
        ¿el silencio se guarda en MP3 o en FLAC?
        reiniciar arregla el computador. A la gente le dicen dormir.
        hay correos que podían ser un pensamiento.
        el botón de «recordar más tarde» es el más optimista de todos.
        nadie ha leído nunca unos términos y condiciones enteros.
        si nadie ve la barra, ¿igual cuento el tiempo? Sí, igual lo cuento.
        el Bloq Mayús siempre se activa solo. Nadie ha sido.
        una actualización es un regalo que no pediste.
        los domingos por la tarde deberían durar el doble.
        el espacio es la tecla más grande y no dice nada.
        si el café es de una fruta, ¿es un jugo?
        «ya casi» es una unidad de tiempo.
        lo bueno de vivir en la barra es la vista.
        lo que está en la nube también está en el computador de alguien.
        un día sin errores es un día sospechoso.
    """),
    "momento": _l("""
        <manana> Las {hora}. La mañana todavía tiene mucho por dar.
        <manana> Buena luz a esta hora, ¿no? [bah?]
        <manana> Lo más difícil del día, ahora que hay energía.
        <tarde> Las {hora}. La tarde pide café.
        <tarde> A esta hora el sueño pasa a saludar. No le abras.
        <tarde> Media tarde. [animo]
        <noche> {hora}. Qué tranquilo está todo.
        <noche> La noche está para cosas suaves.
        <noche> ¿Repasamos el día? Escríbeme «cómo voy».
        <viernes,tarde> Viernes por la tarde: ya se huele la libertad.
        <viernes,noche> Viernes de noche. ¿Plan o cobija?
        <sabado> Sábado, {hora}. Sin prisa.
        <domingo,noche> Domingo de noche. Deja listo lo de mañana y a descansar.
        <domingo> Domingo a paso lento. Así es que es.
        <lunes,manana> Lunes por la mañana. Un café y una cosa a la vez.
        <lunes,noche> Sobrevivimos al lunes.
        <miercoles> Miércoles. Justo en la mitad.
        <jueves,noche> Jueves de noche: casi viernes, casi.
        <!finde,manana> Una cosa importante antes del almuerzo y el día ya valió.
        <finde> {dia}. Lo pendiente también descansa.
    """),
    "consejo": _l("""
        [truco_intro] «recuérdame en 20 sacar la ropa» y yo me encargo.
        [truco_intro] «cuánto es el 19% de 80.000» y te hago la cuenta.
        [truco_intro] «busca» y el nombre de un archivo, y te lo encuentro.
        [truco_intro] «tarea: pagar la luz mañana» y queda apuntada.
        [truco_intro] «cómo voy» y te cuento tu día.
        [truco_intro] «cuéntame un chiste». Bajo tu responsabilidad.
        [truco_intro] «despiértame a las 6» y ahí estaré.
        [truco_intro] «mis recordatorios» y te los leo.
        [truco_intro] «silencio» y no te hablo más por hoy. Sin rencores.
        [truco_intro] «cuánto llevo hoy en» y el nombre de una app.
        [truco_intro] «recuérdame todos los lunes a las 8 sacar la basura».
        Truco: con clic derecho en el reloj salen el cronómetro y las alarmas.
    """),
    "truco_intro": _l("""
        Truco: escríbeme
        Por si no sabías, escríbeme
        Pruébalo: escríbeme
        También sirvo para algo: escríbeme
        Un secreto: escríbeme
    """),
}

# ── cuando le escriben ──
CONTESTA = {
    "resumen": _l("""
        Hoy llevas {tiempo} por aquí.
        Van {tiempo} hoy.
        Tu día hasta ahora: {tiempo}.
        Hoy sumas {tiempo}. [asombro?]
    """),
    "resumen_apps": _l("""
        Lo que más: {que}.
        Sobre todo en {que}.
        Se fue en {que}.
        El podio: {que}.
    """),
    "resumen_musica": _l("""
        Sonó sobre todo {artista}.
        De música, {artista}.
        Banda sonora: {artista}.
    """),
    "resumen_teclas": _l("""
        {n} teclas y clics.
        Tus dedos hicieron {n} pulsaciones.
        Y {n} pulsaciones, que conté una por una.
    """),
    "resumen_ayer": _l("""
        Ayer fueron {ayer}.
        Ayer sumaste {ayer}.
        Para comparar: ayer, {ayer}.
    """),
    "en_app": _l("""
        {tiempo} de {app} {cuando}.
        {cuando} van {tiempo} de {app}. [asombro?]
        {app}: {tiempo} {cuando}.
    """),
    "en_app_nada": _l("""
        No te he visto usar {app} {cuando}.
        {app} no ha salido {cuando}, que yo sepa.
        De {app} no tengo nada {cuando}.
    """),
    "que_suena": _l("""
        Suena «{cancion}», de {artista}.
        «{cancion}», de {artista}. Buena, ¿no?
        Es «{cancion}», de {artista}.
        Suena «{cancion}».
    """),
    "nada_suena": _l("""
        No está sonando nada.
        Silencio total por ahora.
        Nada. ¿Ponemos algo?
    """),
    "de_nada": _l("""
        ¡De nada!
        Para eso estoy.
        Con gusto.
        A la orden.
        ¡Cuando quieras!
        Es un placer. Bueno, casi siempre.
        No hay de qué.
    """),
    "carino": _l("""
        Aww. Yo también.
        Me vas a hacer sonrojar los píxeles.
        Eso va a mi carpeta de cosas bonitas.
        Lo mismo digo.
        Repítelo, que no estaba grabando.
        Con eso ya me alegraste el día.
    """),
    "chao": _l("""
        ¡Chao! Aquí te espero.
        ¡Que te vaya bien!
        ¡Nos vemos! Apaga la luz.
        <noche> ¡Que descanses!
        <noche> Buenas noches. Yo cierro.
        <viernes> ¡Buen fin de semana!
        Hasta luego. Guarda antes de irte.
    """),
    "silencio": _l("""
        Listo, no hablo más por hoy. Los recordatorios sí te los digo.
        Entendido. Hasta mañana me quedo en silencio, menos los recordatorios.
        Ni una palabra más por hoy. Bueno, salvo los recordatorios.
    """),
    "habla": _l("""
        ¡Al fin! Tenía cosas acumuladas.
        Volví. ¿De qué hablamos?
        Listo, ya puedo hablar otra vez.
    """),
    "ayuda": _l("""
        Puedo hacer esto:\\n• Recordatorios: «recuérdame en 20…»\\n• Tareas: «tarea: pagar la luz mañana»\\n• Abrir y buscar: «abre descargas», «busca factura»\\n• Cuentas: «19% de 80.000»\\n• Tu día: «cómo voy», «cuánto llevo en Firefox»\\n• Charlar: «cuéntame algo», «un chiste», «silencio»
    """),
}
CONTESTA["ayuda"] = tuple(o.replace("\\n", "\n") for o in CONTESTA["ayuda"])

GRUPOS = {**TROZOS, **AVISOS, **CUIDARTE, **HACIENDO, **MUSICA, **EQUIPO, **RECUERDOS, **PORQUE_SI, **CONTESTA}

# Lo que se sabe en cada tema, además de {hora} y {dia}. Una frase no puede pedir otra cosa.
_APP = "app tiempo total"
CAMPOS = {tema: set(campos.split()) for tema, campos in {
    "descarga": "que tiempo", "descargas": "n", "actualizado": "que tiempo", "sin_internet": "", "internet": "tiempo",
    "aparato": "aparato nivel", "aparato_bajo": "aparato nivel", "cargada": "nivel", "bateria_baja": "nivel tiempo",
    "temporizador": "tiempo", "alarma": "que", "lluvia_pronto": "que", "volviste": "tiempo",
    "pausa": "tiempo app", "almuerzo": "tiempo", "cena": "tiempo", "tarde_noche": "tiempo", "madrugada": "tiempo", "agua_sola": "",
    **{tipo: _APP for tipo in ("terminal", "codigo", "navegador", "video", "juego", "chat", "oficina", "notas", "diseno",
                               "archivos", "musica", "otra")},
    "saltos": "n", "ventanas": "n", "tecleo": "", "fin_juego": "juego tiempo",
    "artista": "artista n", "repetida": "cancion n", "suena": "artista cancion", "artista_semana": "artista tiempo",
    "memoria": "nivel", "calor": "nivel",
    "teclas": "n", "record": "tiempo", "racha": "n", "ayer_menos": "ayer tiempo", "app_hoy": "app tiempo porcentaje",
    "app_semana": "app tiempo", "novedad": "app", "curioso": "", "chiste": "", "ocurrencia": "", "momento": "", "consejo": "",
    "resumen": "tiempo", "resumen_apps": "que", "resumen_musica": "artista", "resumen_teclas": "n", "resumen_ayer": "ayer",
    "en_app": "app tiempo cuando", "en_app_nada": "app cuando", "que_suena": "cancion artista", "nada_suena": "", "de_nada": "",
    "carino": "", "chao": "", "silencio": "", "habla": "", "ayuda": "",
}.items()}
