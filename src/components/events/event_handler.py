from .events import Event
from .event_type import EventType
from components.detection import Object

import multiprocessing 
import multiprocessing.queues 
from queue import Empty
import time
import logging

logger = logging.getLogger(__name__)

class EventHandler:
    """Coordina la detección de objetos y el envío de alertas mediante una cola de eventos.

    Actúa como núcleo de control del sistema: recibe eventos (detecciones de
    objetos, cambios de volumen y alternancia de estado), filtra para
    eliminar notificaciones de objetos redundantes y avisa al subsistema de salida por cola de comunicacion.

    Attributes:
        _detector (Queue): Cola de comunicación hacia el proceso detector.
        _alerts (Queue): Cola de comunicación hacia el controlador de alertas.
        _state (bool): Estado operativo del sistema. ``True`` = activo,
            ``False`` = inactivo.
        _alert_history (set): Conjunto de objetos notificados en el intervalo
            de tiempo actual, usado para suprimir alertas redundantes.
        _repetition_threshold (int): Segundos que deben transcurrir antes de
            limpiar el historial de alertas. Por defecto ``10``.
        _last_time (float): Marca de tiempo de la última limpieza del
            historial de alertas.
    """

    def __init__(self, detector_queue, alerts_queue):
        """Inicializa el EventHandler con las colas de comunicación necesarias.

        Args:
            detector_queue: Cola ``multiprocessing.Queue`` conectada al proceso
                de detección.
            alerts_queue: Cola ``multiprocessing.Queue`` conectada al
                controlador de alertas.

        Raises:
            TypeError: Si alguna de las colas es ``None`` o no es una instancia
                de ``multiprocessing.Queue``.
        """
        logger.info("Inicializando manejador de evento")

        if detector_queue is None or alerts_queue is None:
            logger.error("Colas de comando no inicializadas")
            raise TypeError("Error de inicializacion de las colas de comando")
        
        if not isinstance(detector_queue, multiprocessing.queues.Queue) or not isinstance(alerts_queue, multiprocessing.queues.Queue):
            logger.error("Colas de comandos no son instancias de Queue")
            raise TypeError("Las colas deben ser instancias de Queue")

        self._detector = detector_queue
        self._alerts = alerts_queue

        self._state: bool = True # Cuando True = on, False = off
        
        # Para control de alertas redundantes
        self._alert_history: set = set()
        self._repetition_threshold: int = 10 # cambiar en un futuro
        self._last_time: float = 0.0
        logger.info("Manejador de eventos inicializado")

    def toggle_state(self):
        """Alterna el estado operativo del sistema entre activo e inactivo.

        Cuando el estado pasa a ``False``, los eventos de detección y volumen
        son ignorados. Los eventos ``TOGGLE_STATE`` se procesan siempre
        independientemente del estado actual.
        """
        logger.info("Cambiado de estado")
        self._state = not self._state

    def manage_event(self, event: Event):
        """Distribuye un evento al método de procesamiento correspondiente.

        Actúa como despachador principal: identifica el tipo del evento
        recibido y delega su manejo a ``_event_toggle_state``,
        ``_event_volume`` o ``_event_detection`` según corresponda.

        Args:
            event: Instancia de ``Event`` que contiene el tipo y los datos
                asociados al evento a procesar.

        Raises:
            ValueError: Si ``event`` es ``None``.
            TypeError: Si ``event`` no es una instancia de ``Event``.
        """
        if event is None:
            logger.warning("Intento de procesamiento de un evento erroneo")
            raise ValueError("Parametro event no inicializado")

        if not isinstance(event, Event):
            logger.warning("Intento de procesamiento de una instancia diferente a Event")
            raise TypeError("El parametro event no es una instancia de la clase Event")
        
        if event.type == EventType.INIT:
            logger.info(f"Procesando evento {event.type}")
            try:
                # envio de señal al alert_controller para avisar que el sistema esta iniciado
                self._alerts.put(event) 
            except Exception:
                logger.warning("Evento INIT descartado: Cola cerrada")
                
        elif event.type == EventType.TOGGLE_STATE:
            logger.info(f"Procesando evento {event.type}")
            self._event_toggle_state(event)
            
        elif event.type == EventType.VOL_UP or event.type == EventType.VOL_DOWN:
            logger.info(f"Procesando evento {event.type}")
            self._event_volume(event)
       
        elif event.type == EventType.DETECTION:
            self._event_detection(event.data)
        
    def _event_toggle_state(self, event: Event):
        """Propaga un evento ``TOGGLE_STATE`` al detector y al controlador de alertas.

        Alterna el estado interno del manejador y reenvía el evento a ambas
        colas para que los procesos dependientes sincronicen su propio estado.

        Args:
            event: Instancia de ``Event`` de tipo ``TOGGLE_STATE``.

        Note:
            Si alguna cola está cerrada en el momento del envío, el evento se
            descarta y se registra una advertencia en el log sin lanzar
            excepción.
        """
        self.toggle_state()
        try:    
            self._detector.put(event)
            self._alerts.put(event)
        except ValueError:
            logger.warning("Evento TOGGLE_STATE descartado: Cola cerrada")
        logger.debug("Evento TOGGLE_STATE procesado")

    def _event_volume(self, event: Event):
        """Envía un evento de cambio de volumen al controlador de alertas.

        Si el sistema está inactivo (``_state = False``), el evento se ignora
        sin notificar ningún error.

        Args:
            event: Instancia de ``Event`` de tipo ``VOL_UP`` o ``VOL_DOWN``.

        Note:
            Si la cola de alertas está cerrada, el evento se descarta y se
            registra una advertencia en el log sin lanzar excepción.
        """
        if not(self._state):
            logger.debug("Estado inactivo: no procesamos el evento VOL")
            return
        
        try:
            self._alerts.put(event)
        except ValueError:
            logger.warning("Evento VOL descartado: Cola cerrada")
        logger.debug("Evento cambiar volumen procesado")

    def _event_detection(self, objects: list):
        """Filtra una lista de objetos detectados y encola las alertas válidas.

        Para cada objeto de la lista aplica ``_discard_alert`` para descartar
        detecciones redundantes. Los objetos que superan el filtro reciben una
        puntuación de prioridad calculada con ``_calculate_scoring``, se
        ordenan de mayor a menor prioridad y se encolan como un único evento
        ``DETECTION`` hacia el controlador de alertas.

        Si el sistema está inactivo (``_state = False``), el método retorna
        inmediatamente sin procesar nada.

        Args:
            objects: Lista de instancias de ``Object`` detectadas en un frame.

        Note:
            Los objetos con atributos inválidos que provocan ``ValueError``
            dentro de ``_discard_alert`` se descartan individualmente sin
            interrumpir el procesamiento del resto de la lista.
        """

        if not(self._state):
            logger.debug("Estado inactivo: no procesamos el evento DETECTION")
            return

        object_list: list = []
        for obj in objects: 
            try:    
                if not(self._discard_alert(obj)):
                    obj.set_score(self._calculate_scoring(obj))
                    object_list.append(obj)
            except ValueError:
                logger.warning("Objeto invalido descartado")    

        object_list.sort()
        if object_list:
            logger.debug("Generando alerta")
            event = Event(EventType.DETECTION, object_list)
            for obj in object_list:
                logger.debug(f"Obj: {obj.category} | distance {obj.distance} | direction {obj.direction} | score {obj.score}")
            try:
                self._alerts.put(event)
            except ValueError:
                logger.warning("Evento DETECTION descartado: Cola cerrada")
        # logger.debug("Evento DETECTION procesado")
            
    def _calculate_scoring(self, obj: Object) -> int:
        """Calcula la puntuación de prioridad de un objeto detectado.

        Asigna un valor numérico sumando pesos parciales según tres atributos
        del objeto: ubicación, gravedad de la alerta y proximidad.
        La puntuación resultante se usa para ordenar las alertas de mayor a
        menor relevancia antes de enviarlas al controlador.

        Args:
            obj: Instancia de ``Object`` con los atributos ``direction``,
                ``severity`` y ``distance`` ya establecidos.

        Returns:
            Puntuación total en el rango ``[0, 10]``, donde ``10`` indica la
            máxima prioridad. La tabla de pesos es:

            +--------------------+---------+--------+
            | Atributo           | Valor   | Peso   |
            +====================+=========+========+
            | Ubicación          | center  | +3     |
            +                    +---------+--------+
            |                    | left    | +1     |
            +                    +---------+--------+
            |                    | right   | +1     |
            +--------------------+---------+--------+
            | Gravedad           | grave   | +3     |
            +                    +---------+--------+
            |                    | medio   | +2     |
            +                    +---------+--------+
            |                    | leve    | +1     |
            +--------------------+---------+--------+
            | Distancia          | cerca   | +4     |
            +                    +---------+--------+
            |                    | media   | +2     |
            +                    +---------+--------+
            |                    | lejos   | +0     |
            +--------------------+---------+--------+

        Raises:
            ValueError: Si ``obj`` es ``None``.
        """

        if obj is None:
            logger.warning("No se pudo realizar el calculo de puntuacion de un objeto")
            raise ValueError("Parametro obj no inicializado.")
        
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
        if obj.distance >= 0.2 and obj.distance < 1.0:
            score += 4
        elif obj.distance >= 1.0 and obj.distance < 2.0:
            score += 2
        elif obj.distance >= 2.0 and obj.distance < 3.0:
            score += 0
        else:
            score += 0

        return score    
        
    def _discard_alert(self, obj: Object) -> bool:
        """Determina si una alerta debe suprimirse por haber sido notificada recientemente.

        Compara el tiempo transcurrido desde la última limpieza del historial
        con ``_repetition_threshold``. Si el umbral se ha superado, limpia el
        historial y registra el objeto como nuevo. De lo contrario, comprueba
        si el objeto ya está en el historial para decidir si descartarlo.

        Args:
            obj: Instancia de ``Object`` que se desea evaluar.

        Returns:
            ``True`` si la alerta debe suprimirse porque el objeto ya fue
            notificado en el intervalo actual. ``False`` si la alerta es nueva
            y debe procesarse.

        Raises:
            ValueError: Si ``obj`` es ``None``.
        """

        if obj is None:
            logger.warning("No se pudo realizar el descarte de un objeto")
            raise ValueError("Parametro obj no inicializado.")
        
        current_time = time.time()
        if current_time - self._last_time > self._repetition_threshold:
            logger.debug("Reiniciando historial de alertas")
            self._last_time = current_time
            self._alert_history.clear()
            self._alert_history.add(obj)
            return False
        else:
            if obj in self._alert_history:
                return True
            else:
                self._alert_history.add(obj)
                return False
            
            
