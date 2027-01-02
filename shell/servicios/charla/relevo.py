"""«Pásame con Luffy»: cambia la mascota de la barra por la que le piden, y es la nueva la que contesta."""
from __future__ import annotations

import random
import re
from typing import Any, Callable

from gi.repository import GLib

from ..hilo.entender import dedazos
from ..recordatorios.entender import llano
from ..teclado.gatos import OTRA_HABLANDO, available_cats, nombres
from .repertorio import limpiar

_CADA_MS = 900  # el humo del relevo dura 720
_VUELTAS = 20  # si no llega (está paseando, hay algo en pantalla completa…), contesta igual

_QUIEN = r"(?P<quien>\w+(?: \w+){0,3}?)"
_ANTES = (r"(?:(?:hola|buenas|holi|listo|ok|no|mejor|ahora|entonces|y|ya) )*(?:(?:me )?(?:puedes|podrias|podemos|puede|quiero que|quisiera que|necesito que|"
          r"me gustaria que|hazme el favor de|te importaria|sera que) )?(?:me )?")
_LUEGO = r"(?: (?:por favor|porfa|ahora(?: mismo)?|ya|un (?:rato|ratico|ratito|momento|momentico|segundo)|de nuevo|otra vez|hoy|gracias|al telefono|en la linea|de una|pues|mejor|rapido|si puedes))*"
_HABLAR = r"(?:hablar(?:le)?|charlar|conversar|platicar|chatear|estar|trabajar|quedarme|seguir|volver)"
_QUIERO = r"(?:quiero|quisiera|querria|necesito|deseo|prefiero|me gustaria|me provoca|tengo ganas de|tengo que|vengo a|puedo|podria|dejame|dejeme|se puede|es posible)"
# Aquí solo puede querer otra mascota: si el nombre no existe, se le dice.
_CLARO = (rf"(?:pasa|pase|pasar|comunica|comunique|comunicar|conecta|conecte|conectar|enlaza|enlazar)(?:me|s|nos)? (?:(?:al telefono|en la linea|ya|ahora|otra vez|de nuevo|un momento) )?con {_QUIEN}",)
# Aquí, solo si es el nombre de una; aguanta un dedazo.
_HABLANDO = (
    rf"{_QUIERO} {_HABLAR} (?:un (?:rato|momento) )?(?:con|a) {_QUIEN}", rf"{_HABLAR} con {_QUIEN}", rf"(?:hablemos|vamos|sigamos|volvamos) con {_QUIEN}",
    rf"(?:(?:que|dile que|dile a {_QUIEN.replace('quien', 'quien2')} que) )?(?:venga|salga|vuelva|aparezca|entre|conteste|hable|pase|regrese|se ponga)(?: {_QUIEN})?",
)
# Y aquí el nombre, tal cual: son palabras que sirven para muchas otras cosas.
_SUELTO = (
    rf"(?:quiero|necesito|prefiero|extrano|echo de menos) (?:(?:ver )?a )?{_QUIEN}", rf"con {_QUIEN}", rf"(?:ahora|le toca|turno) (?:a|de) {_QUIEN}",
    rf"(?:llama|llamame|trae|traeme|traer|saca|sacame|invoca|invocame|despierta|despiertame|manda|mandame|invita|convoca|elige|escoge|pon|ponme|poner|ponerme|dame|muestrame|presentame|busca|buscame) a {_QUIEN}",
    rf"(?:trae|traeme|saca|invoca|elige|escoge|pon|ponme|dame) {_QUIEN}",
    rf"(?:cambia|cambiar|cambiate|cambiame|cambiala|cambialo|cambiemos|conviertete|convertirte|transformate|transformarte|vuelvete|volver|vuelve|pasa|pasate|pasemos|te cambio) (?:a|en|por|al) {_QUIEN}",
    rf"(?:ven|sal|aparece|vuelve|regresa|despierta) {_QUIEN}", rf"{_QUIEN} (?:ven|ven aca|sal|aparece|vuelve|regresa|te (?:necesito|invoco|extrano|elijo)|yo te elijo)",
    rf"yo te elijo {_QUIEN}", rf"(?:dime|di|cuentame|habla|hablame|contesta|responde)(?: (?:algo|una cosa|tu))? {_QUIEN}", rf"{_QUIEN} (?:donde|en donde) (?:esta|estas|anda|andas)",
    rf"(?:donde|en donde) (?:esta|estas|anda|andas) {_QUIEN}", rf"(?:esta|anda|estara|se encuentra|anda por ahi|esta por ahi|estara por ahi) {_QUIEN}(?: (?:por )?(?:ahi|aqui|aca|alli|disponible|en casa|despiert[oa]|ocupad[oa]))?",
)
_PATRONES = tuple((re.compile(_ANTES + patron + _LUEGO), nivel) for nivel, patrones in ((2, _CLARO), (1, _HABLANDO), (0, _SUELTO), (-1, (_QUIEN,))) for patron in patrones)
_TITULO = re.compile(r"(?:(?:el|la|los|las|un|una|mi|senor|senora|don|dona|doctor|personaje|mascota|gat[oa]) )+(?=\w)")
_CUALQUIERA = re.compile(r"(?:alguien(?: (?:mas|distint[oa]|diferente|nuev[oa]))?|otr[oa](?: (?:mascota|personaje|persona|gat[oa]))?|cualquier(?:a|(?: otr[oa])?)|quien (?:sea|quieras)|(?:el|la) que (?:sea|quieras))")


def quien_es(pedido: str, dedazo: bool = False) -> tuple[str, bool] | None:
    """(carpeta, si es su otra forma) de la mascota que se llama así, o que casi."""
    todas = {}
    for carpeta in available_cats():
        suyo, otro = nombres(carpeta)[0], nombres(carpeta, True)[0]
        for nombre in nombres(carpeta):
            todas.setdefault(llano(nombre), (carpeta, nombre == otro != suyo))
    sin_titulo = _TITULO.sub("", pedido)
    for dicho in (pedido, sin_titulo):
        if dicho in todas:
            return todas[dicho]
    if not dedazo or len(sin_titulo) < 4:
        return None
    lejos, nombre = min(((dedazos(sin_titulo, n), n) for n in todas if len(n) >= 4), default=(9, ""))
    return todas[nombre] if lejos <= (1 if len(nombre) < 7 else 2) else None


class Relevo:
    """``gato`` es el de la barra; ``elegir`` guarda la mascota en Configuración; ``decir`` es ``Charla.responder``."""

    def __init__(self, gato: Any, *, elegir: Callable[[str], Any], decir: Callable[..., None]) -> None:
        self._gato, self._elegir, self._decir = gato, elegir, decir
        self._source = self._vueltas = 0
        self._destino, self._otra, self._tema, self._datos = "", False, "", {}
        self._llego = False

    def close(self) -> None:
        if self._source:
            GLib.source_remove(self._source)
            self._source = 0

    def pedir(self, frase: str) -> tuple[bool, str | None]:
        texto = limpiar(llano(frase))
        for patron, nivel in _PATRONES:
            if not (dicho := patron.fullmatch(texto)):
                continue
            grupos = dicho.groupdict()
            pedido = grupos.get("quien") or grupos.get("quien2")
            if not pedido:
                continue
            quien = quien_es(pedido, dedazo=nivel > 0) or quien_es(pedido.partition(" y ")[0])  # «Krampus y Santa» son uno
            if quien and nivel < 0 and self._esta() == quien[0]:
                return False, None  # solo la está llamando
            if quien:
                self._pasar(*quien)
                return True, None
            if nivel and _CUALQUIERA.fullmatch(pedido):
                otras = [c for c in available_cats() if c != self._esta()]
                if otras:
                    self._pasar(random.choice(otras), False)
                    return True, None
            if nivel == 2:
                algunas = random.sample(available_cats(), min(3, len(available_cats())))
                self._decir("relevo_nadie", algunas=", ".join(nombres(c)[0] for c in algunas))
                return True, None
        return False, None

    def _esta(self) -> str:
        return self._gato.gato.carpeta.name

    def _pasar(self, carpeta: str, otra: bool) -> None:
        self.close()
        if self._esta() == carpeta and self._gato.animador.otra == otra:
            self._decir("relevo_ya")
            return
        self._destino, self._otra, self._vueltas = carpeta, otra, 0
        self._tema, self._datos = "relevo", {"antes": next(iter(self._gato.nombres), "")}
        if self._esta() != carpeta:
            self._gato.poner(carpeta)
            self._elegir(carpeta)
            self._llego = self._esta() == carpeta
            self._source = GLib.timeout_add(_CADA_MS, self._presentarse)
        else:
            self._llego = True
            if self._presentarse():
                self._source = GLib.timeout_add(_CADA_MS, self._presentarse)

    def _presentarse(self) -> bool:
        """Cuando ya se ha ido el humo y está en la forma que le pidieron, contesta."""
        self._vueltas += 1
        gato = self._gato
        if self._vueltas < _VUELTAS:
            if self._esta() != self._destino:
                return True
            if not self._llego:
                self._llego = True  # acaba de llegar de un paseo: aún hay humo
                return True
            if gato.cambiando:
                return True
            if gato.animador.otra != self._otra and gato.gato.tiene(OTRA_HABLANDO) and gato.transformar():
                return True
        if self._otra and not gato.gato.tiene(OTRA_HABLANDO) and not gato.animador.otra:
            # Su otra forma no habla: se despide esta y luego cambia.
            self._decir("relevo_otra", otro=nombres(self._destino, True)[0])
            self._vueltas = 0
            self._source = GLib.timeout_add(_CADA_MS, self._ceder)
            return False
        self._decir(self._tema, **self._datos)
        self._source = 0
        return False

    def _ceder(self) -> bool:
        self._vueltas += 1
        if self._gato.habla and self._vueltas < _VUELTAS:
            return True
        self._source = 0
        if self._esta() == self._destino and not self._gato.animador.otra:
            self._gato.transformar()
        return False
