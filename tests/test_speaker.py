import sys
import logging
import time
import os

# 1. Obtener la ruta de 'TFG' (un nivel arriba de 'tests/')
raiz_tfg = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# 2. Apuntar a 'src' que es donde residen los módulos
ruta_src = os.path.join(raiz_tfg, 'src')

# 3. Añadir 'src' al path para que 'import components' funcione
sys.path.insert(0, ruta_src)

from components.output.speaker import Speaker

# =================================================================
# LOGGING
# =================================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/test_speaker.log"),
    ],
)
logger = logging.getLogger(__name__)

# =================================================================
# TESTS
# =================================================================

def test_inicializacion_speaker():
    logger.info("— TEST 1: Inicialización del speaker —")

    try:
        speaker = Speaker()
    except Exception:
        logger.error("Error inicializacion del speaker")
        raise

    logger.info("Inicialización speaker correcta")
    return speaker

def test_reproducir_mensaje(speaker, message):
    logger.info("— TEST 2: Reproduccion de mensaje —")
    try:
        speaker.replay_message(message)
    except Exception:
        logger.error("Error al reproducir mensaje")
        raise
    logger.info("Reproduccion del mensaje correcta")

def test_cambiar_volumen(speaker):
    logger.info("- TEST 3: Configuracion Volumen -")
    logger.info("Aumentamos el volumen")
    speaker.configure_vol(Speaker.VolumeAction.UP)
    # Como por defecto es 50 y sabemos que aumenta de 5 en 5, debe de tener 55
    if speaker._vol != 55:
        logger.error("Error aumentar volumen")
    assert speaker._vol == 55

    speaker.configure_vol(Speaker.VolumeAction.DOWN)
    if speaker._vol != 50:
        logger.error("Error disminuir volumen")
    assert speaker._vol == 50
    logger.info("Configuracion del volumen correcto")

def main():
    
    logger.info("=" * 60)
    logger.info("INICIO TEST DE INTEGRACIÓN — SUBSISTEMA DE DETECCIÓN")
    logger.info("=" * 60)

    speaker = test_inicializacion_speaker()
    test_reproducir_mensaje(speaker, "Reproducion prueba uno")
    test_cambiar_volumen(speaker)

    logger.info("=" * 60)
    logger.info("TODOS LOS TESTS SUPERADOS")
    logger.info("=" * 60)

if __name__=="__main__":
    main()
