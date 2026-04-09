from .event_type import EventType

class Event:
    """Representa un evento del sistema para la comunicación entre módulos.

    Esta clase es inmutable; una vez que se crea un evento, su tipo y datos
    no pueden ser modificados, asegurando la consistencia en el bus de eventos.

    Attributes:
        type: El tipo de evento definido en EventType
        data: Lista opcional de información adicional asociada al evento.
    """

    def __init__(self, type: EventType, data: list = None):
        """Inicializa una nueva instancia de Event.

        Args:
            event_type: El identificador del tipo de evento. Se recomienda 
                usar un Enum (ej. EventType.BUTTON_PRESSED).
            data: Una lista de datos adjuntos al evento. Por defecto es None.
        """
        self.__type = type
        self.__data = data

    def __eq__(self, other):
        """Define la lógica de igualdad para comparar dos instancias de Event.

        Dos eventos se consideran iguales si tienen el mismo tipo y contienen 
        los mismos datos, independientemente de si son el mismo objeto en memoria. 
        Esto es crítico para el correcto funcionamiento de los tests unitarios 
        y la comunicación entre procesos mediante colas.

        Args:
            other: El objeto con el que se desea comparar la instancia actual.

        Returns:
            bool: True si 'other' es una instancia de Event y tiene el mismo 
                'type' y 'data'. False en cualquier otro caso.
        """
        if not isinstance(other, Event):
            return False
        return self.type == other.type and self.data == other.data

    @property
    def type(self):
        """Obtiene el tipo del evento.
        
        Returns:
            El valor asignado al tipo de evento.
        """
        return self.__type
    
    @property
    def data(self):
        """Obtiene los datos asociados al evento.
        
        Returns:
            Una lista con los datos o None si no se proporcionaron.
        """
        return self.__data