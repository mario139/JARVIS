import sqlite3
from datetime import datetime
from core.avisos import RUTA


def _conectar():
    return sqlite3.connect(RUTA, timeout=10)


def inicializar_estado():
    con = _conectar()
    con.execute("CREATE TABLE IF NOT EXISTS estado (clave TEXT PRIMARY KEY, valor TEXT)")
    con.commit()
    con.close()


def toca(clave, cada_minutos):
    """True si ya pasaron 'cada_minutos' desde la última vez que se marcó esta clave."""
    con = _conectar()
    fila = con.execute("SELECT valor FROM estado WHERE clave = ?", (clave,)).fetchone()
    con.close()
    if not fila:
        return True
    return (datetime.now() - datetime.fromisoformat(fila[0])).total_seconds() >= cada_minutos * 60


def marcar_corrida(clave):
    con = _conectar()
    con.execute("INSERT OR REPLACE INTO estado (clave, valor) VALUES (?, ?)",
                (clave, datetime.now().isoformat(timespec="seconds")))
    con.commit()
    con.close()