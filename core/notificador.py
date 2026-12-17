# ============================================================
# core/notificador.py  -  manda avisos al celular (Telegram) y a Windows
# Las claves van en el archivo .env (NUNCA en el código ni en GitHub)
# ============================================================
import os
import requests


def telegram(texto):
    token, chat = os.getenv("TELEGRAM_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return False                                   # no está configurado
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                          data={"chat_id": chat, "text": texto}, timeout=10)
        return r.ok
    except requests.RequestException:
        return False


def windows(titulo, texto):
    try:
        from winotify import Notification              # solo existe en Windows
        Notification(app_id="JARVIS", title=titulo, msg=texto[:250]).show()
        return True
    except Exception:
        return False


def avisar(titulo, texto):
    """Manda el aviso por todos los canales. True si al menos uno funcionó."""
    por_telegram = telegram(f"{titulo}\n{texto}")
    por_windows = windows(titulo, texto)
    return por_telegram or por_windows