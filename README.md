# Sistema de Asistencia para Personas Ciegas
## Descripción del Sistema de Asistencia para Personas Ciegas

El sistema está diseñado bajo una arquitectura modular basada en componentes independientes. Cada subsistema cumple una función específica y se comunica con los demás a través de un gestor de eventos centralizado, lo que permite un mantenimiento sencillo y una escalabilidad robusta.

## Estructura General del Sistema

El proyecto se divide en cuatro grandes bloques funcionales:
1. Subsistema de Entrada (input_subsystem): Captura las interacciones físicas del usuario.
2. Subsistema de Detección (detection_subsystem): Procesa el entorno mediante Inteligencia Artificial.
3. Subsistema de Eventos (events_subsystem): Actúa como el cerebro integrador y orquestador.
4. Subsistema de Salida (output_subsystem): Proporciona retroalimentación auditiva al usuario.

## Análisis Detallado de los Subsistemas

### 1. Subsistema de Entrada (input_subsystem)

Este componente constituye la interfaz táctil del usuario. Está diseñado para ser un sistema reactivo, lo que significa que no consume recursos hasta que el usuario interactúa físicamente con el dispositivo.

- **Responsabilidad:** Monitorizar los pines GPIO asignados a los botones físicos y asegurar que cada pulsación sea única y limpia (filtrado de ruido).

- **Mecánica de Funcionamiento:**
    - **Gestión por Interrupciones:** El sistema configura los pines en modo de escucha de eventos (detección de flanco de bajada o subida). Esto permite que el procesador se dedique a la detección por IA mientras el hardware "despierta" al código solo cuando es necesario.
    - **Funciones Callback:** Cada botón tiene vinculada una función de retorno (callback). Al activarse la interrupción, la callback se ejecuta de forma asíncrona.
    - **Notificación Centralizada:** Una vez validada la pulsación, la callback emite una señal o mensaje hacia el events_subsystem, delegando la decisión de qué hacer a la lógica central.

- **Dependencias:**
    - RPi.GPIO==0.7.1

### 2. Subsistema de Detección (detection_subsystem)

Este componente es el encargado de la percepción espacial del usuario. No se limita a identificar objetos, sino que interpreta el entorno para evaluar el nivel de peligro en tiempo real.

- **Responsabilidad:** Cargar el modelo de IA, procesar los frames de la cámara y devolver etiquetas de objetos.

- **Mecánica de Funcionamiento:**

    - **Captura y Preprocesamiento:** Se adquieren los frames de la cámara y se normalizan (cambio de tamaño, ajuste de color y tensores) para que sean compatibles con la entrada del modelo de IA.

    - **Inferencia de IA:** El modelo procesa la imagen para localizar objetos. Aquí es donde entra en juego tu archivo en la carpeta model/.

    - **Categorización por Niveles de Riesgo:**
        - **Leve:** Objetos detectados en el entorno que no obstruyen la trayectoria inmediata (ej. un banco a un lado).
        - **Medio:** Objetos en la trayectoria pero a una distancia segura, o que requieren atención (ej. una persona caminando hacia el usuario).
        - **Grave:** Obstáculos inminentes o peligros críticos que requieren una acción inmediata (ej. un escalón, un vehículo muy cerca o una pared frontal).

    - **Cálculo Espacial:**
        - **Posición:** Determina si el objeto está a la izquierda, centro o derecha del campo visual.
        - **Distancia:** Estimación métrica para saber a qué distancia real se encuentra el peligro.

- **Dependencias:**

### 3. Subsistema de Eventos (events_subsystem)

Funciona como un Middleware. Su objetivo es desacoplar los componentes para que no dependan directamente entre sí.

- **Responsabilidad:** Centralizar, almacenar y priorizar todas las señales generadas por los subsistemas de entrada y detección para su posterior procesamiento.

- **Mecánica de Funcionamiento:**
    - **Función recibirEvento:** Todos los subsistemas tienen acceso a este método. Cuando un componente detecta algo (ej. una pulsación o un obstáculo), emite un Objeto Evento (que contiene un tipo de evento y datos adicionales) y lo "empuja" hacia una cola sincronizada.

    - **Cola de Eventos (Queue):** Utiliza una estructura de datos tipo FIFO (First-In, First-Out) que garantiza que ningún evento se pierda si varios ocurren al mismo tiempo.

    - **Event Loop (en main.py):** El hilo principal del sistema ejecuta un bucle infinito que monitoriza la cola. Al detectar un objeto evento, lo extrae, analiza su contenido y ejecuta la lógica de negocio correspondiente (ej. llamar al subsistema de salida).

    - **Scoring de Objetos:** Cada evento recibido es evaluado mediante una heurística que suma pesos según tres variables:
        - **Ubicación (Wpos​):** Centro (3 pts), Lateral (1 pt).

        - **Gravedad (Wgrav​):** Alta (3 pts), Media (2 pts), Baja (1 pt).

        - **Proximidad (Wdist​):** d < 1m (4 pts), 1m ≤ d ≤ 3m (2 pts), d > 3m (0 pts).

        **Cálculo de Puntuación (P):** P=Wpos​+Wgrav​+Wdist​

- **Dependencias:**

### 4. Subsistema de Salida (output_subsystem) 

Transforma la información procesada en una respuesta que el usuario pueda percibir.

- **Responsabilidad:** Su función es traducir las decisiones lógicas del gestor de eventos en estímulos sensoriales que el usuario ciego pueda interpretar de forma rápida y segura.

- **Mecánica de Funcionamiento:** El subsistema actúa bajo demanda del main.py y aplica una lógica de priorización y selección de canal:
    - **Recepción de Orden:** Recibe un comando que especifica el objeto detectado, su posición y, lo más importante, su nivel de riesgo.

    - **Selección de Alerta:**
        - **Alerta Sonora (Voz/Beeps):** Utilizada para información descriptiva (ej. "Silla a la derecha") o avisos de riesgo leve/medio. Puede usar síntesis de voz (TTS) o tonos de frecuencia variable según la distancia.

        - **Alerta Háptica (Vibración):** Reservada para situaciones de Riesgo Grave o como refuerzo en entornos ruidosos. La intensidad o el patrón de vibración (pulso corto, largo, constante) indica la urgencia del peligro.
        
    - **Gestión de Colas de Salida:** Asegura que si llegan dos mensajes seguidos, se reproduzcan en orden o que el mensaje de mayor riesgo interrumpa al de menor importancia.

- **Dependencias:**