"""Mide E1 (tamaño de lote) con halving y E2 (catálogo) con coordenadas."""

from pathlib import Path
from random import Random
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from exp_comun import argumentos, escribir_csv, graficar

import numpy as np

from oraculo_ada.algoritmos import coordenadas, halving
from oraculo_ada.espacio import RANURAS, Espacio
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico
from oraculo_ada.teoria import T_coordenadas, T_halving


def medir(espacio, oraculo, escenario, semilla, ruta):
    algoritmo, parametros, incremental, bruto = escenario
    medidor = Medidor(oraculo, incremental, ruta, semilla=semilla)
    inicio = perf_counter()
    resultado = algoritmo.buscar(medidor, espacio, oraculo.datos, parametros, Random(semilla))
    segundos = perf_counter() - inicio
    medido_bruto = sum(r["n"] for r in resultado.historial)
    if resultado.consultas != incremental or medido_bruto != bruto:
        raise RuntimeError("La búsqueda discrepa del conteo exacto")
    return dict(consultas=resultado.consultas, teoricas=incremental,
                evaluaciones_brutas=medido_bruto, teoricas_brutas=bruto, segundos=segundos)


def ejecutar(casos, semilla):
    filas = []
    mediciones = {}
    for serie, k, m, n, n0, replicas in casos:
        oraculo = OraculoSintetico(5, k, n, semilla=semilla)
        espacio = Espacio((k,) * m + (1,) * (5 - m))
        if serie == "n":
            escenario = (halving, {"n0": n0},
                         T_halving(espacio.tamano, n0, n, "incremental"),
                         T_halving(espacio.tamano, n0, n, "bruto"))
        else:
            escenario = (coordenadas, dict(n0=n, I=1, orden=RANURAS[:m]),
                         T_coordenadas(k, m, n, 1, True, n=n),
                         T_coordenadas(k, m, n, 1, False, n=n))
        for repeticion in range(1, replicas + 1):
            clave = k, m, n, n0, repeticion
            if clave not in mediciones:
                with TemporaryDirectory() as carpeta:
                    mediciones[clave] = medir(espacio, oraculo, escenario, semilla,
                                              Path(carpeta) / "bitacora.jsonl")
            filas.append(dict(serie=serie, semilla=semilla, repeticion=repeticion,
                              k=k, m=m, n=n, n0=n0, C=espacio.tamano, **mediciones[clave]))
        print(f"{serie}: k={k}, m={m}, n={n}", flush=True)
    return filas


def ajustar(filas, campo):
    """Ajusta c·f por mínimos cuadrados y estima la pendiente log-log respecto al tamaño."""
    grupos = {x: [r for r in filas if r[campo] == x] for x in sorted({r[campo] for r in filas})}
    x = np.array(list(grupos))
    f = np.array([g[0]["teoricas"] for g in grupos.values()])
    t = np.array([median(r["segundos"] for r in g) for g in grupos.values()])
    c = float((f @ t) / (f @ f))
    previsto = c * f
    r2 = float(1 - np.sum((t - previsto) ** 2) / np.sum((t - t.mean()) ** 2))
    pendiente = float(np.polyfit(np.log(x), np.log(t), 1)[0])
    return [dict(serie=filas[0]["serie"], **{campo: int(tamano)}, consultas_teoricas=int(costo),
                 segundos_mediana=float(mediana), segundos_ajuste=float(ajuste),
                 c=c, pendiente_log_log=pendiente, r2=r2)
            for tamano, costo, mediana, ajuste in zip(x, f, t, previsto)]


def main():
    parser = argumentos(__doc__)
    parser.add_argument("experimento", choices=("e1", "e2"))
    args = parser.parse_args()
    nombre = args.experimento
    if nombre == "e1":
        casos = [("n", 2, 2, n, n // 2, 3) for n in (100, 300, 1000, 3000, 10000)]
        campo = "n"
    else:
        casos = [("varía k", k, 5, 50, 50, 3) for k in range(2, 9)]
        casos += [("varía m", 8, m, 50, 50, 3) for m in range(1, 6)]
        campo = "C"
    filas = ejecutar(casos, args.semilla)
    escribir_csv(args.salida / f"{nombre}.csv", filas)
    series = list(dict.fromkeys(r["serie"] for r in filas))
    figura, ejes, ruta = graficar(args.figuras, nombre, columnas=len(series))
    resumen = []
    for serie, eje in zip(series, np.atleast_1d(ejes)):
        puntos = ajustar([r for r in filas if r["serie"] == serie], campo)
        resumen.extend(puntos)
        x = [r[campo] for r in puntos]
        eje.loglog(x, [r["segundos_mediana"] for r in puntos], "o-", label="Medición")
        eje.loglog(x, [r["segundos_ajuste"] for r in puntos], "--", label="Ajuste c · T")
        eje.set(xlabel="Instancias (n)" if campo == "n" else "Configuraciones (|C|)",
                ylabel="Tiempo de pared (s)", title=f"{serie} · R² = {puntos[0]['r2']:.3f}")
        eje.legend()
    escribir_csv(args.salida / f"{nombre}_ajuste.csv", resumen)
    figura.savefig(ruta, dpi=150)


if __name__ == "__main__":
    main()
