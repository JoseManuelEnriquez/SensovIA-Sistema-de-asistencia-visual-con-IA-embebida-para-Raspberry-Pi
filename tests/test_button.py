import pytest
from unittest.mock import ANY
# =================================================================
# FIXTURES
# =================================================================

@pytest.fixture
def button(mock_gpio_module):
   from components.input.button import Button # Necesario para que lea el sys.module parcheado por mock_gpio_module
   mock_gpio_module.reset_mock()
   return Button(pin_gpio=18, time=2)

# =================================================================
# TESTS: BUTTON
# =================================================================

def test_button_init(button, mock_gpio_module):
    # Comprobamos que use el modo BCM
    mock_gpio_module.setmode.assert_called_once_with(mock_gpio_module.BCM)

    # Comprobamos configuracion del boton: pin18, modo input, pull-up activo
    mock_gpio_module.setup.assert_called_once_with(
        18, 
        mock_gpio_module.IN, 
        pull_up_down=mock_gpio_module.PUD_UP # se pone el nombre porque en el codigo se pasa igual
    )

    from components.input.button import Button
    with pytest.raises(ValueError, match="Valor de pin_gpio erróneo"):
        Button(0,0) # pin_gpio erroneo
    
    with pytest.raises(ValueError, match="Valor del tiempo no puede ser negativo."):
        Button(2, -1)

def test_button_configure_interrupt(mock_gpio_module):
    from components.input.button import Button
   
    local_button = Button(pin_gpio=18, time=2)
    
    mock_gpio_module.reset_mock()

    local_button.configure_interrupt(mock_gpio_module.FALLING, lambda: print("test"))
    mock_gpio_module.add_event_detect.assert_called_once_with(
        18,
        mock_gpio_module.FALLING,
        callback=ANY,
        bouncetime=200
    )

    with pytest.raises(ValueError, match="El parametro callback debe de estar inicializado."):
        local_button.configure_interrupt(mock_gpio_module.FALLING, None)

    with pytest.raises(ValueError, match="El parametro edge no es correcto."):
        local_button.configure_interrupt(None, lambda: print("test"))

def test_button_check_pulsed_success(button, mock_gpio_module, mocker):
    # Simulamos que el boton esta presionado
    mock_gpio_module.input.return_value = mock_gpio_module.LOW

    # Simulamos el tiempo
    mocker.patch("time.time", side_effect=[100.0, 103.0])

    # Se ha pulsado el tiempo suficiente
    assert button.check_pulsed() is True 

def test_button_check_pulsed_failed(button, mock_gpio_module, mocker):
    # Simulamos que el boton esta presionado
    mock_gpio_module.input.side_effect = [
        mock_gpio_module.LOW,  # Entra al bucle
        mock_gpio_module.HIGH  # Sale del bucle inmediatamente
    ]

    # Simulamos el tiempo
    mocker.patch("time.time", side_effect=[100.0, 100.0, 100.1, 100.1,100.0, 100.1])

    # No se ha pulsado el tiempo suficiente
    assert button.check_pulsed() is False



 
