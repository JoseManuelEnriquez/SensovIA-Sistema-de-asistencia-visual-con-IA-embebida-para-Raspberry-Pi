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
        self._cache = {} # Almacena str -> WAV. Sirve para tener sintetizado las frases y reducir latencias
        self._wav_params = None
        threading.Thread(target=self._load_model, daemon=True).start()

        self._set_volume(self._vol) # Configuramos por defecto 50
        self.replay_message("Sistema audio iniciado")
        
        logger.info("Speaker inicializado correctamente")

    def _load_model(self):
        logger.info("Cargando modelo TTS")

        try:
            self._voice = PiperVoice.load(self._model_path)
        except Exception:
            logger.critical("Error al cargar modelo TTS")

        logger.info("Modelo cargado correctamente")
        self._presintetizar()
        logger.info("Pre-sintesis completada.")
        self._ready.set()  # modelo listo
    
    def _sintentizar_chunk(self, texto: str) -> bytes:
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wav_out:
                    self._voice.synthesize_wav(texto, wav_out)
            return buf.getvalue()
    
    def _presintetizar(self):
            vocabulario:dict[str, str] = {}
            OBJETOS = {
                "person": "persona",
                "bicycle": "bicicleta",
                "car": "coche",
                "motorcycle": "moto",
                "airplane": "avión",
                "bus": "autobús",
                "train": "tren",
                "truck": "camión",
                "boat": "barco",
                "traffic light": "semáforo",
                "fire hydrant": "boca de incendio",
                "stop sign": "señal de stop",
                "parking meter": "parquímetro",
                "bench": "banco",
                "bird": "pájaro",
                "cat": "gato",
                "dog": "perro",
                "horse": "caballo",
                "sheep": "oveja",
                "cow": "vaca",
                "elephant": "elefante",
                "bear": "oso",
                "zebra": "cebra",
                "giraffe": "jirafa",
                "backpack": "mochila",
                "umbrella": "paraguas",
                "handbag": "bolso",
                "tie": "corbata",
                "suitcase": "maleta",
                "frisbee": "frisbee",
                "skis": "esquís",
                "snowboard": "snowboard",
                "sports ball": "balón",
                "kite": "cometa",
                "baseball bat": "bate de béisbol",
                "baseball glove": "guante de béisbol",
                "skateboard": "monopatín",
                "surfboard": "tabla de surf",
                "tennis racket": "raqueta de tenis",
                "bottle": "botella",
                "wine glass": "copa de vino",
                "cup": "taza",
                "fork": "tenedor",
                "knife": "cuchillo",
                "spoon": "cuchara",
                "bowl": "cuenco",
                "banana": "plátano",
                "apple": "manzana",
                "sandwich": "sándwich",
                "orange": "naranja",
                "broccoli": "brócoli",
                "carrot": "zanahoria",
                "hot dog": "perrito caliente",
                "pizza": "pizza",
                "donut": "donut",
                "cake": "tarta",
                "chair": "silla",
                "couch": "sofá",
                "potted plant": "planta",
                "bed": "cama",
                "dining table": "mesa",
                "toilet": "inodoro",
                "tv": "televisión",
                "laptop": "portátil",
                "mouse": "ratón",
                "remote": "mando a distancia",
                "keyboard": "teclado",
                "cell phone": "teléfono móvil",
                "microwave": "microondas",
                "oven": "horno",
                "toaster": "tostadora",
                "sink": "fregadero",
                "refrigerator": "nevera",
                "book": "libro",
                "clock": "reloj",
                "vase": "jarrón",
                "scissors": "tijeras",
                "teddy bear": "osito de peluche",
                "hair drier": "secador de pelo",
                "toothbrush": "cepillo de dientes",
            }
            
            DIRECTION = {
                "left": "izquierda",
                "right": "derecha",
                "center": "centro"
            }
            vocabulario.update(OBJETOS)
            vocabulario.update(DIRECTION)
            
            for clave, texto in vocabulario.items():
                    try:
                            self._cache[clave] = self._sintentizar_chunk(texto)
                    except Exception as e:
                            logger.error(f"Error pre-sintentizando '{clave}': {e}")
                            
            if self._cache:
                    primera = next(iter(self._cache.values()))
                    with wave.open(io.BytesIO(primera), "rb") as w:
                            self._wav_params = w.getparams()

    def _recortar_silencio(self, frames: bytes, umbral: int = 200) -> bytes:
    """Elimina muestras de silencio al inicio y al final de un buffer PCM."""
        samples = np.frombuffer(frames, dtype=np.int16)
        mask = np.abs(samples) > umbral
        if not mask.any():
            return frames
        inicio = mask.argmax()
        fin = len(mask) - mask[::-1].argmax()
        return samples[inicio:fin].tobytes()

    def alert(self, obj: str, direction: str, distance: str):
        if not self._ready.is_set():
                logger.warning("Speaker no esta listo")
                return
        
        # Se agrega objeto y direccion
        claves = [obj, direction]
        frames: list[bytes] = []
        for clave in claves:
                if clave not in self._cache:
                        logger.warning(f"Fragmento no cacheado: '{clave}'")
                        continue
                buf = io.BytesIO(self._cache[clave])
                with wave.open(buf, "rb") as wav:
                        frames.append(self._recortar_silencio(wav.readframes(wav.getnframes())))
        
        # Se agrega la distancia
        try:
            audio_dist = self._sintentizar_chunk(distance)
            buf = io.BytesIO(audio_dist)
            with wave.open(buf, "rb") as wav:
                    frames.append(self._recortar_silencio(wav.readframes(wav.getnframes())))
        except Exception as e:
            logger.error(f"Error sintetizando distancia '{distance}': {e}")

        if not frames or self._wav_params is None:
                return 
        
        self._reproducir_frames(frames)
           
    def _reproducir_frames(self, frames: list[bytes]):
        p = self._wav_params
        stream = self._pyaudio.open(
            format=self._pyaudio.get_format_from_width(p.sampwidth),
            channels=p.nchannels,
            rate=p.framerate,
            output=True,
        )
        
        for chunk in frames:
                stream.write(chunk)
        stream.stop_stream()
        stream.close()
    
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
                    
    def __del__(self):
        logger.info("Cerrando speaker")
        self._pyaudio.terminate()

