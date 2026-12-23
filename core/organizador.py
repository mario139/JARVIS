# ============================================================
# core/organizador.py  -  ordena una carpeta de tu PC en subcarpetas (por tipo o por fecha)
#
# Reglas de seguridad (están en el CÓDIGO, no en el prompt, porque el modelo local no es de fiar):
#   1. Primero se arma un PLAN y se muestra. No se mueve nada hasta que TÚ respondas "sí".
#      (La confirmación la detecta Evee.responder en core/evee.py; el modelo no puede confirmar solo.)
#   2. Nunca borra ni sobreescribe: si el nombre ya existe, agrega " (1)".
#   3. Solo carpetas dentro de tu usuario, nunca tu usuario completo, nunca la carpeta de Evee,
#      nunca AppData, .git, .venv, Windows, Program Files.
#   4. Solo archivos sueltos de ESE nivel (no entra en subcarpetas); salta ocultos, accesos
#      directos, archivos de sistema y archivos de los últimos 2 minutos (pueden estar descargándose).
#   5. Guarda un registro y se puede DESHACER.
# ============================================================
import json
import re
import shutil
import time
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

RAIZ_EVEE = Path(__file__).resolve().parent.parent
PENDIENTE = Path("data/organizar_pendiente.json")
REGISTRO = Path("data/organizar_log.json")
CADUCA_MINUTOS = 10
RECIENTE_SEG = 120
MAX_ARCHIVOS = 1000

PARTES_PROHIBIDAS = {"appdata", ".git", ".venv", "venv", "node_modules", "windows",
                     "program files", "program files (x86)", "programdata"}
EXT_SALTAR = {".lnk", ".ini", ".sys", ".dll", ".tmp", ".crdownload", ".part", ".partial"}
NOMBRES_SALTAR = {"desktop.ini", "thumbs.db"}

CATEGORIAS = {
    "Imágenes": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".heic", ".tiff", ".ico"},
    "PDFs": {".pdf"},
    "Documentos": {".doc", ".docx", ".txt", ".rtf", ".odt", ".md"},
    "Hojas de cálculo": {".xls", ".xlsx", ".csv", ".ods"},
    "Presentaciones": {".ppt", ".pptx", ".odp", ".key"},
    "Videos": {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".webm"},
    "Audio": {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".aac"},
    "Comprimidos": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Programas": {".exe", ".msi", ".apk", ".iso"},
    "Código": {".py", ".js", ".html", ".css", ".java", ".c", ".cpp", ".json", ".ipynb"},
}
POR_EXT = {ext: cat for cat, exts in CATEGORIAS.items() for ext in exts}

ALIAS = {                      # "descargas" -> las rutas donde suele estar en Windows (con o sin OneDrive)
    "descargas": ("Downloads", "Descargas"),
    "downloads": ("Downloads", "Descargas"),
    "escritorio": ("Desktop", "Escritorio", "OneDrive/Desktop", "OneDrive/Escritorio"),
    "desktop": ("Desktop", "Escritorio", "OneDrive/Desktop", "OneDrive/Escritorio"),
    "documentos": ("Documents", "Documentos", "OneDrive/Documents", "OneDrive/Documentos"),
    "documents": ("Documents", "Documentos", "OneDrive/Documents", "OneDrive/Documentos"),
}


def _plano(texto):
    return "".join(unicodedata.normalize("NFD", c)[0].lower() for c in texto).strip()


# ---------- validar la carpeta ----------

def _validar_carpeta(ruta):
    """(Path, None) si se puede organizar; (None, motivo) si no."""
    casa = Path.home().resolve()
    ruta = str(ruta).strip().strip('"')
    clave = _plano(ruta)
    if clave in ALIAS:
        for sub in ALIAS[clave]:
            if (casa / sub).is_dir():
                ruta = str(casa / sub)
                break
    carpeta = Path(ruta).expanduser().resolve()
    if not carpeta.is_dir():
        return None, f"No encontré la carpeta: {ruta}"
    try:
        carpeta.relative_to(casa)
    except ValueError:
        return None, "Solo organizo carpetas dentro de tu carpeta de usuario."
    if carpeta == casa:
        return None, "No organizo tu carpeta de usuario completa; elige una dentro (Descargas, Escritorio, Documentos...)."
    if carpeta == RAIZ_EVEE or RAIZ_EVEE in carpeta.parents:
        return None, "Esa carpeta es parte del propio programa de Evee; no la toco."
    if any(p.lower() in PARTES_PROHIBIDAS for p in carpeta.parts):
        return None, "Esa carpeta es del sistema o de programación (AppData, .git, .venv...); no la toco."
    return carpeta, None


# ---------- armar el plan ----------

def _categoria(archivo, criterio):
    if criterio == "fecha":
        return datetime.fromtimestamp(archivo.stat().st_mtime).strftime("%Y-%m")
    return POR_EXT.get(archivo.suffix.lower(), "Otros")


def _planear(carpeta, criterio):
    ahora = time.time()
    reservados = set()                 # destinos ya usados dentro de este plan
    movimientos = []
    for f in sorted(carpeta.iterdir()):
        if (not f.is_file() or f.is_symlink() or f.name.startswith(".") or f.name.lower() in NOMBRES_SALTAR
                or f.suffix.lower() in EXT_SALTAR or ahora - f.stat().st_mtime < RECIENTE_SEG):
            continue
        cat = _categoria(f, criterio)
        dir_cat = carpeta / cat
        if dir_cat.exists() and not dir_cat.is_dir():       # hay un ARCHIVO con el nombre de la categoría
            dir_cat = carpeta / f"{cat} (Evee)"
        destino = dir_cat / f.name
        n = 1
        while destino.exists() or destino in reservados:
            destino = dir_cat / f"{f.stem} ({n}){f.suffix}"
            n += 1
        reservados.add(destino)
        movimientos.append((str(f), str(destino)))
    return movimientos


def organizar_carpeta(ruta, criterio="tipo"):
    """Arma el plan y lo muestra. NO mueve nada."""
    criterio = "fecha" if _plano(str(criterio)) in ("fecha", "mes", "date") else "tipo"
    carpeta, error = _validar_carpeta(ruta)
    if error:
        return error
    movimientos = _planear(carpeta, criterio)
    if not movimientos:
        return f"No hay archivos sueltos para organizar en {carpeta}."
    if len(movimientos) > MAX_ARCHIVOS:
        return f"Hay {len(movimientos)} archivos sueltos; son demasiados para hacerlo de una vez (máximo {MAX_ARCHIVOS})."
    PENDIENTE.parent.mkdir(parents=True, exist_ok=True)
    PENDIENTE.write_text(json.dumps({"carpeta": str(carpeta), "criterio": criterio,
                                     "creado": datetime.now().isoformat(timespec="seconds"),
                                     "movimientos": movimientos}, ensure_ascii=False), encoding="utf-8")
    conteo = {}
    for _, d in movimientos:
        conteo[Path(d).parent.name] = conteo.get(Path(d).parent.name, 0) + 1
    resumen = "\n".join(f"- {cat}: {n}" for cat, n in sorted(conteo.items(), key=lambda x: -x[1]))
    ejemplos = "\n".join(f"  {Path(o).name}  ->  {Path(d).parent.name}/" for o, d in movimientos[:10])
    mas = f"\n  ...y {len(movimientos) - 10} más" if len(movimientos) > 10 else ""
    return (f"Plan para {carpeta} (por {criterio}): {len(movimientos)} archivos.\n{resumen}\n\nEjemplos:\n{ejemplos}{mas}\n\n"
            "Todavía NO moví nada. Responde \"sí\" para aplicarlo o \"cancelar\". No borro ni sobreescribo nada, "
            "y después se puede deshacer.")


# ---------- confirmar, cancelar, deshacer ----------

def _cargar_pendiente():
    try:
        datos = json.loads(PENDIENTE.read_text(encoding="utf-8"))
        creado = datetime.fromisoformat(datos["creado"])
    except (OSError, ValueError, KeyError):
        return None
    if datetime.now() - creado > timedelta(minutes=CADUCA_MINUTOS):
        PENDIENTE.unlink(missing_ok=True)
        return None
    return datos


def hay_pendiente():
    return _cargar_pendiente() is not None


def _normalizar_respuesta(texto):
    return " ".join(re.findall(r"\w+", _plano(texto)))


SI = {"si", "confirmo", "confirmar", "dale", "adelante", "ok", "okay", "hazlo", "aplicalo", "aplica", "procede",
      "si hazlo", "si dale", "si adelante", "si aplicalo", "si confirmo", "si por favor", "claro", "de acuerdo"}
NO = {"no", "cancela", "cancelar", "cancelalo", "mejor no", "no lo hagas", "no gracias", "olvidalo", "detente"}


def es_confirmacion(texto):
    return _normalizar_respuesta(texto) in SI


def es_cancelacion(texto):
    return _normalizar_respuesta(texto) in NO


def cancelar_pendiente():
    PENDIENTE.unlink(missing_ok=True)
    return "Cancelado. No moví nada."


def ejecutar_pendiente():
    datos = _cargar_pendiente()
    if datos is None:
        return "No hay ningún plan pendiente (o ya caducó). Pídeme organizar la carpeta otra vez."
    hechos, omitidos, creadas = [], 0, []
    for origen, destino in datos["movimientos"]:
        o, d = Path(origen), Path(destino)
        if not o.is_file() or d.exists():                  # cambió algo desde el plan: se salta, no se pisa nada
            omitidos += 1
            continue
        try:
            if not d.parent.exists():
                d.parent.mkdir(parents=True)
                creadas.append(str(d.parent))
            shutil.move(str(o), str(d))
            hechos.append((origen, destino))
        except OSError:                                    # archivo abierto en otro programa, sin permiso, etc.
            omitidos += 1
    PENDIENTE.unlink(missing_ok=True)
    if hechos:
        REGISTRO.write_text(json.dumps({"carpeta": datos["carpeta"], "fecha": datetime.now().isoformat(timespec="seconds"),
                                        "movimientos": hechos, "carpetas_creadas": creadas}, ensure_ascii=False),
                            encoding="utf-8")
    extra = f" {omitidos} se omitieron (en uso o ya habían cambiado)." if omitidos else ""
    return (f"Listo: moví {len(hechos)} archivos en {datos['carpeta']}.{extra} "
            "Si no te gusta cómo quedó, dime \"deshaz la organización\".") if hechos else \
        f"No pude mover ningún archivo.{extra}"


def deshacer_organizacion():
    try:
        datos = json.loads(REGISTRO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "No hay ninguna organización reciente que deshacer."
    devueltos, omitidos = 0, 0
    for origen, destino in reversed(datos["movimientos"]):
        o, d = Path(origen), Path(destino)
        if d.is_file() and not o.exists():
            try:
                shutil.move(str(d), str(o))
                devueltos += 1
                continue
            except OSError:
                pass
        omitidos += 1
    for carpeta in datos.get("carpetas_creadas", []):      # quita las subcarpetas que Evee creó, si quedaron vacías
        try:
            Path(carpeta).rmdir()
        except OSError:
            pass
    if omitidos == 0:
        REGISTRO.unlink(missing_ok=True)
    extra = f" {omitidos} no se pudieron devolver (los moviste o cambiaste después)." if omitidos else ""
    return f"Deshecho: devolví {devueltos} archivos a su lugar en {datos['carpeta']}.{extra}"