import pytest
import multiprocessing
import multiprocessing.queues
from unittest.mock import MagicMock

from components.events.events import Event
from components.events.event_type import EventType
from components.detection.object import Object

# =================================================================
# FIXTURES
# =================================================================

@pytest.fixture
def mock_detector():
    return MagicMock(spec=multiprocessing.queues.Queue)

@pytest.fixture
def mock_alerts():
    return MagicMock(spec=multiprocessing.queues.Queue)

@pytest.fixture
def handler(mock_detector, mock_alerts):
    """Proporciona una instancia preconfigurada de EventHandler.

    Args:
        mock_detector: Mock de la cola del detector.
        mock_alerts: Mock de la cola de alertas.

    Returns:
        EventHandler: Una instancia real de EventHandler inyectada con mocks.
    """
    from components.events.event_handler import EventHandler
    return EventHandler(mock_detector, mock_alerts)

# Objetos de detección reutilizables en los tests de detección
@pytest.fixture
def sample_objects():
    return [
        Object("persona",  0.9, "center", 5.0,  "grave"),
        Object("farola",   0.8, "left",   5.5,  "grave"),
        Object("vehiculo", 0.7, "right",  10.0, "leve"),
    ]


# =================================================================
# TEST __init__
# =================================================================

class TestInit:

    def test_dependencias_asignadas(self, handler, mock_detector, mock_alerts):
        assert handler._detector == mock_detector
        assert handler._alerts   == mock_alerts

    def test_estado_inicial_activo(self, handler):
        assert handler._state is True

    def test_umbral_repeticion_por_defecto(self, handler):
        assert handler._repetition_threshold == 10

    def test_last_time_inicial(self, handler):
        assert handler._last_time == 0


# =================================================================
# TEST toggle_state
# =================================================================

class TestToggleState:

    def test_toggle_desactiva(self, handler):
        handler.toggle_state()
        assert handler._state is False

    def test_toggle_doble_restaura(self, handler):
        handler.toggle_state()
        handler.toggle_state()
        assert handler._state is True


# =================================================================
# TEST manage_event  — despachador principal
# =================================================================

class TestManageEvent:

    def test_despacha_toggle_state(self, handler, mocker):
        mock_toggle = mocker.patch(
            'components.events.event_handler.EventHandler._event_toggle_state'
        )
        event = Event(EventType.TOGGLE_STATE, None)
        handler.manage_event(event)
        mock_toggle.assert_called_once()

    def test_despacha_vol_up_y_vol_down(self, handler, mocker):
        mock_volume = mocker.patch(
            'components.events.event_handler.EventHandler._event_volume'
        )
        event_up   = Event(EventType.VOL_UP,   None)
        event_down = Event(EventType.VOL_DOWN, None)

        handler.manage_event(event_up)
        handler.manage_event(event_down)

        assert mock_volume.call_count == 2
        mock_volume.assert_any_call(event_up)
        mock_volume.assert_any_call(event_down)

    def test_despacha_detection(self, handler, mocker):
        mock_detection = mocker.patch(
            'components.events.event_handler.EventHandler._event_detection'
        )
        event = Event(EventType.DETECTION, None)
        handler.manage_event(event)
        mock_detection.assert_called_once_with(None)

    def test_evento_none_lanza_value_error(self, handler):
        with pytest.raises(ValueError):
            handler.manage_event(None)

    def test_evento_tipo_incorrecto_lanza_type_error(self, handler):
        with pytest.raises(TypeError):
            handler.manage_event("no_soy_un_evento")


# =================================================================
# TEST _event_toggle_state
# =================================================================

class TestEventToggleState:

    def test_on_a_sleep_notifica_ambas_colas(self, handler, mock_detector, mock_alerts):
        event = Event(EventType.TOGGLE_STATE, None)

        handler._event_toggle_state(event)

        mock_detector.put.assert_called_once()
        mock_alerts.put.assert_called_once()
        assert handler._state is False

    def test_sleep_a_on_notifica_ambas_colas(self, handler, mock_detector, mock_alerts):
        event = Event(EventType.TOGGLE_STATE, None)

        handler._event_toggle_state(event)  # ON → SLEEP
        mock_detector.reset_mock()
        mock_alerts.reset_mock()
        handler._event_toggle_state(event)  # SLEEP → ON

        mock_detector.put.assert_called_once()
        mock_alerts.put.assert_called_once()
        assert handler._state is True


# =================================================================
# TEST _event_volume
# =================================================================

class TestEventVolume:

    def test_sleep_no_envia_alerta(self, handler, mock_alerts):
        handler.toggle_state()  # ON → SLEEP
        handler._event_volume(Event(EventType.VOL_UP, None))
        assert mock_alerts.put.call_count == 0

    def test_on_envia_vol_up(self, handler, mock_alerts):
        event = Event(EventType.VOL_UP, None)
        handler._event_volume(event)
        mock_alerts.put.assert_called_once_with(event)

    def test_on_envia_vol_down(self, handler, mock_alerts):
        event = Event(EventType.VOL_DOWN, None)
        handler._event_volume(event)
        mock_alerts.put.assert_called_once_with(event)


# =================================================================
# TEST _calculate_scoring
# =================================================================

class TestCalculateScoring:

    def test_puntuacion_maxima(self, handler):
        obj = Object("persona", 0.9, "center", "cerca", "grave")
        assert handler._calculate_scoring(obj) == 10

    def test_puntuacion_lateral_lejos_grave(self, handler):
        obj = Object("persona", 0.8, "left", "lejos", "grave")
        assert handler._calculate_scoring(obj) == 4

    def test_puntuacion_lateral_media_leve(self, handler):
        obj = Object("vehiculo", 0.7, "right", "distancia media", "leve")
        assert handler._calculate_scoring(obj) == 4

    def test_objeto_none_lanza_value_error(self, handler):
        with pytest.raises(ValueError, match="Parametro obj no inicializado."):
            handler._calculate_scoring(None)


# =================================================================
# TEST _discard_alert
# =================================================================

class TestDiscardAlert:

    def test_objeto_nuevo_no_se_descarta(self, handler, mocker):
        mocker.patch("time.time", side_effect=[105.0, 106.0, 107.0, 120.0, 120.0])
        obj = Object("persona", 0.9, "center", 5.0, "grave")
        assert handler._discard_alert(obj) is False

    def test_objeto_repetido_se_descarta(self, handler, mocker):
        mocker.patch("time.time", side_effect=[105.0, 106.0, 107.0, 120.0, 120.0])
        obj_1 = Object("persona", 0.9, "center", 5.0, "grave")
        obj_2 = Object("persona", 0.8, "center", 5.5, "grave")  # mismo hash

        handler._discard_alert(obj_1)
        assert handler._discard_alert(obj_2) is True

    def test_objeto_distinto_no_se_descarta(self, handler, mocker):
        mocker.patch("time.time", side_effect=[105.0, 106.0, 107.0, 120.0, 120.0])
        obj_1 = Object("persona",  0.9, "center", 5.0,  "grave")
        obj_3 = Object("vehiculo", 0.7, "right",  10.0, "leve")

        handler._discard_alert(obj_1)
        assert handler._discard_alert(obj_3) is False

    def test_reinicio_historial_tras_umbral(self, handler, mocker):
        mocker.patch("time.time", side_effect=[105.0, 106.0, 116.0, 120.0, 120.0])
        obj_1 = Object("persona", 0.9, "center", 5.0, "grave")
        obj_2 = Object("persona", 0.8, "center", 5.5, "grave")

        handler._discard_alert(obj_1)
        handler._discard_alert(obj_2)  # descartado

        # T=120 supera umbral → historial se reinicia
        assert handler._discard_alert(obj_1) is False
        assert len(handler._alert_history) == 1

    def test_objeto_none_lanza_value_error(self, handler):
        with pytest.raises(ValueError, match="Parametro obj no inicializado."):
            handler._discard_alert(None)


# =================================================================
# TEST _event_detection
# =================================================================

class TestEventDetection:

    def test_sleep_no_notifica(self, handler, mock_alerts, sample_objects):
        handler.toggle_state()  # ON → SLEEP
        handler._event_detection(sample_objects)
        assert mock_alerts.put.call_count == 0

    def test_on_sin_descartes_notifica_todos(self, handler, mock_alerts, sample_objects, mocker):
        mocker.patch(
            'components.events.event_handler.EventHandler._discard_alert',
            return_value=False
        )
        mocker.patch(
            'components.events.event_handler.EventHandler._calculate_scoring',
            return_value=100
        )

        handler._event_detection(sample_objects)

        mock_alerts.put.assert_called_once()
        event = mock_alerts.put.call_args[0][0]
        assert len(event.data) == len(sample_objects)

    def test_on_con_descartes_filtra_redundantes(self, handler, mock_alerts, mocker):
        mocker.patch(
            'components.events.event_handler.EventHandler._calculate_scoring',
            return_value=100
        )
        objects = [
            Object("persona",  0.9, "center", 5.0,  "grave"),
            Object("persona",  0.8, "center", 5.5,  "grave"),  # mismo hash → descartado
            Object("vehiculo", 0.7, "right",  10.0, "leve"),
        ]

        handler._event_detection(objects)

        event = mock_alerts.put.call_args[0][0]
        assert len(event.data) == 2

    def test_on_lista_vacia_no_notifica(self, handler, mock_alerts):
        handler._event_detection([])
        assert mock_alerts.put.call_count == 0