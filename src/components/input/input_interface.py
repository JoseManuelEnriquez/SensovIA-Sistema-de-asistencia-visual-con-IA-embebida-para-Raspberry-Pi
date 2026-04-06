from .button import Button
from components.events import Event, EventHandler, EventType
import RPi.GPIO as GPIO

class InputInterface:
    """Interfaz de entrada para el manejo de botones físicos mediante GPIO.

    Esta clase centraliza la configuración de botones (sleep, volumen arriba, 
    volumen abajo) y vincula sus interrupciones de hardware con los métodos 
    de respuesta (callbacks) correspondientes.

    Attributes:
        __button_sleep (Button): Instancia del botón para controlar el modo suspensión.
        __button_vol_up (Button): Instancia del botón para subir el volumen.
        __button_vol_down (Button): Instancia del botón para bajar el volumen.
        __gestor: Objeto encargado de la lógic de gestión del sistema al que se notifican los eventos de entrada.
    """
    
    # Anotacion: Especificar el tipo de las variables gestor y poner las funciones callbacks cuando cree la clase evento
    # y gestorEvento

    def __init__(self, handler):
        """Inicializa la interfaz de entrada y configura las interrupciones.

        Args:
            gestor: Instancia del controlador o gestor que procesará las acciones
                derivadas de las pulsaciones.
        """

        # Configuración de pines y tiempos de rebote/pulsación larga
        self.__button_sleep: Button = Button(pin_gpio=3, time=2)
        self.__button_vol_up: Button = Button(pin_gpio=4, time=0)
        self.__button_vol_down: Button = Button(pin_gpio=5, time=0)
        self.__handler: EventHandler = handler

        # Configuración de interrupciones de hardware
        self.__button_sleep.configure_interrupt(GPIO.FALLING, self.__callback_sleep)
        self.__button_vol_up.configure_interrupt(GPIO.FALLING, self.__callback_vol_up)
        self.__button_vol_down.configure_interrupt(GPIO.FALLING, self.__callback_vol_down)

    def __callback_sleep(self):
        """Manejador de evento para el botón de suspensión.
        
        Se ejecuta cuando se detecta un flanco de bajada en el pin del botón sleep.
        """
        # Dejamos el parametro dato como None (por defecto), porque no se requiere enviar datos.
        self.__handler.receive_event(Event(EventType.TOGGLE_STATE))

    def __callback_vol_up(self):
        """Manejador de evento para el botón de subir volumen.
        
        Se ejecuta cuando se detecta un flanco de bajada en el pin de volumen arriba.
        """
        # Dejamos el parametro dato como None (por defecto), porque no se requiere enviar datos.
        self.__handler.receive_event(Event(EventType.VOL_UP))

    def __callback_vol_down(self):
        """Manejador de evento para el botón de bajar volumen.
        
        Se ejecuta cuando se detecta un flanco de bajada en el pin de volumen abajo.
        """
        # Dejamos el parametro dato como None (por defecto), porque no se requiere enviar datos.
        self.__handler.receive_event(Event(EventType.VOL_DOWN))

