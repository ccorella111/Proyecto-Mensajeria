import os
import re

class TextWorker:
    def __init__(self):
        # Bilingüe: Detecta amenazas tanto en español como en inglés
        self.keywords = [
            "arma", "pistola", "droga", "paquete", "dinero", "efectivo", 
            "pago", "jefe", "mercancía", "weapon", "gun", "drugs", "money", 
            "cash", "deal", "payment"
        ]

    def process(self, file_path):
        if not os.path.exists(file_path):
            return "Error: Archivo no encontrado."

        hallazgos = []
        total_lineas = 0

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for num_linea, linea in enumerate(f, 1):
                    total_lineas += 1
                    linea_limpia = linea.strip().lower()
                    
                    # Motor de búsqueda Regex por cada palabra clave
                    for kw in self.keywords:
                        if re.search(r'\b' + kw + r'\b', linea_limpia):
                            hallazgos.append(f"Línea {num_linea}: {linea.strip()}")
                            break # Evita duplicar hallazgos si hay dos palabras clave en una línea

            # Estructura de retorno para el LLM
            if not hallazgos:
                return f"Análisis completado. {total_lineas} mensajes procesados. No se detectaron anomalías."
            
            reporte = f"Análisis completado. {total_lineas} mensajes procesados. Se detectaron {len(hallazgos)} líneas de interés:\n"
            reporte += "\n".join(hallazgos[:30]) # Limitamos a 30 para no saturar el contexto del LLM
            return reporte

        except Exception as e:
            return f"Error procesando texto: {str(e)}"