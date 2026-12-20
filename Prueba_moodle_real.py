import os
from dotenv import load_dotenv
load_dotenv()

import requests
from core.moodle import leer_calendario

url = os.getenv("MOODLE_ICAL_URL")
print("1) URL cargada desde .env:", bool(url))
if not url:
    raise SystemExit("Falta MOODLE_ICAL_URL en .env (o el archivo no se llama exactamente .env)")

try:
    r = requests.get(url, timeout=20)
except requests.RequestException as e:
    raise SystemExit(f"2) No se pudo conectar: {type(e).__name__}")
print("2) Respuesta de Moodle:", r.status_code)
if r.status_code != 200:
    raise SystemExit("Moodle rechazó la URL: copia de nuevo el enlace completo de 'Obtener URL del calendario'")

eventos = leer_calendario(r.content)
print("3) Eventos en el calendario:", len(eventos))
for e in eventos:
    print("   -", e["vence"], e["titulo"], f"({e['curso']})")
if not eventos:
    print("   Está vacío: crea un evento de prueba en Moodle (Calendario -> Nuevo evento) con fecha futura.")