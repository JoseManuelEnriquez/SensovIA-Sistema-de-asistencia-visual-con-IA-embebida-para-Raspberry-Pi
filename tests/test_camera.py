"""
Programa principal para comprobar el correcto despliegue y funcionamiento de la camara OAK.
"""

import os
import sys

# 1. Obtener la ruta de 'TFG' (un nivel arriba de 'tests/')
raiz_tfg = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# 2. Apuntar a 'src' que es donde residen los módulos
ruta_src = os.path.join(raiz_tfg, 'src')

# 3. Añadir 'src' al path para que 'import components' funcione
sys.path.insert(0, ruta_src)

from components.detection.camera_oak import Camera_oak
import logging
import time

# =================================================================
# CONFIGURACIÓN DE LOGGING
# =================================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),  # Ver en consola
        logging.FileHandler("logs/camera_test.log")  # Guardar en archivo
    ]
)
logger = logging.getLogger(__name__)

def main():
    logger.info("Comienzo del test de integracion")
    logger.info("Inicializando camara oak")
    try:
        camera = Camera_oak()
    except Exception:
        logger.error("Fallo al inicializar camara oak")
        logger.info("Test finalizado")
        return

    logger.info("Camara inicializada correctamente")

    frame = None
    for _ in range(10):
        frame = camera.get_frame()
        if frame is not None:
            break
        time.sleep(0.2)

    if frame is None:
        logger.error("La cámara no devolvió ningún frame")
    assert frame is not None, "La cámara no devolvió ningún frame"

    if frame.ndim != 3:
        logger.error("El frame no tiene 3 canales BGR")
    assert frame.ndim == 3, "El frame no tiene 3 canales BGR"

    if not (frame.shape[0] > 0 and frame.shape[1] > 0):
        logger.error("Dimensiones inválidas: %s", frame.shape)
    assert frame.shape[0] > 0 and frame.shape[1] > 0, "Dimensiones inválidas"

    if frame.mean() <= 5:
        logger.error("El frame está completamente negro (mean=%.2f)", frame.mean())
    assert frame.mean() > 5, "El frame está completamente negro"

    if frame.std() <= 5:
        logger.error("El frame no tiene varianza (std=%.2f)", frame.std())
    assert frame.std() > 5, "El frame no tiene varianza"

    logger.info("Todas las comprobaciones superadas correctamente")
    logger.info("Test finalizado")

if __name__ == "__main__":
    main()