"""
Programa principal para comprobar el correcto despliegue y funcionamiento de la camara OAK e inferencia 
del modelo.
"""

import os
import sys

# 1. Obtener la ruta de 'TFG' (un nivel arriba de 'tests/')
raiz_tfg = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# 2. Apuntar a 'src' que es donde residen los módulos
ruta_src = os.path.join(raiz_tfg, 'src')

# 3. Añadir 'src' al path para que 'import components' funcione
sys.path.insert(0, ruta_src)

from components.detection import Detector
import logging

# =================================================================
# CONFIGURACIÓN DE LOGGING
# =================================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),  # Ver en consola
        logging.FileHandler("logs/test_detection.log")  # Guardar en archivo
    ]
)
logger = logging.getLogger(__name__)

def main():
    logger.info("Comienzo test integracion del subsistema de deteccion")
    try:
        detector = Detector()
    except (Exception, FileNotFoundError):
        logger.error("Fallo test integracion")
        logger.info("Test finalizado")
        return 

    logger.info("Realizacion de deteccion")
    try:
        object_list = detector.detection()
    except Exception:
        logger.error("Fallo durante la deteccion")
        logger.info("Test finalizado")
        return
    
    if object_list is None:
        logger.error("detection() devolvió None — posible fallo en inferencia o frame vacío")
    assert object_list is not None, "detection() no debe devolver None en condiciones normales"

    assert isinstance(object_list, list), "detection() debe devolver una lista"

    if object_list:
        logger.info("Objetos detectados: %d", len(object_list))
        for obj in object_list:
            if not hasattr(obj, 'category'):
                logger.error("Objeto sin atributo 'category': %s", obj)
            assert hasattr(obj, 'category'), "Cada objeto debe tener atributo 'category'"
            logger.info("Categoria: %s", obj.category)
    else:
        logger.info("Ningún objeto detectado (escena vacía)")

    logger.info("Test finalizado correctamente")
if __name__ == "__main__":
    main()