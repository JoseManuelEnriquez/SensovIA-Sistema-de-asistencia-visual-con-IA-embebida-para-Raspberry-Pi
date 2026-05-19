# SensovIA 🦯

> **Sistema de asistencia para personas con discapacidad visual basado en Inteligencia Artificial**

SensovIA es un sistema embebido de asistencia en tiempo real diseñado para personas ciegas o con baja visión. Ejecutándose sobre **Raspberry Pi**, combina detección de objetos mediante IA, retroalimentación auditiva por síntesis de voz (TTS) y alertas hápticas por vibración para proporcionar una percepción espacial del entorno de forma segura y autónoma.

---

## 📋 Tabla de Contenidos

- [Características](#características)
- [Arquitectura del Sistema](#arquitectura-del-sistema)
- [Requisitos de Hardware](#requisitos-de-hardware)
- [Requisitos de Software](#requisitos-de-software)
- [Instalación](#instalación)
- [Estructura del Proyecto](#estructura-del-proyecto)
- [Uso](#uso)
- [Tests](#tests)

---

## ✨ Características

- 🔍 **Detección de objetos en tiempo real** con inferencia ejecutada directamente en el chip Myriad X de la cámara OAK-D vía DepthAI
- 🗣️ **Síntesis de voz (TTS)** con Piper para describir objetos y su posición
- 📳 **Alertas hápticas** con patrones de vibración según nivel de riesgo
- 🧠 **Sistema de puntuación de riesgo** que prioriza obstáculos por posición, gravedad y distancia
- ⌨️ **Interfaz física** mediante botones GPIO con detección por interrupciones (sin polling)
- 🔌 **Arquitectura modular** basada en eventos desacoplados
- ⚡ **Inferencia offloaded** a la NPU de la OAK-D, liberando completamente la CPU de la Raspberry Pi

---

## 🏛️ Arquitectura del Sistema

SensovIA se divide en cuatro subsistemas independientes que se comunican a través de un gestor de eventos centralizado:

```
┌─────────────────────────────────────────────────────────────┐
│                        main.py (Event Loop)                 │
└──────────┬──────────────────────────────────────────────────┘
           │
    ┌──────▼──────────────────────────────────────┐
    │          events_subsystem (Cola FIFO)        │
    └───┬───────────┬─────────────────────────────┘
        │           │
┌───────▼──────┐  ┌─▼──────────────┐  ┌──────────────────────┐
│ input_       │  │ detection_      │  │ output_              │
│ subsystem    │  │ subsystem       │  │ subsystem            │
│              │  │                 │  │                      │
│ Botones GPIO │  │ OAK-D + Myriad X│  │ TTS + Vibración      │
│ Interrupciones│  │ Inferencia local│  │ Beeps / Voz / Motor  │
└──────────────┘  └─────────────────┘  └──────────────────────┘
```

### Scoring de Riesgo

Cada objeto detectado recibe una puntuación **P = W_pos + W_grav + W_dist** que determina la urgencia de la alerta:

| Variable   | Valor           | Puntos |
|------------|-----------------|--------|
| Posición   | Centro          | 3 pts  |
|            | Lateral         | 1 pt   |
| Gravedad   | Alta            | 3 pts  |
|            | Media           | 2 pts  |
|            | Baja            | 1 pt   |
| Distancia  | d < 1 m         | 4 pts  |
|            | 1 m ≤ d ≤ 3 m   | 2 pts  |
|            | d > 3 m         | 0 pts  |

---

## 🔧 Requisitos de Hardware

- Raspberry Pi 4/5 (recomendado) o compatible
- **Cámara OAK-D** (Luxonis) — la inferencia del modelo se ejecuta en su chip Myriad X (NPU)
- Altavoz o auriculares (salida de audio)
- Motor de vibración o actuador háptico (GPIO)
- Botones físicos conectados a pines GPIO

---

## 💻 Requisitos de Software

- Python 3.10+
- Sistema operativo: Raspberry Pi OS / Ubuntu 22.04+
- Dependencias principales:

| Librería          | Versión      | Uso                                        |
|-------------------|--------------|--------------------------------------------|
| `depthai`         | 3.5.0        | Comunicación con OAK-D y ejecución del modelo en Myriad X |
| `opencv-python`   | 4.13.0.92    | Procesamiento de frames recibidos de la cámara |
| `piper-tts`       | 1.4.2        | Síntesis de voz                            |
| `rpi-lgpio`       | 0.6          | Control GPIO (botones y vibración)         |
| `numpy`           | 1.26.4       | Operaciones numéricas                      |

---

## 🚀 Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/JoseManuelEnriquez/TFG.git
cd TFG
```

### 2. Crear entorno virtual (recomendado)

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar hardware

Conecta los botones y el motor de vibración a los pines GPIO según la configuración definida en `src/input_subsystem/`.

---

## 📁 Estructura del Proyecto

```
TFG/
├── src/
│   ├── input_subsystem/       # Gestión de botones GPIO
│   ├── detection_subsystem/   # Detección de objetos con IA
│   ├── events_subsystem/      # Cola de eventos y orquestador
│   └── output_subsystem/      # Salida de voz y vibración
├── docs/                      # Documentación del proyecto
├── scripts/                   # Scripts auxiliares
├── tests/                     # Tests unitarios y de integración
├── requirements.txt           # Dependencias Python
├── pytest.ini                 # Configuración de tests
└── README.md
```

---

## ▶️ Uso

```bash
python src/main.py
```

El sistema iniciará el bucle de eventos principal. Los botones físicos activarán distintas funcionalidades (detección, descripción del entorno, modo de emergencia, etc.) según la configuración del `input_subsystem`.

---

## 🧪 Tests

El proyecto usa **pytest** con soporte para mocks:

```bash
# Ejecutar todos los tests
pytest

# Ejecutar con salida detallada
pytest -v

# Ejecutar un módulo específico
pytest tests/test_detection.py
```

---

## 📄 Licencia

Este proyecto fue desarrollado como **Trabajo de Fin de Grado (TFG)** por José Manuel Enríquez.
