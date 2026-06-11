import sys
import os
import multiprocessing
import threading
import subprocess
import json
import time
from datetime import datetime
import psutil
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QFileDialog, 
                             QTabWidget, QListWidget, QTextEdit, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QProgressBar, QMessageBox, QSplitter)
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QFont, QColor

from orchestrator import Orchestrator

class ForensicsGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.orchestrator = Orchestrator()
        
        self.setWindowTitle("Consola Forense y Dashboard de Telemetría (SO - TEC)")
        self.setGeometry(100, 100, 1250, 850)
        
        self.casos_en_proceso_ia = set()
        self.archivos_registrados_procesados = set() 
        self.notificaciones_enviadas = set() 
        
        self.audit_json_data = {} 
        self.timestamps_benchmarks = {} 
        self.ruta_reportes = os.path.join(os.getcwd(), "Reportes")
        
        self.init_ui()
        self.init_timers()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        titulo = QLabel("SISTEMA DE TRIAJE PREEMPTIVO Y CONTROL DE RECURSOS CRÍTICOS")
        titulo.setFont(QFont("Arial", 12, QFont.Bold))
        titulo.setStyleSheet("color: #ffffff; background-color: #1a237e; padding: 10px;")
        titulo.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(titulo)

        self.tabs = QTabWidget()
        self.tab_hardware = QWidget() 
        self.tab_dashboard = QWidget() 
        self.tab_reportes = QWidget()  
        
        self.tabs.addTab(self.tab_hardware, "📊 Telemetría de Hardware en Tiempo Real")
        self.tabs.addTab(self.tab_dashboard, "📁 Monitor del Kernel Multi-Caso")
        self.tabs.addTab(self.tab_reportes, "📜 Servidor de Salidas y Registros por Caso")
        main_layout.addWidget(self.tabs)

        self.setup_hardware_tab()
        self.setup_dashboard_tab()
        self.setup_reportes_tab()

    def setup_hardware_tab(self):
        layout = QVBoxLayout(self.tab_hardware)
        lbl_info = QLabel("Monitoreo Dinámico de Carga de Trabajo e Infraestructura Física (Ryzen 3200G + GTX 1050 Ti)")
        lbl_info.setFont(QFont("Arial", 11, QFont.Bold))
        lbl_info.setStyleSheet("color: #0d47a1; margin-bottom: 10px;")
        layout.addWidget(lbl_info)

        grid_layout = QHBoxLayout()
        self.card_cpu = QTextEdit()
        self.card_cpu.setReadOnly(True)
        self.card_cpu.setStyleSheet("background-color: #212121; color: #00e676; font-family: 'Consolas'; font-size: 11pt; border: 2px solid #00c853;")
        
        self.card_ram = QTextEdit()
        self.card_ram.setReadOnly(True)
        self.card_ram.setStyleSheet("background-color: #212121; color: #33b5e5; font-family: 'Consolas'; font-size: 11pt; border: 2px solid #0099cc;")

        self.card_gpu = QTextEdit()
        self.card_gpu.setReadOnly(True)
        self.card_gpu.setStyleSheet("background-color: #212121; color: #ffbb33; font-family: 'Consolas'; font-size: 11pt; border: 2px solid #ff8800;")

        grid_layout.addWidget(self.card_cpu)
        grid_layout.addWidget(self.card_ram)
        grid_layout.addWidget(self.card_gpu)
        layout.addLayout(grid_layout)

        lbl_nota = QLabel("💡 Nota del Kernel: El Núcleo 0 se mantiene aislado automáticamente para proteger los hilos de esta interfaz gráfica.")
        lbl_nota.setFont(QFont("Arial", 9, QFont.StyleItalic))
        lbl_nota.setStyleSheet("color: #555; padding: 5px;")
        layout.addWidget(lbl_nota)

    def setup_dashboard_tab(self):
        layout = QVBoxLayout(self.tab_dashboard)

        carga_layout = QHBoxLayout()
        self.btn_seleccionar = QPushButton("📁 Cargar Nueva Carpeta de Caso")
        self.btn_seleccionar.setFixedSize(240, 40)
        self.btn_seleccionar.setStyleSheet("font-weight: bold; background-color: #0d47a1; color: white;")
        self.btn_seleccionar.clicked.connect(self.cargar_nuevo_caso)
        carga_layout.addWidget(self.btn_seleccionar)
        carga_layout.addStretch()
        layout.addLayout(carga_layout)

        splitter_superior = QSplitter(Qt.Horizontal)

        izq_widget = QWidget()
        izq_layout = QVBoxLayout(izq_widget)
        lbl_lista = QLabel("Casos Activos bajo Supervisión:")
        lbl_lista.setFont(QFont("Arial", 10, QFont.Bold))
        self.lista_casos_ui = QListWidget()
        self.lista_casos_ui.setStyleSheet("background-color: #eceff1; font-weight: bold;")
        izq_layout.addWidget(lbl_lista)
        izq_layout.addWidget(self.lista_casos_ui)
        splitter_superior.addWidget(izq_widget)

        der_widget = QWidget()
        der_layout = QVBoxLayout(der_widget)
        self.lbl_caso_seleccionado = QLabel("Seleccione un caso de la izquierda para ver sus ráfagas...")
        self.lbl_caso_seleccionado.setFont(QFont("Arial", 10, QFont.Bold))
        
        self.tabla_procesos = QTableWidget(0, 2)
        self.tabla_procesos.setHorizontalHeaderLabels(["Evidencia del Caso", "Estado de Extracción (Matriz OS)"])
        self.tabla_procesos.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.tabla_procesos.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        
        der_layout.addWidget(self.lbl_caso_seleccionado)
        der_layout.addWidget(self.tabla_procesos)
        splitter_superior.addWidget(der_widget)
        splitter_superior.setSizes([350, 800])

        contenedor_total = QSplitter(Qt.Vertical)
        contenedor_total.addWidget(splitter_superior)

        log_widget = QWidget()
        log_layout = QVBoxLayout(log_widget)
        lbl_log = QLabel("📜 Registro de Eventos Históricos del Kernel (Logs de Auditoría):")
        lbl_log.setFont(QFont("Arial", 10, QFont.Bold))
        lbl_log.setStyleSheet("color: #37474f;")
        
        self.lista_logs_historicos = QListWidget()
        self.lista_logs_historicos.setStyleSheet("background-color: #1a1a1a; color: #cfd8dc; font-family: 'Consolas'; font-size: 9pt;")
        log_layout.addWidget(lbl_log)
        log_layout.addWidget(self.lista_logs_historicos)
        
        contenedor_total.addWidget(log_widget)
        contenedor_total.setSizes([500, 250]) 
        layout.addWidget(contenedor_total)

    def setup_reportes_tab(self):
        layout = QVBoxLayout(self.tab_reportes)
        btn_actualizar = QPushButton("🔄 Sincronizar Historial de Salidas")
        btn_actualizar.clicked.connect(self.cargar_lista_reportes)
        layout.addWidget(btn_actualizar)

        splitter_principal = QSplitter(Qt.Horizontal)
        self.lista_reportes_casos = QListWidget()
        self.lista_reportes_casos.setFont(QFont("Consolas", 9)) 
        self.lista_reportes_casos.itemClicked.connect(self.cargar_vistas_paralelas_caso)
        splitter_principal.addWidget(self.lista_reportes_casos)

        splitter_visores = QSplitter(Qt.Horizontal)

        panel_json = QWidget()
        layout_json = QVBoxLayout(panel_json)
        layout_json.setContentsMargins(0, 0, 0, 0)
        lbl_title_json = QLabel("⚙️ 1. Registro de Performance y Métrica de Colas (JSON):")
        lbl_title_json.setFont(QFont("Arial", 9, QFont.Bold))
        self.visor_json_auditoria = QTextEdit()
        self.visor_json_auditoria.setReadOnly(True)
        self.visor_json_auditoria.setFont(QFont("Consolas", 9))
        self.visor_json_auditoria.setStyleSheet("background-color: #1e1e1e; color: #9cdcfe; border: 1px solid #3c3c3c;")
        layout_json.addWidget(lbl_title_json)
        layout_json.addWidget(self.visor_json_auditoria)
        splitter_visores.addWidget(panel_json)

        panel_txt = QWidget()
        layout_txt = QVBoxLayout(panel_txt)
        layout_txt.setContentsMargins(0, 0, 0, 0)
        lbl_title_txt = QLabel("🧠 2. Reporte Forense Consolidado (IA TXT):")
        lbl_title_txt.setFont(QFont("Arial", 9, QFont.Bold))
        self.visor_txt_forense = QTextEdit()
        self.visor_txt_forense.setReadOnly(True)
        self.visor_txt_forense.setFont(QFont("Consolas", 9))
        self.visor_txt_forense.setStyleSheet("background-color: #252526; color: #d4d4d4; border: 1px solid #3c3c3c;")
        layout_txt.addWidget(lbl_title_txt)
        layout_txt.addWidget(self.visor_txt_forense)
        splitter_visores.addWidget(panel_txt)

        splitter_visores.setSizes([500, 500])
        splitter_principal.addWidget(splitter_visores)
        splitter_principal.setSizes([320, 930]) 
        
        layout.addWidget(splitter_principal)
        self.cargar_lista_reportes()

    def registrar_log_y_json(self, case_id, mensaje, color_hex="#cfd8dc"):
        hora_actual = datetime.now().strftime("%H:%M:%S")
        item_log = QTableWidgetItem(f"[{hora_actual}] {mensaje}")
        item_log.setForeground(QColor(color_hex))
        self.lista_logs_historicos.insertItem(0, item_log.text())
        self.lista_logs_historicos.item(0).setForeground(QColor(color_hex))

        if case_id not in self.audit_json_data:
            self.audit_json_data[case_id] = {
                "case_id": case_id,
                "timestamp_creacion": datetime.now().isoformat(),
                "metricas_rendimiento": {"tiempo_espera_cola_seg": 0.0, "tiempo_ejecucion_neto_seg": 0.0, "conteo_desalojos_preempt": 0},
                "eventos_kernel": []
            }
        self.audit_json_data[case_id]["eventos_kernel"].append({"hora": hora_actual, "evento": mensaje})

    def cargar_nuevo_caso(self):
        carpeta = QFileDialog.getExistingDirectory(self, "Seleccionar Directorio de Evidencia (Individual o Padre)")
        if not carpeta: return

        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Tipo de Carga Forense")
        msg_box.setText(f"¿Cómo desea procesar la carpeta '{os.path.basename(carpeta)}'?")
        btn_padre = msg_box.addButton("📁 Procesar como Carpeta Padre (Multi-Caso)", QMessageBox.ActionRole)
        btn_individual = msg_box.addButton("📄 Procesar como Caso Único", QMessageBox.ActionRole)
        msg_box.addButton("Cancelar", QMessageBox.RejectRole)
        msg_box.exec_()

        carpetas_a_cargar = []
        if msg_box.clickedButton() == btn_padre:
            try:
                for elemento in os.listdir(carpeta):
                    ruta_hija = os.path.join(carpeta, elemento)
                    if os.path.isdir(ruta_hija): carpetas_a_cargar.append(ruta_hija)
                if not carpetas_a_cargar:
                    QMessageBox.warning(self, "Aviso del Kernel", "No se encontraron subcarpetas hijas.")
                    return
            except Exception as e:
                QMessageBox.critical(self, "Error de E/S", f"No se pudo escanear el directorio: {str(e)}")
                return
        elif msg_box.clickedButton() == btn_individual:
            carpetas_a_cargar.append(carpeta)
        else: return

        for ruta_caso in carpetas_a_cargar:
            case_id = os.path.basename(ruta_caso)
            prio_num, prio_txt = self.orchestrator.evaluar_prioridad_caso(ruta_caso)
            
            self.timestamps_benchmarks[case_id] = {"inicio_cola": time.time(), "inicio_ejecucion": 0.0}
            self.audit_json_data[case_id] = {
                "case_id": case_id,
                "timestamp_creacion": datetime.now().isoformat(),
                "prioridad_asignada": prio_num,
                "complejidad_detectada": prio_txt,
                "nucleos_asignados": [1] if prio_num == 3 else ([1, 2] if prio_num == 2 else [1, 2, 3]),
                "metricas_rendimiento": {"tiempo_espera_cola_seg": 0.0, "tiempo_ejecucion_neto_seg": 0.0, "conteo_desalojos_preempt": 0},
                "eventos_kernel": []
            }
            self.registrar_log_y_json(case_id, f"ENCOLANDO CASO: Clasificado autónomamente como Prioridad {prio_txt}", "#64b5f6")
            
            exito = self.orchestrator.cargar_caso_completo(ruta_caso)
            if exito:
                items = self.lista_casos_ui.findItems(case_id, Qt.MatchExactly)
                if not items: self.lista_casos_ui.addItem(case_id)
                    
        if self.lista_casos_ui.count() > 0:
            self.lista_casos_ui.setCurrentRow(self.lista_casos_ui.count() - 1)

    def init_timers(self):
        self.timer_ui = QTimer()
        self.timer_ui.timeout.connect(self.actualizar_interfaz_dinamica)
        self.timer_ui.start(400)

        self.timer_hardware = QTimer()
        self.timer_hardware.timeout.connect(self.actualizar_telemetria_hardware)
        self.timer_hardware.start(500) 

    def actualizar_telemetria_hardware(self):
        try:
            datos_backend = self.orchestrator.get_ui_data()
            tareas_pendientes = datos_backend.get("queue_size", 0)

            porcentajes_nucleos = psutil.cpu_percent(interval=None, percpu=True)
            txt_cpu = "=== PROCESADOR RYZEN ===\n\n"
            for idx, pct in enumerate(porcentajes_nucleos):
                barra = "█" * int(pct // 10) + "░" * (10 - int(pct // 10))
                txt_cpu += f"Núcleo {idx}: [{barra}] {pct}%\n"
            txt_cpu += f"\nFrecuencia: {psutil.cpu_freq().current:.0f} MHz\n"
            
            txt_cpu += "\n=== COLAS DE TRABAJO ===\n\n"
            counts = dict(datos_backend.get("queue_counts", {1: 0, 2: 0, 3: 0}))
            txt_cpu += f"Prio 1 (Alta - Audios):     [{'►' * min(counts.get(1,0), 5)}{'═' * max(0, 5-counts.get(1,0))}] {counts.get(1,0)} u.\n"
            txt_cpu += f"Prio 2 (Media - Fotos):     [{'►' * min(counts.get(2,0), 5)}{'═' * max(0, 5-counts.get(2,0))}] {counts.get(2,0)} u.\n"
            txt_cpu += f"Prio 3 (Baja - Textos):     [{'►' * min(counts.get(3,0), 5)}{'═' * max(0, 5-counts.get(3,0))}] {counts.get(3,0)} u.\n\n"
            
            if tareas_pendientes > 0:
                txt_cpu += f"Estado: DESALOJO ACTIVO ⚠️\nCarga total en Buffer: {tareas_pendientes} descargas"
            else:
                txt_cpu += "Estado: Colas Vacías (Idle)\nCarga total en Buffer: 0 descargas"
            self.card_cpu.setText(txt_cpu)

            mem = psutil.virtual_memory()
            txt_ram = f"=== MEMORIA RAM (OS) ===\n\nTotal:      {mem.total / (1024**3):.2f} GB\nEn Uso:     {mem.used / (1024**3):.2f} GB\n"
            barra_ram = "█" * int(mem.percent // 10) + "░" * (10 - int(mem.percent // 10))
            txt_ram += f"Porcentaje: [{barra_ram}] {mem.percent}%"
            self.card_ram.setText(txt_ram)

            txt_gpu = "=== GPU GTX 1050 Ti ===\n\n"
            try:
                cmd = "nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader,nounits"
                resultado = subprocess.check_output(cmd, shell=True, text=True).strip()
                gpu_util, vram_used, vram_total = resultado.split(', ')
                barra_gpu = "█" * int(int(gpu_util) // 10) + "░" * (10 - int(int(gpu_util) // 10))
                txt_gpu += f"Carga GPU:  [{barra_gpu}] {gpu_util}%\nVRAM Usada: {vram_used} MB / {vram_total} MB"
            except:
                txt_gpu += "Estado: Dedicada en Reposo\n(Esperando Pipeline final de Ollama...)"
            self.card_gpu.setText(txt_gpu)
        except Exception as e: print(f"Error en telemetría: {e}")

    def actualizar_interfaz_dinamica(self):
        datos = self.orchestrator.get_ui_data()
        estados_casos = datos["case_states"]
        resultados_casos = datos["results"]

        for i in range(self.lista_casos_ui.count()):
            item = self.lista_casos_ui.item(i)
            case_id = item.text().split(" -> ")[0]
            if case_id in estados_casos:
                estado_actual = estados_casos[case_id]
                
                if estado_actual == "Completado" and case_id not in self.notificaciones_enviadas:
                    self.notificaciones_enviadas.add(case_id)
                    QMessageBox.information(self, "Procesamiento Exitoso", f"¡Análisis Terminado con Éxito!\n\nEl caso '{case_id}' ha completado las ráfagas del Kernel, volcado la bitácora JSON y consolidado el informe forense mediante IA local.")
                
                if "Ejecutando" in estado_actual and case_id in self.timestamps_benchmarks and self.timestamps_benchmarks[case_id]["inicio_ejecucion"] == 0.0:
                    self.timestamps_benchmarks[case_id]["inicio_ejecucion"] = time.time()
                    latencia = self.timestamps_benchmarks[case_id]["inicio_ejecucion"] - self.timestamps_benchmarks[case_id]["inicio_cola"]
                    self.audit_json_data[case_id]["metricas_rendimiento"]["tiempo_espera_cola_seg"] = round(latencia, 3)
                
                if "PAUSADO" in estado_actual and "SUSPENDIDO" not in self.audit_json_data[case_id]["eventos_kernel"][-1]["evento"]:
                    self.audit_json_data[case_id]["metricas_rendimiento"]["conteo_desalojos_preempt"] += 1
                    self.registrar_log_y_json(case_id, "⚠️ DESALOJO INTER-CASO: Procesos suspendidos por entrada de prioridad mayor", "#e65100")
                
                if "Media" in estado_actual: estado_actual = "En cola (Media [Texto+Imágenes])"
                elif "Alta" in estado_actual: estado_actual = "En cola (Alta [Texto+Imágenes+Audios])"
                elif "Baja" in estado_actual: estado_actual = "En cola (Baja [Solo Texto])"
                
                item.setText(f"{case_id} -> [{estado_actual}]")
                if "⚠️" in estados_casos[case_id]: item.setForeground(QColor("#e65100"))
                elif "Completado" in estados_casos[case_id]: item.setForeground(QColor("#1b5e20"))
                else: item.setForeground(QColor("#0d47a1"))

        item_seleccionado = self.lista_casos_ui.currentItem()
        if item_seleccionado:
            case_id_seleccionado = item_seleccionado.text().split(" -> ")[0]
            self.lbl_caso_seleccionado.setText(f"Monitoreo de Evidencia para: {case_id_seleccionado}")
            diccionario_archivo_caso = resultados_casos.get(case_id_seleccionado, {})
            
            if len(diccionario_archivo_caso) != self.tabla_procesos.rowCount():
                self.tabla_procesos.setRowCount(0)
                for archivo, resultado in diccionario_archivo_caso.items():
                    fila = self.tabla_procesos.rowCount()
                    self.tabla_procesos.insertRow(fila)
                    self.tabla_procesos.setItem(fila, 0, QTableWidgetItem(archivo))
                    
                    item_estado = QTableWidgetItem(resultado)
                    if "⚠️" in estados_casos.get(case_id_seleccionado, ""): item_estado.setBackground(QColor("#ffe082"))
                    elif "completada" in resultado.lower() or "concluido" in resultado.lower() or "visión" in resultado.lower() or "speech" in resultado.lower():
                        item_estado.setBackground(QColor("#a5d6a7"))
                        id_registro_listo = f"{case_id_seleccionado}_{archivo}"
                        if id_registro_listo not in self.archivos_registrados_procesados:
                            self.archivos_registrados_procesados.add(id_registro_listo)
                            self.registrar_log_y_json(case_id_seleccionado, f"PROCESADO EXITOSO: Extracción completa para '{archivo}'", "#81c784")
                    else: item_estado.setBackground(QColor("#90caf9"))
                    self.tabla_procesos.setItem(fila, 1, item_estado)

        for case_id, estado in estados_casos.items():
            if "Esperando LLM" in estado and case_id not in self.casos_en_proceso_ia:
                self.casos_en_proceso_ia.add(case_id)
                timestamp_id = datetime.now().strftime("%Y%m%d_%H%M%S")
                os.makedirs(self.ruta_reportes, exist_ok=True)
                
                if case_id in self.timestamps_benchmarks and self.timestamps_benchmarks[case_id]["inicio_ejecucion"] > 0.0:
                    tiempo_rafaga = time.time() - self.timestamps_benchmarks[case_id]["inicio_ejecucion"]
                    self.audit_json_data[case_id]["metricas_rendimiento"]["tiempo_ejecucion_neto_seg"] = round(tiempo_rafaga, 3)

                ruta_json_auditoria = os.path.join(self.ruta_reportes, f"REGISTRO_AUDITORIA_{case_id}_{timestamp_id}.json")
                try:
                    self.registrar_log_y_json(case_id, "Estructurando bitácora de hilos. Volcando registro .json al disco duro...", "#b0bec5")
                    with open(ruta_json_auditoria, "w", encoding="utf-8") as json_file:
                        json.dump(self.audit_json_data[case_id], json_file, indent=2, ensure_ascii=False)
                except Exception as e: print(f"Error escribiendo JSON: {e}")
                
                threading.Thread(target=self.ejecutar_ia_caso_aislado, args=(case_id, resultados_casos[case_id], timestamp_id), daemon=True).start()

    def ejecutar_ia_caso_aislado(self, case_id, metadatos_caso, timestamp_id):
        try:
            from llm_client import LLMAnalyst
            analista = LLMAnalyst()
            reporte_generado = analista.analyze_case(case_id, dict(metadatos_caso))
            
            nombre_archivo_reporte = f"REPORTE_FINAL_{case_id}_{timestamp_id}.txt"
            ruta_final = os.path.join(self.ruta_reportes, nombre_archivo_reporte)
            with open(ruta_final, "w", encoding="utf-8") as f: f.write(reporte_generado)
                
            self.orchestrator.registrar_reporte_final(case_id, reporte_generado)
            self.registrar_log_y_json(case_id, f"REPORTE GENERADO: Informe analítico disponible en -> {nombre_archivo_reporte}", "#ffbb33")
            self.cargar_lista_reportes()
        except Exception as e: self.orchestrator.registrar_reporte_final(case_id, f"Falla en la inferencia dedicada: {str(e)}")

    def cargar_lista_reportes(self):
        self.lista_reportes_casos.clear()
        if not os.path.exists(self.ruta_reportes): return
        lista_metadatos_ordenamiento = []

        for archivo in os.listdir(self.ruta_reportes):
            if archivo.startswith("REPORTE_FINAL_") and archivo.endswith(".txt"):
                partes = archivo.replace("REPORTE_FINAL_", "").replace(".txt", "").split("_")
                if len(partes) >= 3:
                    stamp_hora, stamp_fecha = partes[-1], partes[-2]
                    nombre_caso = "_".join(partes[:-2])
                    key_cronologica = f"{stamp_fecha}{stamp_hora}"
                    fecha_objeto = datetime.strptime(key_cronologica, "%Y%m%d%H%M%S")
                    fecha_legible = fecha_objeto.strftime("%d/%m/%Y a las %H:%M:%S")
                    
                    lista_metadatos_ordenamiento.append({
                        "key": key_cronologica, "id_original": f"{nombre_caso}_{stamp_fecha}_{stamp_hora}",
                        "texto_ui": f"🕒 {fecha_legible} -> [{nombre_caso}]"
                    })

        lista_metadatos_ordenamiento.sort(key=lambda x: x["key"], reverse=True)
        for metadata in lista_metadatos_ordenamiento:
            self.lista_reportes_casos.addItem(metadata["texto_ui"])
            self.lista_reportes_casos.item(self.lista_reportes_casos.count() - 1).setData(Qt.UserRole, metadata["id_original"])

    def cargar_vistas_paralelas_caso(self, item):
        identificador = item.data(Qt.UserRole)
        if not identificador: return
        
        ruta_txt = os.path.join(self.ruta_reportes, f"REPORTE_FINAL_{identificador}.txt")
        ruta_json = os.path.join(self.ruta_reportes, f"REGISTRO_AUDITORIA_{identificador}.json")

        if os.path.exists(ruta_txt):
            try:
                with open(ruta_txt, 'r', encoding='utf-8') as f: self.visor_txt_forense.setText(f.read())
            except Exception as e: self.visor_txt_forense.setText(f"Error: {str(e)}")

        if os.path.exists(ruta_json):
            try:
                with open(ruta_json, 'r', encoding='utf-8') as f:
                    datos_json = json.load(f)
                    self.visor_json_auditoria.setText(json.dumps(datos_json, indent=2, ensure_ascii=False))
            except Exception as e: self.visor_json_auditoria.setText(f"Error: {str(e)}")

if __name__ == '__main__':
    multiprocessing.freeze_support()
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    ventana = ForensicsGUI()
    ventana.show()
    sys.exit(app.exec_())