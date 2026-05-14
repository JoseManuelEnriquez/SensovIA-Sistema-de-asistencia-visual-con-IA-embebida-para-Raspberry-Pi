
class Object:
    """Representación de un objeto detectado por el sistema de visión.

    Esta clase actúa como un contenedor de datos (DTO) que encapsula las 
    propiedades físicas y analíticas de una entidad detectada en un frame.

    Attributes:
        category: Etiqueta que identifica el tipo de objeto (ej. 'persona', 'vehículo').
        confidence: Nivel de certeza de la detección (rango 0.0 a 1.0).
        direction: Orientación relativa del objeto respecto a la cámara.
        distance: Distancia estimada al objeto (normalmente en metros).
        severity: Grado de importancia o riesgo asociado al objeto (Low, Medium, High).
    """

    def __init__(self, category: str, confidence: float, direction: str, distance: float, severity: str, timestamp):
        """Inicia una nueva instancia de un objeto detectado.

        Args:
            category: Nombre de la clase del objeto.
            confidence: Puntuación de confianza del modelo de IA.
            direction: Vector o descripción de la ubicación espacial.
            distance: Valor numérico de la proximidad física.
            severity: Clasificación de la gravedad del evento detectado.
        """
        self._category = category
        self._confidence = confidence
        self._direction = direction
        self._distance = distance
        self._severity = severity
        self._score = 0
        self._timestamp = timestamp

    def __eq__(self, other):
        """Determina si dos objetos de detección son equivalentes.

        La igualdad se basa en la coincidencia de categoría, dirección y gravedad. 
        Se utilizan los atributos privados con 'mangling' para asegurar que la 
        comparación sea consistente incluso si los objetos han sido serializados.

        Args:
            other: Objeto con el que se realiza la comparación.

        Returns:
            bool: True si ambos objetos pertenecen a la misma categoría, tienen 
                la misma dirección y nivel de gravedad. False en caso contrario.
        """
        if not isinstance(other, Object):
            return False
        
        return (self._category == other._category and 
                self._direction == other._direction and 
                self._severity == other._severity)

    def __hash__(self):
        """
        Calculamos el hash basándonos en los atributos que definen
        'qué' es el objeto y 'dónde' está a grandes rasgos.
        Excluimos confidence y distance porque fluctúan mucho.
        """
        return hash((self._category, self._direction, self._severity))

    def __lt__(self, obj): # Necesario para poder luego ordenar en una lista por puntuacion
        """Define el criterio de ordenación 'menor que' basado en la puntuación.

        Este método es indispensable para permitir que las listas de objetos 
        sean ordenadas mediante funciones como sort() o sorted(). La comparación 
        se realiza utilizando el atributo 'score'.

        Args:
            other: El otro objeto de tipo Object con el que comparar.

        Returns:
            bool: True si el score de la instancia actual es estrictamente 
                menor que el score del objeto comparado.

        Note:
            Requiere que el método 'set_score' haya sido llamado previamente 
            en ambos objetos para que la comparación sea significativa.
        """
        return self.score < obj.score

    def set_score(self, score):
        """Asigna una puntuación de prioridad al objeto.

        Args:
            score: Valor numérico que representa la relevancia de la detección. 
                Suele ser el resultado del cálculo realizado por el EventHandler.
        """
        self.score = score

    @property
    def category(self):
        """str: Devuelve la categoría del objeto."""
        return self._category
    
    @property
    def confidence(self):
        """float: Devuelve el nivel de confianza de la detección."""    
        return self._confidence
    
    @property
    def direction(self):
        """str: Devuelve la dirección donde se encuentra el objeto."""
        return self._direction
    
    @property
    def distance(self):
        """float: Devuelve la distancia estimada al objeto."""
        return self._distance
    
    @property
    def severity(self):
        """str: Devuelve el nivel de severidad asignado al objeto."""
        return self._severity
        
    @property
    def timestamp(self):
        return self._timestamp
