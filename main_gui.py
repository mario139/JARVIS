# main_gui.py  -  arranca la ventana de JARVIS con Evee de verdad
# Ejecutar desde la RAÍZ del proyecto:  python main_gui.py
import sys
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from core.evee import Evee
from gui.ventana import VentanaJarvis


def main():
    app = QApplication(sys.argv)
    evee = Evee()
    ventana = VentanaJarvis(
        responder_fn=evee.responder,      # sin paréntesis: se le pasa la función, no su resultado
        iniciar_fn=evee.iniciar,
        cerrar_fn=evee.cerrar,
    )
    ventana.resize(1280, 720)
    ventana.show()
    QTimer.singleShot(0, ventana.arrancar)    # el repaso inicial empieza con la ventana ya visible
    sys.exit(app.exec())


if __name__ == "__main__":
    main()