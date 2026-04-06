from .events import Event
from .event_type import EventType
from multiprocessing import Process, Queue
from queue import Empty
from components.output import AlertController 
# from components.detection import Detector

class EventHandler:
    def __init__(self, alert_controller: AlertController): #detector: Detector):
        self.__event_queue: Queue = Queue()
        self.__state: bool = True
        self.__alert_history: set = set()
        # self.__detector: Detector = detector
        self.__alert_controller: AlertController = alert_controller
        self.__repetition_threshold: int = 10 # cambiar en un futuro
    def receive_event(self, event: Event):
        if(self.__state):
            self.__event_queue.append(event)
        
    def state_on(self):
        self.__state = True

    def state_sleep(self):
        self.__state = False

    def manage_event(self):
        try:
            # Si la cola esta vacia, la funcion get_nowait genera una excepcion Empty
            event: Event = self.__event_queue.get_nowait()
            if event.type == EventType.TOGGLE_STATE:
                self.__event_toggle_state()
            elif event.type == EventType.VOL_UP:
                pass
            elif event.type == EventType.VOL_DOWN:
                pass
            elif event.type == EventType.DETECTION:
                pass
        except Empty:
            pass

    def __event_toggle_state(self):
        if(self.__state):
            self.__detector.state_sleep()
            self.__alert_controller.state_sleep()
            self.__state = False
        else:
            self.__detector.state_on()
            self.__alert_controller.state_on()
            self.__state = True

    def __event_detection(self):
        pass
    
    def discard_alert(self):
        pass
    


