from object import Object
from events import EventHandler
from camera_wrapped import Camera, Camera_wrapped

class Detector:
    def __init__(self, handler: EventHandler):
        self.__state = True
        self.__handler = handler
        self.__reference_list = list() # Esto es provisional
        self.__camera: Camera = Camera_wrapped(None) # Provisional tambien

    def detection(self):
        pass 

    def state_on(self):
        self.__state = True

    def state_sleep(self):
        self.__state = False

    def __apply_filter(self, object_list: list): # Pensar en cambiar a set u otra estructura
        pass    

    def __discard_object(self, object: Object):
        pass
