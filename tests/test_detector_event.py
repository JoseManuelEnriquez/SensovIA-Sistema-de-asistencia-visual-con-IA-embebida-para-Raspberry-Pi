# =================================================================
# TEST DE INTEGRACIÓN — SUBSISTEMA DE DETECCIÓN Y MANEJADOR DE EVENTOS
#
# Verifica el flujo completo entre el sistema de inferencia
# (DetectorCameraOak) y el manejador de eventos (EventHandler).
#
# Flujo validado:
#   1. DetectorCameraOak detecta objetos mediante la cámara OAK.
#   2. Se construye un Event(DETECTION) y se publica en event_queue.
#   3. EventHandler consume el evento y lo enruta a alert_queue.
#   4. Se verifica que el evento final contiene datos válidos.
#
# Nota: RPi.GPIO se sustituye por un MagicMock para permitir la
# ejecución en entornos sin hardware físico (portátil, CI, etc.).
# =================================================================

import sys
import logging
import os
from unittest.mock import MagicMock
from multiprocessing import Queue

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
from components.events.event_handler import EventHandler
from components.events.events import Event
from components.events.event_type import EventType

# =================================================================
# LOGGING
# =================================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/test_detection_event.log"),
    ],
)
logger = logging.getLogger(__name__)

def test_recibir_detecciones(event_handler, event_queue):
    logger.info("Recibiendo deteccion")
    try:
        event = event_queue.get()
    except Exception:
        logger.error("Error recepcion evento")
        logger.error("Fin Test - Fallido")
        raise

    detecciones = event.data
    assert detecciones is not None 
    try:
        event_handler.manage_event(event)
    except Exception:
        logger.error("Error manejar evento")
        logger.error("Fin Test - Fallido")
        raise
    

def test_enviar_detecciones(detector, event_queue):
    logger.info("Realizando deteccion")
    try:
        objetos = []
        intento = 0
        while objetos == []: # iterar hasta encontrar algun objeto
            objetos = detector.detection()
            intento += 1
            logger.info(f"Intento: {intento}")
    except Exception:
        logger.error("Error en la deteccion")
        logger.error("Test finalizado - Fallido")
        raise
    
    event = Event(EventType.DETECTION, objetos)
    try:
        event_queue.put(event)
    except Exception:
        logger.error("Error envio de eventos")
        logger.error("Test finalizado - Fallido")
        raise
    logger.info("Envio de evento deteccion")

def test_toggle_state(detector, detector_queue):
    try:
        event = detector_queue.get()
    except Exception:
        logger.error("Error recibir evento")
        logger.error("Fin test - Fallido")
        raise

    logger.info("Comando recibido")
    assert event.type == EventType.TOGGLE_STATE
    detector.toggle_state()


def imprimir_objetos(objetos):
    for obj in objetos:
        logger.info(f"Objeto {obj.category} | Distancia {obj.distance} | score {obj.score}")

def main():
    logger.info("=" * 60)
    logger.info("INICIO TEST DE INTEGRACIÓN — SUBSISTEMA DE DETECCIÓN Y EVENT")
    logger.info("=" * 60)

    logger.info("Inicializando cola de eventos y cola de commando")
    try:
        event_queue = Queue()
        detector_queue = Queue()
        alert_queue = Queue()
    except Exception:
        logger.error("Error inicializacion de colas")
        logger.error("Test finalizado - Fallido")
        raise

    try:
        logger.info("Inicializacion del sistema de inferencia")
        detector = DetectorCameraOak()
        logger.info("Inicialiacion correcta")
        
        logger.info("Inicializacion del sistema de eventos")
        handler = EventHandler(detector_queue, alert_queue)
        logger.info("Inicializacion correcta")
    except Exception:
        logger.error("Error inicializacion de subsistemas")
        logger.error("Test finalizado - Fallido")
        raise
    
    logger.info("=" * 60)
    logger.info("Test 1: Envio evento deteccion")
    test_enviar_detecciones(detector, event_queue)
    logger.info("Deteccion enviada correctamente")
    logger.info("=" * 60)

    logger.info("=" * 60)
    logger.info("Test 2: Recibir evento deteccion")
    test_recibir_detecciones(handler, event_queue)
    logger.info("Deteccion recibida y enviada a la cola de alerts")
    event = alert_queue.get()
    assert event.type == EventType.DETECTION and event.data is not None
    logger.info("Mostrando objetos:")
    imprimir_objetos(event.data)
    logger.info("=" * 60)

    logger.info("=" * 60)
    logger.info("Test 3: Evento de cambio de estado")
    logger.info("Manejo de evento toggle")
    event = Event(EventType.TOGGLE_STATE, None)
    try:
        handler.manage_event(event)
    except Exception:
        logger.error("Fallo en la notificacion")
        logger.error("Fin Test - Fallido")
        raise
    test_toggle_state(detector, detector_queue)
    objetos = detector.detection()
    assert objetos is None
    logger.info("Cambio de estado correcto")
    logger.info("=" * 60)

    logger.info("Test finalizado correctamente")

if __name__ == "__main__":
    main()

