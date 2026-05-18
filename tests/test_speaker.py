"""
Módulo de pruebas de integración para el sistema de audio (Speaker).
 
Este archivo contiene tests manuales de integración que verifican el correcto
funcionamiento del componente `Speaker`, encargado de la reproducción de mensajes
de voz en el sistema. Las pruebas cubren tres aspectos fundamentales:
 
    1. Inicialización del objeto Speaker y comprobación de que no lanza excepciones.
    2. Reproducción de un mensaje de texto mediante síntesis de voz.
    3. Control del volumen (subir y bajar) y validación del estado interno del volumen.
 
Los resultados de cada test se registran tanto en la salida estándar como en el
archivo ``logs/test_speaker.log``. Este módulo está pensado para ejecutarse de forma
independiente durante el desarrollo y la validación del subsistema de audio, antes
de su integración completa en el sistema principal.
 
Uso típico::
 
    python test_speaker.py
 
Note:
    El archivo de log ``logs/test_speaker.log`` debe existir o el directorio ``logs/``
    debe estar creado previamente para evitar errores al iniciar el logger.
"""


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
    """Verifica que el objeto Speaker se inicializa sin errores.
 
    Instancia un objeto de la clase `Speaker` y comprueba que el constructor
    no lanza ninguna excepción. Si la inicialización falla, se registra el
    error y se propaga la excepción para detener la ejecución del test.
 
    Returns:
        Speaker: Instancia del speaker correctamente inicializada.
 
    Raises:
        Exception: Cualquier excepción lanzada durante la construcción del
            objeto `Speaker`.
    """
    logger.info("— TEST 1: Inicialización del speaker —")

    try:
        speaker = Speaker()
    except Exception:
        logger.error("Error inicializacion del speaker")
        raise

    logger.info("Inicialización speaker correcta")
    return speaker

def test_reproducir_mensaje(speaker, message):
    """Verifica que el Speaker reproduce un mensaje de texto sin errores.
 
    Llama al método `replay_message` del speaker con el mensaje proporcionado
    y comprueba que la reproducción se completa sin lanzar excepciones.
 
    Args:
        speaker (Speaker): Instancia del speaker previamente inicializada.
        message (str): Texto del mensaje que se desea reproducir por audio.
 
    Raises:
        Exception: Cualquier excepción lanzada durante la reproducción del
            mensaje.
    """
    logger.info("— TEST 2: Reproduccion de mensaje —")
    try:
        speaker.replay_message(message)
    except Exception:
        logger.error("Error al reproducir mensaje")
        raise
    logger.info("Reproduccion del mensaje correcta")

def test_reproducir_alert(speaker):
    logger.info("— TEST 3: Reproduccion de alert —")
    try:
        casos = [
            ("person", "left", "2.0"),
            ("car", "right", "1.0"),
            ("person", "center", "3.0"),
            ("dog", "left", "1.0"),
        ]
        for obj, direction, distance in casos:
            inicio = time.time()
            speaker.alert(obj, direction, distance)
            fin = time.time()
            logger.info(f"Latencia [{obj} {direction} {distance}]: {fin - inicio:.3f}s")
    except Exception:
        logger.error("Error al reproducir alert")
        raise
        
def test_cambiar_volumen(speaker):
    """Verifica el correcto funcionamiento del control de volumen del Speaker.
 
    Comprueba que las acciones de subir y bajar el volumen modifican el
    atributo interno ``_vol`` en los incrementos esperados (+5 al subir,
    -5 al bajar). El volumen de partida por defecto es 50.
 
    Args:
        speaker (Speaker): Instancia del speaker previamente inicializada.
 
    Raises:
        AssertionError: Si el volumen tras subir no es 55, o si tras bajar
            no vuelve a 50.
    """
    logger.info("- TEST 4: Configuracion Volumen -")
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
    """Punto de entrada principal que ejecuta todos los tests de integración.
 
    Orquesta la ejecución secuencial de los tres tests del subsistema de audio:
    inicialización, reproducción de mensaje y control de volumen. Registra el
    inicio y fin de la batería de tests mediante separadores visuales en el log.
    """
    logger.info("=" * 60)
    logger.info("INICIO TEST DE INTEGRACIÓN — SUBSISTEMA DE DETECCIÓN")
    logger.info("=" * 60)

    speaker = test_inicializacion_speaker()
    test_reproducir_mensaje(speaker, "Reproducion prueba uno")
    test_reproducir_alert(speaker)
    test_cambiar_volumen(speaker)

    logger.info("=" * 60)
    logger.info("TODOS LOS TESTS SUPERADOS")
    logger.info("=" * 60)

if __name__=="__main__":
    main()
