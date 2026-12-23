# ver_memoria.py  -  mira y limpia la memoria de Evee (la tabla "recuerdos" de data/memoria.db)
# Ejecutar desde la RAÍZ del proyecto:
#   python ver_memoria.py              -> lista todos los recuerdos con su id
#   python ver_memoria.py borrar 3 7   -> borra los recuerdos con id 3 y 7
import sys
from core.memory import inicializar, listar, borrar


def main():
    inicializar()
    if len(sys.argv) >= 3 and sys.argv[1] == "borrar":
        for dato in sys.argv[2:]:
            if not dato.isdigit():
                print(f"'{dato}' no es un id válido")
            else:
                print(f"#{dato}:", "borrado" if borrar(int(dato)) else "no existe")
        return
    filas = listar(100000)
    if not filas:
        print("La memoria está vacía.")
    for id_, fecha, texto, tipo in reversed(filas):
        print(f"#{id_} [{fecha}] ({tipo}) {texto[:300]}")
    print(f"\n{len(filas)} recuerdos. Para borrar: python ver_memoria.py borrar <id> <id> ...")


if __name__ == "__main__":
    main()