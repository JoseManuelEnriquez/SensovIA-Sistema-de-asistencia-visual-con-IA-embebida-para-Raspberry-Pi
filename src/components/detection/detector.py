import depthai as dai
import yaml
import logging
from abc import ABC, abstractmethod
from .object import Object
import math

logger = logging.getLogger(__name__)

class IDetector(ABC):
    """Interfaz base para los detectores de objetos.

    Define el contrato que deben cumplir todas las implementaciones
    concretas de detectores en el sistema.
    """

    @abstractmethod
    def detection(self) -> list:
        """Ejecuta un ciclo de detección y retorna los objetos encontrados.

        Returns:
            list: Lista de objetos detectados en el frame actual.
        """
        pass

    @abstractmethod
    def toggle_state(self):
        """Alterna el estado activo/inactivo del detector."""
        pass


class DetectorCameraOak(IDetector):
    """Detector de objetos basado en la cámara OAK con profundidad espacial.

    Coordina el flujo entre la captura de frames mediante la cámara OAK-D,
    el análisis de visión artificial con un modelo YOLO y el filtrado de
    resultados. Utiliza visión estéreo para calcular distancias en 3D.

    Attributes:
        CONF_THRESHOLD (float): Umbral mínimo de confianza para aceptar
            una detección. Por defecto ``0.7``.
    """

    CONF_THRESHOLD: float = 0.7

    def __init__(self):
        """Inicializa el detector, construye el pipeline y carga la configuración.

        Construye el pipeline de DepthAI con los nodos de cámara RGB, cámaras
        monocromas para visión estéreo y la red neuronal de detección espacial.
        Carga también el mapa de clases y niveles de riesgo desde ``severity.yaml``.

        Raises:
            Exception: Si ocurre un error durante la creación del pipeline de DepthAI.
            FileNotFoundError: Si no se encuentra el archivo ``severity.yaml``.
            Exception: Si ocurre un error inesperado al cargar ``severity.yaml``.
        """
        logger.info("Inicializando sistema de inferencia...")

        self._state: bool = True
        logger.debug("Intentando inicializar device")
        self._device = dai.Device(maxUsbSpeed=dai.UsbSpeed.HIGH)
        self._pipeline = dai.Pipeline(self._device)
        logger.debug("Intentando crear pipeline")
        try:
            self._camera_node = self._pipeline.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_A)

            self._monoLeft = self._pipeline.create(dai.node.Camera).build(
                dai.CameraBoardSocket.CAM_B
            )
            self._monoRight = self._pipeline.create(dai.node.Camera).build(
                dai.CameraBoardSocket.CAM_C
            )
            logger.debug("Creacion de los tres nodos camara")
            self._stereo = self._pipeline.create(dai.node.StereoDepth)
            self._stereo.setExtendedDisparity(True)
            self._stereo.setDepthAlign(dai.CameraBoardSocket.CAM_A)
            self._monoLeftOut = self._monoLeft.requestFullResolutionOutput().link(self._stereo.left)
            self._monoRightOut = self._monoRight.requestFullResolutionOutput().link(self._stereo.right)
            logger.debug("Configuracion de la profundidad")
            nn_archive = dai.NNArchive("src/components/detection/model/yolov10n.rvc2.tar.xz")
            self._detectionNetwork = self._pipeline.create(
                dai.node.SpatialDetectionNetwork
            ).build(input=self._camera_node, stereo=self._stereo, nnArchive=nn_archive)
            logger.debug("Modelo cargado")
            self._detectionNetwork.setDepthLowerThreshold(100)
            self._detectionNetwork.setDepthUpperThreshold(5000)
            self._qDet = self._detectionNetwork.out.createOutputQueue()

        except Exception:
            logger.critical("Error en la creacion del pipeline")
            raise

        logger.info("Creacion del pipeline correctamente")
        
        try:
            with open("./src/components/detection/severity.yaml", "r") as f:
                self._reference_list = yaml.safe_load(f).get("objetos_mapeados", {})
        except FileNotFoundError:
            logger.critical("No se encuentra la lista de objetos: severity.yaml")
            raise
        except Exception:
            logger.critical("Error inesperado cargando severity.yaml")
            raise

        logger.info("Lista de objetos cargada correctamente")

        self._pipeline.start()
        logger.info("Iniciamos pipeline en camara oak")
        logger.info("Sistema de inferencia inicializado correctamente")

    def detection(self) -> list | None:
        """Captura un frame y retorna los objetos detectados tras el filtrado.

        Si el detector está inactivo (``_state = False``), retorna ``None``
        sin realizar ninguna operación. En caso de error al obtener el frame
        de la cola, también retorna ``None`` y registra una advertencia.

        Returns:
            list | None: Lista de objetos :class:`Object` que superaron los
            filtros de confianza y están presentes en el mapa de clases, o
            ``None`` si el detector está inactivo o se produjo un error.
        """
        if not self._state:
            return None

        if not self._pipeline.isRunning():
            logger.debug("No se realiza deteccion por pipeline cerrado")
            return None

        try:
            inDet: dai.ImgDetections = self._qDet.get()
            # logger.debug("Deteccion realizada")
        except Exception:
            logger.warning("No se ha podido realizar una deteccion")
            return None

        object_list = self._apply_filter(inDet.detections)
        # logger.debug("Filtro aplicado y retorno de objetos detectados")
        return object_list

    def toggle_state(self):
        """Alterna el estado activo/inactivo del detector.

        Cuando el estado es ``False``, :meth:`detection` retorna ``None``
        sin procesar ningún frame.
        """
        logger.info("Cambiando de estado")
        self._state = not self._state

    def _apply_filter(self, detections: list) -> list:
        """Filtra las detecciones crudas según confianza y mapa de clases.

        Descarta las detecciones cuya confianza sea inferior a
        :attr:`CONF_THRESHOLD` y aquellas cuya etiqueta no esté registrada
        en ``severity.yaml``. Las detecciones válidas se convierten en
        instancias de :class:`Object`.

        Args:
            detections (list): Lista de detecciones crudas devuelta por
                ``dai.ImgDetections.detections``. Cada elemento expone los
                atributos ``label``, ``confidence``, ``xmin``, ``xmax``,
                ``ymin``, ``ymax`` y ``spatialCoordinates``.

        Returns:
            list: Lista de objetos :class:`Object` que superaron todos los
            filtros aplicados.
        """
        object_list = []
        for det in detections:
            if det.confidence < self.CONF_THRESHOLD:
                continue

            if det.label not in self._reference_list:
                continue
            
            distance = det.spatialCoordinates.z
            if distance <= 0.0 or distance > 3000.0: # Si la distancia que mido es mas de 3 metros, lo descarto
                continue
            
            obj = Object(
                category=self._reference_list[det.label]["nombre"],
                confidence=det.confidence,
                direction=self._get_direction(det.xmin, det.xmax),
                distance=self._get_distance(distance),
                severity=self._reference_list[det.label]["riesgo"],
            )
            logger.debug(f"Objeto: {obj.category} | Distance: {obj.distance}")
            object_list.append(obj)

        return object_list

    def _get_distance(self, z: float,):
        '''Determina la distancia de un objeto medido por la coordenaza z del nodo SpatialDetectorNetwork
        
        La camara usada es una OAK D Lite que tiene un MinZ aproximadamente de 40cm-8m. Si se
        un objeto esta a 30cm 
        '''
        
        return z / 1000

    def _get_direction(self, xmin: float, xmax: float) -> str:
        """Determina la dirección lateral del objeto respecto a la cámara.

        Calcula el punto central horizontal del bounding box usando
        coordenadas normalizadas (0.0–1.0) y lo clasifica en tres zonas:

        .. code-block:: text

            0.0        0.33       0.66       1.0
            |----------|----------|----------|
            | izquierda|  centro  |  derecha |

        Args:
            xmin (float): Borde izquierdo del bounding box normalizado (0–1).
            xmax (float): Borde derecho del bounding box normalizado (0–1).

        Returns:
            str: ``'left'`` si el objeto está en el tercio izquierdo,
            ``'right'`` si está en el tercio derecho, o ``'center'``
            si está en el tercio central.
        """
        cx = (xmin + xmax) / 2
        if cx < 0.33:
            return "left"
        elif cx > 0.66:
            return "right"
        else:
            return "center"
        
    def __del__(self):
        """Libera los recursos del hardware al destruir la instancia.

        Comprueba la existencia del pipeline antes de detenerlo para evitar
        errores si ``__init__`` no completó su ejecución correctamente.
        """
        if hasattr(self, '_pipeline') and self._pipeline.isRunning():
            self._pipeline.stop()
            logger.info("Pipeline de la cámara OAK detenido correctamente")
