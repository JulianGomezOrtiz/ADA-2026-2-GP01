"""Regenera el resumen emparejado y la figura S3 desde el CSV consolidado."""

from argparse import ArgumentParser
from csv import DictReader
from itertools import product
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

import matplotlib
import numpy as np

from exp_comun import RAIZ, SEMILLA, escribir_csv
from exp_reparto import MODOS, N_INSTANCIAS, PRESUPUESTOS, TAMANO_POOL, resumir
from exp_s3_reparto import REPETICIONES


RESULTADOS = RAIZ / "resultados" / "segunda-entrega"


def leer_parejas(entrada):
    """Lee una fila por semilla, presupuesto y política del diseño publicado."""
    por_clave = {}
    with entrada.open(encoding="utf-8", newline="") as archivo:
        for fila in DictReader(archivo):
            for campo in ("semilla", "B", "consultas"):
                fila[campo] = int(fila[campo])
            for campo in ("precision_esperada", "arrepentimiento"):
                fila[campo] = float(fila[campo])
            clave = (fila["semilla"], fila["B"], fila["modo"])
            if clave in por_clave:
                raise ValueError(f"Fila duplicada para {clave}")
            por_clave[clave] = fila
    semillas = sorted({s for s, _, _ in por_clave})
    if len(semillas) != REPETICIONES or por_clave.keys() != set(product(semillas, PRESUPUESTOS, MODOS)):
        raise ValueError("El consolidado S3 debe contener todas las parejas de los cinco presupuestos")
    return semillas, por_clave


def calcular_resumen(semillas, por_clave, semilla):
    """Reutiliza el bootstrap de E5 y expresa ambas diferencias como UCB1 menos uniforme."""
    intervalos = {(r["B"], r["modo"]): r for r in resumir(list(por_clave.values()), semilla)}
    resumen = []
    for B in PRESUPUESTOS:
        fila = dict(B=B, replicas=len(semillas), tamano_pool=TAMANO_POOL, n_instancias=N_INSTANCIAS,
                    semilla_base=min(semillas), semilla_bootstrap=semilla, remuestreos_bootstrap=10000)
        for modo in MODOS:
            grupo = [por_clave[s, B, modo] for s in semillas]
            int_modo = intervalos[B, modo]
            fila[f"precision_esperada_media_{modo}"] = mean(r["precision_esperada"] for r in grupo)
            fila[f"arrepentimiento_medio_{modo}"] = int_modo["media"]
            fila[f"arrepentimiento_{modo}_ic95_inf"] = int_modo["ic95_inf"]
            fila[f"arrepentimiento_{modo}_ic95_sup"] = int_modo["ic95_sup"]
            fila[f"consultas_medias_{modo}"] = mean(r["consultas"] for r in grupo)
        delta = intervalos[B, "ucb1 - uniforme"]
        fila.update(delta_arrepentimiento_ucb1_menos_uniforme=delta["media"],
                    delta_arrepentimiento_ic95_inf=delta["ic95_inf"],
                    delta_arrepentimiento_ic95_sup=delta["ic95_sup"],
                    delta_precision_ucb1_menos_uniforme=0.0 - delta["media"],
                    delta_precision_ic95_inf=0.0 - delta["ic95_sup"],
                    delta_precision_ic95_sup=0.0 - delta["ic95_inf"])
        resumen.append(fila)
    return resumen, intervalos


def dibujar(intervalos, ruta):
    """Dibuja las medias y las diferencias emparejadas con sus IC en puntos porcentuales."""
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.ticker import FuncFormatter

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    figura, (medias, diferencias) = plt.subplots(
        2, 1, sharex=True, figsize=(6.2, 3.9), height_ratios=(1.25, 1), layout="constrained"
    )
    posiciones = np.arange(len(PRESUPUESTOS))
    comas = FuncFormatter(lambda x, _: f"{x:g}".replace(".", ",").replace("-", "−"))
    for modo, rotulo, color, estilo, marca, ajuste in (
        ("uniforme", "Uniforme", "#255C8C", "-", "o", -0.055),
        ("ucb1", "UCB1", "#A34017", "--", "s", 0.055),
    ):
        datos = [intervalos[B, modo] for B in PRESUPUESTOS]
        centro, bajo, alto = (100 * np.array([r[k] for r in datos]) for k in ("media", "ic95_inf", "ic95_sup"))
        medias.errorbar(posiciones + ajuste, centro, yerr=[centro - bajo, alto - centro],
                        capsize=3, color=color, ls=estilo, marker=marca, ms=4.5, label=rotulo)
    medias.set_ylabel("Arrepentimiento (pp)")
    medias.legend(loc="upper right", ncols=2, frameon=False)
    medias.margins(y=0.23)

    datos = [intervalos[B, "ucb1 - uniforme"] for B in PRESUPUESTOS]
    centro, bajo, alto = (100 * np.array([r[k] for r in datos]) for k in ("media", "ic95_inf", "ic95_sup"))
    diferencias.axhline(0, color="#666666", ls="--", lw=1, zorder=1)
    diferencias.errorbar(posiciones, centro, yerr=[centro - bajo, alto - centro],
                         capsize=4, color="#304050", marker="D", ls="-", ms=4, zorder=2)
    diferencias.set_ylabel("UCB1 − uniforme (pp)")
    diferencias.set_xlabel("Presupuesto B (consultas)")
    diferencias.set_xticks(posiciones, [str(B) for B in PRESUPUESTOS])
    for eje in (medias, diferencias):
        eje.yaxis.set_major_formatter(comas)
        eje.grid(axis="y", color="#DFE4E8", linewidth=0.75)
        eje.set_axisbelow(True)
        eje.set_xlim(-0.28, len(PRESUPUESTOS) - 0.72)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    try:
        with TemporaryDirectory(dir=ruta.parent) as carpeta:
            temporal = Path(carpeta) / "figura.png"
            figura.savefig(temporal, dpi=300, facecolor="white")
            temporal.replace(ruta)
    finally:
        plt.close(figura)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--entrada", type=Path, default=RESULTADOS / "s3_reparto.csv")
    parser.add_argument("--salida-csv", type=Path, default=RESULTADOS / "s3_resumen.csv")
    parser.add_argument("--salida-figura", type=Path, default=RAIZ / "informe/figuras/s3_reparto.png")
    parser.add_argument("--semilla", type=int, default=SEMILLA, help="semilla del bootstrap emparejado")
    args = parser.parse_args()
    if len({p.resolve() for p in (args.entrada, args.salida_csv, args.salida_figura)}) != 3:
        parser.error("La entrada y las dos salidas requieren rutas distintas")
    semillas, por_clave = leer_parejas(args.entrada)
    resumen, intervalos = calcular_resumen(semillas, por_clave, args.semilla)
    dibujar(intervalos, args.salida_figura)
    escribir_csv(args.salida_csv, resumen)
    print(f"{len(por_clave)} filas, {len(semillas)} parejas por presupuesto, bootstrap {args.semilla}.")
    print(args.salida_csv)
    print(args.salida_figura)


if __name__ == "__main__":
    main()
