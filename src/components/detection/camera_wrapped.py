from abc import ABC, abstractmethod
from .camera_oak import Camera_oak
import cv2
import numpy as np

class Camera(ABC):
    """Interfaz abstracta para la gestión de dispositivos de captura.

    Define el contrato mínimo que cualquier implementación de cámara debe 
    cumplir para ser compatible con el sistema de visión.
    """

    @abstractmethod
    def get_frame(self):
        """Captura y devuelve un frame del dispositivo.

        Returns:
            numpy.ndarray: El frame procesado listo para el análisis. (REVISAR)
        """
        pass

    @abstractmethod
    def _preprocess(self):
        """Realiza el tratamiento inicial de los datos crudos de la cámara.

        Este método debe encargarse de tareas como redimensionado, 
        cambio de espacio de color o filtrado de ruido.
        """
        pass

class Camera_wrapped(Camera):
    """Adaptador para la cámara específica OAK.

    Implementa la interfaz Camera envolviendo la funcionalidad de la 
    librería nativa de OAK para asegurar la compatibilidad con el sistema.

    Attributes:
        camera: Instancia del SDK nativo de la cámara OAK.
        frame: Almacenamiento temporal del último frame capturado.
    """
    
    def __init__(self):
        """Inicia el adaptador con una instancia de cámara específica.

        """
        self._camera = Camera_oak()
    
    def get_frame(self):
        """Captura un frame de la cámara OAK y lo preprocesa.

        Returns:
            El frame tras aplicar las transformaciones de preprocesamiento.
        """
        frame = self._camera.get_frame()
        return self._preprocess(frame=frame)

    def _preprocess(self, frame):
        """Aplica las transformaciones específicas para el modelo."""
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
