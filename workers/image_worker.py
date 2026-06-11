import cv2
import numpy as np
import os
import time

class ImageWorker:
    def __init__(self):
        print("[ImageWorker] Cargando motor de análisis geométrico y clasificación de objetos...")

    def process(self, file_path):
        """
        Abre la imagen real, aplica filtros de umbralización para aislar las formas
        que dibujó el generador, calcula sus lados matemáticamente y clasifica qué 
        tipo de objeto o entidad representa.
        """
        if not os.path.exists(file_path):
            return "Error: El archivo de imagen no existe en el directorio."

        try:
            # 1. Leer la imagen en su matriz de color nativa
            img = cv2.imread(file_path)
            if img is None:
                return "Error: Falla al decodificar la matriz de píxeles de la imagen."

            # 2. Pre-procesamiento de imágenes (Principios de Visión por Computadora)
            # Convertimos a escala de grises para eliminar ruido de canales de color
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Aplicamos un filtro de umbral (Threshold) para binarizar la imagen (Blanco y Negro puro)
            # Esto hace que las formas dibujadas por el generador resalten perfectamente
            _, threshold = cv2.threshold(gray, 15, 255, cv2.THRESH_BINARY)

            # 3. Encontrar los contornos de las formas geométricas independientes
            contornos, _ = cv2.findContours(threshold, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

            conteo_objetos = 0
            entidades_detectadas = []

            for contorno in contornos:
                # Calcular el área del contorno para ignorar ruidos pequeños de píxeles o el texto de metadatos
                area = cv2.contourArea(contorno)
                if area < 150: # Ignorar texto o artefactos minúsculos
                    continue

                conteo_objetos += 1

                # Aproximar el contorno a una forma poligonal matemática basada en sus vértices
                epsilon = 0.04 * cv2.arcLength(contorno, True)
                aproximacion = cv2.approxPolyDP(contorno, epsilon, True)
                vertices = len(aproximacion)

                # 4. LÓGICA DE CLASIFICACIÓN ORIENTADA A OBJETOS (Mapeo Geométrico)
                if vertices == 3:
                    entidades_detectadas.append("Patrón Triangular (Objeto Punzante/Estructura)")
                
                elif vertices == 4:
                    # Evaluar si es un cuadrado o un rectángulo alargado
                    x, y, w, h = cv2.boundingRect(aproximacion)
                    relacion_aspecto = float(w) / h
                    if 0.8 <= relacion_aspecto <= 1.2:
                        entidades_detectadas.append("Patrón Cuadrangular regular (Paquete/Contenedor Cúbico)")
                    else:
                        entidades_detectadas.append("Patrón Rectangular alargado (Compatible con Silueta de Arma o Dispositivo)")
                
                elif 5 <= vertices <= 8:
                    entidades_detectadas.append("Polígono Complejo (Estructura de Objeto portado no identificado)")
                
                else:
                    # Si tiene muchos vértices, el contorno es curvo (Círculo o Elipse)
                    # Calculamos la excentricidad del objeto para diferenciar círculo de elipse
                    x, y, w, h = cv2.boundingRect(aproximacion)
                    relacion_aspecto = float(w) / h
                    if 0.85 <= relacion_aspecto <= 1.15:
                        entidades_detectadas.append("Patrón Circular simétrico (Compatible con Rostro Humano / Biometría)")
                    else:
                        entidades_detectadas.append("Patrón Elíptico irregular (Compatible con Vehículo / Contenedor Orgánico)")

            # Simulamos una ventana de procesamiento pesado (para dar tiempo a que ocurra el desalojo en tu orquestador)
            time.sleep(1.5)

            # 5. Formatear la salida estructurada de los hallazgos
            if conteo_objetos == 0:
                return "Análisis de visión concluido. Imagen limpia, no se identificaron patrones de objetos ni rostros."
            
            resumen_hallazgos = f"Visión Computacional completada. Detectados {conteo_objetos} objetos de interés analíticos: "
            resumen_hallazgos += f"[{', '.join(entidades_detectadas)}]."
            
            return resumen_hallazgos

        except Exception as e:
            return f"Error crítico en el hilo de análisis de ImageWorker: {str(e)}"