from enum import Enum

class EventType(Enum):
    TOGGLE_STATE = 0
    VOL_UP = 1
    VOL_DOWN = 2
    DETECTION = 3
    INIT = 4