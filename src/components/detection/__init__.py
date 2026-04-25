"""Módulo de gestión de visión artificial y detección de objetos.

Este módulo abstrae el uso de cámaras mediante el patrón Adapter y procesa 
el flujo de vídeo para notificar eventos de detección al sistema.
"""

from .detector import DetectorCameraOak
from .detector import Object