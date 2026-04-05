#!/usr/bin/env python3
"""
Programa principal para pruebas del componente InputInterface.
Hace uso del módulo logging para un seguimiento estructurado.
"""

import RPi.GPIO as GPIO
import time
import signal
import sys
import logging
from components.input.input_interface import InputInterface
from components.events.event_handler import EventHandler
from components.events.event_type import EventType
from components.events.events import Event

# =================================================================
# CONFIGURACIÓN DE LOGGING
# =================================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),  # Ver en consola
        logging.FileHandler("input_test.log")  # Guardar en archivo
    ]
)
logger = logging.getLogger(__name__)

class TestEventHandler(EventHandler):
    """Manejador de eventos para las pruebas de entrada."""
    
    def __init__(self):
        self.event_count = {
            EventType.TOGGLE_STATE: 0,
            EventType.VOL_UP: 0,
            EventType.VOL_DOWN: 0,
        }
        self.start_time = time.time()
    
    def receive_event(self, event: Event):
        elapsed = time.time() - self.start_time
        
        # Mapeo de mensajes para evitar repetir código
        msg_map = {
            EventType.TOGGLE_STATE: ("SLEEP (GPIO 3 - 2s)", "TOGGLE_STATE"),
            EventType.VOL_UP: ("VOL_UP (GPIO 4)", "VOL_UP"),
            EventType.VOL_DOWN: ("VOL_DOWN (GPIO 5)", "VOL_DOWN")
        }

        if event.type in msg_map:
            self.event_count[event.type] += 1
            nombre, e_type = msg_map[event.type]
            # Usamos logger.info para eventos normales
            logger.info(f"✓ BOTÓN {nombre} activado | Evento: {e_type} | Total: {self.event_count[event.type]}")
    
    def print_summary(self):
        total_elapsed = time.time() - self.start_time
        total_events = sum(self.event_count.values())
        
        # Usamos logger.info para el resumen final
        summary = (
            f"\n" + "="*40 +
            f"\nRESUMEN DE PRUEBAS" +
            f"\n" + "="*40 +
            f"\nTiempo total: {total_elapsed:.2f}s" +
            f"\nTotal eventos: {total_events}" +
            f"\n  - SLEEP   : {self.event_count[EventType.TOGGLE_STATE]}" +
            f"\n  - VOL_UP  : {self.event_count[EventType.VOL_UP]}" +
            f"\n  - VOL_DOWN: {self.event_count[EventType.VOL_DOWN]}" +
            f"\n" + "="*40
        )
        logger.info(summary)


def manejador_interrupcion(signum, frame):
    logger.warning("Interrupción detectada (Ctrl+C). Limpiando...")
    GPIO.cleanup()
    sys.exit(0)


def main():
    logger.info("Iniciando prueba de sistema: InputInterface")
    logger.info("Pines: Sleep=3, VolUp=4, VolDown=5")
    
    signal.signal(signal.SIGINT, manejador_interrupcion)
    
    handler = TestEventHandler()
    
    try:
        # Intentamos inicializar la interfaz
        input_interface = InputInterface(handler)
        logger.info("✓ InputInterface cargada correctamente")
        
        duracion_prueba = 60
        tiempo_inicio = time.time()
        
        logger.info(f"⏱️  Monitoreando durante {duracion_prueba} segundos...")
        
        while time.time() - tiempo_inicio < duracion_prueba:
            # El feedback visual del tiempo restante lo dejamos con print 
            # para que no llene el log de basura, usando \r para la misma línea
            restante = int(duracion_prueba - (time.time() - tiempo_inicio))
            print(f"⏳ Tiempo restante: {restante}s  ", end="\r")
            time.sleep(1)
            
    except Exception as e:
        # logger.exception incluye automáticamente el Traceback del error
        logger.exception("✗ Error crítico durante la ejecución:")
    
    finally:
        handler.print_summary()
        GPIO.cleanup()
        logger.info("✓ GPIO limpiado y script finalizado.")

if __name__ == "__main__":
    main()