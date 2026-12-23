# ============================================================
# gui/paneles.py  -  los dos paneles que flotan sobre la ventana de JARVIS
#
#   PanelIzquierdo : AVISOS (tarjetas discretas), PRÓXIMO (entregas y recordatorios) y POR HACER (to-do)
#   PanelArchivos  : barra lateral derecha, desplegable, con los archivos del proyecto abierto
#
# Son widgets "tontos": reciben datos con actualizar()/mostrar() y avisan con señales lo que hizo el usuario.
# Quien habla con Evee y con la base de datos es VentanaJarvis (gui/ventana.py).
# ============================================================
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget, QFrame, QLabel, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit, QMenu, QFileDialog, QScrollArea,
)

FUENTES = ["Segoe UI Light", "Segoe UI", "Inter", "Helvetica Neue", "Arial"]

# Colores apagados a propósito: que acompañen y no llamen la atención
C_TITULO = "#b4cbe9"
C_TEXTO = "#8ea9cf"
C_TENUE = "#587aa6"
C_SECCION = "#47698f"
C_URGENTE = "#cfe3ff"
C_VENCIDA = "#c79a68"
C_ACENTO = "#2f8cff"

QSS_SCROLL = """
    QScrollArea { background: transparent; border: none; }
    QScrollArea > QWidget > QWidget { background: transparent; }
    QScrollBar:vertical { background: transparent; width: 6px; margin: 0; }
    QScrollBar::handle:vertical { background: #17487f; border-radius: 3px; min-height: 24px; }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
"""


def _fuente(puntos, espaciado=0, negrita=False):
    f = QFont()
    f.setFamilies(FUENTES)
    f.setPointSize(puntos)
    f.setWeight(QFont.Weight.Normal if negrita else QFont.Weight.Light)
    f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, espaciado)
    return f


def _etiqueta(texto, puntos, color, espaciado=0, ajustar=False):
    lbl = QLabel(texto)
    lbl.setFont(_fuente(puntos, espaciado))
    lbl.setStyleSheet(f"color: {color}; background: transparent;")
    lbl.setWordWrap(ajustar)
    lbl.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
    return lbl


def _recortar(texto, largo):
    texto = " ".join(str(texto).split())
    return texto if len(texto) <= largo else texto[: largo - 1].rstrip() + "…"


def _vaciar(layout):
    while layout.count():
        widget = layout.takeAt(0).widget()
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()

def _boton_hecho(clave, señal):
    b = QPushButton("✓")
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setFixedSize(18, 18)
    b.setToolTip("Marcar como hecho")
    b.setStyleSheet("QPushButton { color: #3d5f8f; background: transparent; border: none; font-size: 12px; }"
                    "QPushButton:hover { color: #7fd1a0; }")
    b.clicked.connect(lambda _=False: señal.emit(clave))
    return b


class EtiquetaClic(QLabel):
    """Etiqueta que se puede pulsar (la usa la línea 'PROYECTO: ...' de abajo)."""
    clic = Signal()

    def __init__(self, texto=""):
        super().__init__(texto)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, evento):
        if evento.button() == Qt.MouseButton.LeftButton:
            self.clic.emit()


# ============================================================
# COLUMNA IZQUIERDA
# ============================================================

class PanelIzquierdo(QWidget):
    descartar = Signal(int)      # id de un aviso
    completar = Signal(int)      # id de una tarea
    borrar = Signal(int)         # id de una tarea
    nueva = Signal(str)          # texto de una tarea nueva
    hecho = Signal(str)          # 'entrega:<uid>' o 'recordatorio:<id>' marcado como hecho

    def __init__(self, padre=None):
        super().__init__(padre)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._ultimo = None

        contenido = QWidget()
        cuerpo = QVBoxLayout(contenido)
        cuerpo.setContentsMargins(0, 0, 8, 0)
        cuerpo.setSpacing(16)
        self.zona_avisos = self._zona(cuerpo)
        self.zona_proximo = self._zona(cuerpo)

        # POR HACER: la lista cambia, pero la caja de "nueva tarea" se queda (así no pierde el foco al refrescar)
        bloque = QVBoxLayout()
        bloque.setSpacing(6)
        self.zona_tareas = self._zona(bloque)
        self.entrada = QLineEdit()
        self.entrada.setFont(_fuente(9))
        self.entrada.setPlaceholderText("+  nueva tarea")
        self.entrada.setMaxLength(200)
        self.entrada.setStyleSheet(f"""
            QLineEdit {{ background: transparent; border: none; border-bottom: 1px solid #14355f;
                         color: {C_TITULO}; padding: 3px 2px; selection-background-color: #1b5fae; }}
            QLineEdit:focus {{ border-bottom: 1px solid #2f6cb8; }}
        """)
        self.entrada.returnPressed.connect(self._enviar_nueva)
        bloque.addWidget(self.entrada)
        cuerpo.addLayout(bloque)
        cuerpo.addStretch(1)

        desplazable = QScrollArea()
        desplazable.setWidgetResizable(True)
        desplazable.setFrameShape(QFrame.Shape.NoFrame)
        desplazable.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        desplazable.setStyleSheet(QSS_SCROLL)
        desplazable.setWidget(contenido)
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(desplazable)

    @staticmethod
    def _zona(layout_padre):
        zona = QWidget()
        lay = QVBoxLayout(zona)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        layout_padre.addWidget(zona)
        return zona

    def _enviar_nueva(self):
        texto = self.entrada.text().strip()
        if texto:
            self.entrada.clear()
            self.nueva.emit(texto)

    # ----- dibujar
    def actualizar(self, datos):
        if datos == self._ultimo:          # nada cambió: no se reconstruye (evita parpadeos)
            return
        self._ultimo = datos
        self._llenar_avisos(datos.get("avisos", []))
        self._llenar_proximo(datos.get("proximos", []))
        self._llenar_tareas(datos.get("tareas", []))

    def _seccion(self, zona, titulo):
        lay = zona.layout()
        _vaciar(lay)
        zona.setVisible(True)
        lay.addWidget(_etiqueta(titulo, 8, C_SECCION, 3))
        return lay

    def _llenar_avisos(self, avisos):
        zona = self.zona_avisos
        if not avisos:
            _vaciar(zona.layout())
            zona.setVisible(False)
            return
        lay = self._seccion(zona, "AVISOS")
        for a in avisos:
            tarjeta = QFrame()
            tarjeta.setObjectName("tarjeta")
            tarjeta.setStyleSheet("QFrame#tarjeta { background: rgba(10,30,62,70); border: 1px solid rgba(40,110,200,55);"
                                  " border-radius: 8px; }")
            v = QVBoxLayout(tarjeta)
            v.setContentsMargins(10, 6, 6, 8)
            v.setSpacing(2)
            cab = QHBoxLayout()
            cab.setSpacing(0)
            cab.addWidget(_etiqueta(str(a["origen"]).upper(), 7, C_TENUE, 2))
            cab.addStretch(1)
            if a.get("uid"):
                cab.addWidget(_boton_hecho(f"entrega:{a['uid']}", self.hecho))
            x = QPushButton("×")
            x.setCursor(Qt.CursorShape.PointingHandCursor)
            x.setFixedSize(18, 18)
            x.setToolTip("Descartar")
            x.setStyleSheet("QPushButton { color: #3d5f8f; background: transparent; border: none; font-size: 13px; }"
                            "QPushButton:hover { color: #9fc4f5; }")
            x.clicked.connect(lambda _=False, id_=a["id"]: self.descartar.emit(id_))
            cab.addWidget(x)
            v.addLayout(cab)
            v.addWidget(_etiqueta(_recortar(a["titulo"], 60), 9, C_TITULO, 0, True))
            if a.get("detalle"):
                v.addWidget(_etiqueta(_recortar(a["detalle"], 110), 8, C_TENUE, 0, True))
            lay.addWidget(tarjeta)

    def _llenar_proximo(self, proximos):
        zona = self.zona_proximo
        if not proximos:
            _vaciar(zona.layout())
            zona.setVisible(False)
            return
        lay = self._seccion(zona, "PRÓXIMO")
        for e in proximos:
            fila = QWidget()
            h = QHBoxLayout(fila)
            h.setContentsMargins(2, 0, 0, 0)
            h.setSpacing(4)
            v = QVBoxLayout()
            v.setSpacing(0)
            color = C_URGENTE if e.get("urgente") else C_TEXTO
            v.addWidget(_etiqueta(_recortar(e["titulo"], 60), 9, color, 0, True))
            sub = e["cuando_texto"] + (f"  ·  {_recortar(e['detalle'], 34)}" if e.get("detalle") else
                                       ("  ·  recordatorio" if e["tipo"] == "recordatorio" else ""))
            v.addWidget(_etiqueta(sub, 8, C_TENUE))
            h.addLayout(v, 1)
            if e.get("ref"):
                h.addWidget(_boton_hecho(f"{e['tipo']}:{e['ref']}", self.hecho), 0, Qt.AlignmentFlag.AlignTop)
            lay.addWidget(fila)

    def _llenar_tareas(self, tareas):
        lay = self._seccion(self.zona_tareas, "POR HACER")
        if not tareas:
            lay.addWidget(_etiqueta("Nada pendiente", 9, C_TENUE))
        for t in tareas:
            fila = QWidget()
            h = QHBoxLayout(fila)
            h.setContentsMargins(2, 1, 0, 1)
            h.setSpacing(8)
            circulo = QPushButton()
            circulo.setFixedSize(14, 14)
            circulo.setCursor(Qt.CursorShape.PointingHandCursor)
            circulo.setToolTip("Marcar como hecha")
            circulo.setStyleSheet("QPushButton { border: 1px solid #2a5f9e; border-radius: 7px; background: transparent; }"
                                  "QPushButton:hover { background: #1b5fae; }")
            h.addWidget(circulo, 0, Qt.AlignmentFlag.AlignTop)
            texto = _etiqueta(_recortar(t["texto"], 80), 9, C_VENCIDA if t.get("vencida") else C_TEXTO, 0, True)
            h.addWidget(texto, 1)
            if t.get("cuando"):
                h.addWidget(_etiqueta(t["cuando"], 8, C_VENCIDA if t.get("vencida") else C_TENUE), 0, Qt.AlignmentFlag.AlignTop)
            circulo.clicked.connect(lambda _=False, id_=t["id"], lbl=texto, b=circulo: self._marcar(id_, lbl, b))
            fila.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            fila.customContextMenuRequested.connect(lambda pos, id_=t["id"], f=fila: self._menu_tarea(id_, f, pos))
            lay.addWidget(fila)

    def _marcar(self, id_, etiqueta, boton):
        """Tacha la tarea un instante (se siente hecha) y luego avisa."""
        f = etiqueta.font()
        f.setStrikeOut(True)
        etiqueta.setFont(f)
        boton.setEnabled(False)
        boton.setStyleSheet("QPushButton { border: 1px solid #1b5fae; border-radius: 7px; background: #1b5fae; }")
        QTimer.singleShot(280, lambda: self.completar.emit(id_))

    def _menu_tarea(self, id_, fila, pos):
        menu = QMenu(self)
        menu.setStyleSheet("QMenu { background:#0b1a33; color:#cfe3ff; border:1px solid #1f4f99; padding:4px; }"
                           "QMenu::item { padding:5px 18px; } QMenu::item:selected { background:#12305c; }")
        accion = menu.addAction("Eliminar tarea")
        if menu.exec(fila.mapToGlobal(pos)) == accion:
            self.borrar.emit(id_)


# ============================================================
# BARRA LATERAL DERECHA: archivos del proyecto
# ============================================================

class FilaArchivo(QFrame):
    clic = Signal(str)

    def __init__(self, archivo):
        super().__init__()
        self.ruta = archivo["ruta"]
        self.setObjectName("fila")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(f"Abrir {archivo['nombre']}")
        self.setStyleSheet("QFrame#fila { background: transparent; border-radius: 6px; }"
                           "QFrame#fila:hover { background: rgba(30,100,190,60); }")
        h = QHBoxLayout(self)
        h.setContentsMargins(8, 6, 8, 6)
        h.setSpacing(10)
        tipo = QLabel(archivo["ext"][:4])
        tipo.setFixedWidth(38)
        tipo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tipo.setFont(_fuente(7, 1, True))
        tipo.setStyleSheet(f"color: {C_ACENTO}; border: 1px solid #1d4f8f; border-radius: 4px; padding: 2px 0;"
                           " background: transparent;")
        h.addWidget(tipo, 0, Qt.AlignmentFlag.AlignVCenter)
        v = QVBoxLayout()
        v.setSpacing(0)
        v.addWidget(_etiqueta(_recortar(archivo["nombre"], 34), 9, C_TITULO))
        v.addWidget(_etiqueta(archivo["tam"], 8, C_TENUE))
        h.addLayout(v, 1)

    def mousePressEvent(self, evento):
        if evento.button() == Qt.MouseButton.LeftButton:
            self.clic.emit(self.ruta)


class PanelArchivos(QFrame):
    abrir = Signal(str)          # ruta de un archivo
    agregar = Signal(list)       # rutas (arrastradas o elegidas)
    carpeta = Signal()           # "Abrir carpeta"
    cerrar = Signal()

    QSS = "QFrame#drawer {{ background: rgba(4,12,26,238); border: 1px solid {borde}; border-radius: 12px; }}"

    def __init__(self, padre=None):
        super().__init__(padre)
        self.setObjectName("drawer")
        self.setAcceptDrops(True)
        self._normal()
        v = QVBoxLayout(self)
        v.setContentsMargins(14, 12, 12, 12)
        v.setSpacing(8)

        cab = QHBoxLayout()
        titulos = QVBoxLayout()
        titulos.setSpacing(1)
        titulos.addWidget(_etiqueta("ARCHIVOS", 8, C_SECCION, 3))
        self.lbl_proyecto = _etiqueta("", 11, C_TITULO)
        titulos.addWidget(self.lbl_proyecto)
        cab.addLayout(titulos, 1)
        x = QPushButton("›")
        x.setCursor(Qt.CursorShape.PointingHandCursor)
        x.setFixedSize(26, 26)
        x.setToolTip("Cerrar")
        x.setStyleSheet("QPushButton { color: #5f86b8; background: transparent; border: none; font-size: 20px; }"
                        "QPushButton:hover { color: #cfe3ff; }")
        x.clicked.connect(self.cerrar.emit)
        cab.addWidget(x, 0, Qt.AlignmentFlag.AlignTop)
        v.addLayout(cab)

        self.lista = QWidget()
        self.lay_lista = QVBoxLayout(self.lista)
        self.lay_lista.setContentsMargins(0, 0, 0, 0)
        self.lay_lista.setSpacing(2)
        self.lay_lista.addStretch(1)
        desplazable = QScrollArea()
        desplazable.setWidgetResizable(True)
        desplazable.setFrameShape(QFrame.Shape.NoFrame)
        desplazable.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        desplazable.setStyleSheet(QSS_SCROLL)
        desplazable.setWidget(self.lista)
        v.addWidget(desplazable, 1)

        self.lbl_mensaje = _etiqueta("", 8, C_TENUE, 0, True)
        v.addWidget(self.lbl_mensaje)

        pie = QHBoxLayout()
        pie.setSpacing(8)
        for texto, accion in (("+  Agregar", self._elegir_archivos), ("Abrir carpeta", self.carpeta.emit)):
            b = QPushButton(texto)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setFont(_fuente(9))
            b.setStyleSheet("QPushButton { color: #8fb8f0; background: rgba(20,70,140,50); border: 1px solid #1d4f8f;"
                            " border-radius: 6px; padding: 6px 10px; }"
                            "QPushButton:hover { background: rgba(30,100,190,110); color: #e6f0ff; }")
            b.clicked.connect(lambda _=False, a=accion: a())
            pie.addWidget(b, 1)
        v.addLayout(pie)

    def _normal(self):
        self.setStyleSheet(self.QSS.format(borde="#143a6e"))

    # ----- contenido
    def mostrar(self, nombre, archivos):
        _vaciar(self.lay_lista)
        if nombre is None:
            self.lbl_proyecto.setText("Sin proyecto")
            self.lay_lista.addWidget(_etiqueta("Abre un proyecto con el botón de la carpeta (abajo a la derecha) "
                                               "para ver aquí sus archivos.", 9, C_TENUE, 0, True))
        else:
            n = len(archivos)
            self.lbl_proyecto.setText(f"{_recortar(nombre, 26)}  ·  {n}")
            if not archivos:
                self.lay_lista.addWidget(_etiqueta("Todavía no tiene archivos. Arrastra uno aquí o pulsa Agregar.",
                                                   9, C_TENUE, 0, True))
            for a in archivos:
                fila = FilaArchivo(a)
                fila.clic.connect(self.abrir.emit)
                self.lay_lista.addWidget(fila)
        self.lay_lista.addStretch(1)

    def mostrar_mensaje(self, texto):
        self.lbl_mensaje.setText(texto)
        if texto:
            QTimer.singleShot(6000, lambda: self.lbl_mensaje.text() == texto and self.lbl_mensaje.setText(""))

    # ----- agregar: botón o arrastrar
    def _elegir_archivos(self):
        rutas, _ = QFileDialog.getOpenFileNames(self, "Agregar archivos al proyecto")
        if rutas:
            self.agregar.emit(rutas)

    def dragEnterEvent(self, evento):
        if evento.mimeData().hasUrls():
            evento.acceptProposedAction()
            self.setStyleSheet(self.QSS.format(borde="#2f8cff"))

    def dragLeaveEvent(self, evento):
        self._normal()

    def dropEvent(self, evento):
        self._normal()
        rutas = [u.toLocalFile() for u in evento.mimeData().urls() if u.isLocalFile()]
        if rutas:
            evento.acceptProposedAction()
            self.agregar.emit(rutas)