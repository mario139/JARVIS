# ============================================================
# core/avisos.py  -  recordatorios y bandeja de avisos (todo en data/memoria.db)
# ============================================================
import sqlite3
from datetime import datetime, timedelta

RUTA = "data/memoria.db"
FORMATOS = ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S")
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def _conectar():
    return sqlite3.connect(RUTA, timeout=10)      # timeout: espera si la ventana y el vigilante escriben a la vez


def inicializar_avisos():
    con = _conectar()
    con.execute("CREATE TABLE IF NOT EXISTS recordatorios (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "texto TEXT, cuando TEXT, avisado INTEGER DEFAULT 0)")
    con.execute("CREATE TABLE IF NOT EXISTS avisos (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "fecha TEXT, origen TEXT, titulo TEXT, detalle TEXT, leido INTEGER DEFAULT 0)")
    con.commit()
    con.close()


# ---------- HERRAMIENTAS PARA EL MODELO (devuelven texto) ----------

def crear_recordatorio(texto, cuando=None, en_minutos=None):
    ahora = datetime.now().replace(second=0, microsecond=0)
    if en_minutos not in (None, ""):
        try:
            momento = ahora + timedelta(minutes=int(en_minutos))
        except (TypeError, ValueError):
            return "en_minutos debe ser un número entero."
    elif cuando:
        momento = None
        for formato in FORMATOS:
            try:
                momento = datetime.strptime(str(cuando).strip(), formato)
                break
            except ValueError:
                pass
        if momento is None:
            return "Fecha no válida. Usa el formato AAAA-MM-DD HH:MM, por ejemplo 2026-12-18 15:00."
    else:
        return "Falta saber cuándo avisar: usa 'cuando' (AAAA-MM-DD HH:MM) o 'en_minutos'."

    if momento < ahora:
        return (f"Esa fecha ya pasó ({momento:%Y-%m-%d %H:%M}). Ahora son {ahora:%Y-%m-%d %H:%M}; "
                "corrige la fecha.")
    con = _conectar()
    con.execute("INSERT INTO recordatorios (texto, cuando) VALUES (?, ?)", (texto, f"{momento:%Y-%m-%d %H:%M}"))
    con.commit()
    con.close()
    return f"Listo: te avisaré el {DIAS[momento.weekday()]} {momento:%Y-%m-%d} a las {momento:%H:%M}: {texto}"


def listar_recordatorios():
    con = _conectar()
    filas = con.execute("SELECT id, texto, cuando FROM recordatorios WHERE avisado = 0 ORDER BY cuando").fetchall()
    con.close()
    if not filas:
        return "No hay recordatorios pendientes."
    lineas = []
    for id_, texto, cuando in filas:
        momento = datetime.strptime(cuando, "%Y-%m-%d %H:%M")
        lineas.append(f"- (id {id_}) {DIAS[momento.weekday()]} {cuando}: {texto}")
    return "\n".join(lineas)


def borrar_recordatorio(id):
    try:
        id = int(id)
    except (TypeError, ValueError):
        return "El id debe ser un número."
    con = _conectar()
    cur = con.execute("DELETE FROM recordatorios WHERE id = ? AND avisado = 0", (id,))
    con.commit()
    con.close()
    return "Recordatorio borrado." if cur.rowcount else f"No encontré un recordatorio pendiente con id {id}."


# ---------- PARA EL VIGILANTE Y PARA EL REPASO INICIAL ----------

def recordatorios_vencidos():
    ahora = datetime.now().strftime("%Y-%m-%d %H:%M")
    con = _conectar()
    filas = con.execute("SELECT id, texto, cuando FROM recordatorios WHERE avisado = 0 AND cuando <= ? "
                        "ORDER BY cuando", (ahora,)).fetchall()
    con.close()
    return filas


def marcar_avisado(id_):
    con = _conectar()
    con.execute("UPDATE recordatorios SET avisado = 1 WHERE id = ?", (id_,))
    con.commit()
    con.close()


def agregar_aviso(origen, titulo, detalle=""):
    con = _conectar()
    con.execute("INSERT INTO avisos (fecha, origen, titulo, detalle) VALUES (?, ?, ?, ?)",
                (datetime.now().strftime("%Y-%m-%d %H:%M"), origen, titulo, detalle))
    con.commit()
    con.close()


def avisos_pendientes():
    con = _conectar()
    filas = con.execute("SELECT fecha, origen, titulo, detalle FROM avisos WHERE leido = 0 ORDER BY id").fetchall()
    con.close()
    return filas


def marcar_leidos():
    con = _conectar()
    con.execute("UPDATE avisos SET leido = 1 WHERE leido = 0")
    con.commit()
    con.close()