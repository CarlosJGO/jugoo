"""Genera las mascotas que falten en este equipo, o las que tengan su script cambiado.

    python3 libreto/generar.py [mascota que va primero]

Jugoo lo lanza al arrancar, en segundo plano. Las mascotas con script no se suben a git:
cada carpeta generada lleva un ``.gitignore`` que la oculta y dice de qué versión salió.
Se suben los originales (``idle/1`` y ``teclear`` de las que parten de un dibujo) y las
que no se pueden generar en otro equipo: el pollito y el explorador.

Escribe el nombre de cada una al terminarla.
"""
import fcntl, hashlib, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

LIBRETO = Path(__file__).resolve().parent
CAT = LIBRETO.parent/'shell/assets/cat'

def recetas():
    """Carpeta de cada mascota -> su script; lo dice la línea de uso del propio script."""
    r = {}
    for script in sorted(LIBRETO.glob('*.py')):
        uso = re.search(rf'libreto/{script.stem}\.py shell/assets/cat/keyboard/(\w+) \[estado', script.read_text(encoding='utf-8'))
        if uso: r[uso[1]] = script
    return r

def version(script):
    """Cambia si cambia el script o algo de ``libreto`` que use."""
    vistos, cola = {}, [script, LIBRETO/'zarpazo.py']
    while cola:
        f = cola.pop()
        if f in vistos or not f.is_file(): continue
        vistos[f] = f.read_bytes()
        cola += [LIBRETO/f'{n.decode()}.py' for n in re.findall(rb'^(?:from|import) (\w+)', vistos[f], re.M)]
    return hashlib.sha256(b''.join(vistos[f] for f in sorted(vistos))).hexdigest()

def marca(script): return f'# Generada por libreto/generar.py, no editar: {version(script)}\n*\n'

def al_dia(carpeta, script):
    try: return (carpeta/'.gitignore').read_text(encoding='utf-8') == marca(script)
    except OSError: return False

def generar(nombre, script, gatos, taller):
    """En una copia, y se cambia de golpe: la barra nunca ve una mascota a medias."""
    nueva, final = taller/nombre, gatos/nombre
    sello = marca(script)                                  # antes de dibujar: si el script cambia mientras, se repite
    if final.is_dir(): shutil.copytree(final, nueva)       # sus originales, y lo que haya añadido el usuario
    else: nueva.mkdir()
    for orden in ([script, nueva], [LIBRETO/'zarpazo.py', taller, nombre]):
        subprocess.run([sys.executable, *orden], check=True, capture_output=True, text=True)
    (nueva/'.gitignore').write_text(sello, encoding='utf-8')
    if final.is_dir(): final.rename(taller/f'{nombre}.vieja')
    nueva.rename(final)

def principal(primera=''):
    gatos, taller, fallos = CAT/'keyboard', CAT/'.taller', 0
    faltan = sorted(((n, s) for n, s in recetas().items() if not al_dia(gatos/n, s)), key=lambda r: r[0] != primera)
    for vieja in taller.glob('*.vieja'):                   # se apagó el equipo justo al cambiarla: ahí están sus originales
        if not (gatos/vieja.stem).exists(): vieja.rename(gatos/vieja.stem)
    shutil.rmtree(taller, ignore_errors=True)
    if not faltan: return 0
    taller.mkdir()
    with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as hilos:
        tareas = {hilos.submit(generar, n, s, gatos, taller): n for n, s in faltan}
        for t in as_completed(tareas):
            try: t.result(); print(tareas[t], flush=True)
            except (OSError, shutil.Error, subprocess.CalledProcessError) as e:
                fallos += 1; print(f'jugoo: no se pudo generar la mascota {tareas[t]}: {getattr(e, "stderr", None) or e}', file=sys.stderr, flush=True)
    shutil.rmtree(taller, ignore_errors=True)
    return 1 if fallos else 0

if __name__ == '__main__':
    os.nice(19)
    cerrojo = os.open(CAT, os.O_RDONLY); fcntl.flock(cerrojo, fcntl.LOCK_EX)       # uno a la vez; se suelta al salir
    sys.exit(principal(*sys.argv[1:2]))
