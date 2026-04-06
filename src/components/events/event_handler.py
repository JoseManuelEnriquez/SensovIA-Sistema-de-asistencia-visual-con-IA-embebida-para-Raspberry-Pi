from .events import Event
from .event_type import EventType
from components.output import AlertController 
from components.detection import Detector
from components.detection import Object
from multiprocessing import Queue
from queue import Empty
import time

class EventHandler:
    
    def __init__(self, detector: Detector, alert_controller: AlertController):
        self.__event_queue: Queue = Queue()
        self.__state: bool = True # Cuando True = on, False = off
        self.__alert_history: set = set()
        self.__detector: Detector = detector
        self.__alert_controller: AlertController = alert_controller
        self.__repetition_threshold: int = 10 # cambiar en un futuro
        self.__last_time: int = 0

    def receive_event(self, event: Event):
        if(self.__state):
            self.__event_queue.append(event)
        
    def state_on(self):
        self.__state = True

    def state_sleep(self):
        self.__state = False

    def manage_event(self):
        try:
            event: Event = self.__event_queue.get_nowait() # Si la cola esta vacia, la funcion get_nowait genera una excepcion Empty
            if event.type == EventType.TOGGLE_STATE:
                self.__event_toggle_state()
            
            elif event.type == EventType.VOL_UP:
                self.__event_volume(event.type)

            elif event.type == EventType.VOL_DOWN:
                self.__event_volume(event.type)
            
            elif event.type == EventType.DETECTION:
                self.__event_detection(event.data)
        except Empty:
            return

    def __event_toggle_state(self):
        # Si el estado actual es activo, pasa a modo sleep y viceversa
        if self.__state:
            self.__detector.state_sleep()
            self.__alert_controller.state_sleep()
            self.__state = False
        else:
            self.__detector.state_on()
            self.__alert_controller.state_on()
            self.__state = True

    def __event_volume(self, event_type: EventType):
        if not(self.__state):
            return
        
        if event_type == EventType.VOL_UP:
            self.__alert_controller.change_vol(event_type)
        else:
            self.__alert_controller.change_vol(event_type)

    def __event_detection(self, objects: list):
        object_list: list = []
        for obj in objects: 
            if not(self.__discard_alert()):
                # aplicar sistema de puntuacion
                object_list.append(obj)

        object_list.sort()
        self.__alert_controller.notify_alerts(object_list)

    def __discard_alert(self, obj: Object) -> bool:
        if time.time() - self.__last_time > self.__repetition_threshold:
            self.__alert_history.clear()
            self.__alert_history.add(obj)
            return False
        else:
            if obj in self.__alert_history:
                return True
            else:
                self.__alert_history.add(obj)
                return False
            
    


