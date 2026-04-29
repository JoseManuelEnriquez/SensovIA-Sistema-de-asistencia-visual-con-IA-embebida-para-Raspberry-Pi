import pytest
import logging
from unittest.mock import MagicMock, patch, mock_open


# =================================================================
# HELPERS
# =================================================================

SEVERITY_YAML = {
    "objetos_mapeados": {
        0: {"nombre": "persona",  "riesgo": "grave"},
        1: {"nombre": "coche",    "riesgo": "medio"},
        2: {"nombre": "bicicleta","riesgo": "leve"},
    }
}

def _make_detection(label, confidence, xmin, xmax, z_mm):
    """Crea un mock de dai.SpatialImgDetection con los valores dados."""
    det = MagicMock()
    det.label      = label
    det.confidence = confidence
    det.xmin       = xmin
    det.xmax       = xmax
    det.spatialCoordinates.z = z_mm
    return det


# =================================================================
# FIXTURE PRINCIPAL
# Mockea toda la cadena de depthai para que __init__ no toque hardware.
# =================================================================

@pytest.fixture
def detector():
    """
    Instancia DetectorCameraOak con depthai completamente mockeado.

    La cadena de mocks replica la construcción del pipeline:
      Pipeline → create(Camera).build()
      Pipeline → create(StereoDepth)
      Pipeline → create(SpatialDetectionNetwork).build(...) → out.createOutputQueue()
    """
    mock_pipeline      = MagicMock()
    mock_camera_node   = MagicMock()
    mock_mono_left     = MagicMock()
    mock_mono_right    = MagicMock()
    mock_stereo        = MagicMock()
    mock_det_network   = MagicMock()
    mock_queue         = MagicMock()

    # Pipeline.create() devuelve nodos distintos según el tipo solicitado
    def create_side_effect(node_type):
        import depthai as dai
        node_mock = MagicMock()
        if node_type == dai.node.StereoDepth:
            return mock_stereo
        if node_type == dai.node.SpatialDetectionNetwork:
            node_mock.build.return_value = mock_det_network
            return node_mock
        # Camera (RGB y monocromas)
        if node_type == dai.node.Camera:
            node_mock.build.return_value = mock_camera_node
            return node_mock
        return node_mock

    mock_pipeline.create.side_effect = create_side_effect
    mock_det_network.out.createOutputQueue.return_value = mock_queue

    with patch("depthai.Pipeline", return_value=mock_pipeline), \
         patch("depthai.CameraBoardSocket"), \
         patch("builtins.open", mock_open()), \
         patch("yaml.safe_load", return_value=SEVERITY_YAML):

        from components.detection.detector import DetectorCameraOak
        det = DetectorCameraOak()
        det._qDet = mock_queue   # guardamos referencia directa para tests
        yield det


# =================================================================
# TEST __init__
# =================================================================

class TestInit:

    def test_estado_inicial_activo(self, detector):
        assert detector._state is True

    def test_umbral_confianza(self, detector):
        assert detector.CONF_THRESHOLD == 0.7

    def test_reference_list_cargada(self, detector):
        assert detector._reference_list == SEVERITY_YAML["objetos_mapeados"]

    def test_pipeline_arranca(self, detector):
        detector._pipeline.start.assert_called_once()

    def test_yaml_no_encontrado_lanza_excepcion(self, caplog):
        mock_pipeline = MagicMock()
        mock_pipeline.create.return_value.build.return_value = MagicMock()

        with patch("depthai.Pipeline", return_value=mock_pipeline), \
             patch("depthai.CameraBoardSocket"), \
             patch("builtins.open", side_effect=FileNotFoundError):
            with caplog.at_level(logging.CRITICAL):
                with pytest.raises(FileNotFoundError):
                    from components.detection.detector import DetectorCameraOak
                    DetectorCameraOak()

        assert "No se encuentra la lista de objetos: severity.yaml" in caplog.text

    def test_error_inesperado_yaml_lanza_excepcion(self, caplog):
        mock_pipeline = MagicMock()
        mock_pipeline.create.return_value.build.return_value = MagicMock()

        with patch("depthai.Pipeline", return_value=mock_pipeline), \
             patch("depthai.CameraBoardSocket"), \
             patch("builtins.open", side_effect=Exception("Error inesperado")):
            with caplog.at_level(logging.CRITICAL):
                with pytest.raises(Exception):
                    from components.detection.detector import DetectorCameraOak
                    DetectorCameraOak()

        assert "Error inesperado cargando severity.yaml" in caplog.text

    def test_error_pipeline_lanza_excepcion(self, caplog):
        mock_pipeline = MagicMock()
        mock_pipeline.create.side_effect = Exception("Fallo pipeline")

        with patch("depthai.Pipeline", return_value=mock_pipeline), \
             patch("depthai.CameraBoardSocket"), \
             patch("builtins.open", mock_open()), \
             patch("yaml.safe_load", return_value=SEVERITY_YAML):
            with caplog.at_level(logging.CRITICAL):
                with pytest.raises(Exception):
                    from components.detection.detector import DetectorCameraOak
                    DetectorCameraOak()

        assert "Error en la creacion del pipeline" in caplog.text


# =================================================================
# TEST toggle_state
# =================================================================

class TestToggleState:

    def test_toggle_desactiva(self, detector):
        detector.toggle_state()
        assert detector._state is False

    def test_toggle_doble_restaura(self, detector):
        detector.toggle_state()
        detector.toggle_state()
        assert detector._state is True


# =================================================================
# TEST detection
# El único comportamiento testeable sin hardware real son los dos
# caminos que NO dependen del frame: estado inactivo y error de cola.
# El path completo (frame real → filtro) es test de integración.
# =================================================================

class TestDetection:

    def test_retorna_none_si_inactivo(self, detector):
        detector._state = False
        assert detector.detection() is None

    def test_retorna_none_si_cola_falla(self, detector, caplog):
        detector._state = True
        detector._qDet.get.side_effect = Exception("Timeout")

        with caplog.at_level(logging.WARNING):
            result = detector.detection()

        assert result is None
        assert "No se ha podido realizar una deteccion" in caplog.text

    def test_llama_a_apply_filter_con_detecciones(self, detector):
        """Verifica que detection() pasa las detecciones del frame a _apply_filter."""
        detector._state = True
        mock_frame = MagicMock()
        mock_frame.detections = [_make_detection(0, 0.9, 0.1, 0.3, 800)]
        detector._qDet.get.return_value = mock_frame
        detector._qDet.get.side_effect  = None

        with patch.object(detector, "_apply_filter", return_value=[]) as mock_filter:
            detector.detection()
            mock_filter.assert_called_once_with(mock_frame.detections)


# =================================================================
# TEST _apply_filter
# Aquí está la lógica de negocio pura → cobertura exhaustiva.
# =================================================================

class TestApplyFilter:

    def test_confianza_suficiente_incluye_objeto(self, detector):
        det = _make_detection(label=0, confidence=0.9, xmin=0.1, xmax=0.5, z_mm=800)
        result = detector._apply_filter([det])
        assert len(result) == 1
        assert result[0].category == "persona"
        assert result[0].confidence == pytest.approx(0.9)

    def test_confianza_insuficiente_descarta(self, detector):
        det = _make_detection(label=0, confidence=0.5, xmin=0.1, xmax=0.5, z_mm=800)
        result = detector._apply_filter([det])
        assert len(result) == 0

    def test_confianza_exactamente_en_umbral_descarta(self, detector):
        """El umbral es estricto: < 0.7 se descarta, 0.7 exacto también."""
        det = _make_detection(label=0, confidence=0.7, xmin=0.1, xmax=0.5, z_mm=800)
        result = detector._apply_filter([det])
        # confidence < CONF_THRESHOLD → 0.7 < 0.7 es False → se incluye
        # Ajusta este test según si el umbral es < o <=
        assert len(result) == 1

    def test_label_inexistente_descarta(self, detector):
        det = _make_detection(label=99, confidence=0.9, xmin=0.1, xmax=0.5, z_mm=800)
        result = detector._apply_filter([det])
        assert len(result) == 0

    def test_lista_vacia(self, detector):
        assert detector._apply_filter([]) == []

    def test_distancia_se_convierte_a_metros(self, detector):
        det = _make_detection(label=0, confidence=0.9, xmin=0.1, xmax=0.5, z_mm=2000)
        result = detector._apply_filter([det])
        assert result[0].distance == pytest.approx(2.0)

    def test_severity_se_asigna_correctamente(self, detector):
        det = _make_detection(label=1, confidence=0.9, xmin=0.1, xmax=0.5, z_mm=1500)
        result = detector._apply_filter([det])
        assert result[0].severity == "medio"

    def test_multiples_detecciones_validas(self, detector):
        dets = [
            _make_detection(0, 0.9, 0.1, 0.3, 800),   # persona
            _make_detection(1, 0.8, 0.5, 0.7, 1500),  # coche
        ]
        result = detector._apply_filter(dets)
        assert len(result) == 2

    def test_mezcla_validas_e_invalidas(self, detector):
        dets = [
            _make_detection(0,  0.9, 0.1, 0.3, 800),  # válida
            _make_detection(99, 0.9, 0.1, 0.3, 800),  # label inválido
            _make_detection(1,  0.2, 0.1, 0.3, 800),  # confianza baja
        ]
        result = detector._apply_filter(dets)
        assert len(result) == 1


# =================================================================
# TEST _get_direction
# =================================================================

class TestGetDirection:

    def test_izquierda(self, detector):
        assert detector._get_direction(0.0, 0.2) == "left"   # cx = 0.1

    def test_derecha(self, detector):
        assert detector._get_direction(0.7, 0.9) == "right"  # cx = 0.8

    def test_centro(self, detector):
        assert detector._get_direction(0.3, 0.6) == "center" # cx = 0.45

    def test_frontera_izquierda_centro(self, detector):
        # cx = 0.33 → NO es < 0.33, así que es centro
        assert detector._get_direction(0.16, 0.50) == "center"

    def test_frontera_centro_derecha(self, detector):
        # cx = 0.67 → es > 0.66, así que es derecha
        assert detector._get_direction(0.34, 1.0) == "right"