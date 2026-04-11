import depthai as dai

'''
DepthAI no es unicamente una libreria. Sino una forma de poder montar un circuito
hardware dentro de la camara OAK. Por ello intervienen muchos elementos:
1. Pipeline: Una coleccion de nodos y enlaces entre ellos. Es como definir un ambito
2. Nodos: Cada nodo representa una funcionalidad dentro del pipeline. Estos se conectan
con otros nodos para conseguir el comportamiento que uno busca
3. Clase Device: Que representa el elemento hardware 

En el sistema nos interesa exclusivamente el nodo Camera. Este nodo produce mensajes
ImgFrame que pueden ser usadas para procesamiento de imagenes e inferencia.

Cuando se crea la camara, luego se pide una forma de salida con request y de esta forma 
podemos obtener las imagenes de la camara
'''

class Camera_oak:
    def __init__(self):
        try:
            # 1. Definir el Pipeline
            self._pipeline = dai.Pipeline()
            
            # 2. Creamos el nodo Camera y obtenemos la cola de video
            self._cam = self._pipeline.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_A)
            self._videoQueue = self._cam.requestFullResolutionOutput(type=dai.ImgFrame.Type.BGR888p, fps=1).createOutputQueue(maxSize=1, blocking=False)
        
            # 3. Cargamos el pipeline en el dispositivo
            self._pipeline.start()
        except Exception as e:
            raise RuntimeError(f"No se pudo inicializar la cámara OAK: {e}") from e

    def get_frame(self):
        """
        Obtiene el último frame disponible. 
        Si no hay frame nuevo, devuelve None para no bloquear el sistema.
        """
        if not(self._pipeline.isRunning()):
            return None
        
        videoIn = self._videoQueue.tryGet()
        if videoIn is not None:
            # Retorna el frame listo para OpenCV y ONNX (BGR, 8-bit)
            return videoIn.getCvFrame()
        
        return None

    def __del__(self):
        if self._pipeline.isRunning():
            self._pipeline.stop()


    


    