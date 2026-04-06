from enum import Enum
import pyttsx3 as tts

class Speaker:
    """Clase para gestionar la salida de voz y sonidos del sistema.

    Esta clase utiliza la librería pyttsx3 para convertir texto a voz y 
    gestionar el nivel de volumen de la salida de audio mediante un motor TTS.

    Attributes:
        VolumeAction: Clase enumerada interna para definir acciones de volumen.
        vol: Define el volumen del speaker
        engine: Objecto de la libreria pyttsx3 para convertir texto a audio.
    """

    class VolumeAction(Enum):
        """Enumeración de las acciones posibles sobre el volumen."""
        UP = 1
        DOWN = -1

    def __init__(self, pin_gpio):
        """Inicializa el motor de texto a voz y la configuración inicial.

        Args:
            pin_gpio: Identificador del pin GPIO (reservado para hardware).
        
        Attributes:
            __pin_gpio (int): Almacena el número de pin asignado.
            __vol (int): Nivel de volumen actual (0-100).
            __engine (pyttsx3.Engine): Instancia del motor de síntesis de voz.
        """
        self.__pin_gpio = pin_gpio # Dejarlo por si acaso, sino se quita.
        self.__vol = 100
        self.__engine = tts.init()

    def play_sound(self, frequency: int): # ver si es necesario al final la frecuencia
        """Emite un sonido de confirmación acústica mediante síntesis de voz.

        Args:
            frequency: Valor de frecuencia para el tono (parámetro de reserva).
        """
        self.__engine.say("Bip.")
        self.__engine.runAndWait()

    def configure_vol(self, vol_action: VolumeAction):
        """Ajusta el volumen del sistema y emite una confirmación sonora.

        Incrementa o decrementa el volumen en pasos de 5 unidades. Si el volumen
        está al máximo y se intenta subir, o al mínimo y se intenta bajar, 
        se gestiona el límite y la respuesta acústica.

        Args:
            vol_action: Instancia de VolumeAction que indica la dirección del cambio.
        """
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
        """Reproduce un mensaje de voz procesando la cola del motor TTS.

        Args:
            message: Cadena de texto que será dictada por el altavoz.
        """
        self.__engine.say(message) # agrega el string en una cola de mensajes
        self.__engine.runAndWait() # Bloquea para emitir los mensajes de la cola
            

