import multiprocessing
from multiprocessing import Queue
from queue import Empty

import logging
import logging.handlers
import os
import sys
import asyncio

from components.detection import Detector
from components.events import Event, EventHandler, EventType
from components.output import AlertController
from components.input import InputInterface

def main():

    # ========================================
    # Inicializacion de logging
    # ========================================
    log_queue, listener = setup_logging()
    configure_worker_logging(log_queue=log_queue)
    
    logger = logging.getLogger(__name__)
    logger.info("Inicializando sistema...")
    
    # ========================================
    # Inicializacion de cola de mensajes
    # ========================================
    event_queue: Queue = Queue()
    cmd_detector: Queue = Queue()
    cmd_alerts: Queue = Queue()

    # ========================================
    # Inicializacion procesos subsistemas
    # ========================================
    input_interface = InputInterface(event_queue=event_queue)

    inference_process = multiprocessing.Process(target=inference, args=(cmd_detector, event_queue, log_queue,))
    handler_process = multiprocessing.Process(target=handler, args=(event_queue, cmd_detector, cmd_alerts, log_queue,))
    output_process = multiprocessing.Process(target=output_sync, args=(cmd_alerts, log_queue,))
    
    inference_process.start()
    handler_process.start()
    output_process.start()

    # ========================================
    # Finalizacion procesos subsistemas
    # ========================================
    inference_process.join()
    handler_process.join()
    output_process.join()

    listener.stop()

if __name__ == "__main__":
    main()

# ========================================
# FUNCIONES CONFIGURACION LOGGING
# ========================================

def setup_logging():
    log_queue = multiprocessing.Queue()
    
    formatter = logging.Formatter(
        "%(asctime)s [%(processName)s] %(name)s - %(levelname)s - %(message)s"
    )
    
    # Consola
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    
    # Fichero
    file_handler = logging.handlers.RotatingFileHandler(
        "./logs/app.log",
        maxBytes=1 * 1024 * 1024,  # 1 MB por fichero
        backupCount=3               # máximo 3 ficheros de backup
        )
    file_handler.setFormatter(formatter)

    listener = logging.handlers.QueueListener(log_queue, stream_handler, file_handler)
    listener.start()
    return log_queue, listener

def configure_worker_logging(log_queue):
    root = logging.getLogger()
    root.addHandler(logging.handlers.QueueHandler(log_queue))
    root.setLevel(logging.DEBUG if os.getenv("DEBUG") else logging.INFO)

# ========================================
# FUNCIONES PROCESOS DE SUBSISTEMAS
# ========================================

def inference(cmd_queue: Queue, event_queue: Queue, log_queue: Queue):
    configure_worker_logging(log_queue)
    logger = logging.getLogger(__name__)
    
    logger.info("Iniciando proceso inferencia")
    try:
        detector = Detector()
    except Exception:
        logger.critical("Fallo al inicializar el detector, terminando proceso")
        sys.exit(1)
    while True:
        try:
            event: Event = cmd_queue.get_nowait()
            if event.type == EventType.TOGGLE_STATE:
                logger.debug("Evento TOGGLE_STATE recibido")
                detector.toggle_state()
        except Empty:
            pass

        data = None
        try:  
            data = detector.detection()
            logger.debug("Deteccion realizada correctamente")
        except Exception:
            continue # Descartamos el frame. Detector loguea el warning
        if data:
            logger.debug("Evento DETECTION enviado")
            event_queue.put(Event(EventType.DETECTION, data))

def handler(event_queue: Queue, cmd_detector: Queue, cmd_alerts: Queue, log_queue: Queue):
    configure_worker_logging(log_queue)
    logger = logging.getLogger(__name__)
    
    logger.info("Iniciado proceso manejador de eventos")
    try:
        event_handler = EventHandler(cmd_detector, cmd_alerts)
    except TypeError:
        logger.critical("Fallo inicializacion del manejador de evento, terminando proceso")
        sys.exit(1)
    while True:
        try:    
            event = event_queue.get() # El get es bloqueante
        except ValueError:
            logger.warning("No se puede procesar evento de la cola: Cola cerrada")
            sys.exit(1) 

        logger.debug(f"Procesando evento {event.type}")
        
        try:
            event_handler.manage_event(event)
        except (ValueError, TypeError):
            continue # Descartamos el evento

# Como output es async, necesitamos un wrapped para que seas sincrono para multiprocessing
def output_sync(cmd_alerts: Queue, log_queue: Queue):
    asyncio.run(output(cmd_alerts, log_queue))

async def output(cmd_alerts: Queue, log_queue: Queue):
    configure_worker_logging(log_queue)
    logger = logging.getLogger(__name__)
    
    logger.info("Iniciado proceso interfaz de salida")
    alert_controller = AlertController()
    await alert_controller.initialize_ble()
    while True:
        event = cmd_alerts.get()
        if event.type == EventType.TOGGLE_STATE:
            logger.debug("Evento TOGGLE_STATE recibido")
            alert_controller.toggle_state()
        
        elif event.type == EventType.VOL_UP:
            logger.debug("Evento VOL_UP recibido")
            alert_controller.change_vol(EventType.VOL_UP)

        elif event.type == EventType.VOL_DOWN:
            logger.debug("Evento VOL_DOWN recibido")
            alert_controller.change_vol(EventType.VOL_DOWN)

        elif event.type == EventType.DETECTION:
            logger.debug("Evento DETECTION recibido")
            data = event.data 
            await alert_controller.notify_alerts(data)
        