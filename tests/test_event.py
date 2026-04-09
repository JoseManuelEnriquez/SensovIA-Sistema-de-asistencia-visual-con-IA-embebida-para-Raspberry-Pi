import pytest
import time
from queue import Empty

# =================================================================
# FIXTURES
# =================================================================

# Simulamos el objeto detector del event_handler
@pytest.fixture 
def detector(mocker):
    mocker_class = mocker.patch('components.events.event_handler.Detector', autospec=True)
    return mocker_class.return_value # Necesario para que devuelva una instancia del objeto

# Simulamos el objeto AlertController del event_handler
@pytest.fixture
def controller(mocker):
    mocker_class = mocker.patch('components.events.event_handler.AlertController', autospec=True)
    return mocker_class.return_value

# fixture para cuando no quiera crear en la funcion test un objeto EventHandler
@pytest.fixture
def handler(detector, controller):
    from components.events.event_handler import EventHandler
    return EventHandler(detector, controller)

# =================================================================
# FUNCIONES TESTS DE EVENT_HANDLER
# =================================================================

def test_handler_init(handler, detector, controller):
    """Verifica que el handler esta en el estado inicial correcto"""
    assert handler._EventHandler__detector == detector
    assert handler._EventHandler__alert_controller == controller
    assert handler._EventHandler__state == True
    assert handler._EventHandler__repetition_threshold == 10
    assert handler._EventHandler__last_time == 0

def test_handler_state_on(handler):
    handler.state_on()
    assert handler._EventHandler__state == True

def test_handler_state_sleep(handler):
    handler.state_sleep()
    assert handler._EventHandler__state == False 

def test_handler_receive_event(handler):
    from components.events.events import Event
    from components.events.event_type import EventType

    event = Event(EventType.TOGGLE_STATE, None)

    handler.receive_event(event)

    queue = handler._EventHandler__event_queue

    assert queue.qsize() == 1
    assert queue.get() == event

def test_handler_manage_event(handler, mocker):
    # 1. Mock para simular las funciones
    mock_toggle = mocker.patch('components.events.event_handler.EventHandler._event_toggle_state')
    mock_volume = mocker.patch('components.events.event_handler.EventHandler._event_volume')
    mock_detection = mocker.patch('components.events.event_handler.EventHandler._event_detection')
    
    from components.events.events import Event
    from components.events.event_type import EventType
    
    # 2. Comprobamos cuando la cola esta vacia. Tiene un bloque try/except para la excepcion Empty, 
    # por lo que no deberia de saltar nada
    handler.manage_event()

    # 3. Definimos los eventos que vamos a insertar y manejar 
    eventos = [
        Event(EventType.TOGGLE_STATE, None),
        Event(EventType.VOL_UP, None),
        Event(EventType.VOL_DOWN, None),
        Event(EventType.DETECTION, None),
    ]

    for e in eventos:
        handler.receive_event(e)
        
    '''
    Al usar queue de multiprocessing, al insertar serializa los datos por lo que tarda un tiempo
    Como estamos en un ambiente de prueba, va tan rapido que no da tiempo y da error porque get_noawait(),
    intenta obtener un evento pero ve que esta vacio porque no dio tiempo a insertarlo
    '''
    time.sleep(0.1)

    for _ in range(len(eventos)+1): # Llamamos a manage_event tantas veces como eventos hayamos insertado
        handler.manage_event()

    # 4. Verificamos si al hacer las 4 llamadas manage_event, se llaman a las funciones que quiero
    mock_toggle.assert_called_once()

    assert mock_volume.call_count == 2
    mock_volume.assert_any_call(EventType.VOL_UP)
    mock_volume.assert_any_call(EventType.VOL_DOWN)

    mock_detection.assert_called_once_with(None)

def test_handler_event_toggle_state(handler, detector, controller):
    '''Verificamos el comportamiento de la funcion que maneja un evento TOGGLE_STATE'''
    
    # 1. Comprobamos que Estado Actual ON => Estado Sleep
    handler.state_on() # Esta funcion ya esta comprobada
    
    handler._event_toggle_state()
    detector.state_sleep.assert_called_once()
    controller.state_sleep.assert_called_once()
    assert handler._EventHandler__state == False

    # 2. Comprobamos que Estado Actual Sleep => Estado ON
    handler.state_sleep()

    handler._event_toggle_state()
    detector.state_on.assert_called_once()
    controller.state_on.assert_called_once()
    assert handler._EventHandler__state == True