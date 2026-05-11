from enum import Enum
import subprocess
import logging 
import time
import threading

logger = logging.getLogger(__name__)

class Speaker:
    """Gestiona la salida de voz y sonidos del sistema mediante Piper TTS.

    Utiliza Piper TTS para convertir texto a voz en tiempo real, manteniendo
    el proceso activo entre llamadas para minimizar la latencia. El volumen
    del sistema se controla mediante amixer.

    Attributes:
        VolumeAction (Enum): Enumeración interna para definir la dirección
            del cambio de volumen.
    """

    class VolumeAction(Enum):
        """Dirección del ajuste de volumen.

        Attributes:
            UP: Incrementa el volumen en 5 unidades.
            DOWN: Decrementa el volumen en 5 unidades.
        """
        UP = 1
        DOWN = -1

    def __init__(self):
        """Inicializa el motor TTS y configura el volumen por defecto.

        Lanza los subprocesos de Piper y aplay manteniendo un pipeline
        de audio abierto listo para recibir texto. El volumen inicial
        se establece en 50.
        """
        logger.info("Inicializando speaker")

        try:
            self._model = "src/components/output/model/es_ES-carlfm-x_low.onnx"
        except Exception:
            logger.critical("Error al cargar modelo TTS")
            raise

        self._vol = 50
        self._ready = threading.Event()  # señal de modelo cargado

        threading.Thread(target=self._start_pipeline, daemon=True).start()

        self._ready.wait()

        self._set_volume(self._vol) # Configuramos por defecto 50
        logger.info("Speaker inicializado correctamente")

     def _start_pipeline(self):
        self._piper = subprocess.Popen(
            ["piper", "--model", self._model, "--output-raw", "--sentence-silence", "0"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        self._aplay = subprocess.Popen(
            ["aplay", "-D", "pulse", "-r", "22050", "-f", "S16_LE", "-t", "raw", "-"],
            stdin=self._piper.stdout,
            stderr=subprocess.DEVNULL
        )

        self.replay_message("Sistema Audio iniciado")

        # Espera a que piper confirme que cargó el modelo
        for line in self._piper.stderr:
            if "Loaded model" in line.decode():
                self._ready.set()  # señal: ya está listo
                break

    def play_sound(self): 
        """Reproduce un archivo de sonido del sistema.

        .. note::
            Pendiente de implementar.
        """
        pass

    def _set_volume(self, volume):
        """Aplica el nivel de volumen al dispositivo de audio del sistema.

        Llama a amixer sobre el canal Master del dispositivo pulse para
        establecer el volumen. Este cambio afecta al volumen del sistema,
        no solo al proceso actual.

        Args:
            volume: Nivel de volumen a establecer, entre 0 y 100.
        """
        logger.debug("Cambiando volumen")
        subprocess.run(
            ["amixer", "-D", "pulse", "set", "Master", f"{volume}%"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )

    def configure_vol(self, vol_action: VolumeAction):
        """Ajusta el volumen del sistema en pasos de 5 unidades.

        Incrementa o decrementa el volumen según la acción indicada,
        respetando los límites de 0 y 100. Si ya se encuentra en el
        límite correspondiente, no realiza ningún cambio.

        Args:
            vol_action: Dirección del cambio, instancia de VolumeAction.
        """
        logger.info(f"Configurando volumen: {vol_action}")
        if vol_action == self.VolumeAction.UP:
            if self._vol < 100:
                self._vol += 5
                self._set_volume(self._vol)
        else:  # DOWN
            if self._vol > 0:
                self._vol -= 5
                self._set_volume(self._vol)
                
    def replay_message(self, message: str):
        """Sintetiza y reproduce un mensaje de voz mediante Piper TTS.

        Envía el texto al proceso de Piper que permanece activo, evitando
        el tiempo de arranque de un nuevo proceso. La latencia típica
        es de 200-300ms con modelos de calidad baja.

        Args:
            message: Texto a sintetizar y reproducir.
        """
        logger.info(f"Reproduciendo: {message}")
        self._piper.stdin.write((message + "\n").encode())
        self._piper.stdin.flush()
        
            
    def __del__(self):
        """Cierra ordenadamente los subprocesos de Piper y aplay."""
        logger.info("Cerrando speaker")
        self._piper.stdin.close()
        self._aplay.wait()

