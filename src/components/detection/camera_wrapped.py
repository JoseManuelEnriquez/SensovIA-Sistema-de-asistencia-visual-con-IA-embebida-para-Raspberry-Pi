from abc import ABC, abstractmethod
from .camera_oak import Camera_oak
import cv2
import numpy as np
import logging

logger = logging.getLogger(__name__)

class Camera(ABC):
    """Interfaz abstracta para la gestión de dispositivos de captura.

    Define el contrato mínimo que cualquier implementación de cámara debe
    cumplir para ser compatible con el sistema de visión.
    """

    @abstractmethod
    def get_frame(self):
        """Captura y devuelve un frame del dispositivo preprocesado.

        Returns:
            numpy.ndarray: Array de shape ``(1, 3, 640, 640)`` en formato
                NCHW, normalizado en ``[0.0, 1.0]``, listo para inferencia.
            None: Si no hay frames disponibles o el dispositivo no está activo.
        """
        pass

    @abstractmethod
    def _preprocess(self, frame: np.ndarray):
        """Realiza el tratamiento inicial del frame crudo de la cámara.

        Args:
            frame: Array BGR de shape ``(H, W, 3)`` capturado por el dispositivo.

        Returns:
            numpy.ndarray: Frame transformado listo para el modelo de inferencia.
        """
        pass

class Camera_wrapped(Camera):
    """Adaptador para la cámara OAK sobre la interfaz Camera.

    Envuelve la funcionalidad nativa de la librería OAK para garantizar
    la compatibilidad con el resto del sistema de visión.

    Attributes:
        _camera (Camera_oak): Instancia del SDK nativo de la cámara OAK.
    """
    
    def __init__(self):
        """Inicializa el adaptador con una instancia de la cámara OAK.

        Raises:
            Exception: Cualquier error lanzado por ``Camera_oak`` durante
                su inicialización se propaga al llamador con contexto de log.
        """   
        self._camera = Camera_oak()

    def get_frame(self):
        """Captura un frame de la cámara OAK y lo preprocesa.

        Returns:
            numpy.ndarray: Array de shape ``(1, 3, 640, 640)`` listo para
                inferencia, o ``None`` si no hay frames disponibles.
        """
        frame = self._camera.get_frame()
        if frame is None:
            logger.debug("No hay frames disponibles en la cámara OAK")
            return None
        return self._preprocess(frame=frame)

    def _preprocess(self, frame):
        """Aplica letterbox y normalización al frame para el modelo YOLO.

        Redimensiona manteniendo el aspect ratio, añade padding gris neutro
        hasta 640x640, convierte a RGB, normaliza a ``[0.0, 1.0]`` y
        transpone al formato NCHW esperado por ONNX Runtime.

        Args:
            frame: Array BGR de shape ``(H, W, 3)``.

        Returns:
            numpy.ndarray: Array de shape ``(1, 3, 640, 640)`` en formato
                NCHW con dtype ``float32``.
        """
        target = 640

        # --- Letterbox: resize manteniendo aspect ratio ---
        h, w = frame.shape[:2]
        scale = target / max(h, w)
        new_w, new_h = int(w * scale), int(h * scale)

        resized = cv2.resize(frame, (new_w, new_h))

        # Padding centrado hasta 640x640 con gris neutro (114 es el estándar YOLO)
        canvas = np.full((target, target, 3), 114, dtype=np.uint8)
        pad_top  = (target - new_h) // 2
        pad_left = (target - new_w) // 2
        canvas[pad_top:pad_top + new_h, pad_left:pad_left + new_w] = resized
        
        img_rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)
        img_normalized = img_rgb.astype(np.float32) / 255.0
        img_transposed = np.transpose(img_normalized, (2, 0, 1))  # HWC -> CHW
        return np.expand_dims(img_transposed, axis=0)             # CHW -> NCHW
