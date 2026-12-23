from core.memory import listar_filtrado
from datetime import datetime

MAX_CHARS_RECUERDO = 400          # un recuerdo larguísimo no debe comerse todo el contexto


def _corto(texto):
    texto = " ".join(str(texto).split())
    return texto if len(texto) <= MAX_CHARS_RECUERDO else texto[:MAX_CHARS_RECUERDO] + "..."


class Historial:
    def __init__(self, n_resumenes=3, n_datos=8):
        with open("prompt/system.txt", "r", encoding="utf-8") as archi:
            self.system_prompt = archi.read()

        hoy = datetime.now().strftime("%Y-%m-%d")
        self.system_prompt += (
            f"\n\nLa fecha de hoy es {hoy}. Tu conocimiento de entrenamiento puede estar "
            "desactualizado: para cualquier dato actual, usa buscar_web."
        )

        # Los resúmenes de sesiones y los datos sueltos se cargan POR SEPARADO: así unas pruebas
        # recientes (recordatorios, etc.) no desplazan los resúmenes de las conversaciones de verdad.
        resumenes = listar_filtrado(n_resumenes, solo=("resumen",))
        datos = listar_filtrado(n_datos, excluir=("resumen",))
        bloque = "\n\nMEMORIA DE EVEE (lo que sabes de conversaciones anteriores):"
        if resumenes:
            bloque += "\nResúmenes de las últimas sesiones (del más viejo al más nuevo):\n"
            bloque += "\n".join(f"- [{fecha}] {_corto(texto)}" for _, fecha, texto, _ in reversed(resumenes))
        if datos:
            bloque += "\nDatos y preferencias guardados (del más viejo al más nuevo):\n"
            bloque += "\n".join(f"- [{fecha}] ({tipo}) {_corto(texto)}" for _, fecha, texto, tipo in reversed(datos))
        if not resumenes and not datos:
            bloque += "\nTodavía no hay nada guardado."
        self.system_prompt += bloque

        self.historial = [{"role": "system", "content": self.system_prompt}]

    def agregar_usuario(self, mensaje):
        self.historial.append({"role": "user", "content": mensaje})

    def agregar_asistente(self, respuesta):
        self.historial.append({"role": "assistant", "content": respuesta})

    def obtener_historial(self):
        return self.historial