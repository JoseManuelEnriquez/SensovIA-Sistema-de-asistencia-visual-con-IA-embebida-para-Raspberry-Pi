from abc import ABC, abstractmethod
from .camera_oak import Camera_oak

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
        self.__camera = Camera_oak()
    
    def get_frame(self):
        """Captura un frame de la cámara OAK y lo preprocesa.

        Returns:
            El frame tras aplicar las transformaciones de preprocesamiento.
        """
        # Como la camara oak ya devuele un frame listo para el modelo no hace falta preprocess
        return self.__camera.get_frame()

    def _preprocess(self):
        """Aplica las transformaciones específicas para el sensor OAK."""
        pass
