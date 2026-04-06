"""Módulo de gestión de entradas mediante GPIO.

Este módulo proporciona una interfaz simplificada para interactuar con botones
físicos conectados a una Raspberry Pi.
"""

from .input_interface import InputInterface
from .button import Button # Necesario para los tests unitarios

# Definir qué es accesible al importar con 'from input_module import *'
__all__ = ['InputInterface']