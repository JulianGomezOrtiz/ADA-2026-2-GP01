"""E5. Mide el arrepentimiento de reparto uniforme y UCB1 a igual presupuesto."""

from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from exp_comun import REPLICAS, argumentos, escribir_csv, graficar

import numpy as np

from oraculo_ada.algoritmos import reparto
from oraculo_ada.espacio import Espacio
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico


PRESUPUESTOS = (16, 32, 64, 128, 256)
MODOS = ("uniforme", "ucb1")
TAMANO_POOL = 8
N_INSTANCIAS = 50


def replicar(semilla, carpeta, presupuestos=PRESUPUESTOS):
    oraculo = OraculoSintetico(5, 2, N_INSTANCIAS, gamma=0.15, semilla=semilla)
    espacio = Espacio((2,) * 5)
    pool = espacio.muestra(TAMANO_POOL, Random(semilla))
    optimo_pool = max(map(oraculo.precision_exacta, pool))
    optimo_global = oraculo.optimo_exacto()[1]
    filas = []
    for B in presupuestos:
        for modo in MODOS:
            ruta = carpeta / str(B) / modo / "bitacora.jsonl"
            medidor = Medidor(oraculo, B, ruta, semilla=semilla)
            parametros = dict(pool=pool, modo=modo, precision_exacta=oraculo.precision_exacta,
                              precision_optima=optimo_global)
            resultado = reparto.buscar(medidor, espacio, oraculo.datos, parametros, Random(semilla))
            if resultado.consultas != B:
                raise RuntimeError(f"{modo} no consumió el mismo presupuesto B={B}")
            lograda = oraculo.precision_exacta(resultado.config)
            filas.append(dict(semilla=semilla, B=B, modo=modo, consultas=resultado.consultas,
                              indice_elegido=espacio.indice_de_config(resultado.config),
                              precision_esperada=lograda, optimo_pool=optimo_pool,
                              optimo_global=optimo_global,
                              arrepentimiento=max(0, resultado.metricas["arrepentimiento"]),
                              arrepentimiento_pool=max(0, optimo_pool - lograda),
                              pool=" ".join(str(espacio.indice_de_config(c)) for c in pool)))
    return filas


def resumir(filas, semilla):
    """Remuestrea semillas completas y conserva el emparejamiento entre métodos."""
    rng = np.random.default_rng(semilla)
    resumen = []
    for B in sorted({r["B"] for r in filas}):
        grupos = {}
        for modo in MODOS:
            grupos[modo] = {r["semilla"]: r["arrepentimiento"] for r in filas
                            if r["B"] == B and r["modo"] == modo}
        parejas = sorted(grupos["uniforme"])
        if grupos["uniforme"].keys() != grupos["ucb1"].keys():
            raise ValueError("Faltan réplicas emparejadas")
        valores = np.array([[grupos[m][s] for s in parejas] for m in MODOS])
        valores = np.vstack((valores, valores[1] - valores[0]))
        muestras = rng.integers(0, len(parejas), size=(10000, len(parejas)))
        for modo, serie in zip((*MODOS, "ucb1 - uniforme"), valores):
            bajo, alto = np.quantile(serie[muestras].mean(axis=1), (0.025, 0.975))
            resumen.append(dict(B=B, modo=modo, replicas=len(parejas), semilla_bootstrap=semilla,
                                media=float(serie.mean()), ic95_inf=float(bajo), ic95_sup=float(alto)))
    return resumen


def dibujar(resumen, carpeta):
    figura, ejes, ruta = graficar(carpeta, "e5", columnas=2)
    for modo in (*MODOS, "ucb1 - uniforme"):
        puntos = [r for r in resumen if r["modo"] == modo]
        eje = ejes[0] if modo in MODOS else ejes[1]
        x = [r["B"] for r in puntos]
        linea, = eje.plot(x, [r["media"] for r in puntos], "o-", label=modo)
        eje.fill_between(x, [r["ic95_inf"] for r in puntos], [r["ic95_sup"] for r in puntos],
                         color=linea.get_color(), alpha=0.18)
    ejes[0].set(ylabel="Arrepentimiento medio frente al óptimo global")
    ejes[0].legend()
    ejes[1].axhline(0, color="black", ls="--")
    ejes[1].set(ylabel="Diferencia media UCB1 − uniforme")
    for eje in ejes:
        eje.set_xscale("log", base=2)
        eje.set_xlabel("Presupuesto B (consultas)")
        eje.set_xticks(PRESUPUESTOS, labels=PRESUPUESTOS)
        eje.minorticks_off()
    figura.savefig(ruta, dpi=150)


def main():
    args = argumentos(__doc__).parse_args()
    filas = []
    with TemporaryDirectory() as carpeta:
        for semilla in range(args.semilla, args.semilla + REPLICAS):
            filas.extend(replicar(semilla, Path(carpeta) / str(semilla)))
    escribir_csv(args.salida / "e5.csv", filas)
    resumen = resumir(filas, args.semilla)
    escribir_csv(args.salida / "e5_resumen.csv", resumen)
    dibujar(resumen, args.figuras)


if __name__ == "__main__":
    main()
