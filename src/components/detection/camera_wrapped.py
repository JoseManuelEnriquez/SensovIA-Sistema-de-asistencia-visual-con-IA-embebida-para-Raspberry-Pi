from abc import ABC, abstractmethod
from camera_oak import camera_oak

class Camera(ABC):
    @abstractmethod
    def get_frame(self):
        pass

    @abstractmethod
    def __preprocess(self):
        pass

class Camera_wrapped(Camera):
    def __init__(self, camera: camera_oak):
        self.__camera = camera
        self.__frame = None
    
    def get_frame(self):
        pass

    def __preprocess(self):
        pass
