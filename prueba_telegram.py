import os, requests
from dotenv import load_dotenv
load_dotenv()

token, chat = os.getenv("TELEGRAM_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
print("token cargado:", bool(token), "| chat id cargado:", bool(chat))

r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                  data={"chat_id": chat, "text": "Hola, soy Evee. Si lees esto, Telegram funciona."}, timeout=10)
print("telegram:", r.status_code, r.text[:200])

from core.notificador import windows
print("windows:", windows("JARVIS", "Prueba de notificación"))