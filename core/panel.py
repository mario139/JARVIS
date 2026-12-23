# ============================================================
# core/panel.py  -  los datos que muestra la columna izquierda de la ventana:
#   AVISOS (lo que detectó el vigilante), PRÓXIMO (entregas de Moodle y recordatorios) y POR HACER (to-do)
# Casi todo es LECTURA de la base de datos (con poca espera, para que la ventana nunca se quede colgada).
# ============================================================
import sqlite3
from datetime import datetime, timedelta

from core.avisos import RUTA
from core.tareas import cuando_texto, tareas_pendientes

HORAS_AVISOS = 48        # los avisos se muestran durante 2 días (o hasta que los descartes)
MAX_AVISOS = 3
MAX_PROXIMOS = 4
DIAS_ENTREGAS = 7


def _conectar():
    return sqlite3.connect(RUTA, timeout=2)


def inicializar_panel():
    con = sqlite3.connect(RUTA, timeout=10)
    con.execute("CREATE TABLE IF NOT EXISTS tarjetas_descartadas (clave TEXT PRIMARY KEY, fecha TEXT)")
    con.commit()
    con.close()


def descartar_aviso(id_):
    con = sqlite3.connect(RUTA, timeout=5)
    con.execute("INSERT OR IGNORE INTO tarjetas_descartadas VALUES (?, ?)",
                (f"aviso:{id_}", datetime.now().isoformat(timespec="seconds")))
    con.commit()
    con.close()


def _consulta(sql, parametros=()):
    """Una lectura; si la tabla todavía no existe o la base está ocupada, devuelve [] en vez de romper."""
    try:
        con = _conectar()
        try:
            return con.execute(sql, parametros).fetchall()
        finally:
            con.close()
    except sqlite3.Error:
        return []


def _fecha(texto):
    for formato in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(str(texto), formato)
        except ValueError:
            pass
    try:
        return datetime.fromisoformat(str(texto))
    except ValueError:
        return None


def _hecho(uid):
    return f"hecho:{uid}"


def marcar_hecho(tipo, ref):
    """Completa algo de PRÓXIMO: una entrega (la oculta de todo el panel) o un recordatorio (ya no avisará)."""
    if tipo == "recordatorio":
        from core.avisos import marcar_avisado
        marcar_avisado(int(ref))
        return
    con = sqlite3.connect(RUTA, timeout=5)
    con.execute("INSERT OR IGNORE INTO tarjetas_descartadas VALUES (?, ?)",
                (_hecho(ref), datetime.now().isoformat(timespec="seconds")))
    con.commit()
    con.close()


def _evento_de_aviso(detalle, eventos):
    """Un aviso de entrega dice 'Titulo (Curso)\nVence el ...': lo une con su evento de Moodle."""
    primera = str(detalle).split("\n")[0].strip()
    for uid, titulo, curso, vence in eventos:
        if primera == f"{titulo} ({curso})":
            return uid, vence
    return None, None


def avisos_recientes(ahora):
    descartados = {c for (c,) in _consulta("SELECT clave FROM tarjetas_descartadas")}
    desde = (ahora - timedelta(hours=HORAS_AVISOS)).strftime("%Y-%m-%d %H:%M")
    filas = _consulta("SELECT id, fecha, origen, titulo, detalle FROM avisos WHERE fecha >= ? ORDER BY id DESC LIMIT 30", (desde,))
    eventos = _consulta("SELECT uid, titulo, curso, vence FROM moodle_eventos")
    avisos = []
    for i, f, o, t, d in filas:
        if f"aviso:{i}" in descartados:
            continue
        uid = None
        if o == "moodle" and str(t).startswith("Entrega"):
            uid, vence = _evento_de_aviso(d, eventos)
            if uid and (_hecho(uid) in descartados or (_fecha(vence) and _fecha(vence) < ahora)):
                continue                                  # ya la hiciste o ya pasó: el aviso viejo no estorba
        avisos.append({"id": i, "fecha": f, "origen": o, "titulo": t, "detalle": d or "", "uid": uid})
    return avisos[:MAX_AVISOS]


def proximos(ahora):
    eventos = []
    hasta = (ahora + timedelta(days=DIAS_ENTREGAS)).isoformat()
    hechos = {c for (c,) in _consulta("SELECT clave FROM tarjetas_descartadas")}
    for uid, titulo, curso, vence in _consulta("SELECT uid, titulo, curso, vence FROM moodle_eventos WHERE vence BETWEEN ? AND ?",
                                               (ahora.isoformat(), hasta)):
        cuando = _fecha(vence)
        if cuando and _hecho(uid) not in hechos:
            eventos.append({"tipo": "entrega", "ref": uid, "titulo": titulo, "detalle": curso, "cuando": cuando})
    for id_, texto, cuando in _consulta("SELECT id, texto, cuando FROM recordatorios WHERE avisado = 0"):
        momento = _fecha(cuando)
        if momento and ahora - timedelta(minutes=5) <= momento <= ahora + timedelta(days=DIAS_ENTREGAS):
            eventos.append({"tipo": "recordatorio", "ref": str(id_), "titulo": texto, "detalle": "", "cuando": momento})
    eventos.sort(key=lambda e: e["cuando"])
    for e in eventos:
        e["cuando_texto"] = cuando_texto(e["cuando"], ahora)
        e["urgente"] = (e["cuando"] - ahora) <= timedelta(hours=24)
    return eventos[:MAX_PROXIMOS]


def datos_panel(ahora=None):
    ahora = ahora or datetime.now()
    try:
        tareas = tareas_pendientes()
    except sqlite3.Error:
        tareas = []
    return {"avisos": avisos_recientes(ahora), "proximos": proximos(ahora), "tareas": tareas}