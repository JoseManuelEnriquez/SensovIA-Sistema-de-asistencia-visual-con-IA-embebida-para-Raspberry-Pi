import depthai as dai
import logging

"""
CONTEXTO DEL SISTEMA DEPTHAI:
DepthAI no es únicamente una librería, sino una forma de montar un "circuito"
de hardware dentro de la cámara OAK. Elementos clave:
  1. Pipeline : Colección de nodos y enlaces (definición del flujo de trabajo).
  2. Nodos    : Funcionalidades específicas (sensores, redes neuronales, etc.).
  3. Device   : Representación del hardware físico.

En este módulo se usa el nodo 'Camera' para producir mensajes 'ImgFrame',
extraídos mediante una cola de salida para su procesamiento posterior.
"""

logger = logging.getLogger(__name__)

class Camera_oak:
    """Gestiona la captura de imágenes de una cámara OAK con DepthAI.

    Abstrae la configuración del Pipeline, la creación de nodos y la gestión
    de la cola de salida para obtener frames compatibles con OpenCV.

    Attributes:
        _pipeline (dai.Pipeline): Pipeline de DepthAI con el nodo de cámara.
        _videoQueue: Cola de salida de frames en formato BGR.
    """

    def __init__(self):
        """Inicializa el pipeline de DepthAI y arranca el dispositivo.

        Raises:
            RuntimeError: Si no se detecta hardware OAK conectado.
            Exception: Si falla cualquier paso de la configuración del pipeline.
        """
        try:
            # 1. Definir el Pipeline
            self._pipeline = dai.Pipeline()
            
            # 2. Creamos el nodo Camera y obtenemos la cola de video
            self._cam = self._pipeline.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_A)
            self._videoQueue = self._cam.requestFullResolutionOutput(type=dai.ImgFrame.Type.BGR888p, fps=1).createOutputQueue(maxSize=1, blocking=False)
        
            # 3. Cargamos el pipeline en el dispositivo
            self._pipeline.start()
        except Exception:
            logger.critical("Fallo al inicializar el pipeline de la cámara OAK")
            raise
        logger.info("Pipeline de la cámara OAK iniciado correctamente")

    def get_frame(self):
        """Recupera el último frame disponible en la cola de salida.

        Returns:
            numpy.ndarray: Frame en formato BGR compatible con OpenCV,
                o ``None`` si no hay frames nuevos o el pipeline se detuvo.
        """

        if not(self._pipeline.isRunning()):
            logger.warning("Se solicitó un frame con el pipeline detenido")
            return None
        
        videoIn = self._videoQueue.tryGet()
        if videoIn is not None:
            # Retorna el frame listo para OpenCV y ONNX (BGR, 8-bit)
            return videoIn.getCvFrame()
        
        return None

    def __del__(self):
        """Libera los recursos del hardware al destruir la instancia.

        Comprueba la existencia del pipeline antes de detenerlo para evitar
        errores si ``__init__`` no completó su ejecución correctamente.
        """
        if hasattr(self, '_pipeline') and self._pipeline.isRunning():
            self._pipeline.stop()
            logger.info("Pipeline de la cámara OAK detenido correctamente")


    


    