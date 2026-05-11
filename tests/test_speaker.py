import sys
import logging
import time
import os

# 1. Obtener la ruta de 'TFG' (un nivel arriba de 'tests/')
raiz_tfg = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# 2. Apuntar a 'src' que es donde residen los módulos
ruta_src = os.path.join(raiz_tfg, 'src')

# 3. Añadir 'src' al path para que 'import components' funcione
sys.path.insert(0, ruta_src)

from components.output.speaker import Speaker

def main():
    speaker = Speaker()
    speaker.replay_message("hola esto es una pruebaaaaa")
    speaker.replay_message("esto es otra pruebaa")

if __name__=="__main__":
    main()