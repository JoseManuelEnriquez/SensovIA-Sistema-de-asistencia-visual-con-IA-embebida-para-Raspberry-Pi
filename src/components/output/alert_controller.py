from .speaker import Speaker
from .vibration import Vibration
from components.events import EventType

class AlertController:
    
    def __init__(self, speaker: Speaker, vibration: Vibration):
        self.__speaker: Speaker = speaker
        self.__vibration: Vibration = vibration
        self.__state: bool = True
        
    def state_on(self):
        self.__state = True

    def state_off(self):
        self.__state = False

    def change_vol(self, event_type: EventType):
        if not(self.__state):
            return
        
        if event_type == EventType.VOL_UP:
            self.__speaker.configure_vol(self.__speaker.VolumeAction.UP)
        else:
            self.__speaker.configure_vol(self.__speaker.VolumeAction.DOWN)

    def notify_alerts(objects: list):
        # Se recibe una lista de objetos ordenados de mayor a menor prioridad
        for obj in objects:
            pass # En el bucle se incluye la decision que se debe tomar       

