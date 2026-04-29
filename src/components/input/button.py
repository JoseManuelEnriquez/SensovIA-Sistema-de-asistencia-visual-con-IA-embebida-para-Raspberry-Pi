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
        _pin_gpio (int): Número del pin BCM al que está conectado el botón.
        _time_pulsed (int): Tiempo mínimo en segundos para validar la pulsación.
        _callback (callable | None): Función registrada para ejecutarse tras
            una pulsación válida.
    """

    def __init__(self, pin_gpio: int, time: int):
        """Inicializa el botón y configura el pin GPIO en modo Pull-Up.

        Valida los parámetros de entrada, establece el modo de numeración BCM
        y configura la resistencia pull-up interna del pin indicado.

        Args:
            pin_gpio (int): Número del pin en esquema BCM. Debe estar en el
                rango [2, 27].
            time (int): Segundos que debe mantenerse presionado el botón para
                que se considere una pulsación válida. Debe ser >= 0.
                Si es 0, cualquier pulsación se considera válida.

        Raises:
            ValueError: Si ``pin_gpio`` está fuera del rango permitido [2, 27],
                si ``time`` es negativo, o si hay un error al configurar el
                modo de numeración GPIO.
            RuntimeError: Si ocurre un error de hardware al configurar el pin.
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
        """Gestiona el evento de interrupción GPIO de forma interna.

        Es invocado automáticamente por ``RPi.GPIO`` al detectar un flanco
        en el pin. Verifica si la pulsación cumple el tiempo mínimo requerido
        y, en ese caso, ejecuta el callback registrado por el usuario.

        Args:
            pin_gpio (int): Número del pin que disparó la interrupción.
                Este parámetro es inyectado automáticamente por
                ``GPIO.add_event_detect()`` y no debe pasarse manualmente.

        Note:
            Este método es de uso interno. No debe llamarse directamente.
        """   
        if self.check_pulsed():
            logger.debug(f"Pulsacion activada boton {self._pin_gpio}")
            self._callback()

    def configure_interrupt(self, edge, callback):
        """Registra el callback y activa la detección de eventos en el pin.

        Asocia una función al botón y configura la interrupción GPIO para
        el tipo de flanco indicado. A partir de este momento, cada vez que
        se detecte el flanco y la pulsación supere el tiempo mínimo, se
        ejecutará ``callback``.

        Args:
            edge (int): Tipo de flanco que dispara la interrupción. Debe ser
                uno de los valores de ``RPi.GPIO``:

                - ``GPIO.FALLING``: flanco de bajada (botón presionado en Pull-Up).
                - ``GPIO.RISING``: flanco de subida (botón liberado en Pull-Up).
                - ``GPIO.BOTH``: cualquier cambio de estado.

            callback (callable): Función sin argumentos que se ejecutará tras
                una pulsación válida.

        Raises:
            ValueError: Si ``edge`` no es ``GPIO.FALLING``, ``GPIO.RISING``
                ni ``GPIO.BOTH``.
            TypeError: Si ``callback`` no es invocable o no está correctamente
                inicializado.
            RuntimeError: Si ocurre un error al registrar la interrupción en
                el sistema GPIO.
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
        """Mide la duración de la pulsación actual y comprueba si es válida.

        Bloquea la ejecución del hilo mientras el pin permanece en estado
        ``LOW``, hasta que el botón se libere o se supere el umbral de tiempo
        más un segundo de margen. Finalizado el bloqueo, evalúa si la
        duración superó ``_time_pulsed``.

        Returns:
            bool: ``True`` si la pulsación duró al menos ``_time_pulsed``
            segundos, o si ``_time_pulsed`` es 0 (cualquier pulsación es
            válida). ``False`` en caso contrario.

        Note:
            El bucle añade un segundo de margen (``_time_pulsed + 1``) como
            tiempo máximo de espera para evitar bloqueos indefinidos en caso
            de que el pin quede en estado bajo por un fallo de hardware.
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

