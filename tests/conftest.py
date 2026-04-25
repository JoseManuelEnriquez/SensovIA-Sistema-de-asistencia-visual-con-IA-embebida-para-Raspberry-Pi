import pytest
import sys
from unittest.mock import MagicMock

# Mock a nivel de módulo — activo antes de cualquier import de pytest
_mock_gpio = MagicMock()
sys.modules["RPi.GPIO"] = _mock_gpio

@pytest.fixture(scope="session", autouse=True)
def mock_gpio_module():
    _mock_gpio.reset_mock()  # limpiamos entre sesiones
    yield _mock_gpio