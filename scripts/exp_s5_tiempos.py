"""Mide en CPU las búsquedas de la segunda entrega y coteja sus consultas."""

from collections import defaultdict
from random import Random
from statistics import median
from time import perf_counter

import numpy as np

from exp_comun import RAIZ, argumentos, escribir_csv, graficar
from exp_reparto import MODOS, N_INSTANCIAS, PRESUPUESTOS, TAMANO_POOL
from oraculo_ada.algoritmos import halving, recocido, reparto
from oraculo_ada.espacio import Espacio
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico
from oraculo_ada.teoria import T_halving, T_uniforme


REPETICIONES = 3
TEMPERATURAS = (0.0, 0.3, 0.7)
N = 100
SERIES = {
    "halving_C": ("Varía el catálogo", "Candidatos (C₀)", "halving"),
    "halving_n": ("Varía el lote", "Instancias (n)", "halving"),
    "recocido": ("Recocido simulado", "Propuestas (I)", "recocido"),
    "uniforme": ("Uniforme", "Presupuesto (B)", "reparto"),
    "ucb1": ("UCB1", "Presupuesto (B)", "reparto"),
}


def casos():
    """Fija cinco tamaños por serie y cambia solo el parámetro del barrido."""
    for k in (7, 9, 11, 13, 15):
        base, resto = divmod(k, 5)
        catalogo = tuple(2 ** (base + (i < resto)) for i in range(5))
        espacio = Espacio(catalogo, temperaturas=TEMPERATURAS)
        yield "halving_C", espacio.tamano, espacio, N, espacio.tamano * N, dict(
            modo="guia", n0=1, n=N)
    espacio = Espacio((4, 4, 2, 2, 2), temperaturas=TEMPERATURAS)
    for n in (4, 8, 16, 32, 64):
        yield "halving_n", n, espacio, n, espacio.tamano * n, dict(modo="guia", n0=1, n=n)
    espacio = Espacio()
    for I in (30, 60, 120, 240, 480):
        yield "recocido", I, espacio, N, N + 50 * I, dict(n0=50, I=I, tau0=0.02, alfa=0.90)
    espacio = Espacio((2,) * 5)
    for B in PRESUPUESTOS:
        for modo in MODOS:
            yield modo, B, espacio, N_INSTANCIAS, B, dict(modo=modo)


def medir(caso, semilla, repeticion, simuladores, pool):
    """Cronometra la búsqueda y verifica las fórmulas fuera del intervalo."""
    serie, tamano, espacio, n, B, parametros = caso
    pieza = SERIES[serie][2]
    algoritmo = {"halving": halving, "recocido": recocido, "reparto": reparto}[pieza]
    oraculo = simuladores[serie]
    lote = oraculo.datos[:n]
    if pieza == "reparto":
        parametros = dict(parametros, pool=pool)
    rng = Random(semilla)
    inicio = perf_counter()
    medidor = Medidor(oraculo, B, None, semilla)
    resultado = algoritmo.buscar(medidor, espacio, lote, parametros, rng)
    segundos = perf_counter() - inicio

    C = espacio.tamano if pieza != "reparto" else len(pool)
    n0 = parametros.get("n0")
    I = parametros.get("I")
    D = None
    bruto = sum(r["n"] for r in resultado.historial)
    if pieza == "halving":
        bruto_teorico = T_halving(C, n0, n, "guia")
        rondas = [(C // 2**r, min(n0 * 2**r, n)) for r in range(C.bit_length() - 1)]
        muestras = [0, *(muestra for _, muestra in rondas)]
        teoricas = sum(candidatos * (muestra - anterior)
                       for (candidatos, muestra), anterior in zip(rondas, muestras))
        T = bruto_teorico
        completas = [(r["candidatos"], r["n"]) for r in resultado.decisiones] == rondas
        completas &= resultado.metricas["costo_bruto"] == bruto_teorico
        completas &= resultado.metricas["costo_incremental"] == teoricas
    elif pieza == "recocido":
        prefijos = [tuple(r["config"].items()) for r in resultado.historial if r["etapa"] != "confirmación"]
        D = len(set(prefijos))
        teoricas = D * n0 + n - n0
        bruto_teorico = (1 + I) * n0 + n
        T = teoricas
        completas = resultado.metricas["iteraciones"] == I and len(prefijos) == I + 1
        completas &= resultado.metricas["consultas_busqueda"] == D * n0
        completas &= resultado.metricas["consultas_confirmacion"] == n - n0
        completas &= resultado.metricas["cota_consultas"] == n + I * n0
    else:
        teoricas = T_uniforme(C, min(n, B // C)) if serie == "uniforme" else min(B, C * n)
        T = bruto_teorico = teoricas
        completas = sum(r["n"] for r in resultado.decisiones[0]["asignacion"]) == teoricas == B

    if not completas or resultado.config is None or (resultado.consultas, bruto) != (teoricas, bruto_teorico):
        raise RuntimeError(f"El historial no coincide con la fórmula de {serie}, tamaño {tamano}")
    return dict(pieza=pieza, serie=serie, tamano=tamano, repeticion=repeticion, semilla=semilla,
                C=C, n=n, n0=n0, I=I, B=B, D=D, consultas=resultado.consultas,
                consultas_teoricas=teoricas, bruto=bruto, bruto_teorico=bruto_teorico, T=T,
                segundos=segundos)


def barrer(semilla):
    """Intercala los tamaños en un orden reproducible y reinicia la caché."""
    simulador_halving = OraculoSintetico.perfil_real(semilla=semilla)
    simulador_reparto = OraculoSintetico(5, 2, N_INSTANCIAS, gamma=0.15, semilla=semilla)
    simuladores = {
        "halving_C": simulador_halving,
        "halving_n": simulador_halving,
        "recocido": OraculoSintetico.perfil_real(gamma=0.15, semilla=semilla),
        "uniforme": simulador_reparto,
        "ucb1": simulador_reparto,
    }
    pool = Espacio((2,) * 5).muestra(TAMANO_POOL, Random(semilla))
    escenarios = list(casos())
    orden = Random(semilla)
    filas = []
    for repeticion in range(1, REPETICIONES + 1):
        orden.shuffle(escenarios)
        for caso in escenarios:
            fila = medir(caso, semilla, repeticion, simuladores, pool)
            filas.append(fila)
            print(f"{fila['serie']} {fila['tamano']} · réplica {repeticion} · {fila['segundos']:.4f} s",
                  flush=True)
    return filas


def ajustar(filas):
    """Usa mínimos cuadrados sobre medianas con el mismo R² centrado."""
    grupos = defaultdict(list)
    for fila in filas:
        grupos[fila["serie"], fila["tamano"]].append(fila)
    medianas, ajustes = [], []
    for serie, (_, _, pieza) in SERIES.items():
        puntos = []
        for (nombre, tamano), replicas in sorted(grupos.items()):
            if nombre != serie:
                continue
            tiempos = [r["segundos"] for r in replicas]
            puntos.append(dict(pieza=pieza, serie=serie, tamano=tamano, T=replicas[0]["T"],
                               segundos_min=min(tiempos), segundos_mediana=median(tiempos),
                               segundos_max=max(tiempos)))
        T = np.array([p["T"] for p in puntos], dtype=float)
        t = np.array([p["segundos_mediana"] for p in puntos])
        c = float((T @ t) / (T @ T))
        b, a = map(float, np.linalg.lstsq(np.column_stack((T, np.ones_like(T))), t, rcond=None)[0])
        proporcional = c * T
        afin = a + b * T
        total = sum((t - t.mean()) ** 2)
        ajustes.append(dict(pieza=pieza, serie=serie, tamanos=len(puntos), c=c,
                            r2_proporcional=1 - sum((t - proporcional) ** 2) / total,
                            a=a, b=b, r2_afin=1 - sum((t - afin) ** 2) / total))
        medianas.extend(dict(p, proporcional=float(tp), afin=float(ta),
                             residuo_proporcional=p["segundos_mediana"] - float(tp),
                             residuo_afin=p["segundos_mediana"] - float(ta))
                        for p, tp, ta in zip(puntos, proporcional, afin))
    return medianas, ajustes


def dibujar(medianas, carpeta):
    """Publica una figura por pieza con réplicas y los dos ajustes."""
    from matplotlib import use
    use("Agg")
    from matplotlib import pyplot as plt

    for pieza in ("halving", "recocido", "reparto"):
        series = [serie for serie, (_, _, familia) in SERIES.items() if familia == pieza]
        figura, ejes, ruta = graficar(carpeta, f"s5_{pieza}", columnas=len(series))
        figura.set_size_inches(6.6, 3.2)
        for serie, eje in zip(series, np.atleast_1d(ejes)):
            titulo, etiqueta, _ = SERIES[serie]
            puntos = [p for p in medianas if p["serie"] == serie]
            x = [p["tamano"] for p in puntos]
            unidad = 1 if serie == "halving_C" else 1000
            if serie == "halving_C":
                eje.set_yscale("symlog", linthresh=0.01)
                eje.set_yticks([-0.01, 0, 0.01, 0.1, 1, 10],
                               labels=["−0,01", "0", "0,01", "0,1", "1", "10"])
            eje.set_xscale("log", base=2)
            eje.set_xticks(x, labels=[f"{valor:,}".replace(",", " ") for valor in x])
            eje.minorticks_off()
            eje.set(title=titulo, xlabel=etiqueta)
            if serie != "ucb1":
                eje.set_ylabel("Tiempo de pared (s)" if unidad == 1 else "Tiempo de pared (ms)")
            eje.grid(axis="y", alpha=0.25)
            eje.plot(x, [p["proporcional"] * unidad for p in puntos], "--", color="#9a4700", label="c · T")
            eje.plot(x, [p["afin"] * unidad for p in puntos], ":", color="#236e59", label="a + b · T")
            eje.vlines(x, [p["segundos_min"] * unidad for p in puntos],
                       [p["segundos_max"] * unidad for p in puntos], color="#172b4d")
            eje.plot(x, [p["segundos_mediana"] * unidad for p in puntos], "o",
                     color="#172b4d", markersize=4, label="Mediana")
        np.atleast_1d(ejes)[0].legend(fontsize=8)
        figura.savefig(ruta, dpi=240)
        plt.close(figura)


def main():
    parser = argumentos(__doc__)
    parser.set_defaults(salida=RAIZ / "resultados" / "segunda-entrega")
    args = parser.parse_args()
    filas = barrer(args.semilla)
    medianas, ajustes = ajustar(filas)
    escribir_csv(args.salida / "s5_mediciones.csv", filas)
    escribir_csv(args.salida / "s5_medianas.csv", medianas)
    escribir_csv(args.salida / "s5_ajustes.csv", ajustes)
    dibujar(medianas, args.figuras)


if __name__ == "__main__":
    main()
