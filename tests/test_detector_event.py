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

    test_enviar_detecciones(detector, event_queue)
    logger.info("Deteccion enviada correctamente")
    test_recibir_detecciones(handler, event_queue)
    logger.info("Deteccion recibida y enviada a la cola de alerts")

    event = alert_queue.get()
    assert event.type == EventType.DETECTION and event.data is not None
    logger.info("Mostrando objetos:")
    imprimir_objetos(event.data)

if __name__ == "__main__":
    main()

