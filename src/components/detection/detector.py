import onnxruntime as ort
import cv2
import numpy as np
from object import Object
from events import EventHandler
from camera_wrapped import Camera, Camera_wrapped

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

    def detection(self):
        """Ejecuta el ciclo principal de captura y reconocimiento de objetos.

        Coordina la obtención del frame, el paso por el modelo de IA y la 
        posterior generación de eventos si se cumplen los criterios.
        """

        CONF_THRESHOLD = 0.5
        INPUT_SIZE = (640, 640)

        frame = self.__camera.get_frame()

        # --- Preprocesamiento ---
        img_resized = cv2.resize(frame, INPUT_SIZE)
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
        object_list = []
        detections = prediction[0]  # (num_detections, 4 + num_classes)

        for det in detections:
            bbox = det[:4]           # cx, cy, w, h
            class_scores = det[4:]   # sin confidence separada en YOLO26
            class_id = int(np.argmax(class_scores))
            confidence = float(class_scores[class_id])

            if confidence < CONF_THRESHOLD:
                continue

            cx, cy, w, h = bbox
            x1 = int(cx - w / 2)
            y1 = int(cy - h / 2)
            x2 = int(cx + w / 2)
            y2 = int(cy + h / 2)

            obj = Object(
                class_id=class_id,
                confidence=confidence,
                bbox=(x1, y1, x2, y2)
            )
            object_list.append(obj)

            # --- Filtrado y eventos ---
            filtered = self.__apply_filter(object_list)
            if filtered:
                self.__handler.notify(filtered)


    def state_on(self):
        """Activa el sistema de detección."""
        self.__state = True

    def state_sleep(self):
        """Pone el sistema de detección en modo de bajo consumo o pausa."""
        self.__state = False

    def __apply_filter(self, object_list: list): # Pensar en cambiar a set u otra estructura
        """Filtra la lista de objetos detectados según criterios de relevancia.

        Args:
            object_list: Lista de objetos crudos detectados por el modelo.

        Returns:
            list: Objetos que han superado los filtros de confianza y persistencia.
        """
        pass    

    def __discard_object(self, object: Object):
        """Determina si un objeto individual debe ser ignorado.

        Args:
            object_detected: El objeto a evaluar.

        Returns:
            bool: True si el objeto debe ser descartado, False en caso contrario.
        """
        pass
