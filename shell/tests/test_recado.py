"""`jugoo action …` le pasa la orden al Jugoo abierto; sin ninguno, no ocupa su nombre."""
import subprocess
import sys

_GUION = '''
import subprocess, sys
from gi.repository import Gio
bus = Gio.TestDBus.new(Gio.TestDBusFlags.NONE)
bus.up()
from shell.recado import dar_recado
ID = "com.jugoo.Prueba"
assert dar_recado(["jugoo", "action", "ask"], ID) is None
ABIERTO = """
from gi.repository import Gio
app = Gio.Application(application_id="com.jugoo.Prueba", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
def orden(app, linea):
    print(*linea.get_arguments()[1:], flush=True)
    return 2
app.connect("command-line", orden)
app.hold()
app.register(None)
print("listo", app.get_is_remote(), flush=True)
app.run(None)
"""
otro = subprocess.Popen([sys.executable, "-c", ABIERTO], stdout=subprocess.PIPE, text=True)
try:
    assert otro.stdout.readline() == "listo False\\n"  # el nombre seguía libre
    assert dar_recado(["jugoo", "action", "bluetooth-connect", "AA:BB"], ID) == 2
    lineas = [otro.stdout.readline(), otro.stdout.readline()]
    assert "action bluetooth-connect AA:BB\\n" in lineas, lineas
finally:
    otro.kill()
    bus.stop()
print("bien")
'''


def test_the_order_reaches_the_open_shell_with_its_exit_code():
    hecho = subprocess.run([sys.executable, "-c", _GUION], capture_output=True, text=True, timeout=30)
    assert hecho.stdout.strip().endswith("bien"), hecho.stderr
