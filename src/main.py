#!/usr/bin/env python3
"""
Programa principal para pruebas del componente InputInterface.
Configura los botones GPIO y verifica su funcionamiento.
"""

import RPi.GPIO as GPIO
import time
import signal
import sys
from components.input.input_interface import InputInterface
from components.events.event_handler import EventHandler
from components.events.event_type import EventType
from components.events.events import Event


class TestEventHandler(EventHandler):
    """Manejador de eventos para las pruebas de entrada."""
    
    def __init__(self):
        """Inicializa el manejador con contadores de eventos."""
        self.event_count = {
            EventType.TOGGLE_STATE: 0,
            EventType.VOL_UP: 0,
            EventType.VOL_DOWN: 0,
        }
        self.start_time = time.time()
    
    def receive_event(self, event: Event):
        """Procesa un evento recibido.
        
        Args:
            event: El evento a procesar.
        """
        elapsed = time.time() - self.start_time
        
        if event.type == EventType.TOGGLE_STATE:
            self.event_count[EventType.TOGGLE_STATE] += 1
            print(f"\n[{elapsed:.2f}s] ✓ BOTÓN SLEEP activado (GPIO 3 - 2 segundos)")
            print(f"  Evento: TOGGLE_STATE | Total: {self.event_count[EventType.TOGGLE_STATE]}")
        
        elif event.type == EventType.VOL_UP:
            self.event_count[EventType.VOL_UP] += 1
            print(f"\n[{elapsed:.2f}s] ✓ BOTÓN VOL_UP activado (GPIO 4)")
            print(f"  Evento: VOL_UP | Total: {self.event_count[EventType.VOL_UP]}")
        
        elif event.type == EventType.VOL_DOWN:
            self.event_count[EventType.VOL_DOWN] += 1
            print(f"\n[{elapsed:.2f}s] ✓ BOTÓN VOL_DOWN activado (GPIO 5)")
            print(f"  Evento: VOL_DOWN | Total: {self.event_count[EventType.VOL_DOWN]}")
    
    def print_summary(self):
        """Imprime un resumen de los eventos recibidos."""
        total_elapsed = time.time() - self.start_time
        total_events = sum(self.event_count.values())
        
        print("\n" + "="*60)
        print("RESUMEN DE PRUEBAS")
        print("="*60)
        print(f"Tiempo total: {total_elapsed:.2f}s")
        print(f"Total de eventos: {total_events}")
        print(f"  - TOGGLE_STATE (Sleep): {self.event_count[EventType.TOGGLE_STATE]}")
        print(f"  - VOL_UP        (GPIO 4): {self.event_count[EventType.VOL_UP]}")
        print(f"  - VOL_DOWN      (GPIO 5): {self.event_count[EventType.VOL_DOWN]}")
        print("="*60 + "\n")


def manejador_interrupcion(signum, frame):
    """Manejador para limpiar los pines GPIO al recibir Ctrl+C."""
    print("\n\n⚠ Interrumpido por el usuario. Limpiando GPIO...")
    GPIO.cleanup()
    print("✓ GPIO limpiado correctamente")
    sys.exit(0)


def main():
    """Función principal."""
    
    print("\n" + "="*60)
    print("PRUEBA DEL COMPONENTE InputInterface")
    print("="*60)
    print("\nConfiguración de botones:")
    print("  • GPIO 3 (SLEEP)   : Requiere 2 segundos presionado → TOGGLE_STATE")
    print("  • GPIO 4 (VOL_UP)  : Activación inmediata → VOL_UP")
    print("  • GPIO 5 (VOL_DOWN): Activación inmediata → VOL_DOWN")
    print("\n⏱️  Monitoreando botones durante 60 segundos...")
    print("(Presiona Ctrl+C para salir antes)\n")
    
    # Registrar manejador para Ctrl+C
    signal.signal(signal.SIGINT, manejador_interrupcion)
    
    try:
        # Crear manejador de eventos y la interfaz de entrada
        handler = TestEventHandler()
        input_interface = InputInterface(handler)
        
        print("✓ InputInterface configurado correctamente\n")
        
        # Monitorear durante 60 segundos
        tiempo_inicio = time.time()
        duracion_prueba = 60
        
        while time.time() - tiempo_inicio < duracion_prueba:
            tiempo_restante = duracion_prueba - (time.time() - tiempo_inicio)
            print(f"\r⏳ Tiempo restante: {tiempo_restante:.1f}s", end="", flush=True)
            time.sleep(0.5)
        
        print("\n")
        
    except Exception as e:
        print(f"\n✗ Error durante la ejecución: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Mostrar resumen
        handler.print_summary()
        
        # Limpiar GPIO
        print("Limpiando GPIO...")
        GPIO.cleanup()
        print("✓ GPIO limpiado correctamente\n")


if __name__ == "__main__":
    main()
