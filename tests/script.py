#!/usr/bin/env python3
"""
Script de configuración de GPIO para Raspberry Pi 3.
Configura GPIO 2 como salida para LED y GPIO 3 como entrada para botón.
Utiliza la librería RPi.GPIO
"""

import RPi.GPIO as GPIO
import time
import signal
import sys

# Configuración del modo de numeración de pines (BCM = numeración por GPIO)
GPIO.setmode(GPIO.BCM)

# Ignorar advertencias de pines ya en uso
GPIO.setwarnings(False)

# Definición de pines
LED_PIN = 2
BUTTON_PIN = 3

# Configurar el GPIO 2 como salida (para el LED)
GPIO.setup(LED_PIN, GPIO.OUT, initial=GPIO.LOW)
print(f"✓ GPIO {LED_PIN} configurado como salida para LED")

# Configurar el GPIO 3 como entrada con pull-up activado (para el botón)
GPIO.setup(BUTTON_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
print(f"✓ GPIO {BUTTON_PIN} configurado como entrada con pull-up para botón")


def parpadear_led(numero_veces=5, duracion=0.5):
    """Parpadea el LED un número de veces especificado."""
    print(f"\nParpadeando LED {numero_veces} veces...")
    for i in range(numero_veces):
        GPIO.output(LED_PIN, GPIO.HIGH)
        print(f"  LED ENCENDIDO ({i+1}/{numero_veces})")
        time.sleep(duracion)
        
        GPIO.output(LED_PIN, GPIO.LOW)
        print(f"  LED APAGADO")
        time.sleep(duracion)


def leer_boton():
    """Lee el estado del botón."""
    estado = GPIO.input(BUTTON_PIN)
    # Con pull-up: 1 = no presionado, 0 = presionado
    return "PRESIONADO" if estado == 0 else "NO PRESIONADO"


def manejador_interrupcion(signum, frame):
    """Manejador para limpiar los pines GPIO al recibir Ctrl+C."""
    print("\n\n⚠ Limpiando GPIO...")
    GPIO.output(LED_PIN, GPIO.LOW)
    GPIO.cleanup()
    print("✓ GPIO limpiado correctamente")
    sys.exit(0)


# Registrar el manejador de Ctrl+C
signal.signal(signal.SIGINT, manejador_interrupcion)

if __name__ == "__main__":
    print("\n" + "="*50)
    print("SCRIPT DE PRUEBA GPIO - Raspberry Pi 3")
    print("="*50)
    
    try:
        # Prueba: Parpadear LED
        parpadear_led(numero_veces=3, duracion=0.5)
        
        # Prueba: Leer botón durante 10 segundos
        print(f"\nMonitoreando botón durante 10 segundos...")
        print("(Presiona Ctrl+C para salir)")
        inicio = time.time()
        
        while time.time() - inicio < 10:
            estado_boton = leer_boton()
            print(f"  Botón: {estado_boton}", end="\r")
            time.sleep(0.1)
        
        print("\n✓ Script completado exitosamente")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
    
    finally:
        # Limpiar GPIO al finalizar
        GPIO.output(LED_PIN, GPIO.LOW)
        GPIO.cleanup()
        print("✓ GPIO limpiado")
