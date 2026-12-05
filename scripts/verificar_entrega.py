"""Comprueba la entrega de F5 contra la selección y la evidencia original."""

from argparse import ArgumentParser
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from evidencia_f5 import ORIGEN, RAIZ, RUN_ID, leer, particiones, reconstruir_validacion


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("destino", nargs="?", type=Path, default=RAIZ / "resultados" / RUN_ID)
    args = parser.parse_args()
    destino = args.destino
    if args.destino == RAIZ / "resultados" / RUN_ID:
        if leer(RAIZ / "entrega.json") != leer(destino / "entrega.json"):
            raise SystemExit("entrega.json del repositorio difiere de la evidencia final")
    origen = destino / "origen"
    if not origen.exists():
        origen = ORIGEN  # En Git, los registros originales ya están en la campaña de F3.
    medida = reconstruir_validacion(destino, origen, *particiones(RAIZ))
    if leer(destino / "validacion.json") != medida:
        raise SystemExit("validacion.json difiere de las consultas registradas")
    print(f"Entrega verificada. Validación visible: {medida['aciertos']}/{medida['n']}.")


if __name__ == "__main__":
    main()
