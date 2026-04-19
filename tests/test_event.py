import pytest
import time
from unittest.mock import MagicMock

# =================================================================
# FIXTURES
# =================================================================

@pytest.fixture
def mock_event():
    return MagicMock()

@pytest.fixture
def mock_detector():
    return MagicMock()

@pytest.fixture
def mock_alerts():
    return MagicMock()

# fixture para cuando no quiera crear en la funcion test un objeto EventHandler
@pytest.fixture
def handler(mock_event, mock_detector, mock_alerts):
    """Proporciona una instancia preconfigurada de EventHandler.

    Args:
        detector: El mock de la clase Detector proporcionado por la fixture.
        controller: El mock de la clase AlertController proporcionado por la fixture.

    Returns:
        EventHandler: Una instancia real de EventHandler inyectada con mocks.
    """

    from components.events.event_handler import EventHandler
    return EventHandler(mock_detector, mock_alerts)

# =================================================================
# FUNCIONES TESTS DE EVENT_HANDLER
# =================================================================

def test_handler_init(handler, mock_event, mock_detector, mock_alerts):
    """Verifica que el handler se inicialice con el estado y dependencias correctos.

    Comprueba que los atributos privados se asignen según los
    valores por defecto y las dependencias inyectadas.
    """
    from components.events.event_handler import EventHandler
    assert handler._detector == mock_detector
    assert handler._alerts == mock_alerts
    assert handler._state == True
    assert handler._repetition_threshold == 10
    assert handler._last_time == 0
    
def test_handler_toggle_state(handler):
    handler.toggle_state()
    assert handler._state == False
    handler.toggle_state()
    assert handler._state == True

def test_handler_manage_event(handler, mocker):
    """Verifica el procesamiento y despacho de eventos según su tipo.

    Este test simula la llegada de múltiples tipos de eventos (TOGGLE, VOL, DETECTION)
    y asegura que el despachador llame a las funciones internas correspondientes.

    Args:
        handler: La instancia de EventHandler a probar.
        mocker: El objeto fixture de pytest-mock.
    """
    # 1. Mock para simular las funciones
    mock_toggle = mocker.patch('components.events.event_handler.EventHandler._event_toggle_state')
    mock_volume = mocker.patch('components.events.event_handler.EventHandler._event_volume')
    mock_detection = mocker.patch('components.events.event_handler.EventHandler._event_detection')
    
    from components.events.events import Event
    from components.events.event_type import EventType
    
    # 2. Definimos los eventos que vamos a insertar y manejar 
    eventos = [
        Event(EventType.TOGGLE_STATE, None),
        Event(EventType.VOL_UP, None),
        Event(EventType.VOL_DOWN, None),
        Event(EventType.DETECTION, None),
    ]

    for e in eventos:
        handler.manage_event(e)
        
    # 3. Verificamos si al hacer las 4 llamadas manage_event, se llaman a las funciones que quiero
    mock_toggle.assert_called_once()

    assert mock_volume.call_count == 2
    mock_volume.assert_any_call(eventos[1])
    mock_volume.assert_any_call(eventos[2])

    mock_detection.assert_called_once_with(None)

def test_handler_event_toggle_state(handler, mock_detector, mock_alerts):
    """Verifica la lógica de conmutación de estado entre ON y SLEEP.

    Asegura que al alternar el estado, se notifique correctamente tanto al
    detector como al controlador de alertas.

    Args:
        handler: La instancia de EventHandler a probar.
        detector: El mock del detector inyectado.
        controller: El mock del controlador inyectado.
    """

    from components.events.events import Event
    from components.events.event_type import EventType
    event = Event(EventType.TOGGLE_STATE, None)
    
    # 1. Caso: Estado Actual ON => Cambia a SLEEP
    handler._event_toggle_state(event)
    mock_detector.put.assert_called_once()
    mock_alerts.put.assert_called_once()
    assert handler._state == False
    
    mock_detector.reset_mock()
    mock_alerts.reset_mock()

    # 2. Caso: Estado Actual SLEEP => Cambia a ON
    handler._event_toggle_state(event)

    mock_detector.put.assert_called_once()
    mock_alerts.put.assert_called_once()
    assert handler._state == True

def test_handler_event_volume(handler, mock_alerts):
    """Verifica que el cambio de volumen solo ocurra cuando el sistema está activo.

    Comprueba dos escenarios:
    1. Si el estado es 'sleep', no se debe interactuar con el controlador de audio.
    2. Si el estado es 'on', se deben emitir las señales de VOL_UP y VOL_DOWN
       correctamente hacia el controlador.
    """
    from components.events.event_type import EventType
    from components.events.events import Event

    # Caso 1: State = sleep => No se cambia volumen
    handler.toggle_state()
    event_vol_up = Event(EventType.VOL_UP, None)
    handler._event_volume(event_vol_up)
    assert mock_alerts.put.call_count == 0

    # Caso 2: State => ON => Se llama a put con parametro correcto
    handler.toggle_state()

    # 2.1: Probamos con parametro VOL_UP
    handler._event_volume(event_vol_up)
    mock_alerts.put.assert_called_once_with(event_vol_up)

    mock_alerts.reset_mock() # Para que no cuente dos veces put

    # 2.2: Probamos con parametro VOL_DOWN
    event_vol_down = Event(EventType.VOL_DOWN, None)
    handler._event_volume(event_vol_down)
    mock_alerts.put.assert_called_once_with(event_vol_down)

    # Caso 3: Comprobacion TypeError
    with pytest.raises(TypeError, match="Error de tipo en el parametro event."):
        handler._event_volume("hola")
    
def test_handler_discard_alert(handler, mocker):
    """Valida la lógica de filtrado de alertas redundantes por tiempo y hash.

    El test simula el paso del tiempo para verificar tres comportamientos:
    1. Un objeto nuevo debe ser aceptado.
    2. Un objeto con el mismo hash detectado inmediatamente después debe ser descartado.
    3. Un objeto con el mismo hash detectado tras superar el umbral de tiempo 
       debe ser aceptado nuevamente y el historial debe actualizarse.
    """
    from components.detection.object import Object
    mock_time = mocker.patch("time.time") # Simulamos la funcion time
    
    obj_1 = Object("persona", 0.9, "center", 5.0, "grave")
    obj_2 = Object("persona", 0.8, "center", 5.5, "grave") # Mismo hash que obj_1
    obj_3 = Object("vehiculo", 0.7, "right", 10.0, "leve") # Hash distinto

    mock_time.side_effect = [105.0, 106.0, 107.0, 120.0] 

    # --- ESCENARIO 1: Objeto nuevo ---
    # T=105. obj_1 no está en historial.
    assert handler._discard_alert(obj_1) is False
    
    # --- ESCENARIO 2: Objeto redundante (mismo hash) ---
    # T=106. obj_2 tiene el mismo hash que obj_1. Debe descartarse.
    assert handler._discard_alert(obj_2) is True
    
    # T=107. obj_3 no esta en el historial
    assert handler._discard_alert(obj_3) is False

    # --- ESCENARIO 3: Reinicio de historial
    # T=120. Se supera el umbral (currentTime - last_time > umbral_tiempo)
    assert handler._discard_alert(obj_1) is False
    assert len(handler._alert_history) == 1 # Se agrega el objeto que se acaba de introducir

    with pytest.raises(ValueError, match="Parametro objeto no inicializado."):
        handler._discard_alert(None)

def test_handler_calculate_scoring(handler):
    """Comprueba que el cálculo de prioridad (scoring) sea correcto según el objeto.

    Valida que la lógica interna asigne los pesos adecuados a diferentes tipos 
    de detecciones basándose en sus atributos (clase, distancia, gravedad).
    """
    from components.detection.object import Object
    tests_objects =[
        (Object("persona", 0.9, "center", 'cerca', "grave"), 10),
        (Object("persona", 0.8, "left", 'lejos', "grave"), 4),
        (Object("vehiculo", 0.7, "right", 'distancia media', "leve"), 4)
    ]

    for obj, result in tests_objects:
        assert handler._calculate_scoring(obj) == result

    with pytest.raises(ValueError, match="Parametro objeto no inicializado."):
        handler._calculate_scoring(None)

def test_handler_event_detection_without_discard(handler, mock_alerts, mocker):
    """Prueba el flujo completo de detección cuando no existen descartes.

    Verifica que:
    1. No se notifiquen alertas si el sistema está en modo 'sleep'.
    2. Se procesen, puntúen y notifiquen todos los objetos si el sistema está 'on'
       y la función de descarte devuelve siempre falso.
    """
    from components.detection.object import Object
    # Definicion de los objetos
    obj_1 = Object("persona", 0.9, "center", 5.0, "grave")
    obj_2 = Object("farola", 0.8, "left", 5.5, "grave")
    obj_3 = Object("vehiculo", 0.7, "right", 10.0, "leve")

    test_objects = [obj_1, obj_2, obj_3]

    mock_discard = mocker.patch(
        'components.events.event_handler.EventHandler._discard_alert', 
        return_value=False # Necesario porque al mockear la funcion, lo que devuevle es un objeto mock que siempre es True
    )
    mock_score = mocker.patch(
        'components.events.event_handler.EventHandler._calculate_scoring',
        return_value=100 # Necesario para que sort pueda ordenar
    )

    # Caso 1: State => Sleep
    handler.toggle_state()
    handler._event_detection(test_objects)
    assert mock_alerts.put.call_count == 0

    # Case 2: State => ON
    handler.toggle_state()
    handler._event_detection(test_objects)
    # NOTA: De la lista actual no se descarta ningun objeto
    assert mock_discard.call_count == len(test_objects)
    assert mock_score.call_count == len(test_objects)
    mock_alerts.put.assert_called_once()

def test_handler_event_detection_with_discard(handler, mock_alerts, mocker):
    """Verifica que el flujo de detección filtre correctamente las alertas redundantes.

    Este test asegura que, ante una lista de objetos detectados, solo aquellos 
    que superan el filtro de descarte lleguen a la fase de notificación del controlador.
    """
    from components.detection.object import Object
    # Definicion de los objetos
    obj_1 = Object("persona", 0.9, "center", 5.0, "grave")
    obj_2 = Object("persona", 0.8, "center", 5.5, "grave")
    obj_3 = Object("vehiculo", 0.7, "right", 10.0, "leve")

    test_objects = [obj_1, obj_2, obj_3] # Debe de quedarse una lista con 2 objetos

    mock_score = mocker.patch(
        'components.events.event_handler.EventHandler._calculate_scoring',
        return_value=100 # Necesario para que sort pueda ordenar
    )

    handler._event_detection(test_objects)
    args, kwargs = mock_alerts.put.call_args_list[0]
    # Comprobar que se ha descartado un objeto y solo tenemos dos alertas
    event = args[0]
    assert len(event.data) == 2