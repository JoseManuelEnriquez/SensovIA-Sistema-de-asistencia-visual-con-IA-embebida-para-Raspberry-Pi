"""Módulo de gestión de eventos.

Este módulo centraliza la estructura de los eventos utilizados para la 
comunicación asíncrona entre los subsistemas (GPIO, Detecccion y Salida). 

Proporciona una clase base Event inmutable para asegurar la integridad de los datos transmitidos.
"""

from .event_type import EventType

from .events import Event

from .event_handler import EventHandler

__all__ = ['Event','EventType','EventHandler']