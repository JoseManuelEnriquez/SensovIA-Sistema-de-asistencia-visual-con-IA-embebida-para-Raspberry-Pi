from .speaker import Speaker
from .vibration import Vibration
from components.events import EventType

class AlertController:
    """Controlador encargado de gestionar las salidas físicas de alerta.

    Esta clase coordina los periféricos de salida (altavoz y vibración) 
    para notificar al usuario sobre detecciones y gestionar la configuración 
    del sistema de audio.

    Attributes:
        speaker (Speaker): Componente para la salida de audio y gestión de volumen.
        vibration (Vibration): Componente para la retroalimentación háptica.
        state: Indica si el componente esta en modo on o sleep.
    """

    def __init__(self, speaker: Speaker, vibration: Vibration):
        """Inicializa el controlador con los periféricos correspondientes.

        Args:
            speaker: Instancia para el manejo del altavoz.
            vibration: Instancia para el manejo del motor de vibración.
        """
        self.__speaker: Speaker = speaker
        self.__vibration: Vibration = vibration
        self.__state: bool = True
        
    def state_on(self):
        """Activa el controlador de alertas para permitir notificaciones."""
        self.__state = True

    def state_sleep(self):
        """Desactiva el controlador y silencia las salidas de alerta."""
        self.__state = False

    def change_vol(self, event_type: EventType):
        """Ajusta el volumen del altavoz según el tipo de evento recibido.

        Args:
            event_type: Tipo de evento que indica si se debe subir o bajar el volumen.
        """
        if not(self.__state):
            return
        
        if event_type == EventType.VOL_UP:
            self.__speaker.configure_vol(self.__speaker.VolumeAction.UP)
        else:
            self.__speaker.configure_vol(self.__speaker.VolumeAction.DOWN)

    def notify_alerts(self, objects: list):
        """Procesa y ejecuta las notificaciones para una lista de objetos detectados.

        Args:
            objects: Lista de objetos detectados, ordenados de mayor a menor prioridad.
        """
        for obj in objects:
            pass # En el bucle se incluye la decision que se debe tomar       

