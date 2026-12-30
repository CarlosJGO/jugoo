"""Las mascotas con script se suben a git ya dibujadas con ``libreto/generar.py``."""
import subprocess
import sys
from pathlib import Path

import pytest

from shell.servicios.teclado import gatos

LIBRETO = Path(__file__).parents[2] / "libreto"
sys.path.insert(0, str(LIBRETO))
import generar  # noqa: E402

SCRIPT = '''"""python3 libreto/uno.py shell/assets/cat/keyboard/Uno_svg [estado…]"""
import sys
import comun
from pathlib import Path
d = Path(sys.argv[1]) / "bailar"; d.mkdir(exist_ok=True); (d / "1.svg").write_text(comun.DIBUJO)
'''


@pytest.fixture
def taller(tmp_path, monkeypatch):
    libreto, cat = tmp_path / "libreto", tmp_path / "cat"
    libreto.mkdir()
    (libreto / "uno.py").write_text(SCRIPT)
    (libreto / "comun.py").write_text("DIBUJO = 'a'\n")
    (libreto / "zarpazo.py").write_text("")
    (cat / "keyboard/Uno_svg/idle").mkdir(parents=True)
    (cat / "keyboard/Uno_svg/idle/1.svg").write_text("original")
    monkeypatch.setattr(generar, "LIBRETO", libreto)
    monkeypatch.setattr(generar, "CAT", cat)
    return tmp_path


def test_draws_what_is_missing_or_changed_and_keeps_the_originals(taller, capsys):
    gato = taller / "cat/keyboard/Uno_svg"
    assert generar.principal() == 0 and capsys.readouterr().out == "Uno_svg\n"
    assert (gato / "bailar/1.svg").read_text() == "a" and (gato / "idle/1.svg").read_text() == "original"
    assert generar.principal() == 0 and capsys.readouterr().out == ""  # up to date
    (taller / "libreto/comun.py").write_text("DIBUJO = 'bb'\n")  # something its script imports
    assert generar.principal() == 0 and (gato / "bailar/1.svg").read_text() == "bb"
    assert (gato / "idle/1.svg").read_text() == "original" and not (taller / "cat/.taller").exists()


def test_a_broken_script_leaves_the_pet_as_it_was(taller, capsys):
    gato = taller / "cat/keyboard/Uno_svg"
    (taller / "libreto/comun.py").write_text("raise SystemExit('roto')\n")
    assert generar.principal() == 1 and "roto" in capsys.readouterr().err
    assert [p.name for p in gato.iterdir()] == ["idle"]


def test_originals_survive_a_power_cut_in_the_middle_of_the_swap(taller):
    gato = taller / "cat/keyboard/Uno_svg"
    (taller / "cat/.taller").mkdir()
    gato.rename(taller / "cat/.taller/Uno_svg.vieja")
    assert generar.principal() == 0 and (gato / "idle/1.svg").read_text() == "original"


def test_every_pet_is_in_git_or_has_a_recipe():
    recetas = generar.recetas()
    assert {s.name for s in LIBRETO.glob("*.py") if ".principal()\n" in s.read_text() and s.name != "generar.py"} <= {s.name for s in recetas.values()}
    subidos = subprocess.run(["git", "ls-files", "shell/assets/cat/keyboard/*/idle/1.*"], cwd=LIBRETO.parent, capture_output=True, text=True, check=True).stdout
    for carpeta in gatos.cats_root().iterdir():
        assert carpeta.name in recetas or f"/{carpeta.name}/" in subidos


def test_every_pet_matches_its_script():
    viejas = [n for n, s in generar.recetas().items() if not generar.al_dia(generar.CAT / "keyboard" / n, s)]
    assert not viejas, "python3 libreto/generar.py"
