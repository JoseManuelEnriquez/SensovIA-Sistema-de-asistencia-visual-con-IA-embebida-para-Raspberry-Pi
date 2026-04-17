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
        self._speaker: Speaker = speaker
        self._vibration: Vibration = vibration
        self._state: bool = True
        
    def state_on(self):
        """Activa el controlador de alertas para permitir notificaciones."""
        self._state = True

    def state_sleep(self):
        """Desactiva el controlador y silencia las salidas de alerta."""
        self._state = False

    def change_vol(self, event_type: EventType):
        """Ajusta el volumen del altavoz según el tipo de evento recibido.

        Args:
            event_type: Tipo de evento que indica si se debe subir o bajar el volumen.
        """
        if not(self._state):
            return
        
        if event_type == EventType.VOL_UP:
            self._speaker.configure_vol(self._speaker.VolumeAction.UP)
        else:
            self._speaker.configure_vol(self._speaker.VolumeAction.DOWN)

    def notify_alerts(self, objects: list):
        """Procesa y ejecuta las notificaciones para una lista de objetos detectados.

        Args:
            objects: Lista de objetos detectados, ordenados de mayor a menor prioridad.
        """
        for obj in objects:
            '''
                Dependiendo del estado del objeto, se toma la decision de usar un medio u otro para
                transmitir la informacion.
                
                Si el objeto esta cerca y esta en la trayectoria del usuario -> vibracion
                Si el objeto esta en algun lateral (izquierda o derecha) -> sonora
                Si el objeto esta en frente y a cierta distancia -> sonora 
            '''       

            if obj.distance == "cerca" and obj.direction == "center": # Cuando es posible colision inminente
                self._vibration.play_vibration(0, 0, 0) # Habra que cambiarlo en el futuro
                
            message: str = f"{obj.category} {obj.direction} {obj.distance}"
            self._speaker.replay_message(message)
            
                


