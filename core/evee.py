# ============================================================
# core/evee.py  -  Evee como UN objeto (lo comparten la terminal y la ventana)
# ============================================================
from core.avisos import inicializar_avisos, avisos_pendientes, marcar_leidos
from core.memory import inicializar, guardar
from core.history import Historial
from core import agent, proyectos, organizador, tareas, panel     # agent.responder(...) y agent.cerrar_sesion(...)
from core.moodle import inicializar_moodle


INICIO = "Inicia la sesión."      # agent.cerrar_sesion usa este texto para ignorar el repaso inicial


class Evee:
    def __init__(self):
        inicializar()           # crea la base de datos si no existe
        inicializar_avisos()
        inicializar_moodle()      # para que el panel pueda leer las entregas aunque el vigilante no haya corrido
        tareas.inicializar_tareas()
        panel.inicializar_panel()
        self.historial = Historial()         # system prompt + recuerdos recientes

    def iniciar(self):
        """Repaso inicial: Evee habla primero. Devuelve el saludo."""
        pedido = (INICIO + " Lee la sección MEMORIA DE EVEE de tu mensaje de sistema y haz un repaso breve "
                  "(2 a 4 frases) de lo que dicen los resúmenes y los datos guardados. Usa solo eso. "
                  "Si esa sección dice que no hay nada guardado, dilo; si hay algo, NO digas que no tienes memoria. "
                  "Después pregúntame en qué seguimos.")
        avisos = avisos_pendientes()         # lo que el vigilante detectó mientras no estabas
        if avisos:
            lista = "\n".join(f"- [{fecha}] {origen}: {detalle or titulo}" for fecha, origen, titulo, detalle in avisos)
            pedido += ("\n\nMientras no estabas llegaron estos avisos. Menciónalos al final, de forma "
                       "breve y sin inventar nada que no esté aquí:\n" + lista)
            marcar_leidos()
        self.historial.agregar_usuario(pedido)
        saludo = agent.responder(self.historial.obtener_historial())
        self.historial.agregar_asistente(saludo)
        return saludo

    def responder(self, texto):
        """Lo que antes hacía el while de main.py con cada mensaje. Siempre devuelve un texto."""
        if texto.lower().startswith("recuerda:"):
            guardar(texto[len("recuerda:"):].strip())
            return "Guardado."
        if organizador.hay_pendiente():         # hay un plan de carpetas esperando tu "sí" (lo decide el código, no el modelo)
            if organizador.es_confirmacion(texto):
                return self._respuesta_directa(texto, organizador.ejecutar_pendiente())
            if organizador.es_cancelacion(texto):
                return self._respuesta_directa(texto, organizador.cancelar_pendiente())
        self.historial.agregar_usuario(texto)
        try:
            respuesta = agent.responder(self.historial.obtener_historial())
        except Exception:
            self.historial.obtener_historial().pop()     # quita tu mensaje para no dejar el historial a medias
            raise                                        # y deja que la ventana muestre el error
        self.historial.agregar_asistente(respuesta)
        return respuesta

    def _respuesta_directa(self, texto, respuesta):
        self.historial.agregar_usuario(texto)
        self.historial.agregar_asistente(respuesta)
        return respuesta

    # ----- proyectos (los usa la ventana)
    def lista_proyectos(self):
        """(lista de nombres, nombre del abierto o None)"""
        return proyectos.nombres_proyectos(), proyectos.nombre_activo()

    def elegir_proyecto(self, nombre):
        """Abre un proyecto (o cierra el actual si nombre es None). Devuelve el nombre abierto o None."""
        if nombre is None:
            proyectos.cerrar_proyecto()
        else:
            proyectos.abrir_proyecto(nombre)
        return proyectos.nombre_activo()

    # ----- archivos del proyecto (barra lateral derecha)
    def archivos_proyecto(self):
        return proyectos.info_archivos()

    def abrir_archivo(self, ruta):
        return proyectos.abrir_archivo(ruta)

    def abrir_carpeta_proyecto(self):
        return proyectos.abrir_carpeta_proyecto()

    def agregar_archivos(self, rutas):
        return proyectos.agregar_archivos(rutas)

    # ----- columna izquierda: avisos, próximo y por hacer
    def datos_panel(self):
        return panel.datos_panel()

    def agregar_tarea_panel(self, texto):
        return tareas.agregar_tarea(texto)

    def completar_tarea_panel(self, id_):
        return tareas.completar_tarea(id=id_)

    def borrar_tarea_panel(self, id_):
        return tareas.borrar_tarea(id_)

    def descartar_aviso(self, id_):
        panel.descartar_aviso(id_)
        
    def marcar_hecho(self, clave):
        """clave = 'entrega:<uid>' o 'recordatorio:<id>' (viene del botón ✓ de la columna izquierda)."""
        tipo, _, ref = clave.partition(":")
        panel.marcar_hecho(tipo, ref)

    def cerrar(self):
        """Al cerrar: resume la sesión y la guarda en la memoria."""
        return agent.cerrar_sesion(self.historial.obtener_historial())