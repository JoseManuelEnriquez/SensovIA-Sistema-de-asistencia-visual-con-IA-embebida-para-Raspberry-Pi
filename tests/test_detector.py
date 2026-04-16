import pytest   

# =================================================================
# FIXTURES
# =================================================================

@pytest.fixture
def Camera(mocker):
    mocker_class = mocker.patch('components.detection.detector.Camera_wrapped', autospec=True)
    return mocker_class.return_value

@pytest.fixture
def detector(Camera):
    from components.detection.detector import Detector
    return Detector()

# =================================================================
# FUNCIONES TESTS DE DETECTOR
# =================================================================

def test_detector_init(detector):
    return

def test_detector_callback(detector):
    callback = lambda: print("callback")

    # Caso 1 => No se ha seteado la funcion callback
    assert detector._callback == None

    # Caso 2 => Se ha seteado la funcion callback
    detector.set_callback(callback)
    assert detector._callback != None

def test_detector_detection():
    return

def test_detector_state_on(detector):
    detector.state_on()
    assert detector._state == True

def test_detector_state_sleep(detector):
    detector.state_sleep()
    assert detector._state == False

def test_detector_apply_filter(detector):
    return 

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
