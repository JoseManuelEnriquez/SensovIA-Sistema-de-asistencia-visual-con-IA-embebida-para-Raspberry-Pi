import RPi.GPIO as GPIO
import time
import logging 

logger = logging.getLogger(__name__)

class Button:
    """Representa un botón físico con lógica de pulsación variable.

    Esta clase gestiona la configuración de pines GPIO en modo Pull-Up y
    permite ejecutar un callback solo si el botón se mantiene presionado
    durante un tiempo determinado mediante interrupciones.

    Attributes:
        pin_gpio (int): El número del pin BCM al que está conectado el botón.
        time (int): Tiempo mínimo en segundos para validar la pulsación.
    """

    def __init__(self, pin_gpio: int, time: int):
        """Inicializa el botón y configura el pin GPIO.

        Args:
            pin_gpio: Número del pin en esquema BCM.
            seconds_required: Segundos que debe estar presionado para activar el callback.
        """

        if not (2 <= pin_gpio <= 27):
            logger.error(f"Valor pin_gpio erroneo {pin_gpio}", exc_info=True)
            raise ValueError(f"Valor de pin_gpio erróneo ({pin_gpio}). Rango permitido: 2 - 27")
        self._pin_gpio = pin_gpio

        if time < 0 :
            logger.error(f"Tiempo no puede ser negativo", exc_info=True)
            raise ValueError(f"Valor del tiempo no puede ser negativo.")
        self._time_pulsed = time

        self._callback = None
        try:
            GPIO.setmode(GPIO.BCM)  
            GPIO.setup(self._pin_gpio, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        except ValueError as e:
            logger.error("Error de configuracion modo de numeracion")
            raise ValueError("Error de configuracion modo de numeracion") from e
        except RuntimeError:
            logger.error(f"Error configuracion boton gpio {pin_gpio}")
            raise 
        logger.info(f"Boton gpio {pin_gpio} inicializado correctamente")

    def _button_callback(self, pin_gpio: int):
        """Gestiona el evento de interrupción de GPIO internamente.

        Args:
            pin_gpio: El pin que disparó la interrupción (enviado por RPi.GPIO).
            El parametro pin_gpio es necesario por add_event_detect()
        """   
        if self.check_pulsed():
            logger.debug(f"Pulsacion activada boton {self._pin_gpio}")
            self._callback()

    def configure_interrupt(self, edge, callback):
        """Registra la función a ejecutar y activa la detección de eventos.

        Args:
            callback (callable): Función sin argumentos que se ejecutará tras 
                una pulsación válida.
        """
        self._callback = callback

        if not(edge == GPIO.FALLING or edge == GPIO.RISING or edge == GPIO.BOTH):
            logger.error(f"Valor de edge incorrecto | {edge}", exc_info=True)
            raise ValueError("El parametro edge no es correcto.")
        
        try:
            GPIO.add_event_detect(self._pin_gpio, edge, callback=self._button_callback, bouncetime=200)
        except TypeError:
            logger.error(f"Callback no esta bien inicializado en boton gpio {self._pin_gpio}")
            raise 
        except RuntimeError:
            logger.error(f"Error en configuracion de interrupcion en boton gpio {self._pin_gpio}")
            raise
        logger.info(f"Interrupcion boton {self._pin_gpio} configurada")

    def check_pulsed(self):  
        """Mide la duración de la pulsación actual.

        Bloquea la ejecución mientras el botón está presionado para calcular
        si el tiempo transcurrido supera el umbral requerido.

        Returns:
            bool: True si la pulsación duró más que seconds_required, False en caso contrario.
        """
        if self._time_pulsed == 0:
            return True
        
        init: int = time.time()
        fin: int = time.time()

        while(GPIO.input(self._pin_gpio) == GPIO.LOW  and fin - init < (self._time_pulsed+1)):
            fin: int = time.time()

        if(fin - init >= self._time_pulsed):
            return True
        
        return False

