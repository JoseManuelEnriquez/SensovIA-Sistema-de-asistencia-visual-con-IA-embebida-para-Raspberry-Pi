import pytest
from src.components.input import Button

@pytest.fixture
def button():
    return Button(pin_gpio=18, time=2)

def test_init_btn(button, mock_gpio_module):
    # Comprobamos que use el modo BCM
    mock_gpio_module.setmode.assert_called_once_with(mock_gpio_module.BCM)

    # Comprobamos configuracion del boton: pin18, modo input, pull-up activo
    mock_gpio_module.setup.assert_called_once()
    mock_gpio_module.setup.assert_called_once_with(
        18, 
        mock_gpio_module.IN, 
        pull_up_down=mock_gpio_module.PUD_UP # se pone el nombre porque en el codigo se pasa igual
    )