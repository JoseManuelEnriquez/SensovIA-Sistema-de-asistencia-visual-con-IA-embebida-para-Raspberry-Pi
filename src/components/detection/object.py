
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

    def __init__(self, category: str, confidence: float, direction: str, distance: float, severity: str):
        """Inicia una nueva instancia de un objeto detectado.

        Args:
            category: Nombre de la clase del objeto.
            confidence: Puntuación de confianza del modelo de IA.
            direction: Vector o descripción de la ubicación espacial.
            distance: Valor numérico de la proximidad física.
            severity: Clasificación de la gravedad del evento detectado.
        """
        self.__category = category
        self.__confidence = confidence
        self.__direction = direction
        self.__distance = distance
        self.__severity = severity
        self.__score = 0

    def __eq__(self, other):
        if not isinstance(other, Object):
            return False
        
        return (self._Object__category == other._Object__category and 
                self._Object__direction == other._Object__direction and 
                self._Object__severity == other._Object__severity)

    def __hash__(self):
        """
        Calculamos el hash basándonos en los atributos que definen
        'qué' es el objeto y 'dónde' está a grandes rasgos.
        Excluimos confidence y distance porque fluctúan mucho.
        """
        return hash((self.__category, self.__direction, self.__severity))

    def __lt__(self, obj): # Necesario para poder luego ordenar en una lista por puntuacion
        return self.score < obj.score

    def set_score(self, score):
        self.score = score

    @property
    def category(self):
        """str: Devuelve la categoría del objeto."""
        return self.__category
    
    @property
    def confidence(self):
        """float: Devuelve el nivel de confianza de la detección."""    
        return self.__confidence
    
    @property
    def direction(self):
        """str: Devuelve la dirección donde se encuentra el objeto."""
        return self.__direction
    
    @property
    def distance(self):
        """float: Devuelve la distancia estimada al objeto."""
        return self.__distance
    
    @property
    def severity(self):
        """str: Devuelve el nivel de severidad asignado al objeto."""
        return self.__severity
