"""Barre presupuestos de reparto uniforme y UCB1 en el simulador de E5."""

from argparse import ArgumentParser
from csv import DictReader
from pathlib import Path
from time import perf_counter

from exp_comun import RAIZ, SEMILLA, escribir_csv
from evidencia_f5 import fijar
from exp_reparto import MODOS, N_INSTANCIAS, PRESUPUESTOS, TAMANO_POOL, replicar
from oraculo_ada.medidor import _bloquear


SALIDA = RAIZ / "resultados" / "segunda-entrega" / "s3_parcial"
REPETICIONES = 100


def barrer(salida, repeticiones, presupuestos, semilla, *, reanudar=False):
    """Publica las parejas completas y recupera las consultas de un corte."""
    presupuestos = sorted(presupuestos)
    if repeticiones < 1:
        raise ValueError("Se necesita al menos una repetición")
    if len(presupuestos) < 4 or len(set(presupuestos)) != len(presupuestos):
        raise ValueError("Se necesitan al menos cuatro presupuestos distintos")
    if any(B < TAMANO_POOL or B > TAMANO_POOL * N_INSTANCIAS or B % TAMANO_POOL
           for B in presupuestos):
        raise ValueError(f"Los presupuestos deben ser múltiplos de {TAMANO_POOL}, "
                         f"entre {TAMANO_POOL} y {TAMANO_POOL * N_INSTANCIAS}, "
                         "para que ambas políticas gasten exactamente B")

    salida.mkdir(parents=True, exist_ok=True)
    diseno = salida / "campana.json"
    parcial = salida / "parcial.csv"
    with _bloquear(salida / "campana.lock"):
        if diseno.exists() and not reanudar:
            raise ValueError("La salida ya tiene una campaña. Use --reanudar u otra carpeta")
        if not diseno.exists() and (parcial.exists() or (salida / "bitacoras").exists()):
            raise ValueError("Falta campana.json para recuperar la salida existente")
        fijar(diseno, dict(semilla=semilla, presupuestos=presupuestos,
                          tamano_pool=TAMANO_POOL, n_instancias=N_INSTANCIAS))

        filas = []
        if parcial.exists():
            with parcial.open(encoding="utf-8", newline="") as archivo:
                filas = list(DictReader(archivo))
        completas, sobrantes = divmod(len(filas), len(presupuestos) * len(MODOS))
        claves = [(r["semilla"], r["B"], r["modo"]) for r in filas]
        esperadas = [(str(s), str(B), modo) for s in range(semilla, semilla + completas)
                     for B in presupuestos for modo in MODOS]
        if sobrantes or completas > repeticiones or claves != esperadas:
            raise ValueError("El CSV parcial debe ser un prefijo de repeticiones completas")

        for numero in range(completas, repeticiones):
            actual = semilla + numero
            inicio = perf_counter()
            nuevas = replicar(actual, salida / "bitacoras" / str(actual), presupuestos)
            segundos = perf_counter() - inicio
            filas.extend(dict(fila, segundos_repeticion=segundos) for fila in nuevas)
            escribir_csv(parcial, filas)
            print(f"Repetición {numero + 1}/{repeticiones}, semilla {actual}, {segundos:.2f} s",
                  flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--repeticiones", type=int, default=REPETICIONES,
                        help="total de repeticiones, incluidas las ya guardadas (por defecto: 100)")
    parser.add_argument("--presupuestos", type=int, nargs="+", default=PRESUPUESTOS,
                        help="al menos cuatro valores de B separados por espacios")
    parser.add_argument("--semilla", type=int, default=SEMILLA, help="semilla de la primera repetición")
    parser.add_argument("--salida", type=Path, default=SALIDA, help="carpeta de la campaña")
    parser.add_argument("--reanudar", action="store_true", help="recuperar la campaña en la misma carpeta")
    args = parser.parse_args()
    try:
        barrer(args.salida, args.repeticiones, args.presupuestos, args.semilla, reanudar=args.reanudar)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
