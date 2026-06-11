# Análisis Multiproceso y Distribuido de Datos en Aplicaciones de Mensajería v2.0

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-blue?style=for-the-badge&logo=python" alt="Python">
  <img src="https://img.shields.io/badge/PyQt5-5.15-green?style=for-the-badge&logo=qt" alt="PyQt5">
  <img src="https://img.shields.io/badge/Ollama-AI_Local-black?style=for-the-badge&logo=ollama" alt="Ollama">
  <img src="https://img.shields.io/badge/OpenAI_Whisper-Audio-orange?style=for-the-badge&logo=openai" alt="Whisper">
</p>

---

## Descripción del Proyecto
Este sistema implementa una **infraestructura distribuida y multiproceso** diseñada para recibir, gestionar y procesar de manera concurrente cargas de trabajo asociadas al análisis de datos provenientes de aplicaciones de mensajería (historiales de texto, audios e imágenes) 

El núcleo del proyecto aplica de forma práctica principios fundamentales de **Sistemas Operativos y Sistemas Distribuidos**, tales como la gestión de procesos, concurrencia, sincronización, planificación de tareas por prioridades y monitoreo de recursos de hardware

---

## Arquitecture y Tecnologías Utilizadas
El sistema se encuentra completamente desacoplado en componentes especializados que colaboran en paralelo:

* **Interfaz y Dashboard de Monitoreo (`PyQt5`):** Panel gráfico en tiempo real que permite crear casos de análisis, consultar tareas activas/fallidas y visualizar gráficos de uso de recursos
* **Procesamiento de Audio (`whisper`):** Worker especializado en tareas de *Speech-to-Text* para la transcripción automatizada de notas de voz
* **Procesamiento de Texto y Hallazgos (`ollama`):** Integración de modelos de lenguaje locales para la detección de lenguaje ofensivo, análisis de sentimiento y clasificación temática sin depender de APIs de pago.
* **Administración de Recursos (`psutil` & `numpy`):** Control y recolección de métricas físicas de la CPU y memoria durante la ejecución de las tareas paralelas

---

## Características de Sistemas Operativos Implementadas

### Concurrencia y Asincronía
El sistema procesa múltiples casos de análisis de manera asíncrona. La interfaz gráfica no se bloquea mientras los workers ejecutan los modelos pesados de Whisper u Ollama en segundo plano.

### Planificación por Prioridades y Monitoreo (CPU Scheduling)
* **Niveles de Prioridad:** Las cargas se gestionan en niveles (*Baja, Media, Alta, Crítica*) emulando colas multinivel de los sistemas operativos
* **Métricas del Sistema:** Mediante `psutil`, el dashboard evalúa el impacto del procesamiento batch en el hardware, previniendo condiciones de inanición (*starvation*)
* **Estados de las Tareas:** Flujo completo de ciclo de vida: `queued`, `processing`, `completed` y `failed`

---

## Dashboard e Interfaz Gráfica (PyQt5)
> [!TIP]
> Guarda capturas de tu interfaz PyQt5 en una carpeta local (ej. `docs/img/`) y referéncialas aquí para asegurar la nota de calidad visual.

---

## Instrucciones de Instalación y Despliegue

Sigue estos pasos de manera estricta para configurar y ejecutar la infraestructura en tu entorno local:

### Prerrequisitos
1. **Python 3.11+** instalado en el sistema.
2. **Ollama** instalado y corriendo localmente (requerido para el análisis de texto).
   * Descárgalo desde [ollama.com](https://ollama.com) e inicializa el modelo base desde tu terminal:
     ```bash
     ollama run llama3  # (O el modelo específico que hayas integrado)
     ```

### Pasos para la Configuración Local
1. **Clonar el repositorio:**
   ```bash
   git clone https://github.com/ccorella111/Proyecto-Mensajeria.git
   cd Proyecto-Mensajeria

2. **Crear y activar el entorno virtual:**
   ```bash
   python -m venv venv

   # En Windows (PowerShell):
   .\venv\Scripts\activate

   # En Linux/macOS:
   source venv/bin/activate

3. **Instalar las dependencias del proyecto:**
   ```bash
   pip install -r requirements.txt

4. **Ejecutar la infraestructura y el Dashboard:**
   Para inicializar el sistema de control, la interfaz gráfica de monitoreo y el flujo asíncrono, ejecuta el script principal de la GUI:
   ```bash
   python main_gui.py