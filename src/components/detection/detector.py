import onnxruntime as ort
import yaml
import logging

from .object import Object
from .camera_wrapped import Camera, Camera_wrapped

logger = logging.getLogger(__name__)

class Detector:
    """Controlador principal para la detección y filtrado de objetos.

    Esta clase coordina el flujo entre la captura de frames, el análisis 
    de visión artificial y la notificación de eventos. Gestiona el estado 
    operativo del sistema de detección.

    Attributes:
        state: Booleano que indica si la detección está activa o en reposo.
        handler: Instancia encargada de gestionar los eventos generados.
        reference_list: Lista de objetos de referencia para la comparación.
        camera: Interfaz de la cámara para la obtención de frames.
    """
    
    def __init__(self):
        """Inicia el detector y la camara.

        """
        logger.info("Inicializando sistema de inferencia")
        
        self.CONF_THRESHOLD = 0.5 # Umbral de confianza
        self._state: bool = True
        try:
            self._camera: Camera = Camera_wrapped() 
        except:
            logger.critical("Error inicializar camara")
            raise RuntimeError("No se pudo inicializar la cámara") from e
        logger.info("Camara inicializada correctamente")
        
        
        # Modelo YOLO26 exportado con cabezal uno a uno (end-to-end).
        # No requiere NMS en el postprocesamiento.
        # Shape de salida: (1, 300, 6) → [x1, y1, x2, y2, class_id, confidence]
        try:
            self._session = ort.InferenceSession("./src/components/detection/model/yolo26n.onnx")
            self._input_name = self._session.get_inputs()[0].name
            self._output_name = self._session.get_outputs()[0].name
        except FileNotFoundError as e:
            logger.critical(f"Modelo ONNX no encontrado: {e}", exc_info=True)
            raise
        except Exception as e:
            logger.critical(f"Fallo al inicializar el modelo ONNX: {e}", exc_info=True)
            raise
        logger.info("Modelo de inferencia inicializado correctamente")

        # Leemos el archivo yaml que contiene los objetos con su class_id y el riesgo
        try:
            with open('severity.yaml','r') as f:
                data = yaml.safe_load(f)
                self._reference_list = data.get('objetos_mapeados', data)
        except FileNotFoundError:
            logger.critical(f"No se encuentra la lista de objetos", exc_info=True)
            raise FileNotFoundError("No se encuentra la lista de objetos")
        except Exception as e:
            logger.critical(f"Error inesperado", exc_info=True)
            raise Exception("Error inesperado")
        logger.info("Lista objetos cargada correctamente")
        logger.info("Sistema de inferencia inicializado correctamente")

    def detection(self):
        """Ejecuta el ciclo principal de captura y reconocimiento de objetos.

        Coordina la obtención del frame, el paso por el modelo de IA y la 
        posterior generación de eventos si se cumplen los criterios.
        """
        if(self._state):
            input_data = self._camera.get_frame() # get_frame ya aplica preprocesamiento
            logger.debug("frame obtenido")
            
            # --- Inferencia ---
            outputs = self._session.run([self._output_name], {self._input_name: input_data})
            logger.debug("Inferencia completada")
            if outputs is None or len(outputs) == 0: 
                logger.debug("Tensor vacio")
                return # Terminar por tensor vacio
            
            prediction = outputs[0] # shape: (1, 300, 6)

            if prediction is None or prediction.ndim < 2:
                logger.debug("Tensor mal formado")
                return # Terminar tensor mal formado
            
            # --- Postprocesamiento ---
            object_list = self._apply_filter(prediction[0])
            logger.debug("Filtro aplicado y retorno de objetos")
            return object_list

    def toggle_state(self):
        logger.info("Cambiando de estado")
        self._state = not self._state

    def _apply_filter(self, detections: list):
        """Filtra la lista de objetos detectados según criterios de relevancia.

        Args:
            object_list: Lista de objetos crudos detectados por el modelo.

        Returns:
            list: Objetos que han superado los filtros de confianza y persistencia.
        """
        object_list = []
        for det in detections:
            x1, y1, x2, y2 = det[:4]
            class_id = int(det[4])
            confidence = float(det[5])
            
            cx = (x1 + x2) / 2
            cy = (y1 + y2) / 2
            w = x2 - x1
            h = y2 - y1

            if confidence < self.CONF_THRESHOLD: # Si no supera un umbral, no lo contamos
                continue
            
            if class_id >= len(self._reference_list):
                continue

            obj = Object(
                category= self._reference_list[class_id]['nombre'],
                confidence=confidence,
                direction= self._get_direction(cx),
                distance= self._get_distance(w, h), 
                severity= self._reference_list[class_id]['riesgo']
            )
            object_list.append(obj)    

        return object_list

    def _get_direction(self, cx) -> str:
        if cx < 0.33:
            return 'left'
        elif  cx > 0.66:
            return 'right'
        else:
            return 'center'
        
    def _get_distance(self, w, h):
        area = w * h
        if area > 0.3:
            return "muy cerca"
        elif area > 0.1:
            return "media distancia"
        else:
            return "lejos"