import pytest

# =================================================================
# FIXTURES
# =================================================================

@pytest.fixture
def mock_handler(mocker):
    handler = mocker.MagicMock() # No hace falta que sea un mock de EventHandler
    return handler

@pytest.fixture
def mock_button_class(mocker):
    """
    Este fixture intercepta la clase Button ANTES de que la 
    interfaz la use.
    """
    return mocker.patch("components.input.input_interface.Button", autospec=True)

# =================================================================
# TESTS: INPUT_INTERFACE
# =================================================================

'''
NOTA!!: Los botones instanciados por el constructor de InputInterface son realmente
mockers, concretamente, el fixture mock_button_class. Nos permitira ver si se han llamado
a las funciones necesarias y sus argumentos.
'''

def test_interface_init(mock_button_class, mock_handler):
    """Verifica que la interfaz configure los botones correctamente."""
    
    from components.input import InputInterface

    interface = InputInterface(mock_handler)

    # Comprueba que se han instanciado 3 botones
    assert mock_button_class.call_count == 3 

    # Obtenemos la lista de todas las llamadas al constructor de Button
    creation_calls = mock_button_class.call_args_list

    # Verificamos los pines en el orden en que se instancian en el __init__
    assert creation_calls[0].kwargs['pin_gpio'] == 3  # Sleep
    assert creation_calls[1].kwargs['pin_gpio'] == 4  # Vol Up
    assert creation_calls[2].kwargs['pin_gpio'] == 5  # Vol Down

    assert creation_calls[0].kwargs['time'] == 2  # Sleep tiene 2 segundos
    assert creation_calls[1].kwargs['time'] == 0  # Vol Up tiene 0
    assert creation_calls[2].kwargs['time'] == 0  # Vol Down tiene 0

    # Comprobamos que se han llamado 3 veces a configure_interrupt
    instance_button = mock_button_class.return_value 
    assert instance_button.configure_interrupt.call_count == 3

    # Verificamos que se pasaron los callbacks correctos a configure_interrupt
    interrupt_calls = instance_button.configure_interrupt.call_args_list

    # Comprobamos que se mapean bien todas las funciones segun el boton
    callback_map = [
        interface._InputInterface__callback_sleep,
        interface._InputInterface__callback_vol_up,
        interface._InputInterface__callback_vol_down,
    ]

    for i, expected_func in enumerate(callback_map):
        actual_callback = interrupt_calls[i].args[1]
        assert actual_callback == expected_func


def test_interface_callbacks_logic(mock_handler, mock_button_class):
    """Verifica la cadena completa: Callback -> Handler -> Evento Correcto."""
    
    from components.input import InputInterface
    from components.events import EventType
    
    interface = InputInterface(mock_handler)
    
    # Diccionario para mapear el método privado con el resultado esperado
    tests = [
        (interface._InputInterface__callback_sleep, EventType.TOGGLE_STATE),
        (interface._InputInterface__callback_vol_up, EventType.VOL_UP),
        (interface._InputInterface__callback_vol_down, EventType.VOL_DOWN),
    ]

    for callback, expected_type in tests:
        mock_handler.receive_event.reset_mock() # Limpiamos para cada iteración
        callback()
        
        assert mock_handler.receive_event.call_count == 1 # Se ha llamado una vez

        event = mock_handler.receive_event.call_args.args[0] # Tipo de evento
        assert event.type == expected_type
