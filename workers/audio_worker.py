import os
import wave
import time
import whisper

class AudioWorker:
    def __init__(self):
        self.model = None

    def _inicializar_modelo_whisper(self):
        if self.model is None:
            # Modelo "tiny" forzado a CPU para no colisionar con la VRAM de Ollama
            self.model = whisper.load_model("tiny")

    def process(self, file_path):
        """
        Analiza metadatos acústicos y ejecuta el pipeline de Speech-to-Text de forma aislada.
        """
        if not os.path.exists(file_path):
            return "Error: Evidencia acústica no localizada."

        # Liberar el buffer del sistema operativo asegurando que el archivo no esté bloqueado
        time.sleep(0.3)

        try:
            tamano_bytes = os.path.getsize(file_path)
            duracion_seg = 0.0
            canales = 1
            frecuencia_muestreo = 16000

            if file_path.lower().endswith('.wav'):
                try:
                    with wave.open(file_path, 'rb') as w:
                        canales = w.getnchannels()
                        frecuencia_muestreo = w.getframerate()
                        frames = w.getnframes()
                        if frecuencia_muestreo > 0:
                            duracion_seg = round(frames / float(frecuencia_muestreo), 2)
                except:
                    pass

            # Ejecutar Transcripción Forense
            self._inicializar_modelo_whisper()
            resultado_transcripcion = self.model.transcribe(file_path, fp16=False, language="es")
            texto_extraido = resultado_transcripcion.get("text", "").strip()

            if not texto_extraido:
                return f"[Audio] Metadatos: [Tamaño: {tamano_bytes}b, Duración: {duracion_seg}s]. Transcripción: [No se detectó diálogo legible en las frecuencias de voz]."

            return f"[Audio Transcrito] Metadatos: [Duración: {duracion_seg}s, Canales: {canales}]. Contenido de Voz: \"{texto_extraido}\""

        except Exception as e:
            return f"Falla crítica en el subsistema de audio (Speech-to-Text): {str(e)}"