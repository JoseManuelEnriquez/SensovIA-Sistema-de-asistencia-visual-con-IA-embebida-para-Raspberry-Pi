import onnxruntime as ort
import cv2
import numpy as np
import yaml

from .object import Object
from components.events import Event, EventType
from .camera_wrapped import Camera, Camera_wrapped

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
        self.__state = True
        self.__callback = None
        self.__camera: Camera = Camera_wrapped() 
        self.__session = ort.InferenceSession("./model/yolo26n.onnx") # Cambiar por YOLO26
        self.CONF_THRESHOLD = 0.5
        self.INPUT_SIZE = (640, 640)
        # Leemos el archivo yaml que contiene los objetos con su class_id y el riesgo
        try:
            with open('severity.yaml','r') as f:
                data = yaml.safe_load(f)
                self.__reference_list = data.get('objetos_mapeados', data)
        except FileNotFoundError:
            print(" Error: No se encontró el archivo de entrada.")
        except Exception as e:
            print(f" Ocurrió un error: {e}")

    def set_callback(self, callback):
        self.__callback = callback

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

            # --- Postprocesamiento ---
            object_list = self.__apply_filter(prediction[0])
            if self.__callback:
                self.__callback(Event(EventType.DETECTION, object_list))

    def state_on(self):
        """Activa el sistema de detección."""
        self.__state = True

    def state_sleep(self):
        """Pone el sistema de detección en modo de bajo consumo o pausa."""
        self.__state = False

    def __apply_filter(self, detections: list):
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
            class_id = int(np.argmax(class_scores)) # Buscamos quien tiene mayor score porque ese es el class_id que nos interesa de esa caja
            confidence = float(class_scores[class_id]) # Obtenemos el nivel de confianza
            
            if confidence < self.CONF_THRESHOLD: # Si no supera un umbral, no lo contamos
                continue
            
            # Obtenemos coordenadas (para calcular distancias y direccion)
            cx, cy, w, h = bbox
            
            obj = Object(
                category= self.__reference_list[class_id]['nombre'],
                confidence=confidence,
                direction= self.__get_direction(cx),
                distance= self.__get_distance(w, h), 
                severity= self.__reference_list[class_id]['riesgo']
            )
            object_list.append(obj)    

        return object_list

    def __get_direction(self, cx) -> str:
        if cx < 0.33:
            return 'left'
        elif  cx > 0.66:
            return 'right'
        else:
            return 'center'
        
    def __get_distance(self, w, h):
        area = w * h
        if area > 0.3:
            return "muy cerca"
        elif area > 0.1:
            return "media distancia"
        else:
            return "lejos"