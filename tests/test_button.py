import pytest
from unittest.mock import ANY

from components.input.button import Button

# =================================================================
# FIXTURES
# =================================================================

@pytest.fixture
def button(mock_gpio_module):
    """Instancia Button con GPIO mockeado y mock reseteado."""
    mock_gpio_module.reset_mock()
    return Button(pin_gpio=18, time=2)


# =================================================================
# TEST __init__
# =================================================================

class TestInit:

    def test_configura_modo_bcm(self, button, mock_gpio_module):
        mock_gpio_module.setmode.assert_called_once_with(mock_gpio_module.BCM)

    def test_configura_pin_pull_up(self, button, mock_gpio_module):
        mock_gpio_module.setup.assert_called_once_with(
            18,
            mock_gpio_module.IN,
            pull_up_down=mock_gpio_module.PUD_UP
        )

    def test_estado_inicial_callback_none(self, button):
        assert button._callback is None

    def test_pin_gpio_fuera_de_rango_lanza_value_error(self, mock_gpio_module):
        with pytest.raises(ValueError, match="Valor de pin_gpio erróneo"):
            Button(pin_gpio=0, time=0)

    def test_tiempo_negativo_lanza_value_error(self, mock_gpio_module):
        with pytest.raises(ValueError, match="Valor del tiempo no puede ser negativo."):
            Button(pin_gpio=2, time=-1)


# =================================================================
# TEST configure_interrupt
# =================================================================

class TestConfigureInterrupt:

    def test_registra_interrupcion_correctamente(self, button, mock_gpio_module):
        mock_gpio_module.reset_mock()
        callback = lambda: None
        button.configure_interrupt(mock_gpio_module.FALLING, callback)

        mock_gpio_module.add_event_detect.assert_called_once_with(
            18,
            mock_gpio_module.FALLING,
            callback=ANY,
            bouncetime=200
        )

    def test_edge_invalido_lanza_value_error(self, button, mock_gpio_module):
        with pytest.raises(ValueError, match="El parametro edge no es correcto."):
            button.configure_interrupt(None, lambda: None)

    def test_callback_se_asigna(self, button, mock_gpio_module):
        cb = lambda: None
        button.configure_interrupt(mock_gpio_module.FALLING, cb)
        assert button._callback == cb


# =================================================================
# TEST check_pulsed
# =================================================================

class TestCheckPulsed:

    def test_time_cero_siempre_valida(self, mock_gpio_module):
        """Con time=0 cualquier pulsacion es valida sin medir tiempo."""
        mock_gpio_module.reset_mock()
        b = Button(pin_gpio=18, time=0)
        assert b.check_pulsed() is True

    def test_pulsacion_suficiente_retorna_true(self, button, mock_gpio_module, mocker):
        mock_gpio_module.input.return_value = mock_gpio_module.LOW
        mocker.patch("time.time", side_effect=[100.0, 103.0])
        assert button.check_pulsed() is True

    def test_pulsacion_insuficiente_retorna_false(self, button, mock_gpio_module, mocker):
        mock_gpio_module.input.side_effect = [
            mock_gpio_module.LOW,   # entra al bucle
            mock_gpio_module.HIGH   # sale inmediatamente
        ]
        mocker.patch("time.time", side_effect=[100.0, 100.0, 100.1, 100.1, 100.0, 100.1])
        assert button.check_pulsed() is False