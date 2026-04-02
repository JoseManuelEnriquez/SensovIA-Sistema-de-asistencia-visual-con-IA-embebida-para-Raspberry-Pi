import cv2
import depthai as dai
import numpy as np

class Camera_oak:
    def __init__(self):
        # 1. Definir el Pipeline
        self.__pipeline = dai.Pipeline()
        
        # 2. Configurar la cámara (CAM_A suele ser la central/color)
        self.__cam = self.__pipeline.create(dai.node.ColorCamera)
        self.__cam.setBoardSocket(dai.CameraBoardSocket.CAM_A)
        self.__cam.setResolution(dai.ColorCameraProperties.SensorResolution.THE_1080_P)
        
        # 3. Crear salidas (XLinkOut)
        # Salida para video procesado (8-bit BGR/NV12)
        xoutVideo = self.__pipeline.create(dai.node.XLinkOut)
        xoutVideo.setStreamName("video")
        self.__cam.video.link(xoutVideo.input)
        
        # 4. Iniciar el dispositivo y las colas
        # Guardamos la referencia al device para que no se cierre
        self.__device = dai.Device(self.__pipeline)
        
        # Definimos las colas de salida
        self.__videoQueue = self.__device.getOutputQueue(name="video", maxSize=4, blocking=False)

    def get_frame(self):
        """
        Obtiene el último frame disponible. 
        Si no hay frame nuevo, devuelve None para no bloquear el sistema.
        """
        videoIn = self.__videoQueue.tryGet()
        
        if videoIn is not None:
            # Retorna el frame listo para OpenCV y ONNX (BGR, 8-bit)
            return videoIn.getCvFrame()
        
        return None

    def __del__(self):
        # Aseguramos que la cámara se libere al destruir el objeto
        if hasattr(self, 'device'):
            self.__device.close()

    


    