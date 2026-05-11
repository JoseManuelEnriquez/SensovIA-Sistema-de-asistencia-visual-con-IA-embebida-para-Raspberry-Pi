from enum import Enum
import logging 
import time
import subprocess
from piper import PiperVoice
import io
import wave
import threading
import pyaudio
import numpy as np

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

        self._model_path = "src/components/output/model/es_ES-carlfm-x_low.onnx"
        self._vol = 50
        self._voice = None
        self._pyaudio = pyaudio.PyAudio()
        self._ready = threading.Event() # Para indicar cuando se carga el modelo

        threading.Thread(target=self._load_model, daemon=True).start()

        self._set_volume(self._vol) # Configuramos por defecto 50
        self.replay_message("Sistema audio iniciado")

        logger.info("Speaker inicializado correctamente")

    def _load_model(self):
        logger.info("Cargando modelo TTS")

        try:
            self._voice = PiperVoice.load(self._model_path)
            self._ready.set()  # modelo listo
        except Exception:
            logger.critical("Error al cargar modelo TTS")

        logger.info("Modelo cargado correctamente")

    def play_sound(self, frequency): 
        """Reproduce un archivo de sonido del sistema.
        """

        duration = 0.2
        sample_rate=44100

        t = np.linspace(0, duration, int(sample_rate * duration), False)
        wave = (np.sin(2 * np.pi * frequency * t) * self._vol * 32767).astype(np.int16)
        
        fade = np.linspace(1, 0, len(wave))
        wave = (wave * fade * self._vol * 32767).astype(np.int16)

        # Reproducir
        stream = self._pyaudio.open(format=pyaudio.paInt16, channels=1, rate=sample_rate, output=True)
        stream.write(wave.tobytes())
        stream.stop_stream()
        stream.close()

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
                self.play_sound(880)
        else:  # DOWN
            if self._vol > 0:
                self._vol -= 5
                self._set_volume(self._vol)
                self.play_sound(880)
                
    def replay_message(self, message: str):
        self._ready.wait()  # espera si el modelo aún no cargó

        # Sintetizar a buffer en memoria
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav_file:
            self._voice.synthesize_wav(message, wav_file)
        buffer.seek(0) # Mueve el cursor al inicio

        # Reproducir con pyaudio
        with wave.open(buffer, "rb") as wav_file:
            # Se crea el stream pyaudio
            stream = self._pyaudio.open(
                format=self._pyaudio.get_format_from_width(wav_file.getsampwidth()), # bit por muestra
                channels=wav_file.getnchannels(), # Mono o Stereo 
                rate=wav_file.getframerate(), # Frecuencia de muestreo
                output=True # Indica que es salida
            )

            # Recoge todos los frames del audio y los lee en bytes para enviarlo a
            # la tarjeta de sonido
            stream.write(wav_file.readframes(wav_file.getnframes())) 

            # Se cierra el stream para guardar recursos
            stream.stop_stream()
            stream.close()
        
    def __del__(self):
        logger.info("Cerrando speaker")
        self._pyaudio.terminate()

