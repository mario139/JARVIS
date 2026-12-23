# ============================================================
# gui/ventana.py  -  Interfaz gráfica de JARVIS (Evee)
# Ejecutar desde la RAÍZ del proyecto:  python -m gui.ventana
# Librería nueva:  python -m pip install PySide6
# ============================================================

import sys
import math
import time
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, QPoint, QPointF, QRectF, QThread, Signal, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QFontMetricsF, QLinearGradient,
    QRadialGradient, QPainterPath, QPolygonF, QShortcut, QKeySequence,
)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QFrame, QTextBrowser, QGraphicsDropShadowEffect, QMenu,
)
from gui.paneles import PanelIzquierdo, PanelArchivos, EtiquetaClic

# ---------- TEXTOS Y COLORES (cámbialos aquí) ----------
MARCA = "Mendez Industries"                 # texto de arriba a la izquierda
USUARIO = "Mario"                          # nombre en el saludo
FUENTES = ["Segoe UI Light", "Segoe UI", "Inter", "Helvetica Neue", "Arial"]   # usa la primera que exista

FONDO = QColor(3, 7, 14)                   # casi negro azulado
ACENTO = QColor(47, 140, 255)              # azul principal
ACENTO_CLARO = QColor(120, 190, 255)       # azul claro (hover, título)
CIAN = QColor(94, 200, 255)                # hora
TEXTO = "#e6f0ff"                          # texto principal
TEXTO_TENUE = "#6f93c4"                    # texto secundario

DIAS = ["LUN", "MAR", "MIE", "JUE", "VIE", "SAB", "DOM"]
MESES = ["ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC"]


# ---------- AYUDAS ----------

def fuente(puntos, espaciado=0, ligera=True):
    """Crea una fuente fina con espaciado entre letras (el look 'J A R V I S')."""
    f = QFont()
    f.setFamilies(FUENTES)
    f.setPointSize(puntos)
    f.setWeight(QFont.Weight.Light if ligera else QFont.Weight.Normal)
    f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, espaciado)
    return f


def etiqueta(texto, puntos, color, espaciado=0, alinear=Qt.AlignmentFlag.AlignLeft):
    lbl = QLabel(texto)
    lbl.setFont(fuente(puntos, espaciado))
    lbl.setStyleSheet(f"color: {color}; background: transparent;")
    lbl.setAlignment(alinear)
    return lbl


def dibujar_logo(p, x, y, alto):
    """Las tres barras inclinadas '///' del logo."""
    p.setPen(Qt.PenStyle.NoPen)
    ancho_barra, salto, inclin = alto * 0.28, alto * 0.7, alto * 0.45
    for i, alfa in enumerate((255, 170, 90)):
        x0 = x + i * salto
        poligono = QPolygonF([
            QPointF(x0 + inclin, y), QPointF(x0 + inclin + ancho_barra, y),
            QPointF(x0 + ancho_barra, y + alto), QPointF(x0, y + alto),
        ])
        p.setBrush(QColor(40, 140, 255, alfa))
        p.drawPolygon(poligono)


def respuesta_de_prueba(texto):
    """Respuesta falsa para probar la interfaz sin Evee. Tarda 2 segundos a propósito."""
    time.sleep(2)
    return f"Recibí: **{texto}**\n\n- Esto es una respuesta de prueba\n- Aquí irá la respuesta real de Evee"


# ---------- WIDGETS PROPIOS ----------

class Fondo(QWidget):
    """Fondo oscuro con brillo central, cuadrícula de puntos y decoración inferior."""

    def paintEvent(self, evento):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), FONDO)

        brillo = QRadialGradient(w / 2, h * 0.45, max(w, h) * 0.55)       # resplandor azul al centro
        brillo.setColorAt(0, QColor(20, 80, 160, 50))
        brillo.setColorAt(1, QColor(0, 0, 0, 0))
        p.fillRect(self.rect(), QBrush(brillo))

        p.setPen(Qt.PenStyle.NoPen)                                      # cuadrícula de puntos
        p.setBrush(QColor(40, 110, 200, 75))
        for x in range(30, w, 60):
            for y in range(30, h, 60):
                p.drawEllipse(QPointF(x, y), 1.4, 1.4)

        dibujar_logo(p, 40, h - 56, 18)                                  # decoración abajo a la izquierda
        trazo = QPainterPath()
        trazo.moveTo(100, h - 46)
        trazo.lineTo(255, h - 46)
        trazo.lineTo(283, h - 22)
        trazo.lineTo(560, h - 22)
        p.setPen(QPen(QColor(30, 100, 190, 160), 1.2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(trazo)


class Logo(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(50, 24)

    def paintEvent(self, evento):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        dibujar_logo(p, 0, 1, 22)


class Titulo(QWidget):
    """'J A R V I S' centrado; con líneas a los lados cuando está trabajando."""

    def __init__(self, texto="JARVIS"):
        super().__init__()
        self.texto = texto
        self.con_lineas = False
        self.fuente = fuente(15, 12)
        self.setFixedHeight(44)

    def paintEvent(self, evento):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setFont(self.fuente)
        p.setPen(ACENTO_CLARO)
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.texto)
        if self.con_lineas:
            ancho = QFontMetricsF(self.fuente).horizontalAdvance(self.texto)
            cx, cy = self.width() / 2, self.height() / 2
            for lado in (-1, 1):
                x1 = cx + lado * (ancho / 2 + 28)
                x2 = x1 + lado * 220
                g = QLinearGradient(x1, cy, x2, cy)
                g.setColorAt(0, QColor(60, 160, 255, 210))
                g.setColorAt(1, QColor(60, 160, 255, 0))
                p.setPen(QPen(QBrush(g), 1.2))
                p.drawLine(QPointF(x1, cy), QPointF(x2, cy))


class LineaProceso(QWidget):
    """La línea brillante de 'PROCESANDO...'. Solo se anima mientras está activa."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(40)
        self.activa = False
        self.t = 0.0
        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self._tic)

    def activar(self, valor):
        self.activa = valor
        if valor:
            self.reloj.start(16)          # ~60 cuadros por segundo
        else:
            self.reloj.stop()
        self.update()

    def _tic(self):
        self.t += 0.016
        self.update()

    def paintEvent(self, evento):
        if not self.activa:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, cy = self.width(), self.height() / 2
        g = QLinearGradient(0, cy, w, cy)                                 # línea base que se desvanece en los extremos
        g.setColorAt(0, QColor(40, 130, 255, 0))
        g.setColorAt(0.5, QColor(60, 160, 255, 220))
        g.setColorAt(1, QColor(40, 130, 255, 0))
        p.setPen(QPen(QBrush(g), 1.4))
        p.drawLine(QPointF(0, cy), QPointF(w, cy))

        pulso = w / 2 + math.sin(self.t * 1.8) * w * 0.28                 # destello que va y viene
        p.save()
        p.translate(pulso, cy)
        p.scale(7, 1)
        halo = QRadialGradient(0, 0, 40)
        halo.setColorAt(0, QColor(120, 200, 255, 230))
        halo.setColorAt(0.3, QColor(50, 150, 255, 110))
        halo.setColorAt(1, QColor(30, 100, 220, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(halo))
        p.drawEllipse(QPointF(0, 0), 40, 14)
        p.restore()

        p.setPen(Qt.PenStyle.NoPen)                                       # puntos sobre la línea
        for i in range(-4, 5):
            x = w / 2 + i * (w * 0.09)
            cerca = max(0.0, 1 - abs(x - pulso) / (w * 0.25))
            p.setBrush(QColor(110, 190, 255, int(60 + 195 * cerca)))
            p.drawEllipse(QPointF(x, cy), 2.2, 2.2)


class BotonIcono(QPushButton):
    """Botón con icono dibujado a mano (mic, enviar, carpeta, ajustes, power)."""

    def __init__(self, tipo, tam=40, circulo=False):
        super().__init__()
        self.tipo, self.circulo, self._hover = tipo, circulo, False
        self.setFixedSize(tam, tam)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFlat(True)

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, evento):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        if self.circulo:
            p.setPen(QPen(QColor(27, 95, 174), 1.3))
            p.setBrush(QColor(10, 40, 80, 150))
            p.drawEllipse(QRectF(1, 1, w - 2, h - 2))
        p.translate(w / 2, h / 2)
        escala = min(w, h) / 40               # los iconos están dibujados para 40 px
        p.scale(escala, escala)
        lapiz = QPen(ACENTO_CLARO if self._hover else ACENTO, 1.7)
        lapiz.setCapStyle(Qt.PenCapStyle.RoundCap)
        lapiz.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(lapiz)
        p.setBrush(Qt.BrushStyle.NoBrush)
        getattr(self, "_icono_" + self.tipo)(p)

    def _icono_mic(self, p):
        p.drawRoundedRect(QRectF(-4, -10, 8, 14), 4, 4)
        p.drawArc(QRectF(-8, -6, 16, 14), 180 * 16, 180 * 16)
        p.drawLine(QPointF(0, 8), QPointF(0, 11))
        p.drawLine(QPointF(-4, 11), QPointF(4, 11))

    def _icono_enviar(self, p):
        p.drawPolygon(QPolygonF([QPointF(-9, -8), QPointF(10, 0), QPointF(-9, 8), QPointF(-5, 0)]))

    def _icono_carpeta(self, p):
        c = QPainterPath()
        c.moveTo(-10, -6); c.lineTo(-4, -6); c.lineTo(-1, -3)
        c.lineTo(10, -3); c.lineTo(10, 8); c.lineTo(-10, 8); c.closeSubpath()
        p.drawPath(c)

    def _icono_ajustes(self, p):
        p.drawEllipse(QPointF(0, 0), 6, 6)
        p.drawEllipse(QPointF(0, 0), 2.6, 2.6)
        for k in range(8):
            a = k * math.pi / 4
            p.drawLine(QPointF(math.cos(a) * 7.5, math.sin(a) * 7.5),
                       QPointF(math.cos(a) * 10, math.sin(a) * 10))

    def _icono_power(self, p):
        p.drawArc(QRectF(-8, -8, 16, 16), 120 * 16, 300 * 16)
        p.drawLine(QPointF(0, -10), QPointF(0, -1))


def linea_vertical(alto):
    f = QFrame()
    f.setFixedSize(1, alto)
    f.setStyleSheet("background: #2a7fe0;")
    return f

# ---------- TRABAJO EN SEGUNDO PLANO ----------

class Trabajador(QThread):
    """Ejecuta una función larga en OTRO hilo y avisa con una señal cuando termina."""
    listo = Signal(object)      # se emite con el resultado
    fallo = Signal(str)         # se emite con el mensaje de error

    def __init__(self, funcion, *args):
        super().__init__()
        self.funcion, self.args = funcion, args

    def run(self):              # esto corre en el hilo nuevo; aquí NO se toca ningún widget
        try:
            self.listo.emit(self.funcion(*self.args))
        except Exception as error:
            self.fallo.emit(str(error))
# ---------- VENTANA PRINCIPAL ----------

class VentanaJarvis(QMainWindow):
    def __init__(self, responder_fn=None, iniciar_fn=None, cerrar_fn=None,
                 proyectos_fn=None, elegir_proyecto_fn=None, servicios=None):
        super().__init__()
        self.setWindowTitle("JARVIS")
        self.responder_fn = responder_fn or respuesta_de_prueba    # función(texto) -> texto
        self.iniciar_fn = iniciar_fn          # función() -> saludo   (repaso inicial)
        self.cerrar_fn = cerrar_fn            # función() -> resumen  (guarda la sesión)
        self.proyectos_fn = proyectos_fn      # función() -> (lista de nombres, nombre abierto o None)
        self.servicios = servicios
        self.elegir_proyecto_fn = elegir_proyecto_fn    # función(nombre o None) -> nombre abierto o None
        self.servicios = servicios            # diccionario de servicios disponibles
        self.hilo = None                      # el hilo de trabajo actual
        self._cerrando = False
        self._puede_cerrar = False

        central = Fondo()
        self.setCentralWidget(central)
        raiz = QVBoxLayout(central)
        raiz.setContentsMargins(40, 28, 40, 22)
        raiz.setSpacing(0)

        # --- cabecera: logo, marca, línea / fecha y hora
        cab = QHBoxLayout()
        cab.addWidget(Logo(), 0, Qt.AlignmentFlag.AlignVCenter)
        cab.addSpacing(14)
        cab.addWidget(etiqueta(MARCA, 10, "#8fb8f0", 4), 0, Qt.AlignmentFlag.AlignVCenter)
        cab.addSpacing(14)
        fina = QFrame()
        fina.setFixedSize(330, 1)
        fina.setStyleSheet("background: qlineargradient(x1:0,y1:0,x2:1,y2:0,"
                           "stop:0 rgba(40,110,200,150), stop:1 rgba(40,110,200,0));")
        cab.addWidget(fina, 0, Qt.AlignmentFlag.AlignVCenter)
        cab.addStretch(1)
        reloj = QVBoxLayout()
        reloj.setSpacing(0)
        self.lbl_fecha = etiqueta("", 9, "#8fb8f0", 2, Qt.AlignmentFlag.AlignRight)
        self.lbl_hora = etiqueta("", 30, CIAN.name(), 1, Qt.AlignmentFlag.AlignRight)
        reloj.addWidget(self.lbl_fecha)
        reloj.addWidget(self.lbl_hora)
        cab.addLayout(reloj)
        cab.addSpacing(12)
        cab.addWidget(linea_vertical(72))
        raiz.addLayout(cab)
        raiz.addSpacing(8)

        # --- título, línea animada y estado
        self.titulo = Titulo("JARVIS")
        raiz.addWidget(self.titulo)
        self.linea = LineaProceso()
        raiz.addWidget(self.linea)
        self.lbl_estado = etiqueta("", 10, "#5aa8ff", 6, Qt.AlignmentFlag.AlignCenter)
        self.lbl_estado.setFixedHeight(26)
        raiz.addWidget(self.lbl_estado)
        raiz.addSpacing(14)

        # --- zona de respuesta (pregunta pequeña arriba, respuesta debajo)
        self.col = QWidget()
        cl = QVBoxLayout(self.col)
        cl.setContentsMargins(0, 0, 0, 0)
        self.lbl_pregunta = etiqueta("", 11, TEXTO_TENUE)
        self.lbl_pregunta.setWordWrap(True)
        cl.addWidget(self.lbl_pregunta)
        cl.addSpacing(8)
        self.respuesta = QTextBrowser()
        self.respuesta.setOpenExternalLinks(True)
        self.respuesta.setFrameShape(QFrame.Shape.NoFrame)
        self.respuesta.viewport().setAutoFillBackground(False)
        self.respuesta.setFont(fuente(13, 0, ligera=False))
        self.respuesta.setStyleSheet(f"""
            QTextBrowser {{ background: transparent; border: none; color: {TEXTO}; }}
            QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
            QScrollBar::handle:vertical {{ background: #17487f; border-radius: 4px; min-height: 30px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
        """)
        cl.addWidget(self.respuesta, 1)
        fila = QHBoxLayout()
        fila.addStretch(1)
        fila.addWidget(self.col)
        fila.addStretch(1)
        raiz.addLayout(fila, 1)
        raiz.addSpacing(14)

        # --- barra de entrada
        self.barra = QFrame()
        self.barra.setObjectName("barra")
        self.barra.setFixedHeight(58)
        self.barra.setStyleSheet("""
            QFrame#barra { background: rgba(8,28,58,140); border: 1px solid #1b5fae; border-radius: 29px; }
            QLineEdit { background: transparent; border: none; color: #e6f0ff; padding-left: 6px;
                        selection-background-color: #1b5fae; }
        """)
        brillo = QGraphicsDropShadowEffect(self)
        brillo.setBlurRadius(28)
        brillo.setOffset(0, 0)
        brillo.setColor(QColor(30, 120, 255, 120))
        self.barra.setGraphicsEffect(brillo)
        bl = QHBoxLayout(self.barra)
        bl.setContentsMargins(7, 7, 12, 7)
        self.btn_mic = BotonIcono("mic", 44, circulo=True)
        self.btn_mic.setToolTip("Voz: pendiente")
        bl.addWidget(self.btn_mic)
        self.entrada = QLineEdit()
        self.entrada.setFont(fuente(12, 0, ligera=False))
        self.entrada.setPlaceholderText("Pregúntame lo que quieras…")
        self.entrada.returnPressed.connect(self.enviar)
        bl.addWidget(self.entrada, 1)
        self.btn_enviar = BotonIcono("enviar", 38)
        self.btn_enviar.clicked.connect(self.enviar)
        bl.addWidget(self.btn_enviar)
        fila_barra = QHBoxLayout()
        fila_barra.addStretch(1)
        fila_barra.addWidget(self.barra)
        fila_barra.addStretch(1)
        raiz.addLayout(fila_barra)
        raiz.addSpacing(10)

        # --- pie: iconos abajo a la derecha
        pie = QHBoxLayout()
        self.lbl_proyecto = EtiquetaClic("")                 # al pulsarla se abre/cierra la barra de archivos
        self.lbl_proyecto.setFont(fuente(9, 2))
        self.lbl_proyecto.setStyleSheet("color: #8fb8f0; background: transparent;")
        self.lbl_proyecto.setToolTip("Mostrar u ocultar los archivos del proyecto (Ctrl+B)")
        self.lbl_proyecto.clic.connect(self.alternar_archivos)
        pie.addSpacing(70)                    # deja libre el adorno de la esquina
        pie.addWidget(self.lbl_proyecto, 0, Qt.AlignmentFlag.AlignVCenter)
        pie.addStretch(1)
        for i, (tipo, ayuda) in enumerate((("carpeta", "Proyectos"),
                                           ("ajustes", "Ajustes (pendiente)"),
                                           ("power", "Cerrar"))):
            if i:
                pie.addSpacing(10)
                pie.addWidget(linea_vertical(18))
                pie.addSpacing(10)
            b = BotonIcono(tipo, 36)
            b.setToolTip(ayuda)
            if tipo == "power":
                b.clicked.connect(self.close)
            elif tipo == "carpeta":
                self.btn_carpeta = b
                b.clicked.connect(self.menu_proyectos)
            pie.addWidget(b)
        raiz.addLayout(pie)

        # --- reloj, atajos y saludo inicial
        self.timer_reloj = QTimer(self)
        self.timer_reloj.timeout.connect(self.actualizar_reloj)
        self.timer_reloj.start(1000)
        self.actualizar_reloj()
        QShortcut(QKeySequence("F11"), self).activated.connect(self.alternar_pantalla_completa)
        QShortcut(QKeySequence("Ctrl+B"), self).activated.connect(self.alternar_archivos)
        self._crear_paneles(central)
        self.mostrar_saludo()
        self.refrescar_proyecto()
        self.entrada.setFocus()
            # ----- proyectos: el botón de la carpeta abre un menú para elegir
    def refrescar_proyecto(self):
        activo = self.proyectos_fn()[1] if self.proyectos_fn else None
        flecha = "◂" if getattr(self, "_arch_abierto", False) else "▸"
        self.lbl_proyecto.setText(f"PROYECTO: {activo.upper()}   ·   ARCHIVOS {flecha}" if activo else "SIN PROYECTO")
        if self.servicios is not None and hasattr(self, "panel_arch"):
            try:
                nombre, archivos = self.servicios.archivos_proyecto()
            except Exception:
                return                            # la barra se queda como estaba; la ventana nunca se rompe por esto
            self.panel_arch.mostrar(nombre, archivos)

    # ----- paneles flotantes: columna izquierda (avisos, próximo, por hacer) y barra derecha (archivos)
    def _crear_paneles(self, central):
        self._arch_abierto = False
        self._anim = None
        self.panel_izq = PanelIzquierdo(central)
        self.panel_arch = PanelArchivos(central)
        self.panel_arch.hide()
        if self.servicios is None:
            self.panel_izq.hide()
        else:
            self.panel_izq.descartar.connect(lambda id_: self._accion_panel(self.servicios.descartar_aviso, id_))
            self.panel_izq.completar.connect(lambda id_: self._accion_panel(self.servicios.completar_tarea_panel, id_))
            self.panel_izq.hecho.connect(lambda clave: self._accion_panel(self.servicios.marcar_hecho, clave))
            self.panel_izq.borrar.connect(lambda id_: self._accion_panel(self.servicios.borrar_tarea_panel, id_))
            self.panel_izq.nueva.connect(lambda texto: self._accion_panel(self.servicios.agregar_tarea_panel, texto))
            self.panel_arch.abrir.connect(self._abrir_archivo)
            self.panel_arch.agregar.connect(self._agregar_archivos)
            self.panel_arch.carpeta.connect(lambda: self.panel_arch.mostrar_mensaje(self.servicios.abrir_carpeta_proyecto()))
        self.panel_arch.cerrar.connect(self.alternar_archivos)
        self.timer_paneles = QTimer(self)
        self.timer_paneles.timeout.connect(self.refrescar_paneles)
        self.timer_paneles.start(60000)           # cada minuto (el vigilante puede haber traído avisos nuevos)
        self.refrescar_paneles()
        self._colocar_paneles()
        self.refrescar_proyecto()                            # para que la barra de archivos muestre el proyecto abierto (si hay)

    def refrescar_paneles(self):
        if self.servicios is None:
            return
        try:
            self.panel_izq.actualizar(self.servicios.datos_panel())
        except Exception:
            pass                                  # base ocupada o rota: se conserva lo que ya se veía

    def _accion_panel(self, funcion, argumento):
        try:
            funcion(argumento)
        except Exception as error:
            print("panel:", error)
        self.refrescar_paneles()

    def _abrir_archivo(self, ruta):
        self.panel_arch.mostrar_mensaje(self.servicios.abrir_archivo(ruta))

    def _agregar_archivos(self, rutas):
        self.panel_arch.mostrar_mensaje(self.servicios.agregar_archivos(rutas))
        self.refrescar_proyecto()

    def _x_archivos(self):
        return self.width() - 280 - 14 if self._arch_abierto else self.width() + 10

    def _colocar_paneles(self):
        w, h = self.width(), self.height()
        self.panel_izq.setVisible(self.servicios is not None and w >= 1000)    # en ventanas angostas no cabe
        self.panel_izq.setGeometry(28, 170, 236, max(120, h - 170 - 120))
        if self._anim is not None:
            self._anim.stop()
        self.panel_arch.setGeometry(self._x_archivos(), 96, 280, max(220, h - 96 - 76))
        self.panel_arch.setVisible(self._arch_abierto)
        self.panel_izq.raise_()
        self.panel_arch.raise_()

    def alternar_archivos(self):
        """Abre o cierra la barra lateral de archivos con una pequeña animación."""
        self._arch_abierto = not self._arch_abierto
        self.refrescar_proyecto()
        if self._arch_abierto:
            self.panel_arch.show()
            self.panel_arch.raise_()
        if self._anim is not None:
            self._anim.stop()
        self._anim = QPropertyAnimation(self.panel_arch, b"pos", self)
        self._anim.setDuration(200)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.setStartValue(self.panel_arch.pos())
        self._anim.setEndValue(QPoint(self._x_archivos(), self.panel_arch.y()))
        self._anim.finished.connect(lambda: self.panel_arch.setVisible(self._arch_abierto))
        self._anim.start()

    def menu_proyectos(self):
        if self.proyectos_fn is None or self.elegir_proyecto_fn is None:
            return
        nombres, activo = self.proyectos_fn()
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background:#0b1a33; color:#cfe3ff; border:1px solid #1f4f99; padding:4px; }"
            "QMenu::item { padding:6px 24px; } QMenu::item:selected { background:#12305c; }"
            "QMenu::item:disabled { color:#6f93c4; } QMenu::separator { height:1px; background:#1f4f99; margin:4px 8px; }")
        acciones = {}
        sin = menu.addAction("Sin proyecto")
        sin.setCheckable(True)
        sin.setChecked(activo is None)
        acciones[sin] = None
        menu.addSeparator()
        for nombre in nombres:
            a = menu.addAction(nombre)
            a.setCheckable(True)
            a.setChecked(nombre == activo)
            acciones[a] = nombre
        if not nombres:
            menu.addAction("(no hay proyectos: pídele a Evee que cree uno)").setEnabled(False)
        elegida = menu.exec(self.btn_carpeta.mapToGlobal(QPoint(0, -menu.sizeHint().height())))
        if elegida in acciones and acciones[elegida] != activo:
            self.elegir_proyecto_fn(acciones[elegida])
            self.refrescar_proyecto()


    # ----- tamaños que dependen de la ventana
    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        self.col.setFixedWidth(max(420, min(760, self.width() - 600)))     # deja sitio a los paneles de los lados
        self.barra.setFixedWidth(min(680, int(self.width() * 0.62)))
        if hasattr(self, "panel_izq"):
            self._colocar_paneles()

    def alternar_pantalla_completa(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    # ----- reloj y saludo
    def actualizar_reloj(self):
        ahora = datetime.now()
        self.lbl_fecha.setText(f"{DIAS[ahora.weekday()]}, {ahora.day:02d} {MESES[ahora.month - 1]} {ahora.year}")
        self.lbl_hora.setText(ahora.strftime("%H:%M"))

    def mostrar_saludo(self):
        hora = datetime.now().hour
        saludo = "Buenos días" if hora < 12 else "Buenas tardes" if hora < 19 else "Buenas noches"
        self.lbl_pregunta.setText("")
        self.respuesta.setHtml(
            f'<p style="font-size:26pt; font-weight:300; color:#e8f1ff; margin:0;">{saludo}, {USUARIO}.</p>'
            f'<p style="font-size:16pt; color:{TEXTO_TENUE}; margin-top:6px;">¿En qué puedo ayudarle hoy?</p>'
        )

        # ----- estados: "reposo", "procesando", "escuchando" (voz: pendiente)
    def set_estado(self, estado, texto=None):
        trabajando = estado in ("procesando", "escuchando")
        self.titulo.con_lineas = trabajando
        self.titulo.update()
        self.linea.activar(estado == "procesando")
        por_defecto = {"procesando": "PROCESANDO SOLICITUD...", "escuchando": "ESCUCHANDO..."}
        self.lbl_estado.setText(texto or por_defecto.get(estado, ""))
        self.respuesta.setVisible(not trabajando)
        self.entrada.setEnabled(not trabajando)
        self.btn_enviar.setEnabled(not trabajando)

    def mostrar_respuesta(self, texto):
        self.respuesta.setMarkdown(texto)

    # ----- trabajo en segundo plano
    def _lanzar(self, funcion, al_terminar, *args):
        """Corre funcion(*args) en otro hilo; al terminar llama a al_terminar(resultado)."""
        if self.hilo is not None:
            self.hilo.wait()                  # por seguridad: que el hilo anterior ya haya salido
        self.hilo = Trabajador(funcion, *args)
        self.hilo.listo.connect(al_terminar)
        self.hilo.fallo.connect(self._al_fallar)
        self.hilo.start()

    def arrancar(self):
        """Repaso inicial de Evee (si hay iniciar_fn). Se llama una vez, con la ventana ya abierta."""
        if self.iniciar_fn is None:
            return
        self.set_estado("procesando", "REPASANDO MEMORIA...")
        self._lanzar(self.iniciar_fn, self._al_responder)

    def enviar(self):
        texto = self.entrada.text().strip()
        if not texto:
            return
        self.entrada.clear()
        self.lbl_pregunta.setText("›  " + texto)
        self.set_estado("procesando")
        self._lanzar(self.responder_fn, self._al_responder, texto)    # ya no bloquea la ventana

    def _al_responder(self, texto):
        self.refrescar_proyecto()
        self.refrescar_paneles()              # y por si agregó una tarea o llegó un aviso
        self.mostrar_respuesta(texto or "(Evee no devolvió ningún texto)")
        self.set_estado("reposo")
        self.entrada.setFocus()

    def _al_fallar(self, mensaje):
        if self._cerrando:                    # si falló al guardar el resumen, cerramos igual
            self._puede_cerrar = True
            self.close()
            return
        self.mostrar_respuesta(f"Ocurrió un error: {mensaje}")
        self.set_estado("reposo")
        self.entrada.setFocus()

    # ----- cerrar: guarda el resumen de la sesión antes de salir
    def closeEvent(self, evento):
        if self._puede_cerrar or self.cerrar_fn is None:
            evento.accept()
            return
        evento.ignore()                       # todavía no: primero hay que guardar
        if self.hilo is not None and self.hilo.isRunning():
            self.lbl_estado.setText("ESPERA: EVEE SIGUE TRABAJANDO...")
            return
        self._cerrando = True
        self.set_estado("procesando", "GUARDANDO RESUMEN...")
        self._lanzar(self.cerrar_fn, self._al_cerrar)

    def _al_cerrar(self, _resumen):
        self._puede_cerrar = True
        self.close()


def main():
    app = QApplication(sys.argv)
    ventana = VentanaJarvis()
    ventana.resize(1280, 720)
    ventana.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()