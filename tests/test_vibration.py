# =================================================================
# TEST DE INTEGRACIÓN — RASPBERRY Y PULSERA VIBRACION
#
# Verifica la conexion ble de la raspberry con la pulsera 
# de vibracion (Vibration)
# Flujo validado:
#   1. Escaneo de la pulsera de vibracion
#   2. Conexion con la pulsera
#   3. Envio de una señal para reproducir una vibracion lenta o 
#      rapida
#
# =================================================================

# ! Si se ha creado un enum para la velocidad de vibracion
# ! se debe cambiar en test_play_vibration.

import sys
import logging
import os
import asyncio
import time

# 1. Obtener la ruta de 'TFG' (un nivel arriba de 'tests/')
raiz_tfg = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# 2. Apuntar a 'src' que es donde residen los módulos
ruta_src = os.path.join(raiz_tfg, 'src')

# 3. Añadir 'src' al path para que 'import components' funcione
sys.path.insert(0, ruta_src)

from components.output.vibration import Vibration

# =================================================================
# LOGGING
# =================================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/test_vibration.log"),
    ],
)
logger = logging.getLogger(__name__)


# =================================================================
# TESTS
# =================================================================

async def test_inicializacion_ble(vibration):
    try:
        await vibration.init_ble()
    except Exception:
        logger.error("Error inicializacion de conexion")
        raise
    logger.info("Test de inicializacion superado")

async def test_play_vibration(vibration, data):
    try:
        await vibration.play_vibration(data)
    except Exception:
        logger.error("Cliente esta desconectado")
        raise
    logger.info("Test de reproduccion vibracion superado")

# =================================================================
# MAIN
# =================================================================

async def main_async():
    logger.info("=" * 60)
    logger.info("INICIO TEST DE INTEGRACIÓN — RPi <-> PULSERA")
    logger.info("=" * 60)

    logger.info("— TEST 1: Inicialización de ble —")
    vibration = Vibration()
    await test_inicializacion_ble(vibration)

    logger.info("- TEST 2: Reproducir vibracion rapida -")
    await test_play_vibration(vibration, vibration.TypeVibration.FAST) 
    time.sleep(1) # Para que no se solapen
    logger.info("- TEST 3: Reproducir vibracion lenta -")
    await test_play_vibration(vibration, vibration.TypeVibration.SLOW) 

    logger.info("=" * 60)
    logger.info("TODOS LOS TESTS SUPERADOS")
    logger.info("=" * 60)

def main():
    asyncio.run(main_async())

if __name__ == "__main__":
    main()