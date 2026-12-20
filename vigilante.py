# ============================================================
# vigilante.py  -  lo lanza el Programador de tareas de Windows cada pocos minutos
# Hace sus revisiones y TERMINA (no se queda corriendo).
# Prueba a mano desde la raíz del proyecto:  python vigilante.py
# ============================================================
import os
import sys
import logging
import traceback
from datetime import datetime
import requests
from core.estado import inicializar_estado, toca, marcar_corrida
from core.moodle import inicializar_moodle, sincronizar, avisar_entregas

os.chdir(os.path.dirname(os.path.abspath(__file__)))   # para encontrar data/ aunque lo lance Windows
from dotenv import load_dotenv
load_dotenv()

from core.avisos import (inicializar_avisos, recordatorios_vencidos, marcar_avisado, agregar_aviso)
from core.notificador import avisar

logging.basicConfig(filename="data/vigilante.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")


def notificar(origen, titulo, detalle=""):
    """Manda el aviso al celular/Windows y, si salió, lo guarda en la bandeja (Evee lo menciona al abrir)."""
    salio = avisar(titulo, detalle or titulo)
    if salio:                                          # a la bandeja solo si salió: así un reintento no la duplica
        agregar_aviso(origen, titulo, detalle)
    return salio


def revisar_recordatorios():
    for id_, texto, cuando in recordatorios_vencidos():
        momento = datetime.strptime(cuando, "%Y-%m-%d %H:%M")
        tarde = (datetime.now() - momento).total_seconds() / 60
        detalle = texto if tarde < 10 else f"{texto} (era para las {momento:%H:%M} del {momento:%Y-%m-%d})"
        if notificar("recordatorio", "Recordatorio", detalle):
            marcar_avisado(id_)                         # solo se marca si el aviso salió de verdad
            logging.info("recordatorio enviado: %s", texto)
        else:
            logging.warning("no se pudo enviar el recordatorio %s; se reintenta en la próxima vuelta", id_)

def revisar_moodle():
    url = os.getenv("MOODLE_ICAL_URL")
    if not url:
        return                                          # no está configurado
    if toca("moodle", 30):                              # el calendario se descarga como máximo cada 30 min
        try:
            sincronizar(url, notificar)
            marcar_corrida("moodle")
        except requests.RequestException as error:
            logging.warning("Moodle no respondió (%s); se reintenta en la próxima vuelta", type(error).__name__)  # sin la URL: lleva tu clave
    avisar_entregas(notificar)                          # solo base de datos: se revisa en cada vuelta


def main():
    inicializar_avisos()
    inicializar_estado()
    inicializar_moodle()
    for nombre, tarea in (("recordatorios", revisar_recordatorios), ("moodle", revisar_moodle)):
        try:
            tarea()
        except Exception:
            logging.error("falló %s:\n%s", nombre, traceback.format_exc())

if __name__ == "__main__":
    main()