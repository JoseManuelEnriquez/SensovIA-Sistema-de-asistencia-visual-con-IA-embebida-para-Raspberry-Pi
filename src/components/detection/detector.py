import depthai as dai
import yaml
import logging
from abc import ABC, abstractmethod
from .object import Object

logger = logging.getLogger(__name__)

class IDetector(ABC):
    @abstractmethod
    def detection(self) -> list:
        pass

    @abstractmethod
    def toggle_state(self):
        pass

class DetectorCameraOak(IDetector):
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
        logger.info("Inicializando sistema de inferencia...")
        
        self.CONF_THRESHOLD = 0.7 # Umbral de confianza
        self._state: bool = True
        self._pipeline = dai.Pipeline()
        
        """
        EXPLICACION DE PIPELINE
        El nodo camera representa la camara central (RGB) que captara los frames
        El nodo stereo representa las camaras laterales usadas para calcular distancias
        El nodo detectionNetwork es un nodo Spatial para que devuelva las coordenadas en 3D para calcular distancias
        """
        try:
            # Creacion nodo camara central
            self._cameraNode = self._pipeline.create(dai.node.Camera).build() 
            
            # Creacion nodo camaras laterales
            self._monoLeft = self._pipeline.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_B)
            self._monoRight = self._pipeline.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_C)
            
            self._stereo = self._pipeline.create(dai.node.StereoDepth) # Las camaras laterales para calcular distancias
            
            # Linkeamos con el nodo stereo para calcular distancias
            self._monoLeftOut  = self._monoLeft.requestFullResolutionOutput()
            self._monoRightOut = self._monoRight.requestFullResolutionOutput()
            self._monoLeftOut.link(self._stereo.left)
            self._monoRightOut.link(self._stereo.right)

            self._detectionNetwork = self._pipeline.create(dai.node.SpatialDetectionNetwork).build(
                self._cameraNode, 
                self._stereo,
            )
            self._detectionNetwork.setModelPath("model/yolo26n.superblob")
            self._qDet = self._detectionNetwork.out.createOutputQueue() 
        except Exception:
            logger.critical("Error en la creacion del pipeline")
            raise
        logger.info("Creacion del pipeline correctamente")

        # Leemos el archivo yaml que contiene los objetos con su class_id y el riesgo
        try:
            with open('severity.yaml','r') as f:
                self._reference_list = yaml.safe_load(f).get('objetos_mapeados', {})
        except FileNotFoundError:
            logger.critical("No se encuentra la lista de objetos: severity.yaml")
            raise
        except Exception:
            logger.critical("Error inesperado cargando severity.yaml")
            raise

        logger.info("Lista de objetos cargada correctamente")

        self._pipeline.start() # Podemos iniciar pipeline sin riesgo
        logger.info("Iniciamos pipeline en camara oak")
        logger.info("Sistema de inferencia inicializado correctamente")

    def detection(self):
        """Ejecuta el ciclo principal de captura y reconocimiento de objetos.

        Coordina la obtención del frame, el paso por el modelo de IA y la 
        posterior generación de eventos si se cumplen los criterios.
        """
        
        if not self._state:
            return None
        
        try:
            inDet: dai.ImgDetections = self._qDet.get() # Devuelve dai.ImgDetections, que contiene las detecciones
            logger.debug("deteccion realizada")
        except Exception:
            logger.warning("No se ha podido realizar una deteccion")
            return None

        # --- Postprocesamiento ---
        object_list = self._apply_filter(inDet.detections) # Aqui si pasamos la lista de detecciones
        logger.debug("Filtro aplicado y retorno de objetos detectados")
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
            """
            det es un objeto que contiene los siguientes atributos:
            label => indice de la clase
            confidence => confianza de la deteccion (0-1)

            xmin => borde izquierdo 
            xman => borde derecho
            ymin => borde superior
            ymax => borde inferior

            spatialCoordinates.x => Desplazamiento lateral respecto a la camara (mm)
            spatialCoordinates.y => Desplazamiento vertical respecto a la camara (mm)
            spatialCoordinates.z => Distancia frontal al objeto (mm)
            """

            if det.confidence < self.CONF_THRESHOLD: # Si no supera un umbral, no lo contamos
                continue
            
            if det.label not in self._reference_list:
                continue

            obj = Object(
                category=self._reference_list[det.label]['nombre'],
                confidence=det.confidence,
                direction=self._get_direction(det.xmin, det.xmax),
                distance=det.spatialCoordinates.z / 1000, # spatialCoordinates.z esta en mm
                severity=self._reference_list[det.label]['riesgo']
            )
            object_list.append(obj)    

        return object_list

    def _get_direction(self, xmin, xmax) -> str:
        """
        xmin y xmax deben ser valores entre 0-1 porque representa un porcentaje. De esta forma se puede
        calcular el numero de pixeles segun la resolucion de la imagen. Si mi imagen es 640x640,
        xmin = 0.35 => 0.35 * 640 = 224px desde la izquierda
        xmax = 0.65 => 0.65 * 640 = 416px desde la derecha 
        Si buscamos el punto medio podemos adivinar en que zona esta el objeto. 
        De esta forma nos queda que:
        0.0        0.33       0.66       1.0
        |----------|----------|----------|
        | izquierda|  centro  |  derecha |
        """
        cx = (xmin + xmax) / 2 # buscamos punto medio
        if cx < 0.33:
            return 'left'
        elif  cx > 0.66:
            return 'right'
        else:
            return 'center'