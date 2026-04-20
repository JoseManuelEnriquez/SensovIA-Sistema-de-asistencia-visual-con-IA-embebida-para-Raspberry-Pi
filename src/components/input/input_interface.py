from .button import Button
from components.events import Event, EventHandler, EventType
import RPi.GPIO as GPIO
import logging 
from multiprocessing import Queue

logger = logging.getLogger(__name__)

class InputInterface:
    """Interfaz de entrada para el manejo de botones físicos mediante GPIO.

    Esta clase centraliza la configuración de botones (sleep, volumen arriba, 
    volumen abajo) y vincula sus interrupciones de hardware con los métodos 
    de respuesta (callbacks) correspondientes.

    Attributes:
        _button_sleep (Button): Instancia del botón para controlar el modo suspensión.
        _button_vol_up (Button): Instancia del botón para subir el volumen.
        _button_vol_down (Button): Instancia del botón para bajar el volumen.
        _gestor: Objeto encargado de la lógica de gestión del sistema al que se notifican los eventos de entrada.
    """
    
    def __init__(self, event_queue: Queue):
        """Inicializa la interfaz de entrada y configura las interrupciones.

        Args:
            gestor: Instancia del controlador o gestor que procesará las acciones
                derivadas de las pulsaciones.
        """
        logger.info("Inicializando interfaz entrada")
        self._queue: Queue = event_queue

        try:
            # Configuración de pines y tiempos de rebote/pulsación larga
            self._button_sleep: Button = Button(pin_gpio=17, time=2)
            self._button_vol_up: Button = Button(pin_gpio=27, time=0)
            self._button_vol_down: Button = Button(pin_gpio=22, time=0)
            
            # Configuración de interrupciones de hardware
            self._button_sleep.configure_interrupt(GPIO.FALLING, self._callback_sleep)
            self._button_vol_up.configure_interrupt(GPIO.FALLING, self._callback_vol_up)
            self._button_vol_down.configure_interrupt(GPIO.FALLING, self._callback_vol_down)
        except ValueError as e:
            self.cleanup()
            raise RuntimeError(f"Error validacion en los botones: {e}.") from e
        
        except RuntimeError as e:
            self.cleanup()
            raise RuntimeError(f"Fallo critico al configurar hardware GPIO: {e}.") from e
        
        except Exception as e:
            self.cleanup()
            raise RuntimeError(f"Error inesperado al inicializar InputInterface: {e}.") from e
        
        logger.info("Interfaz entrada inicializada correctamente")

    def _send_event_with_retry(self, event: Event):
        try:
            logger.debug(f"Enviando evento {event.type}")
            self._queue.put(event)
        except ValueError as e:
            logger.error(f"INTERFACE: Fallo al enviar evento {event.type}, reintentando: {e}", exc_info=True)
            try:
                self._queue.put(event)
            except ValueError as e:
                logger.error(f"INTERFACE: Fallo definitivo al enviar evento {event.type}", exc_info=True)
                raise

    def _callback_sleep(self):
        """Manejador de evento para el botón de suspensión.
        
        Se ejecuta cuando se detecta un flanco de bajada en el pin del botón sleep.
        """
        # Dejamos el parametro dato como None (por defecto), porque no se requiere enviar datos.
        logger.debug("callback sleep disparada")
        self._send_event_with_retry(Event(EventType.TOGGLE_STATE))
        
    def _callback_vol_up(self):
        """Manejador de evento para el botón de subir volumen.
        
        Se ejecuta cuando se detecta un flanco de bajada en el pin de volumen arriba.
        """
        logger.debug("callback vol_up disparada")
        self._send_event_with_retry(Event(EventType.VOL_UP))

    def _callback_vol_down(self):
        """Manejador de evento para el botón de bajar volumen.
        
        Se ejecuta cuando se detecta un flanco de bajada en el pin de volumen abajo.
        """
        logger.debug("callback vol_down disparada")
        self._send_event_with_retry(Event(EventType.VOL_DOWN))

    def cleanup(self):
        """Libera los recursos de los botones."""
        logger.info("Liberando pines GPIO")
        GPIO.cleanup()

