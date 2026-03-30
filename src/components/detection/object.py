
class Object:
    def __init__(self, category: str, confidence: float, direction: str, distance: float, severity: str):
        self.__category = category
        self.__confidence = confidence
        self.__direction = direction
        self.__distance = distance
        self.__severity = severity

    @property
    def category(self):
        return self.__category
    
    @property
    def confidence(self):
        return self.__confidence
    
    @property
    def direction(self):
        return self.__direction
    
    @property
    def distance(self):
        return self.__distance
    
    @property
    def severity(self):
        return self.__severity
