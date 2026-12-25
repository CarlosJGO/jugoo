"""El botón o atajo que abre Configuración o la búsqueda también las cierra."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from shell.app import ShellApplication


@pytest.mark.parametrize("metodo,vista", [("toggle_settings", "settings"), ("toggle_launcher", "search")])
def test_segunda_pulsacion_cierra(metodo, vista):
    abierta = []
    centro = Mock(showing=lambda v: v in abierta, hide=Mock(side_effect=abierta.clear),
                  toggle=Mock(side_effect=lambda view, **_: abierta.append(view)))
    # close_pickers esconde el centro, como de verdad.
    app = SimpleNamespace(qt_center=centro, ai_prompt_controller=Mock(), steam_controller=Mock(),
                          applications_controller=Mock(), control_center_controller=Mock(),
                          pickers_controller=Mock(close_pickers=Mock(side_effect=abierta.clear)))
    getattr(ShellApplication, metodo)(app)
    assert abierta == [vista]
    getattr(ShellApplication, metodo)(app)
    assert abierta == [] and centro.toggle.call_count == 1
