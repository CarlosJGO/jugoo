"""El pollito: cuadros PNG sacados de vídeo con ``libreto/pollito.py``."""
from shell.servicios.teclado.gatos import ESTADOS, available_cats, cargar_gato, cat_dir, cat_label


def test_the_chick_has_every_state_with_numbered_frames() -> None:
    assert "pollito" in available_cats() and cat_label("pollito") == "Pollito"
    pollito = cargar_gato(cat_dir("pollito"))
    for estado in ESTADOS:
        cuadros = pollito.estados[estado]
        assert [int(c.stem) for c in cuadros] == list(range(1, len(cuadros) + 1)), estado
    assert pollito.patas and pollito.recorre < 1  # sus alas: suben poco, o se despegan del cuerpo
    assert pollito.suelo == 1  # teclear no baja del borde de la barra


def test_the_chick_hatches_to_greet_and_ends_inside_the_egg() -> None:
    pollito = cargar_gato(cat_dir("pollito"))
    assert pollito.estados["saludar"][0].read_bytes() == pollito.estados["despedir"][-1].read_bytes()
