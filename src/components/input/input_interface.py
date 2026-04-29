from .button import Button
from components.events import Event, EventHandler, EventType
import RPi.GPIO as GPIO
import logging 
from multiprocessing import Queue

logger = logging.getLogger(__name__)

class InputInterface:
    """Interfaz de entrada para el manejo de botones físicos mediante GPIO.

    Centraliza la configuración de los botones de sleep, volumen arriba y
    volumen abajo, vinculando sus interrupciones de hardware con los callbacks
    correspondientes. Cada pulsación válida genera un :class:`Event` que se
    deposita en una cola compartida para su procesamiento asíncrono.

    Attributes:
        _queue (multiprocessing.Queue): Cola compartida donde se publican los
            eventos generados por las pulsaciones.
        _button_sleep (Button): Botón para activar/desactivar el modo suspensión.
            Configurado en el pin BCM 17 con pulsación mínima de 2 segundos.
        _button_vol_up (Button): Botón para subir el volumen.
            Configurado en el pin BCM 27 sin tiempo mínimo de pulsación.
        _button_vol_down (Button): Botón para bajar el volumen.
            Configurado en el pin BCM 22 sin tiempo mínimo de pulsación.
    """
    
    def __init__(self, event_queue: Queue):
        """Inicializa la interfaz de entrada y configura las interrupciones GPIO.

        Instancia los tres botones físicos y registra sus interrupciones de
        hardware con los callbacks internos correspondientes. Si cualquier paso
        de inicialización falla, se invoca :meth:`cleanup` antes de propagar
        la excepción para liberar los pines ya configurados.

        Args:
            event_queue (multiprocessing.Queue): Cola donde se publicarán los
                eventos generados por las pulsaciones de los botones.

        Raises:
            ValueError: Si alguno de los pines GPIO o tiempos de pulsación no
                son válidos, o si hay un error en la configuración del modo BCM.
            RuntimeError: Si ocurre un error de hardware al configurar los pines
                o al registrar las interrupciones.
        """
        logger.info("Inicializando interfaz entrada")
        self._queue: Queue = event_queue

        try:
            # Configuración de pines y tiempos de pulsación
            self._button_sleep: Button = Button(pin_gpio=17, time=2)
            self._button_vol_up: Button = Button(pin_gpio=27, time=0)
            self._button_vol_down: Button = Button(pin_gpio=22, time=0)
            
            # Configuración de interrupciones de hardware
            self._button_sleep.configure_interrupt(GPIO.FALLING, self._callback_sleep)
            self._button_vol_up.configure_interrupt(GPIO.FALLING, self._callback_vol_up)
            self._button_vol_down.configure_interrupt(GPIO.FALLING, self._callback_vol_down)
        except (ValueError, RuntimeError):
            logger.error(f"Error inicializacion InputInterface")
            self.cleanup()
            raise
        logger.info("Interfaz entrada inicializada correctamente")

    def _send_event(self, event: Event):
        """Publica un evento en la cola compartida.

        Intenta insertar el evento en ``_queue``. Si la cola está cerrada,
        descarta el evento y registra una advertencia sin propagar la excepción,
        permitiendo que el sistema continúe operando.

        Args:
            event (Event): Instancia del evento a publicar.

        Note:
            Este método es de uso interno. Si la cola está cerrada
            (``ValueError``), el evento se descarta silenciosamente para evitar
            interrumpir el flujo de callbacks de hardware.
        """
        try:
            logger.debug(f"Enviando evento {event.type}")
            self._queue.put(event)
        except ValueError:
            logger.warning(f"Evento {event.type} descartado: Cola de eventos cerrada", exc_info=True)
            # Descartamos el evento

    def _callback_sleep(self):
        """Callback interno del botón de suspensión.

        Invocado automáticamente por :class:`Button` al detectar un flanco de
        bajada en el pin BCM 17, siempre que la pulsación supere los 2 segundos
        requeridos. Publica un evento :attr:`EventType.TOGGLE_STATE` en la cola.

        Note:
            Este método es de uso interno y no debe invocarse directamente.
        """
        logger.debug("callback sleep disparada")
        self._send_event(Event(EventType.TOGGLE_STATE))
        
    def _callback_vol_up(self):
        """Callback interno del botón de subir volumen.

        Invocado automáticamente por :class:`Button` al detectar un flanco de
        bajada en el pin BCM 27. Publica un evento :attr:`EventType.VOL_UP`
        en la cola.

        Note:
            Este método es de uso interno y no debe invocarse directamente.
        """
        logger.debug("callback vol_up disparada")
        self._send_event(Event(EventType.VOL_UP))

    def _callback_vol_down(self):
        """Callback interno del botón de bajar volumen.

        Invocado automáticamente por :class:`Button` al detectar un flanco de
        bajada en el pin BCM 22. Publica un evento :attr:`EventType.VOL_DOWN`
        en la cola.

        Note:
            Este método es de uso interno y no debe invocarse directamente.
        """
        logger.debug("callback vol_down disparada")
        self._send_event(Event(EventType.VOL_DOWN))

    def cleanup(self):
        """Libera todos los pines GPIO configurados por esta interfaz.

        Debe invocarse al finalizar el uso de la interfaz o ante cualquier
        error de inicialización para garantizar que los pines queden en un
        estado seguro y puedan reutilizarse.

        Note:
            Llama a ``GPIO.cleanup()`` de forma global, lo que libera todos
            los pines configurados en el proceso, no solo los de esta clase.
            Si existen otros componentes GPIO activos, considerar un cleanup
            selectivo por pin.
        """
        logger.info("Liberando pines GPIO")
        GPIO.cleanup()

