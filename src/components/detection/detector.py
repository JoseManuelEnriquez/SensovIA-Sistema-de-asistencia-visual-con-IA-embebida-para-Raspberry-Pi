from object import Object
from events import EventHandler
from camera_wrapped import Camera, Camera_wrapped

class Detector:
    """Controlador principal para la detección y filtrado de objetos.

    Esta clase coordina el flujo entre la captura de frames, el análisis 
    de visión artificial y la notificación de eventos. Gestiona el estado 
    operativo del sistema de detección.

    Attributes:
        state: Booleano que indica si la detección está activa o en reposo.
        handler: Instancia encargada de gestionar los eventos generados.
        reference_list: Lista de objetos de referencia para la comparación.
        camera: Interfaz de la cámara para la obtención de frames.
    """
    
    def __init__(self, handler: EventHandler):
        """Inicia el detector con su manejador de eventos.

        Args:
            handler: Instancia de EventHandler para la comunicación de eventos.
        """
        self.__state = True
        self.__handler = handler
        self.__reference_list = list() # Esto es provisional
        self.__camera: Camera = Camera_wrapped(None) # Provisional tambien

    def detection(self):
        """Ejecuta el ciclo principal de captura y reconocimiento de objetos.

        Coordina la obtención del frame, el paso por el modelo de IA y la 
        posterior generación de eventos si se cumplen los criterios.
        """
        pass 

    def state_on(self):
        """Activa el sistema de detección."""
        self.__state = True

    def state_sleep(self):
        """Pone el sistema de detección en modo de bajo consumo o pausa."""
        self.__state = False

    def __apply_filter(self, object_list: list): # Pensar en cambiar a set u otra estructura
        """Filtra la lista de objetos detectados según criterios de relevancia.

        Args:
            object_list: Lista de objetos crudos detectados por el modelo.

        Returns:
            list: Objetos que han superado los filtros de confianza y persistencia.
        """
        pass    

    def __discard_object(self, object: Object):
        """Determina si un objeto individual debe ser ignorado.

        Args:
            object_detected: El objeto a evaluar.

        Returns:
            bool: True si el objeto debe ser descartado, False en caso contrario.
        """
        pass
