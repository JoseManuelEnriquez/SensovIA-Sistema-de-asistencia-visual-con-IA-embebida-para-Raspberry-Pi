import pytest

from components.input import InputInterface
from components.events import EventType

# =================================================================
# FIXTURES
# =================================================================

@pytest.fixture
def mock_handler(mocker):
    """Cola de eventos mockeada."""
    return mocker.MagicMock()

@pytest.fixture
def mock_button_class(mocker):
    """Intercepta la clase Button antes de que InputInterface la instancie."""
    return mocker.patch("components.input.input_interface.Button", autospec=True)

@pytest.fixture
def interface(mock_button_class, mock_handler):
    """Instancia InputInterface con Button y cola mockeados."""
    return InputInterface(mock_handler)


# =================================================================
# TEST __init__
# =================================================================

class TestInit:

    def test_instancia_tres_botones(self, interface, mock_button_class):
        assert mock_button_class.call_count == 3

    def test_pines_correctos(self, interface, mock_button_class):
        calls = mock_button_class.call_args_list
        assert calls[0].kwargs['pin_gpio'] == 17  # sleep
        assert calls[1].kwargs['pin_gpio'] == 27  # vol up
        assert calls[2].kwargs['pin_gpio'] == 22  # vol down

    def test_tiempos_correctos(self, interface, mock_button_class):
        calls = mock_button_class.call_args_list
        assert calls[0].kwargs['time'] == 2  # sleep requiere pulsacion larga
        assert calls[1].kwargs['time'] == 0  # vol up instantaneo
        assert calls[2].kwargs['time'] == 0  # vol down instantaneo

    def test_configura_tres_interrupciones(self, interface, mock_button_class):
        instance = mock_button_class.return_value
        assert instance.configure_interrupt.call_count == 3

    def test_callbacks_mapeados_correctamente(self, interface, mock_button_class):
        instance = mock_button_class.return_value
        calls = instance.configure_interrupt.call_args_list

        expected_callbacks = [
            interface._callback_sleep,
            interface._callback_vol_up,
            interface._callback_vol_down,
        ]
        for i, expected in enumerate(expected_callbacks):
            actual = calls[i].args[1]
            assert actual == expected


# =================================================================
# TEST callbacks — cadena completa callback → cola → evento correcto
# =================================================================

class TestCallbacks:

    def test_callback_sleep_envia_toggle_state(self, interface, mock_handler):
        mock_handler.put.reset_mock()
        interface._callback_sleep()
        assert mock_handler.put.call_count == 1
        event = mock_handler.put.call_args.args[0]
        assert event.type == EventType.TOGGLE_STATE

    def test_callback_vol_up_envia_vol_up(self, interface, mock_handler):
        mock_handler.put.reset_mock()
        interface._callback_vol_up()
        assert mock_handler.put.call_count == 1
        event = mock_handler.put.call_args.args[0]
        assert event.type == EventType.VOL_UP

    def test_callback_vol_down_envia_vol_down(self, interface, mock_handler):
        mock_handler.put.reset_mock()
        interface._callback_vol_down()
        assert mock_handler.put.call_count == 1
        event = mock_handler.put.call_args.args[0]
        assert event.type == EventType.VOL_DOWN

    def test_cola_cerrada_no_propaga_excepcion(self, interface, mock_handler):
        """Si la cola está cerrada, el evento se descarta sin lanzar excepcion."""
        mock_handler.put.side_effect = ValueError("Cola cerrada")
        interface._callback_sleep()  # no debe lanzar