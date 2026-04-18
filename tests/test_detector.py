import pytest   
from unittest.mock import MagicMock, patch
import numpy as np

# =================================================================
# FIXTURES
# =================================================================

@pytest.fixture
def mock_session():
    session = MagicMock()
    session.get_inputs.return_value  = [MagicMock(name="input")]
    session.get_outputs.return_value = [MagicMock(name="output")]
    return session

@pytest.fixture
def detector(mock_session):
    objetos = [{'nombre': 'persona', 'riesgo': 'alto'}]
    with patch("onnxruntime.InferenceSession", return_value=mock_session), \
         patch("components.detection.detector.Camera_wrapped"), \
         patch("builtins.open", MagicMock()), \
         patch("yaml.safe_load", return_value={'objetos_mapeados': objetos}):
            from components.detection.detector import Detector
            return Detector()

# =================================================================
# FUNCIONES TESTS DE DETECTOR
# =================================================================

def test_detector_init(detector, mock_session, caplog):
    import logging 
    # Check 1 => Estado inicial activo
    assert detector._state == True

    # Check 2 => callback sin definir
    assert detector._callback is None
    
    # Check 3 => Umbral de confianza
    assert detector.CONF_THRESHOLD == 0.5

    # Check 4 => Carga input, output names
    assert detector._input_name  == mock_session.get_inputs()[0].name
    assert detector._output_name == mock_session.get_outputs()[0].name

    # Check 5 => Carga del yaml correcto
    assert detector._reference_list == [{'nombre': 'persona', 'riesgo': 'alto'}]

    # Check 6 => yaml no encontrado
    with caplog.at_level(logging.CRITICAL):
        with patch("onnxruntime.InferenceSession", return_value=mock_session), \
            patch("components.detection.detector.Camera_wrapped"), \
            patch("builtins.open", side_effect=FileNotFoundError):
                with pytest.raises(FileNotFoundError,match="No se encuentra la lista de objetos"):
                    from components.detection.detector import Detector
                    Detector()
                    
    assert "DETECTION: No se encuentra la lista de objetos" in caplog.text

    # Check 7 => Error inesperado
    with caplog.at_level(logging.CRITICAL):
        with patch("onnxruntime.InferenceSession", return_value=mock_session), \
            patch("components.detection.detector.Camera_wrapped"), \
            patch("builtins.open", side_effect=Exception("Error inesperado")):
                with pytest.raises(Exception,match="Error inesperado"):
                    from components.detection.detector import Detector
                    Detector()
                    
    assert "DETECTION: Error inesperado" in caplog.text

def test_detector_callback(detector):
    callback = lambda: print("callback")

    # Caso 1 => No se ha seteado la funcion callback
    assert detector._callback == None

    # Caso 2 => Se ha seteado la funcion callback
    detector.set_callback(callback)
    assert detector._callback != None

def test_detector_state_on(detector):
    detector.state_on()
    assert detector._state == True

def test_detector_state_sleep(detector):
    detector.state_sleep()
    assert detector._state == False

def test_detector_apply_filter(detector):
    detector._reference_list = [
            {'nombre': 'persona', 'riesgo': 'alto'},
            {'nombre': 'coche',   'riesgo': 'medio'},
    ]
    
    # Caso 1 => Confianza suficiente
    detections = np.array([
            [0.1, 0.1, 0.4, 0.4, 0.0, 0.9]  # class_id=0, conf=0.9
    ])
    result = detector._apply_filter(detections)
    assert len(result) == 1
    assert result[0].category == 'persona'
    assert result[0].confidence == pytest.approx(0.9)

    # Caso 2 => Confianza insuficiente
    detections = np.array([
            [0.1, 0.1, 0.4, 0.4, 0.0, 0.3]  # conf=0.3 < 0.5
    ])
    result = detector._apply_filter(detections)
    assert len(result) == 0

    # Caso 3 => class_id no existe
    detections = np.array([
            [0.1, 0.1, 0.4, 0.4, 99.0, 0.9]  # class_id=99, no existe
    ])
    result = detector._apply_filter(detections)
    assert len(result) == 0

    # Caso 4 => Lista vacia (sin detecciones)
    detections = np.empty((0, 6))
    result = detector._apply_filter(detections)
    assert len(result) == 0

    # Caso 5 => Asignar direccion left
    detections = np.array([
            [0.05, 0.1, 0.2, 0.4, 0.0, 0.9]  # cx=(0.05+0.2)/2=0.125
    ])
    result = detector._apply_filter(detections)
    assert result[0].direction == 'left'

    # Caso 6 => Asignar direccion right
    detections = np.array([
            [0.7, 0.1, 0.95, 0.4, 0.0, 0.9]  # cx=(0.7+0.95)/2=0.825
    ])
    result = detector._apply_filter(detections)
    assert result[0].direction == 'right'

    # Caso 7 => Asignar direccion center
    detections = np.array([
        [0.3, 0.1, 0.6, 0.4, 0.0, 0.9]  # cx=(0.3+0.6)/2=0.45
    ])
    result = detector._apply_filter(detections)
    assert result[0].direction == 'center'

    # Caso 8 => Asignar distancia corta 
    detections = np.array([
            [0.1, 0.1, 0.8, 0.8, 0.0, 0.9]  # w=0.7, h=0.7, area=0.49
    ])
    result = detector._apply_filter(detections)
    assert result[0].distance == 'muy cerca'

    # Caso 9 => Asignar distancia media
    detections = np.array([
        [0.1, 0.1, 0.6, 0.5, 0.0, 0.9]  # w=0.5, h=0.4, area=0.2
    ])
    result = detector._apply_filter(detections)
    assert result[0].distance == 'media distancia'

    # Caso 10 => Asignar distancia lejos
    detections = np.array([
        [0.1, 0.1, 0.4, 0.3, 0.0, 0.9]  # w=0.3, h=0.2, area=0.06
    ])
    result = detector._apply_filter(detections)
    assert result[0].distance == 'lejos'

    # Caso 11 => Multiples detecciones
    detections = np.array([
            [0.1, 0.1, 0.4, 0.4, 0.0, 0.9],  # válida
            [0.5, 0.5, 0.8, 0.8, 1.0, 0.2],  # conf baja, descartada
            [0.2, 0.2, 0.5, 0.5, 1.0, 0.8],  # válida
    ])
    result = detector._apply_filter(detections)
    assert len(result) == 2

def test_detector_get_direction(detector):
    # Caso 1 => Meter valor para que devuelva 'left'
    assert detector._get_direction(0.2) == 'left'

    # Caso 2 => Valor que devuelva 'right'
    assert detector._get_direction(0.67) == 'right'

    # Caso 3 => Valor que devuelva 'center'
    assert detector._get_direction(0.4) == 'center'

def test_detector_get_distance(detector):
    # Caso 1 => Parametros para que devuelva 'muy cerca'
    assert detector._get_distance(0.8, 0.5) == 'muy cerca'

    assert detector._get_distance(0.4, 0.5) == 'media distancia'

    assert detector._get_distance(0.2, 0.2) == 'lejos'
