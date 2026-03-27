import RPi.GPIO as GPIO
import time

class Button:
    """Representa un botón físico con lógica de pulsación variable.

    Esta clase gestiona la configuración de pines GPIO en modo Pull-Up y
    permite ejecutar un callback solo si el botón se mantiene presionado
    durante un tiempo determinado mediante interrupciones.

    Attributes:
        pin_gpio (int): El número del pin BCM al que está conectado el botón.
        seconds_required (int): Tiempo mínimo en segundos para validar la pulsación.
    """

    def __init__(self, pin_gpio: int, time: int):
        """Inicializa el botón y configura el pin GPIO.

        Args:
            pin_gpio: Número del pin en esquema BCM.
            seconds_required: Segundos que debe estar presionado para activar el callback.
        """
        self.__pin_gpio = pin_gpio
        self.__time_pulsed = time
        self.__callback = None
        GPIO.setmode(GPIO.BCM)  
        GPIO.setup(self.__pin_gpio, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    def __button_callback(self, pin_gpio: int):
        """Gestiona el evento de interrupción de GPIO internamente.

        Args:
            pin_gpio: El pin que disparó la interrupción (enviado por RPi.GPIO).
            El parametro pin_gpio es necesario por add_event_detect()
        """
        if self.comprobar_pulsacion():
            self.__callback()   

    def configurar_interrupcion(self, edge, callback):
        """Registra la función a ejecutar y activa la detección de eventos.

        Args:
            callback (callable): Función sin argumentos que se ejecutará tras 
                una pulsación válida.
        """
        GPIO.add_event_detect(self.__pin_gpio, edge, callback=self.__button_callback, bouncetime=200)
        self.__callback = callback

    def comprobar_pulsacion(self):  
        """Mide la duración de la pulsación actual.

        Bloquea la ejecución mientras el botón está presionado para calcular
        si el tiempo transcurrido supera el umbral requerido.

        Returns:
            bool: True si la pulsación duró más que seconds_required, False en caso contrario.
        """
        if self.__time_pulsed == 0:
            return True
        
        init: int = time.time()
        fin: int = time.time()

        while(GPIO.input(self.__pin_gpio) == GPIO.LOW  and fin - init < (self.__time_pulsed+1)):
            fin: int = time.time()

        if(fin - init >= self.__time_pulsed):
            return True
        
        return False

