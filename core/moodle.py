import sqlite3
from datetime import datetime, time, timedelta

import requests
from icalendar import Calendar

from core.avisos import RUTA, DIAS

REGLAS = ("2dias", "1dia", "hoy")      # cuándo avisar antes de una entrega


def _conectar():
    return sqlite3.connect(RUTA, timeout=10)


def inicializar_moodle():
    con = _conectar()
    con.execute("CREATE TABLE IF NOT EXISTS moodle_eventos (uid TEXT PRIMARY KEY, titulo TEXT, curso TEXT, vence TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS moodle_avisos (uid TEXT, regla TEXT, vence TEXT, PRIMARY KEY (uid, regla, vence))")
    con.commit()
    con.close()


def _fecha(v):
    return f"{DIAS[v.weekday()]} {v:%d/%m} a las {v:%H:%M}"


# ---------- LEER EL CALENDARIO ----------

def _a_local(valor):
    if isinstance(valor, datetime):
        if valor.tzinfo is not None:
            valor = valor.astimezone().replace(tzinfo=None)     # Moodle manda la hora en UTC
        return valor
    return datetime.combine(valor, time(23, 59))                # evento de todo el día


def _curso(ev):
    c = ev.get("CATEGORIES")
    if c is None:
        return ""
    lista = c if isinstance(c, list) else [c]
    return ", ".join(str(cat) for item in lista for cat in getattr(item, "cats", []))


def leer_calendario(contenido):
    eventos = []
    for ev in Calendar.from_ical(contenido).walk("VEVENT"):
        uid, inicio = str(ev.get("UID", "")).strip(), ev.get("DTSTART")
        if not uid or inicio is None:
            continue
        eventos.append({"uid": uid, "titulo": str(ev.get("SUMMARY", "(sin título)")).strip(),
                        "curso": _curso(ev), "vence": _a_local(inicio.dt)})
    return eventos


def descargar(url):
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    return r.content


# ---------- AVISOS DE TAREAS NUEVAS / CAMBIOS ----------

def momento_regla(vence, regla):
    """A qué hora se manda cada aviso (a horas razonables, no a medianoche)."""
    if regla == "2dias":
        return datetime.combine(vence.date() - timedelta(days=2), time(16, 0))
    if regla == "1dia":
        return datetime.combine(vence.date() - timedelta(days=1), time(19, 0))
    if regla == "hoy":
        return datetime.combine(vence.date(), time(7, 0)) if vence.hour >= 9 else None


def _marcar_reglas_pasadas(con, uid, vence, ahora):
    for regla in REGLAS:
        momento = momento_regla(vence, regla)
        if momento is not None and momento <= ahora:
            con.execute("INSERT OR IGNORE INTO moodle_avisos VALUES (?, ?, ?)", (uid, regla, vence.isoformat()))


def sincronizar(url, notificar, ahora=None):
    """Descarga el calendario y avisa de lo nuevo. notificar(...) devuelve True si el aviso salió."""
    ahora = ahora or datetime.now()
    eventos = leer_calendario(descargar(url))
    con = _conectar()
    conocidos = dict(con.execute("SELECT uid, vence FROM moodle_eventos").fetchall())

    def guardar(e):
        con.execute("INSERT OR REPLACE INTO moodle_eventos VALUES (?, ?, ?, ?)",
                    (e["uid"], e["titulo"], e["curso"], e["vence"].isoformat()))
        _marcar_reglas_pasadas(con, e["uid"], e["vence"], ahora)
        con.commit()

    if not conocidos and eventos:                         # primera vez: UN resumen, no un aviso por evento
        proximos = sorted((e for e in eventos if e["vence"] >= ahora), key=lambda e: e["vence"])
        lineas = [f"- {_fecha(e['vence'])}: {e['titulo']} ({e['curso']})" for e in proximos[:6]]
        detalle = f"Calendario de Moodle conectado: {len(proximos)} eventos próximos." + ("\n" + "\n".join(lineas) if lineas else "")
        if notificar("moodle", "Moodle conectado", detalle):
            for e in eventos:
                guardar(e)
        con.close()
        return

    for e in eventos:
        antes = conocidos.get(e["uid"])
        futuro = e["vence"] >= ahora
        if antes is None:
            if not futuro or notificar("moodle", "Nuevo en Moodle", f"{e['titulo']} ({e['curso']})\nPara el {_fecha(e['vence'])}"):
                guardar(e)
        elif antes != e["vence"].isoformat():
            if notificar("moodle", "Cambió una fecha en Moodle",
                         f"{e['titulo']} ({e['curso']})\nAntes: {_fecha(datetime.fromisoformat(antes))}\nAhora: {_fecha(e['vence'])}"):
                guardar(e)
    con.close()


# ---------- AVISOS ANTES DE CADA ENTREGA ----------

def avisar_entregas(notificar, ahora=None):
    ahora = ahora or datetime.now()
    con = _conectar()
    filas = con.execute("SELECT uid, titulo, curso, vence FROM moodle_eventos WHERE vence > ? ORDER BY vence",
                        (ahora.isoformat(),)).fetchall()
    for uid, titulo, curso, vence_iso in filas:
        vence = datetime.fromisoformat(vence_iso)
        pendientes = []
        for regla in REGLAS:
            momento = momento_regla(vence, regla)
            if momento is None or momento > ahora:
                continue
            ya = con.execute("SELECT 1 FROM moodle_avisos WHERE uid=? AND regla=? AND vence=?", (uid, regla, vence_iso)).fetchone()
            if not ya:
                pendientes.append(regla)
        if not pendientes:
            continue
        dias = (vence.date() - ahora.date()).days
        cuando = "HOY" if dias == 0 else "mañana" if dias == 1 else f"en {dias} días"
        if notificar("moodle", f"Entrega {cuando}", f"{titulo} ({curso})\nVence el {_fecha(vence)}"):
            for regla in pendientes:
                con.execute("INSERT OR IGNORE INTO moodle_avisos VALUES (?, ?, ?)", (uid, regla, vence_iso))
            con.commit()
    con.close()


# ---------- HERRAMIENTA PARA EL MODELO ----------

def proximas_entregas(dias=14):
    try:
        dias = int(dias)
    except (TypeError, ValueError):
        dias = 14
    ahora = datetime.now()
    con = _conectar()
    total = con.execute("SELECT COUNT(*) FROM moodle_eventos").fetchone()[0]
    filas = con.execute("SELECT titulo, curso, vence FROM moodle_eventos WHERE vence BETWEEN ? AND ? ORDER BY vence",
                        (ahora.isoformat(), (ahora + timedelta(days=dias)).isoformat())).fetchall()
    con.close()
    if not total:
        return "Todavía no hay datos del calendario de Moodle (no se ha sincronizado o no hay tareas publicadas)."
    if not filas:
        return f"No hay entregas en los próximos {dias} días."
    return "\n".join(f"- {_fecha(datetime.fromisoformat(v))}: {t} ({c})" for t, c, v in filas)