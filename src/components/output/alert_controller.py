from .speaker import Speaker
from .vibration import Vibration
from components.events import EventType
import time
import logging
import subprocess

logger = logging.getLogger(__name__)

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

    def __init__(self):
        """Inicializa el controlador con los periféricos correspondientes.

        Args:
            speaker: Instancia para el manejo del altavoz.
            vibration: Instancia para el manejo del motor de vibración.
        """
        logger.info("Inicializado Controlador de alertas")
        try:
            self._speaker: Speaker = Speaker()
            self._vibration: Vibration = Vibration() 
        except Exception:
            logger.critical("Error de inicializacion en controlador de alertas")
            raise
        
        self._state: bool = True
        
    async def initialize_ble(self):
        await self._vibration.init_ble()

    def toggle_state(self):
        self._state = not self._state
        if self._state:
            self._speaker.replay_message("Sistema activado")
        else:
            self._speaker.replay_message("Sistema en suspension")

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

    def play_message(self, message: str):
        self._speaker.replay_message(message)

    async def notify_alerts(self, objects: list):
        """Procesa y ejecuta las notificaciones para una lista de objetos detectados.

        Args:
            objects: Lista de objetos detectados, ordenados de mayor a menor prioridad.
        """
        
        if not self._state:
            return

        for obj in objects:
            '''
                Dependiendo del estado del objeto, se toma la decision de usar un medio u otro para
                transmitir la informacion.
                
                Si el objeto esta cerca y esta en la trayectoria del usuario -> vibracion
                Si el objeto esta en algun lateral (izquierda o derecha) -> sonora
                Si el objeto esta en frente y a cierta distancia -> sonora 
            '''       
            logger.info(f"{obj.category} | {obj.confidence} |{obj.distance} | {obj.direction} | {obj.severity} | {obj.score}")
            if obj.distance >= 0.2 and obj.distance < 1.0:
                vibration = Vibration.TypeVibration.FAST   
            elif obj.distance >= 1.0 and obj.distance < 2.0:
                vibration = Vibration.TypeVibration.SLOW
            else:
                vibration = 0
            
            if vibration == 0:
                logger.debug("No se activa vibracion")
            
            if vibration != 0 and obj.direction == "center":
                await self._vibration.play_vibration(vibration) 
                
            if (obj.severity == "medio" and obj.distance > 1.0) or obj.severity == "grave":
                logger.debug("Alertando por voz")
                
                if obj.distance < 1.0:
                    distance = round(obj.distance * 100 / 10) * 10
                    distance = max(10, min(90, distance))
                    distance = str(distance)
                else:
                    distance = round(obj.distance * 2) / 2
                    distance = max(1.0, min(3.0, distance))
                    distance = str(f"{distance:.1f}")
                
                self._speaker.alert(obj.category, obj.direction, distance)
                logger.debug(f"Latencia {obj.category}: {time.time() - obj.timestamp}")
            
                


