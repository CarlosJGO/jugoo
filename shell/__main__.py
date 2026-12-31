import ctypes
import sys


def set_process_name(name: str) -> None:
    libc = ctypes.CDLL(None)
    libc.prctl(15, name.encode(), 0, 0, 0)


set_process_name("jugoo")


# The systemd unit of older versions still asks for it: without this it would open a whole Jugoo.
if "--task-watcher" in sys.argv[1:]:
    raise SystemExit(0)

if "--hyprlock" in sys.argv[1:]:
    from .runtime_paths import settings_path
    from .servicios.energia.lock_wallpaper import run_hyprlock, settings_for_lock
    from .settings.schema import build_settings_catalog
    from .settings.store import SettingsStore

    store = SettingsStore(settings_path(), catalog=build_settings_catalog())
    store.load()
    mode, path = settings_for_lock(store.get)
    raise SystemExit(run_hyprlock(mode=mode, fixed_path=path))

if "--qt-center" in sys.argv[1:]:
    from .qt.__main__ import main as qt_center_main

    raise SystemExit(qt_center_main())

if "--reparar" in sys.argv[1:]:
    from .autorreparar import main as reparar_main

    raise SystemExit(reparar_main())

# Los atajos de Hyprland pasan por aquí: con Jugoo ya abierto basta con darle el recado,
# sin cargar el resto (un segundo). SDDM se aplica en su propio proceso, en app.main.
if sys.argv[1:2] == ["action"] and sys.argv[2:3] not in ([], ["list"], ["sddm-apply"], ["sddm-restore"]):
    from .recado import dar_recado

    if (estado := dar_recado(sys.argv)) is not None:
        raise SystemExit(estado)

# Sin GObject/PyQt6 la barra no carga: abre instalar.sh en vez de morir en un import.
from .autorreparar import comprobar_antes_de_cargar

comprobar_antes_de_cargar()

from .app import main

#Jugoo
if __name__ == "__main__":
    main()