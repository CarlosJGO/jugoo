"""Buscar ajustes (``:inicio``) por nombre, apartado, descripción o página.

Los apartados («Sonido de inicio») también son resultados: sus ajustes suelen
llamarse solo «Activar» o «Archivo».
"""
from __future__ import annotations

from .texto import fold_search_text

_MAX = 40
# Se editan dentro de la tarjeta de otro ajuste: no tienen fila propia en Configuración.
CUBIERTOS = frozenset({'general.avatar_crop', 'general.machine_image_crop',
                       'pantalla.lock_wallpaper_path', 'sddm.background_path',
                       'barra.keyboard_cat_rotation', 'barra.keyboard_cat_rotation_minutes',
                       'barra.keyboard_cat_rotation_presses', 'barra.keyboard_cat_walk_minutes_max',
                       'barra.keyboard_cat_idle_seconds_max',
                       'barra.widget_scales_json', 'apariencia.window_border_base'})


def buscar_ajustes(catalogo: dict, texto: str) -> list[dict]:
    """Filas del buscador. Sin texto, las páginas de Configuración."""
    palabras = fold_search_text(texto).split()
    filas = []
    for pagina in catalogo.get('categories') or ():
        titulo = pagina.get('title') or ''
        nota = _nota(palabras, titulo, pagina.get('subtitle') or '')
        if nota is not None:
            filas.append((nota, _fila(pagina['id'], '', titulo, pagina.get('subtitle') or '')))
        if not palabras:
            continue
        apartados = set()
        for ajuste in pagina.get('settings') or ():
            if ajuste['key'] in CUBIERTOS:
                continue
            apartado = ajuste.get('section') or ''
            if apartado not in apartados:
                apartados.add(apartado)
                nota = _nota(palabras, apartado)
                if apartado and nota is not None:
                    filas.append((nota + 1, _fila(pagina['id'], ajuste['key'], apartado, titulo)))
            donde = ' → '.join(filter(None, (titulo, apartado)))
            nota = _nota(palabras, ajuste.get('label') or '', apartado, ajuste.get('description') or '', titulo)
            if nota is not None:
                filas.append((nota + 1, _fila(pagina['id'], ajuste['key'], ajuste.get('label') or '', donde)))
    filas.sort(key=lambda fila: fila[0])  # estable: a igual nota, el orden de Configuración
    return [fila for _nota_, fila in filas[:_MAX]]


def _nota(palabras: list[str], nombre: str, *resto: str) -> int | None:
    """Menor es mejor; None si falta alguna palabra. El nombre pesa más que el resto."""
    nombre, *resto = (fold_search_text(texto) for texto in (nombre, *resto))
    total = 0
    for palabra in palabras:
        if nombre.startswith(palabra):
            continue
        if any(parte.startswith(palabra) for parte in nombre.split()):
            total += 2
        elif palabra in nombre:
            total += 4
        else:
            lugar = next((i for i, texto in enumerate(resto) if palabra in texto), None)
            if lugar is None:
                return None
            total += 10 * (lugar + 1)
    return total


def _fila(pagina: str, clave: str, nombre: str, detalle: str) -> dict:
    return {'kind': 'setting', 'id': f'{pagina}\n{clave}', 'name': nombre, 'comment': detalle,
            'icon': 'preferences-system-symbolic' if clave else 'emblem-system-symbolic'}
