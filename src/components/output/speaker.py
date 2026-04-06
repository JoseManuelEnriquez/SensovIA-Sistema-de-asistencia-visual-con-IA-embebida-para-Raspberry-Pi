from enum import Enum
import pyttsx3 as tts

class Speaker:

    class VolumeAction(Enum):
        UP = 1
        DOWN = -1

    def __init__(self, pin_gpio):
        self.__pin_gpio = pin_gpio # Dejarlo por si acaso, sino se quita.
        self.__vol = 100
        self.__engine = tts.init()

    def play_sound(self, frequency: int): # ver si es necesario al final la frecuencia
        self.__engine.say("Bip.")
        self.__engine.runAndWait()

    def configure_vol(self, vol_action: VolumeAction):
        # Comportamiento Subir Volumen
        if self.__vol == 100 and vol_action == self.VolumeAction.UP:
            self.play_sound(0) # Cambiar frecuencia
            return
        else:
            self.__vol += 5
            self.__engine.setProperty('volume', self.__vol / 100) # setProperty recibe valores entre 0.0 y 1.0 
            self.play_sound(0) # Cambiar frecuencia

        # Cuando se quiere bajar el volumen
        if self.__vol == 0 and vol_action == self.VolumeAction.DOWN:
            return # no se manda ningun sonido porque esta a 0
        else:
            self.__vol -= 5
            self.__engine.setProperty('volumen', self.__vol / 100) # setProperty recibe valores entre 0.0 y 1.0 
            self.play_sound(0) # Cambiar frecuencia

    def replay_message(self, message: str):
        self.__engine.say(message) # agrega el string en una cola de mensajes
        self.__engine.runAndWait() # Bloquea para emitir los mensajes de la cola
            

