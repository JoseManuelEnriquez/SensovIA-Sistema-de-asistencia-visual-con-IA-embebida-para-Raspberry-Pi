import onnxruntime as ort
import cv2
import numpy as np
from .object import Object
from components.events import Event, EventType
from .camera_wrapped import Camera, Camera_wrapped
from components.events.event_handler import EventHandler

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
    
    def __init__(self, handler: EventHandler):
        """Inicia el detector con su manejador de eventos.

        Args:
            handler: Instancia de EventHandler para la comunicación de eventos.
        """
        self.__state = True
        self.__handler = handler
        self.__reference_list = list() # Esto es provisional
        self.__camera: Camera = Camera_wrapped() 
        self.__session = ort.InferenceSession("./model/yolo26n.onnx") # Cambiar por YOLO26
        self.CONF_THRESHOLD = 0.5
        self.INPUT_SIZE = (640, 640)

    def detection(self):
        """Ejecuta el ciclo principal de captura y reconocimiento de objetos.

        Coordina la obtención del frame, el paso por el modelo de IA y la 
        posterior generación de eventos si se cumplen los criterios.
        """
        if(self.__state):
            frame = self.__camera.get_frame()

            # --- Preprocesamiento ---
            img_resized = cv2.resize(frame, self.INPUT_SIZE)
            img_rgb = cv2.cvtColor(img_resized, cv2.COLOR_BGR2RGB)
            img_normalized = img_rgb.astype(np.float32) / 255.0
            img_transposed = np.transpose(img_normalized, (2, 0, 1))  # HWC -> CHW
            input_data = np.expand_dims(img_transposed, axis=0)        # CHW -> NCHW

            # --- Inferencia ---
            input_name = self.__session.get_inputs()[0].name
            output_name = self.__session.get_outputs()[0].name
            outputs = self.__session.run([output_name], {input_name: input_data})
            prediction = outputs[0]  # Shape: (1, num_detections, 4 + num_classes)

            object_list = self.__apply_filter(prediction[0])
            self.__handler.receive_event(Event(EventType.DETECTION,object_list))

    def state_on(self):
        """Activa el sistema de detección."""
        self.__state = True

    def state_sleep(self):
        """Pone el sistema de detección en modo de bajo consumo o pausa."""
        self.__state = False

    def __apply_filter(self, detections: list): # Pensar en cambiar a set u otra estructura
        """Filtra la lista de objetos detectados según criterios de relevancia.

        Args:
            object_list: Lista de objetos crudos detectados por el modelo.

        Returns:
            list: Objetos que han superado los filtros de confianza y persistencia.
        """
        object_list = []
        for det in detections:
            bbox = det[:4]           # cx, cy, w, h
            class_scores = det[4:]   # Todas las clases que el modelo detecta
            class_id = int(np.argmax(class_scores)) # Buscamos quien tiene mayor score para obtener class_id
            confidence = float(class_scores[class_id]) # Obtenemos el nivel de confianza
            
            if confidence < self.CONF_THRESHOLD: # Si no supera un umbral, no lo contamos
                continue
            
            # Obtenemos coordenadas (para calcular distancias/direccion)
            cx, cy, w, h = bbox
            if cx < 0.33: # cx esta normalizado entre 0 y 1
                direction = "left"
            elif cx > 0.66: 
                direction = "right"
            else:
                direction = "center"

            area = w * h
            if area > 0.3:
                distance = "muy cerca"
            elif area > 0.1:
                distance = "media distancia"
            else:
                distance = "lejos"

            # Creamos el objeto detectado
            obj = Object(
                category=None,
                confidence=confidence,
                direction=direction,
                distance=0.0,
                severity=None
            )
            object_list.append(obj)    
        return object_list

    def __discard_object(self, object: Object):
        """Determina si un objeto individual debe ser ignorado.

        Args:
            object_detected: El objeto a evaluar.

        Returns:
            bool: True si el objeto debe ser descartado, False en caso contrario.
        """
        pass
