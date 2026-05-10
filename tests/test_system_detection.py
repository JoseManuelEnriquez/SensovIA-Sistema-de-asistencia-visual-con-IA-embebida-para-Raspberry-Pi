"""
Test de integración del subsistema de detección.

Requiere la cámara OAK-D conectada físicamente y el modelo
yolo26n.superblob presente en src/components/detection/model/.

Ejecución:
    python tests/test_system_detection.py

No se ejecuta con pytest para no bloquear la suite unitaria
en entornos sin hardware.
"""

import sys
import logging
import statistics
import time
import os
from unittest.mock import MagicMock

# 1. Obtener la ruta de 'TFG' (un nivel arriba de 'tests/')
raiz_tfg = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# 2. Apuntar a 'src' que es donde residen los módulos
ruta_src = os.path.join(raiz_tfg, 'src')

# 3. Añadir 'src' al path para que 'import components' funcione
sys.path.insert(0, ruta_src)

# Necesario para poder ejecutar el test en portatil
_mock_gpio = MagicMock()
sys.modules["RPi.GPIO"] = _mock_gpio

from components.detection import DetectorCameraOak
from components.detection.object import Object

# =================================================================
# CONFIGURACIÓN
# =================================================================

N_FRAMES          = 50       # frames a procesar en el test de estabilidad
N_FRAMES_LATENCIA = 200      # frames para el estudio de latencia
MAX_FALLO_RATIO   = 0.10     # tolerancia máxima de frames nulos (10%)
VALID_DIRECTIONS  = {"left", "center", "right"}
VALID_SEVERITIES  = {"leve", "medio", "grave"}

# =================================================================
# LOGGING
# =================================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/test_system_detection.log"),
    ],
)
logger = logging.getLogger(__name__)


# =================================================================
# HELPERS
# =================================================================

def _validar_objeto(obj: Object, frame_idx: int):
    """Lanza AssertionError si el objeto no cumple el contrato de la clase."""

    assert isinstance(obj, Object), \
        f"[Frame {frame_idx}] Elemento de la lista no es instancia de Object: {type(obj)}"

    assert isinstance(obj.category, str) and obj.category, \
        f"[Frame {frame_idx}] 'category' debe ser str no vacío: {obj.category!r}"

    assert 0.0 <= obj.confidence <= 1.0, \
        f"[Frame {frame_idx}] 'confidence' fuera de rango [0,1]: {obj.confidence}"

    assert obj.direction in VALID_DIRECTIONS, \
        f"[Frame {frame_idx}] 'direction' inválida: {obj.direction!r}"

    assert isinstance(obj.distance, float), \
        f"[Frame {frame_idx}] 'distance' debe ser float: {type(obj.distance)}"

    assert obj.distance >= 0.0, \
        f"[Frame {frame_idx}] 'distance' no puede ser negativa: {obj.distance}"

    assert obj.severity in VALID_SEVERITIES, \
        f"[Frame {frame_idx}] 'severity' inválida: {obj.severity!r}"


# =================================================================
# TESTS
# =================================================================

def test_inicializacion():
    """Verifica que el pipeline arranca correctamente con la cámara conectada."""
    logger.info("— TEST 1: Inicialización del detector —")
    detector = DetectorCameraOak()
    assert detector._state is True
    assert detector._reference_list, "La lista de objetos de referencia no debe estar vacía"
    logger.info("Inicialización correcta")
<<<<<<< HEAD
=======
    time.sleep(0.005)
>>>>>>> 6532a9c82d38fb97caf43f7d5aa0a473518d2846
    return detector


def test_primer_frame(detector: DetectorCameraOak):
    """Verifica que el primer frame no devuelve None y tiene estructura válida."""
    logger.info("— TEST 2: Primer frame —")

    result = detector.detection()

    assert result is not None, \
        "detection() devolvió None en el primer frame — fallo de pipeline o inferencia"
    assert isinstance(result, list), \
        f"detection() debe devolver lista, devolvió {type(result)}"

    logger.info("Primer frame OK — %d objeto(s) detectado(s)", len(result))

    for obj in result:
        _validar_objeto(obj, frame_idx=0)
        logger.info("  · %s | conf=%.2f | dir=%s | dist=%.2fm | sev=%s",
                    obj.category, obj.confidence, obj.direction,
                    obj.distance, obj.severity)


def test_estabilidad(detector: DetectorCameraOak):
    """Procesa N_FRAMES consecutivos y verifica estabilidad y contrato de objetos."""
    logger.info("— TEST 3: Estabilidad (%d frames) —", N_FRAMES)

    fallos        = 0
    total_objetos = 0

    for i in range(N_FRAMES):
        result = detector.detection()

        if result is None:
            logger.warning("[Frame %d] detection() devolvió None", i)
            fallos += 1
            continue

        assert isinstance(result, list), \
            f"[Frame {i}] detection() debe devolver lista, devolvió {type(result)}"

        for obj in result:
            _validar_objeto(obj, frame_idx=i)

        total_objetos += len(result)
        logger.debug("[Frame %d] %d objeto(s)", i, len(result))

    fallo_ratio = fallos / N_FRAMES
    logger.info("Frames procesados : %d", N_FRAMES)
    logger.info("Frames nulos      : %d (%.1f%%)", fallos, fallo_ratio * 100)
    logger.info("Objetos totales   : %d", total_objetos)

    assert fallo_ratio < MAX_FALLO_RATIO, (
        f"Tasa de fallos {fallo_ratio:.1%} supera el máximo permitido "
        f"{MAX_FALLO_RATIO:.1%}"
    )

    logger.info("Test de estabilidad superado")


def test_toggle_state(detector: DetectorCameraOak):
    """Verifica que toggle_state detiene y reanuda la detección correctamente."""
    logger.info("— TEST 4: Toggle state —")

    detector.toggle_state()
    assert detector._state is False

    result = detector.detection()
    assert result is None, \
        "Con estado inactivo detection() debe devolver None"

    detector.toggle_state()
    assert detector._state is True

    result = detector.detection()
    assert isinstance(result, list), \
    "Con estado activo detection() debe devolver lista (vacía o con objetos), nunca None"

    logger.info("Toggle state OK")

def estudio_latencia(detector):
    """Mide la latencia por frame durante N_FRAMES_LATENCIA iteraciones.
 
    Metricas calculadas:
    - Latencia minima, maxima y media por frame.
    - Jitter: desviacion estandar de las diferencias entre frames consecutivos,
      indicador de irregularidad en el pipeline.
 
    Args:
        detector: Instancia activa de DetectorCameraOak.
    """
    logger.info("— ESTUDIO DE LATENCIA (%d frames) —", N_FRAMES_LATENCIA)
 
    latencias    = []
    frames_nulos = 0
 
    for i in range(N_FRAMES_LATENCIA):
        t0     = time.perf_counter()
        result = detector.detection()
        t1     = time.perf_counter()
        ms     = (t1 - t0) * 1000
 
        if result is None:
            logger.warning("[Frame %d] detection() devolvio None — excluido del estudio", i)
            frames_nulos += 1
            continue
 
        latencias.append(ms)
        logger.debug("[Frame %d] %.2f ms | %d objeto(s)", i, ms, len(result))
 
    if not latencias:
        logger.error("No se pudo obtener ningun frame valido — estudio abortado")
        return
 
    # Jitter: desviacion estandar de las diferencias entre frames consecutivos
    diferencias = [abs(latencias[i] - latencias[i - 1]) for i in range(1, len(latencias))]
    jitter      = statistics.stdev(diferencias) if len(diferencias) > 1 else 0.0
 
    logger.info("=" * 50)
    logger.info("RESULTADOS DEL ESTUDIO DE LATENCIA")
    logger.info("=" * 50)
    logger.info("Frames medidos   : %d / %d", len(latencias), N_FRAMES_LATENCIA)
    logger.info("Frames nulos     : %d", frames_nulos)
    logger.info("-" * 50)
    logger.info("Latencia minima  : %.2f ms", min(latencias))
    logger.info("Latencia maxima  : %.2f ms", max(latencias))
    logger.info("Latencia media   : %.2f ms", statistics.mean(latencias))
    logger.info("Jitter (std dev) : %.2f ms", jitter)
    logger.info("=" * 50)

# =================================================================
# MAIN
# =================================================================

def main():
    logger.info("=" * 60)
    logger.info("INICIO TEST DE INTEGRACIÓN — SUBSISTEMA DE DETECCIÓN")
    logger.info("=" * 60)

    # Inicialización — si falla aquí el resto no tiene sentido
    detector = test_inicializacion()

    test_primer_frame(detector)
    test_estabilidad(detector)
    test_toggle_state(detector)
    estudio_latencia(detector)

    logger.info("=" * 60)
    logger.info("TODOS LOS TESTS SUPERADOS")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()