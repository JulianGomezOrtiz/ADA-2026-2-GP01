"""Salida y argumentos compartidos por los experimentos de F6."""

from argparse import ArgumentParser
import csv
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

SEMILLA = 20261205
GAMMAS = (0.0, 0.05, 0.15, 0.3, 0.6)
REPLICAS = 50


def argumentos(descripcion):
    parser = ArgumentParser(description=descripcion)
    parser.add_argument("--semilla", type=int, default=SEMILLA)
    parser.add_argument("--salida", type=Path, default=RAIZ / "resultados" / "f6-complejidad")
    parser.add_argument("--figuras", type=Path, default=RAIZ / "informe" / "figuras")
    return parser


def escribir_csv(ruta, filas):
    """Publica el CSV completo después de escribirlo junto al destino."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=ruta.parent,
                            delete=False) as temporal:
        escritor = csv.DictWriter(temporal, fieldnames=filas[0].keys(), lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)
    Path(temporal.name).replace(ruta)


def graficar(carpeta, nombre, *, columnas=1):
    from matplotlib import use
    use("Agg")
    from matplotlib import pyplot as plt

    carpeta.mkdir(parents=True, exist_ok=True)
    figura, ejes = plt.subplots(1, columnas, figsize=(5.6 * columnas, 3.8),
                                layout="constrained")
    return figura, ejes, carpeta / f"{nombre}.png"
