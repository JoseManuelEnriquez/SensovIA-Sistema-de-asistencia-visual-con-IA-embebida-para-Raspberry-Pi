import multiprocessing
from multiprocessing import Queue, Barrier
from queue import Empty, Full
import threading

import logging
import logging.handlers
import os
import sys
import asyncio
import time
import ctypes

from components.detection import DetectorCameraOak
from components.events import Event, EventHandler, EventType
from components.output import AlertController
from components.input import InputInterface
 
# Intervalo en segundos entre comprobaciones del watchdog
WATCHDOG_INTERVAL = 5

# Segundos de espera antes de forzar la terminacion de un proceso colgado
WATCHDOG_KILL_TIMEOUT = 3

# Numero de procesos que tienen que llegar a la barrera
NUM_PROCESS = 3

# ========================================
# FUNCIONES MANEJO DE PROCESOS 
# ========================================

def _start_all(process_definitions: list) -> dict:
    """Lanza todos los subprocesos y devuelve un diccionario {nombre: proceso}."""
    processes = {}
    for name, target, args in process_definitions:
        proc = multiprocessing.Process(target=target, args=args, name=name)
        proc.start()
        processes[name] = proc
    return processes

def _check_processes(processes: dict, process_definitions: list, logger, stop_event, lock) -> dict:
    """Comprueba si algún subproceso ha muerto y lo relanza si es necesario.
 
    Args:
        processes: Diccionario {nombre: proceso} con los procesos activos.
        process_definitions: Lista de definiciones originales para poder relanzar.
        logger: Logger del proceso principal.
 
    Returns:
        Diccionario actualizado con los procesos activos (relanzados si procede).
    """
    definition_map = {name: (target, args) for name, target, args in process_definitions}
    with lock:
        for name, proc in list(processes.items()):
            if not proc.is_alive():
                if stop_event.is_set():
                    break  # no relanzar; estamos apagando
                exit_code = proc.exitcode
                logger.warning(f"Proceso '{name}' caido (exit code: {exit_code}). Relanzando...")
    
                target, args = definition_map[name]
                new_proc = multiprocessing.Process(target=target, args=args, name=name)
                new_proc.start()
                processes[name] = new_proc
                logger.info(f"Proceso '{name}' relanzado con PID {new_proc.pid}")
 
def _stop_all(processes: dict, logger, lock):
    """Detiene todos los subprocesos de forma ordenada.
 
    Intenta terminar cada proceso con SIGTERM y espera WATCHDOG_KILL_TIMEOUT
    segundos. Si sigue vivo, lo fuerza con SIGKILL.
 
    Args:
        processes: Diccionario {nombre: proceso} con los procesos activos.
        logger: Logger del proceso principal.
    """
    with lock:
        for name, proc in processes.items():
            if proc.is_alive():
                logger.info(f"Terminando proceso '{name}' (PID {proc.pid})...")
                proc.terminate()
                proc.join(timeout=WATCHDOG_KILL_TIMEOUT)
                if proc.is_alive():
                    logger.warning(f"Proceso '{name}' no respondio a SIGTERM, forzando SIGKILL...")
                    proc.kill()
 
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
    if os.getenv("DEBUG"):
        file_handler = logging.FileHandler("./logs/debug.log")
        logging.getLogger("bleak").setLevel(logging.WARNING)
    else:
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

def handler(event_queue: Queue, cmd_detector: Queue, cmd_alerts: Queue, log_queue: Queue, barrier, initialized_handler):
    configure_worker_logging(log_queue)
    logger = logging.getLogger(__name__)
    
    logger.info("Iniciado proceso manejador de eventos")
    try:
        try:
            event_handler = EventHandler(cmd_detector, cmd_alerts)
        except TypeError:
            logger.critical("Fallo inicializacion del manejador de evento, terminando proceso")
            sys.exit(1)
    
        if not initialized_handler.value:
                barrier.wait()
                initialized_handler.value = True
        
        while True:
            try:    
                event = event_queue.get() # El get es bloqueante
            except ValueError:
                logger.warning("No se puede procesar evento de la cola: Cola cerrada")
                sys.exit(1) 
            # logger.debug(f"Procesando evento {event.type}")
            
            try:
                event_handler.manage_event(event)
            except (ValueError, TypeError):
                continue # Descartamos el evento
    except KeyboardInterrupt:
        logger.info("Cerrando proceso del manejador de eventos")
        sys.exit(1)

# Como output es async, necesitamos un wrapped para que seas sincrono para multiprocessing
def output_sync(cmd_alerts: Queue, log_queue: Queue, barrier, initialized_output):
    asyncio.run(output(cmd_alerts, log_queue, barrier, initialized_output))
  
        
async def output(cmd_alerts: Queue, log_queue: Queue, barrier, initialized_output):
    configure_worker_logging(log_queue)
    logger = logging.getLogger(__name__)
    
    logger.info("Iniciado proceso interfaz de salida")
    try:
        alert_controller = AlertController()
        connected = False
        while not connected:
            try:
                await alert_controller.initialize_ble()
                connected = True
            except Exception:
                logger.info("Reintentando conexion con pulsera de vibracion")
            
        if not initialized_output.value:
            barrier.wait()
            initialized_output.value = True
        
        while True:
            event = cmd_alerts.get()

            if event.type == EventType.INIT:
                logger.debug("Evento INIT recibido")
                alert_controller.play_message("Sistema iniciado. Funcionando")

            elif event.type == EventType.TOGGLE_STATE:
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
    except KeyboardInterrupt:
        logger.info("Cerrando proceso de la interfaz de salida")
        sys.exit(1)
        
def watchdog(processes, process_definitions, logger, stop_event, lock):
    """Corre en un hilo daemon, independiente del detector."""
    while not stop_event.is_set():
        time.sleep(WATCHDOG_INTERVAL)
        if stop_event.is_set():
            break
        _check_processes(processes, process_definitions, logger, stop_event, lock)

# ========================================
# FLUJO PRINCIPAL - MAIN
# ========================================
def main():

    # ========================================
    # Inicializacion de logging
    # ========================================
    log_queue, listener = setup_logging()
    configure_worker_logging(log_queue=log_queue)
    
    logger = logging.getLogger(__name__)
    logger.info("=" * 60)
    logger.info("INICIALIZANDO SISTEMA")
    logger.info("=" * 60)
    
    # ========================================
    # Inicializacion de cola de mensajes
    # ========================================
    
    '''
    Inicializamos todas las colas necesarias:
    
    - event_queue es la cola que comparten todos y donde se envian los eventos generados por 
      cualquier subsistema
    - cmd_detector y cmd_alerts son colas de comandos que envia el manejador a los subsistemas.

    La barrier es necesaria para mandar el aviso del sistema inicializado cuando todos 
    los subsistemas estan activos en el proceso de inicializacion. 

    Configuramos la cola de eventos con un tam de 2 para que no se llene de eventos 
    deteccion antiguos y mantener los recientes.
    '''
    event_queue: Queue = Queue(maxsize=2)  
    cmd_detector: Queue = Queue()
    cmd_alerts: Queue = Queue()
    barrier = Barrier(NUM_PROCESS)
    
    '''
    Estas flags son necesarias para relanzar los procesos. En el momento de 
    inicializar cada proceso, hace una llamada a la barrier. Cuando se relance, si se produce esa
    llamada, se quedaria bloqueado esperando que los demas procesos hagan la llamada. Para evitar
    este bloqueo, se utiliza esta flag para que solo se llame a barrier.wait en la inicializacion.
    
    Solo necesito la flag en dos procesos porque GPIO es por interrupciones y y la inferencia se hace
    en el hilo principal.
    '''
    initialized_handler = multiprocessing.Value(ctypes.c_bool, False)
    initialized_output  = multiprocessing.Value(ctypes.c_bool, False)

    # ========================================
    # Inicializacion de los subsistemas
    # ========================================

    '''
    No es necesario un proceso para InputInterface porque se usa interrupciones y se
    lanzan en segundo plano las funciones que las manejan
    '''
    input_interface = InputInterface(event_queue=event_queue)
    
    '''
    Definicion de los subsistemas como (nombre, funcion, args) para poder relanzarlos desde el watchdog.

    No se inicializa en un proceso el subsistema de inferencia por un error de comparticion de recursos:
    Cuando se inicializa el detector con la camara en un proceso se queda bloqueado por
    no poder compartir el recurso de USB-C entre el main y el proceso hijo.
    ''' 
    process_definitions = [
        ("handler",   handler,   (event_queue, cmd_detector, cmd_alerts, log_queue, barrier, initialized_handler)),
        ("output",    output_sync, (cmd_alerts, log_queue, barrier, initialized_output)),
    ]
 
    processes = _start_all(process_definitions)
    
    # =================================================
    # Watchdog e inferencia en el proceso principal
    # =================================================
    
    processes_lock = threading.Lock() # Para evitar condiciones de carrera con processes
    stop_event = threading.Event() # Para avisar que se tiene que parar el watchdog

    watchdog_thread = threading.Thread(
        target=watchdog,
        args=(processes, process_definitions, logger, stop_event, processes_lock),
        daemon=True,
        name="watchdog"
    )
    watchdog_thread.start()
    
    logger.info("Iniciando sistema inferencia...")
    try:
        detector = DetectorCameraOak()
        barrier.wait() # Punto de sincronizacion del inicio de todos los subsistemas
        
        logger.info("=" * 60)
        logger.info("SISTEMA INICIALIZADO. Entrando en funcionamiento...")
        logger.info("=" * 60)
        
        event_queue.put(Event(EventType.INIT, None))
        while True:
            try:
                event: Event = cmd_detector.get_nowait()
                if event.type == EventType.TOGGLE_STATE:
                    logger.debug("Evento TOGGLE_STATE recibido")
                    detector.toggle_state()
            except Empty:
                pass

            data = None
            try:  
                data = detector.detection()
            except Exception:
                continue # Descartamos el frame. Detector loguea el warning
                
            if data:
                try:
                    event_queue.put(Event(EventType.DETECTION, data), block=False)
                except Full:
                    pass # La cola de eventos esta llena, descartando evento
            
    except KeyboardInterrupt:
        logger.info("Interrupcion de teclado recibida, apagando sistema...")
        
    except Exception:
        logger.critical("Fallo al inicializar el detector.")
    
    finally:
        stop_event.set()
        watchdog_thread.join(timeout=WATCHDOG_INTERVAL + 1)
        _stop_all(processes, logger, processes_lock)
        input_interface.cleanup()
        listener.stop()

if __name__ == "__main__":
    main()
