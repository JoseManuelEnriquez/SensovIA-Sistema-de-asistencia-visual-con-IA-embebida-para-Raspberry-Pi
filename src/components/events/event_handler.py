from .events import Event
from .event_type import EventType
from components.output import AlertController 
from components.detection import Detector
from components.detection import Object

from multiprocessing import Queue
from queue import Empty
import time
import logging

logger = logging.getLogger(__name__)

class EventHandler:
    """Manejador de eventos que coordina la detección y las alertas.

    Esta clase procesa una cola de eventos (detecciones, cambios de volumen, 
    estados del sistema) y gestiona el historial de alertas para evitar 
    notificaciones redundantes.

    Attributes:
        detector (Detector): Componente encargado de la lógica de detección.
        alert_controller (AlertController): Componente que gestiona las salidas de alerta.
    """

    def __init__(self, detector_queue: Queue, alerts_queue: Queue):
        """Inicializa el EventHandler con sus dependencias y estado inicial.

        Args:
            detector: Instancia del detector de objetos.
            alert_controller: Instancia del controlador de alertas.
        """
        logger.info("Inicializando manejador de evento")
        self._detector = detector_queue
        self._alerts = alerts_queue

        self._state: bool = True # Cuando True = on, False = off
        
        # Para control de alertas redundantes
        self._alert_history: set = set()
        self._repetition_threshold: int = 10 # cambiar en un futuro
        self._last_time: int = 0
        logger.info("Manejador de eventos inicializado")

    def toggle_state(self):
        logger.info("Cambiado de estado")
        self._state = not self._state

    def manage_event(self, event: Event):
        """Extrae y procesa el siguiente evento de la cola.
        """
        try:
            logger.info(f"Procesando evento {event.type}")
            if event.type == EventType.TOGGLE_STATE:
                self._event_toggle_state(event)
            
            elif event.type == EventType.VOL_UP:
                self._event_volume(event)

            elif event.type == EventType.VOL_DOWN:
                self._event_volume(event)
            
            elif event.type == EventType.DETECTION:
                self._event_detection(event.data)

        except (ValueError, TypeError, RuntimeError) as e:
            logger.error(f"EVENT HANDLER: Fallo procesamiento de un evento, {e}", exc_info=True)
            # Si da un error en un evento, lo descartamos no lo reintentamos
        
    def _event_toggle_state(self, event: Event):
        """Alterna el estado de actividad del detector, el controlador y el manejador."""
        self.toggle_state()
        self._detector.put(event)
        self._alerts.put(event)
        logger.debug("Evento TOGGLE_STATE procesado")

    def _event_volume(self, event: Event):
        """Gestiona el cambio de volumen en el controlador de alertas.

        Args:
            event_type: Tipo de evento de volumen (Subir/Bajar).
        """
        if not(self._state):
            return
        
        if not(isinstance(event, Event)):
            raise TypeError("Error de tipo en el parametro event.")

        self._alerts.put(event)
        logger.debug("Evento cambiar volumen procesado")

    def _event_detection(self, objects: list):
        """Procesa una lista de objetos detectados y notifica las alertas válidas.

        Args:
            objects: Lista de instancias de Object detectadas en un frame.
        """

        if not(self._state):
            return

        try:
            object_list: list = []
            logger.debug("Descartando alertas y calculando puntuaciones")
            for obj in objects: 
                if not(self._discard_alert(obj)):
                    obj.set_score(self._calculate_scoring(obj))
                    object_list.append(obj)

            object_list.sort()
            event = Event(EventType.DETECTION, object_list)
            self._alerts.put(event)
            logger.debug("Evento DETECTION procesado")
        except ValueError as e:
            raise RuntimeError(f"Error en el manejo de evento deteccion: {e}.") from e

    def _calculate_scoring(self, obj: Object) -> int:
        """Calcula la prioridad de una detección basada en atributos específicos.

        Asigna una puntuación numérica (score) sumando pesos según la ubicación 
        horizontal, la gravedad de la alerta y la proximidad del objeto detectado. 
        Este valor se utiliza posteriormente para ordenar las alertas por relevancia.

        Args:
            obj: Una instancia de la clase Object que contiene los atributos 
                'direction', 'severity' y 'distance'.

        Returns:
            int: Valor total del scoring. El rango posible es [0, 10], donde 10 
                representa la máxima prioridad.

        Notas de pesos:
            - Ubicación: center (+3), side (+1).
            - Gravedad: grave (+3), medio (+2), leve (+1).
            - Distancia: cerca (+4), media (+2), lejos (+0).
        """

        if obj is None:
            raise ValueError("Parametro objeto no inicializado.")
        
        score = 0

        # Agregar peso Ubicacion
        if obj.direction == 'center':
            score += 3
        elif obj.direction == 'left':
            score += 1
        elif obj.direction == 'right':
            score += 1
        else:
            score += 0

        # Agregar peso gravedad
        if obj.severity == 'grave':
            score += 3
        elif obj.severity == 'medio':
            score += 2
        elif obj.severity == 'leve':
            score += 1
        else:
            score += 0

        # Agregar peso distancia
        if obj.distance == "cerca":
            score += 4
        elif obj.distance == "distancia media":
            score += 2
        elif obj.distance == "lejos":
            score += 0
        else:
            score += 0

        return score    
        
    def _discard_alert(self, obj: Object) -> bool:
        """Determina si una alerta debe ser descartada por redundancia.

        Si ha pasado el tiempo umbral, el historial se limpia. De lo contrario,
        se verifica si el objeto ya ha sido notificado recientemente.

        Args:
            obj: El objeto detectado que se desea evaluar.

        Returns:
            bool: True si la alerta debe ser descartada, False si es nueva.
        """
        if obj is None:
            raise ValueError("Parametro objeto no inicializado.")
        
        current_time = time.time()
        if current_time - self._last_time > self._repetition_threshold:
            logger.debug("Reiniciando historial de alertas")
            self._last_time = current_time
            self._alert_history.clear()
            self._alert_history.add(obj)
            return False
        else:
            if obj in self._alert_history:
                logger.debug("Descartando objeto")
                return True
            else:
                self._alert_history.add(obj)
                return False
            
            