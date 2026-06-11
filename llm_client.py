import os
import json
from ollama import Client

class LLMAnalyst:
    def __init__(self):
        # Conexión nativa al demonio local de Ollama
        self.client = Client(host='http://localhost:11434')
        self.model_name = "llama3.2"

    def analyze_case(self, case_id, metadatos_extractores):
        """
        Clasifica la evidencia según el origen de las 3 colas de procesamiento 
        y genera un informe técnico forense consolidado.
        """
        # Segmentación matricial de la evidencia recolectada por el Kernel
        cola_alta_audios = {}
        cola_media_imagenes = {}
        cola_baja_textos = {}

        for archivo, resultado in metadatos_extractores.items():
            if "[Audio" in resultado:
                cola_alta_audios[archivo] = resultado
            elif "[Imagen" in resultado or "Fotográfica" in resultado or "visión" in resultado.lower():
                cola_media_imagenes[archivo] = resultado
            else:
                cola_baja_textos[archivo] = resultado

        # Construcción del Prompt Estructurado para el Modelo de Lenguaje
        prompt_sistema = (
            f"Actúa como un Perito Informático Forense de la sección de Delitos Tecnológicos.\n"
            f"Analiza la siguiente matriz de evidencia procesada de forma preemptiva por el Kernel para el caso: {case_id}.\n\n"
            f"=== COLA 1: ALTA PRIORIDAD (Transcripciones de Audio e Interceptaciones) ===\n"
            f"{json.dumps(cola_alta_audios, indent=2, ensure_ascii=False)}\n\n"
            f"=== COLA 2: MEDIA PRIORIDAD (Metadatos de Visión Computacional e Imágenes) ===\n"
            f"{json.dumps(cola_media_imagenes, indent=2, ensure_ascii=False)}\n\n"
            f"=== COLA 3: BAJA PRIORIDAD (Registros y Documentos de Texto Plano) ===\n"
            f"{json.dumps(cola_baja_textos, indent=2, ensure_ascii=False)}\n\n"
            f"Escribe un informe forense formal que contenga de forma estricta:\n"
            f"1. RESUMEN EJECUTIVO: Análisis de la gravedad del caso según las prioridades.\n"
            f"2. CORRELACIÓN DE EVIDENCIAS: Cruza lo detectado en las imágenes o transcripciones de audio con las bitácoras de texto.\n"
            f"3. CONCLUSIÓN TÉCNICA: Evaluación final orientada a la toma de decisiones."
        )

        try:
            respuesta = self.client.generate(
                model=self.model_name,
                prompt=prompt_sistema,
                options={
                    "temperature": 0.3,  # Baja temperatura para evitar alucinaciones forenses
                    "num_ctx": 4096      # Ventana de contexto suficiente para ráfagas multi-caso
                }
            )
            return respuesta.get("response", "Error: No se obtuvo respuesta del modelo local.")
        except Exception as e:
            return f"Error crítico de comunicación con el pipeline de Ollama (GTX 1050 Ti): {str(e)}"