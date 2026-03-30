import pytest
import sys
from src.components.input import Button
from src.components.input import InputInterface

@pytest.fixture(scope="session", autouse=True)
def mock_gpio_module(session_mocker):
    """
    Crea un mock del módulo RPi.GPIO para toda la sesión de tests.
    'session_mocker' es la versión de 'mocker' para scope de sesión.
    Con esto simulamos todo el HAL de GPIO.
    """
    # Creamos el objeto mock
    mock_gpio = session_mocker.MagicMock()
    
    # Inyectamos el mock en el registro de módulos de Python
    sys.modules["RPi.GPIO"] = mock_gpio
    
    yield mock_gpio

@pytest.fixture
def button():
    return Button(pin_gpio=18, time=2)

@pytest.fixture
def input_interface():
    return InputInterface()