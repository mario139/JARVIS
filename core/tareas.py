# ============================================================
# core/tareas.py  -  lista de cosas por hacer (to-do) en data/memoria.db
#
# Diferencia con los recordatorios: un recordatorio te AVISA a una hora; una tarea es algo
# pendiente que se queda en la lista (con o sin fecha límite) hasta que la marcas como hecha.
# ============================================================
import sqlite3
from datetime import datetime, date

from core.avisos import RUTA

DIAS_CORTOS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
MAX_TEXTO = 200


def _conectar():
    return sqlite3.connect(RUTA, timeout=5)


def inicializar_tareas():
    con = _conectar()
    con.execute("CREATE TABLE IF NOT EXISTS tareas (id INTEGER PRIMARY KEY AUTOINCREMENT, texto TEXT, creada TEXT, "
                "vence TEXT, hecha INTEGER DEFAULT 0, hecha_en TEXT)")
    con.commit()
    con.close()


def cuando_texto(momento, ahora=None):
    """'hoy', 'mañana', 'vie 25/12' (y la hora si el momento la tiene)."""
    ahora = ahora or datetime.now()
    dia = momento.date() if isinstance(momento, datetime) else momento
    dif = (dia - ahora.date()).days
    hora = f" {momento:%H:%M}" if isinstance(momento, datetime) and (momento.hour or momento.minute) else ""
    if dif < 0:
        return "venció" if not hora else f"{DIAS_CORTOS[dia.weekday()]} {dia.day}/{dia.month}{hora}"
    if dif == 0:
        return "hoy" + hora
    if dif == 1:
        return "mañana" + hora
    return f"{DIAS_CORTOS[dia.weekday()]} {dia.day}/{dia.month}{hora}"


def _parsear_fecha(vence):
    texto = str(vence).strip()[:10]
    try:
        return datetime.strptime(texto, "%Y-%m-%d").date()
    except ValueError:
        return None


# ---------- HERRAMIENTAS PARA EL MODELO (devuelven texto) ----------

def agregar_tarea(texto, vence=None):
    texto = " ".join(str(texto).split())[:MAX_TEXTO]
    if not texto:
        return "La tarea está vacía."
    dia = None
    if vence not in (None, ""):
        dia = _parsear_fecha(vence)
        if dia is None:
            return "La fecha debe ser AAAA-MM-DD (por ejemplo 2026-12-30)."
        if dia < date.today():
            return f"Esa fecha ya pasó (hoy es {date.today():%Y-%m-%d}). Dime la fecha correcta."
    con = _conectar()
    ya = con.execute("SELECT id FROM tareas WHERE hecha = 0 AND lower(texto) = lower(?)", (texto,)).fetchone()
    if ya:
        con.close()
        return f"Ya estaba en la lista (tarea #{ya[0]})."
    cur = con.execute("INSERT INTO tareas (texto, creada, vence) VALUES (?, ?, ?)",
                      (texto, datetime.now().isoformat(timespec="minutes"), dia.isoformat() if dia else None))
    con.commit()
    id_ = cur.lastrowid
    con.close()
    extra = f" para el {cuando_texto(dia)} ({dia:%Y-%m-%d})" if dia else ""
    return f"Tarea #{id_} agregada: {texto}{extra}."


def tareas_pendientes():
    """Para la ventana y para listar_tareas: lista de dicts, con fecha primero (la más cercana arriba)."""
    con = _conectar()
    filas = con.execute("SELECT id, texto, vence FROM tareas WHERE hecha = 0 "
                        "ORDER BY vence IS NULL, vence, id").fetchall()
    con.close()
    hoy = date.today()
    tareas = []
    for id_, texto, vence in filas:
        dia = _parsear_fecha(vence) if vence else None
        tareas.append({"id": id_, "texto": texto, "vence": dia,
                       "cuando": cuando_texto(dia) if dia else "", "vencida": bool(dia and dia < hoy)})
    return tareas


def listar_tareas():
    tareas = tareas_pendientes()
    if not tareas:
        return "No hay tareas pendientes."
    return "\n".join(f"- #{t['id']} {t['texto']}" + (f" (para {t['cuando']})" if t["cuando"] else "") for t in tareas)


def completar_tarea(id=None, texto=None):
    """Marca como hecha por id o por parte del texto (si el texto coincide con una sola tarea)."""
    con = _conectar()
    try:
        if id not in (None, ""):
            try:
                id = int(id)
            except (TypeError, ValueError):
                return "El id debe ser un número (mira listar_tareas)."
            fila = con.execute("SELECT id, texto FROM tareas WHERE id = ? AND hecha = 0", (id,)).fetchone()
        elif texto:
            filas = con.execute("SELECT id, texto FROM tareas WHERE hecha = 0 AND lower(texto) LIKE lower(?)",
                                (f"%{str(texto).strip()}%",)).fetchall()
            if len(filas) > 1:
                return "Hay varias tareas parecidas: " + "; ".join(f"#{i} {t}" for i, t in filas) + ". ¿Cuál?"
            fila = filas[0] if filas else None
        else:
            return "Dime el id o el nombre de la tarea."
        if not fila:
            return "No encontré esa tarea pendiente."
        con.execute("UPDATE tareas SET hecha = 1, hecha_en = ? WHERE id = ?",
                    (datetime.now().isoformat(timespec="minutes"), fila[0]))
        con.commit()
        return f"Listo, tarea #{fila[0]} hecha: {fila[1]}."
    finally:
        con.close()


def borrar_tarea(id):
    con = _conectar()
    cur = con.execute("DELETE FROM tareas WHERE id = ?", (id,))
    con.commit()
    con.close()
    return cur.rowcount > 0