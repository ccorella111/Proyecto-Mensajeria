import multiprocessing
import threading
import queue
import psutil
import os
import time

def worker_process(case_id, task_type, file_path, priority, shared_results):
    try:
        p = psutil.Process(os.getpid())
        if priority == 3: p.cpu_affinity([1])
        elif priority == 2: p.cpu_affinity([1, 2])
        elif priority == 1: p.cpu_affinity([1, 2, 3])

        nombre_archivo = os.path.basename(file_path)
        
        if task_type == "Audio":
            from workers.audio_worker import AudioWorker
            motor = AudioWorker()
        elif task_type == "Imagen":
            from workers.image_worker import ImageWorker
            motor = ImageWorker()
        elif task_type == "Texto":
            from workers.text_worker import TextWorker
            motor = TextWorker()

        resultado = motor.process(file_path)
        
        actual_case_dict = shared_results[case_id]
        actual_case_dict[nombre_archivo] = resultado
        shared_results[case_id] = actual_case_dict 
        
    except Exception as e:
        try:
            actual_case_dict = shared_results[case_id]
            actual_case_dict[os.path.basename(file_path)] = f"Error en extracción: {str(e)}"
            shared_results[case_id] = actual_case_dict
        except: pass

class Orchestrator:
    def __init__(self):
        self.manager = multiprocessing.Manager()
        self.results_dict = self.manager.dict()
        self.case_states = self.manager.dict()
        self.case_reports = self.manager.dict()
        self.queue_counts = self.manager.dict({1: 0, 2: 0, 3: 0})
        
        self.case_priorities = {}
        self.task_queue = queue.PriorityQueue()
        self.running_processes = {}  
        self.paused_processes = {}   
        self.is_system_active = True
        
        self.scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self.scheduler_thread.start()

    def evaluar_prioridad_caso(self, case_folder):
        archivos = os.listdir(case_folder)
        tiene_texto, tiene_imagen, tiene_audio = False, False, False
        for archivo in archivos:
            ext = archivo.lower().split('.')[-1]
            if ext in ['txt', 'csv']: tiene_texto = True
            elif ext in ['jpg', 'jpeg', 'png']: tiene_imagen = True
            elif ext in ['ogg', 'wav', 'mp3']: tiene_audio = True

        if tiene_texto and tiene_imagen and tiene_audio: return 1, "Alta (Multimedia Completo)"
        elif tiene_texto and tiene_imagen: return 2, "Media (Texto + Imágenes)"
        else: return 3, "Baja (Solo Texto)"

    def cargar_caso_completo(self, case_folder):
        case_id = os.path.basename(case_folder)
        
        if case_id not in self.results_dict:
            self.results_dict[case_id] = self.manager.dict()
            self.case_states[case_id] = "Ready"
            self.case_reports[case_id] = ""

        prio_numerica, prio_texto = self.evaluar_prioridad_caso(case_folder)
        self.case_priorities[case_id] = prio_numerica
        self.case_states[case_id] = f"En cola (Prioridad: {prio_texto})"

        if prio_numerica == 1:
            self._suspend_lower_priorities(2)
            self._suspend_lower_priorities(3)
        elif prio_numerica == 2:
            self._suspend_lower_priorities(3)

        for archivo in os.listdir(case_folder):
            ruta_completa = os.path.join(case_folder, archivo)
            if os.path.isfile(ruta_completa):
                ext = archivo.lower().split('.')[-1]
                task_type = None
                if ext in ['ogg', 'wav', 'mp3']: task_type = "Audio"
                elif ext in ['jpg', 'jpeg', 'png']: task_type = "Imagen"
                elif ext in ['txt', 'csv']: task_type = "Texto"
                
                if task_type:
                    self.task_queue.put((prio_numerica, time.time(), case_id, task_type, ruta_completa))
                    temp_counts = self.queue_counts
                    temp_counts[prio_numerica] += 1
                    self.queue_counts = temp_counts
        return True

    def _scheduler_loop(self):
        while self.is_system_active:
            self._check_and_resume_processes()
            try:
                priority, _, case_id, task_type, file_path = self.task_queue.get(timeout=0.5)
                
                temp_counts = self.queue_counts
                temp_counts[priority] = max(0, temp_counts[priority] - 1)
                self.queue_counts = temp_counts

                if case_id in self.case_states and "PAUSADO" in self.case_states[case_id]:
                    self.task_queue.put((priority, time.time(), case_id, task_type, file_path))
                    temp_counts = self.queue_counts
                    temp_counts[priority] += 1
                    self.queue_counts = temp_counts
                    self.task_queue.task_done()
                    continue

                self.case_states[case_id] = "Ejecutando Análisis"
                
                p = multiprocessing.Process(
                    target=worker_process,
                    args=(case_id, task_type, file_path, priority, self.results_dict)
                )
                p.start()
                
                if priority not in self.running_processes:
                    self.running_processes[priority] = []
                self.running_processes[priority].append((case_id, p))
                self.task_queue.task_done()

            except queue.Empty:
                self._clean_finished_processes()
                time.sleep(0.1)

    def _suspend_lower_priorities(self, target_priority):
        if target_priority in self.running_processes and self.running_processes[target_priority]:
            if target_priority not in self.paused_processes:
                self.paused_processes[target_priority] = []
            for case_id, p in self.running_processes[target_priority]:
                if p.is_alive():
                    try:
                        psutil.Process(p.pid).suspend()
                        self.paused_processes[target_priority].append((case_id, p))
                        self.case_states[case_id] = "⚠️ PAUSADO (Desalojado por prioridad mayor)"
                    except: pass
            self.running_processes[target_priority] = []

    def _check_and_resume_processes(self):
        self._clean_finished_processes()
        if 1 in self.running_processes and self.running_processes[1]: return
        
        if 2 in self.paused_processes and self.paused_processes[2]:
            for case_id, p in self.paused_processes[2]:
                try:
                    psutil.Process(p.pid).resume()
                    self.case_states[case_id] = "Ejecutando Análisis (Reanudado)"
                    if 2 not in self.running_processes: self.running_processes[2] = []
                    self.running_processes[2].append((case_id, p))
                except: pass
            self.paused_processes[2] = []
            return

        if not self.running_processes.get(2) and (3 in self.paused_processes and self.paused_processes[3]):
            for case_id, p in self.paused_processes[3]:
                try:
                    psutil.Process(p.pid).resume()
                    self.case_states[case_id] = "Ejecutando Análisis (Reanudado)"
                    if 3 not in self.running_processes: self.running_processes[3] = []
                    self.running_processes[3].append((case_id, p))
                except: pass
            self.paused_processes[3] = []

    def _clean_finished_processes(self):
        for prio in list(self.running_processes.keys()):
            activas = []
            for case_id, p in self.running_processes[prio]:
                if p.is_alive():
                    activas.append((case_id, p))
                else:
                    if not self._tiene_tareas_pendientes(case_id, prio):
                        if self.case_states[case_id] != "Completado" and "Esperando LLM" not in self.case_states[case_id]:
                            self.case_states[case_id] = "Procesamiento de archivos listo. Esperando LLM..."
            self.running_processes[prio] = activas

    def _tiene_tareas_pendientes(self, case_id, priority):
        if priority in self.running_processes:
            if any(cid == case_id for cid, p in self.running_processes[priority] if p.is_alive()):
                return True
        return False

    def get_ui_data(self):
        ui_results = {}
        for cid in self.results_dict.keys():
            ui_results[cid] = dict(self.results_dict[cid])
        return {
            "case_states": dict(self.case_states),
            "results": ui_results,
            "reports": dict(self.case_reports),
            "queue_size": self.task_queue.qsize(),
            "queue_counts": dict(self.queue_counts)
        }

    def registrar_reporte_final(self, case_id, texto_reporte):
        self.case_reports[case_id] = texto_reporte
        self.case_states[case_id] = "Completado"