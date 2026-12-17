# ============================================================
# core/evee.py  -  Evee como UN objeto (lo comparten la terminal y la ventana)
# ============================================================
from core.avisos import inicializar_avisos, avisos_pendientes, marcar_leidos
from core.memory import inicializar, guardar
from core.history import Historial
from core import agent                       # agent.responder(...) y agent.cerrar_sesion(...)


class Evee:
    def __init__(self):
        inicializar()           # crea la base de datos si no existe
        inicializar_avisos()
        self.historial = Historial()         # system prompt + recuerdos recientes

    def iniciar(self):
        """Repaso inicial: Evee habla primero. Devuelve el saludo."""
        pedido = ("Inicia la sesión: haz un repaso breve y natural de lo que recuerdas "
                  "de nuestra última conversación, y pregúntame en qué seguimos.")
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
        self.historial.agregar_usuario(texto)
        try:
            respuesta = agent.responder(self.historial.obtener_historial())
        except Exception:
            self.historial.obtener_historial().pop()     # quita tu mensaje para no dejar el historial a medias
            raise                                        # y deja que la ventana muestre el error
        self.historial.agregar_asistente(respuesta)
        return respuesta

    def cerrar(self):
        """Al cerrar: resume la sesión y la guarda en la memoria."""
        return agent.cerrar_sesion(self.historial.obtener_historial())