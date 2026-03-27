import pytest
from src.components.input import Button

@pytest.fixture
def button():
    return Button(pin_gpio=18, time=2)

def test_init(button, mock_gpio_module):
    # Comprobamos que use el modo BCM
    mock_gpio_module.setmode.assert_called_once_with(mock_gpio_module.BCM)

    # Comprobamos configuracion del boton: pin18, modo input, pull-up activo
    mock_gpio_module.setup.assert_called_once_with(
        18, 
        mock_gpio_module.IN, 
        pull_up_down=mock_gpio_module.PUD_UP # se pone el nombre porque en el codigo se pasa igual
    )

def test_configure_interrupt(button, mock_gpio_module):
    button.configurar_interrupcion(mock_gpio_module.FALLING, lambda: print("test"))
    mock_gpio_module.add_event_detect.assert_called_once_with(
        18,
        mock_gpio_module.FALLING,
        callback=lambda: print("test"),
        bouncetime=200
    )

def test_check_pulsed_success(button, mock_gpio_module, mocker):
    # Simulamos que el boton esta presionado
    mock_gpio_module.input.return_value = mock_gpio_module.LOW

    # Simulamos el tiempo
    mocker.patch("time.time", side_effect=[100.0, 103.0])

    # Se ha pulsado el tiempo suficiente
    assert button.comprobar_pulsacion() is True 

def test_check_pulsed_failed(button, mock_gpio_module, mocker):
    # Simulamos que el boton esta presionado
    mock_gpio_module.input.side_effect = [
        mock_gpio_module.LOW,  # Entra al bucle
        mock_gpio_module.HIGH  # Sale del bucle inmediatamente
    ]

    # Simulamos el tiempo
    mocker.patch("time.time", side_effect=[100.0, 100.5])

    # No se ha pulsado el tiempo suficiente
    assert button.comprobar_pulsacion() is False
    