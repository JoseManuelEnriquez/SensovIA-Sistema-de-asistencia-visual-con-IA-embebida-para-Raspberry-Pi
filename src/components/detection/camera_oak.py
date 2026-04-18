import depthai as dai
import logging
"""
CONTEXTO DEL SISTEMA DEPTHAI:
DepthAI no es únicamente una librería, sino una forma de montar un "circuito" 
de hardware dentro de la cámara OAK. Elementos clave:

1. Pipeline: Colección de nodos y enlaces (definición del flujo de trabajo).
2. Nodos: Funcionalidades específicas (sensores, redes neuronales, etc.).
3. Clase Device: Representación del hardware físico.

En este script, utilizamos el nodo 'Camera' para producir mensajes 'ImgFrame',
los cuales son extraídos mediante un 'request' de salida para su procesamiento.
"""

logger = logging.getLogger(__name__)

class Camera_oak:
    """
    Clase para gestionar la captura de imágenes de una cámara OAK utilizando la arquitectura de DepthAI.
    
    Esta clase abstrae la configuración del Pipeline, la creación de nodos y la gestión 
    de colas de salida para obtener frames procesables por OpenCV.
    """

    def __init__(self):
        """
        Inicializa el pipeline de DepthAI, configura el nodo de la cámara y arranca el dispositivo.
        
        Raises:
            RuntimeError: Si no se encuentra el hardware o falla la carga del pipeline.
        """
        try:
            # 1. Definir el Pipeline
            self._pipeline = dai.Pipeline()
            
            # 2. Creamos el nodo Camera y obtenemos la cola de video
            self._cam = self._pipeline.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_A)
            self._videoQueue = self._cam.requestFullResolutionOutput(type=dai.ImgFrame.Type.BGR888p, fps=1).createOutputQueue(maxSize=1, blocking=False)
        
            # 3. Cargamos el pipeline en el dispositivo
            self._pipeline.start()
        except Exception as e:
            logger.error(f"CAMERA OAK: Error al inicializar camara, {e}", exc_info=True)
            raise RuntimeError(f"No se pudo inicializar la cámara OAK: {e}") from e

    def get_frame(self):
        """
        Recupera el último frame capturado por la cámara desde la cola de salida.

        Returns:
            numpy.ndarray: El frame en formato BGR (compatible con OpenCV) si está disponible.
            None: Si no hay frames nuevos o el pipeline se ha detenido.
        """

        if not(self._pipeline.isRunning()):
            return None
        
        videoIn = self._videoQueue.tryGet()
        if videoIn is not None:
            # Retorna el frame listo para OpenCV y ONNX (BGR, 8-bit)
            return videoIn.getCvFrame()
        
        return None

    def __del__(self):
        """
        Garantiza que el pipeline se detenga y se liberen los recursos del hardware 
        al destruir la instancia de la clase.
        """
        if self._pipeline.isRunning():
            self._pipeline.stop()


    


    