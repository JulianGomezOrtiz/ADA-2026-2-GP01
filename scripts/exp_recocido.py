"""Compara coordenadas y recocido en CPU con semillas emparejadas."""

from argparse import ArgumentParser
from itertools import product
from pathlib import Path
from random import Random
from statistics import mean
from time import perf_counter

import numpy as np

from exp_comun import RAIZ
from evidencia_f5 import guardar, leer
from oraculo_ada.algoritmos import coordenadas, recocido
from oraculo_ada.espacio import Espacio, RANURAS
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico


B = 3736
GAMMA = 0.15
AJUSTE = tuple(range(20262000, 20262008))
EVALUACION = tuple(range(20263000, 20263100))
SEMILLA_BOOTSTRAP = 20264000
REMUESTREOS = 10000
COORDENADAS = dict(n0=50, I=2)
MALLA = dict(tau0=(0.02, 0.1), alfa=(0.9, 0.99), I=(48, 120), n0=(25, 50))
METODOS = ("coordenadas", "recocido")


def preparar(semilla):
    oraculo = OraculoSintetico.perfil_real(gamma=GAMMA, semilla=semilla)
    espacio = Espacio((oraculo.k,) * len(oraculo.ranuras))
    inicial, = espacio.muestra(1, Random(semilla))
    return oraculo, espacio, inicial


def medir(algoritmo, parametros, semilla, oraculo, espacio, inicial):
    inicio = perf_counter()
    medidor = Medidor(oraculo, B, None, semilla)
    resultado = algoritmo.buscar(medidor, espacio, oraculo.datos, dict(parametros, inicial=inicial),
                                 Random(semilla))
    if resultado.config is None or not 0 < resultado.consultas <= B:
        raise RuntimeError("La búsqueda debe devolver una configuración confirmada dentro de B")
    fila = dict(config=resultado.config, consultas=resultado.consultas,
                precision_esperada=oraculo.precision_exacta(resultado.config),
                precision_confirmada=resultado.precision_estimada, segundos=perf_counter() - inicio,
                parada=resultado.metricas["parada"])
    if algoritmo is recocido:
        metricas = resultado.metricas
        fila.update({k: metricas[k] for k in ("iteraciones", "cota_consultas", "consultas_busqueda",
                                             "consultas_confirmacion")})
        n, n0 = len(oraculo.datos), parametros["n0"]
        if not (fila["consultas"] <= n0 + n0 * fila["iteraciones"] + n - n0 <= fila["cota_consultas"]
                and fila["consultas"] == fila["consultas_busqueda"] + fila["consultas_confirmacion"]
                and fila["consultas_confirmacion"] == n - n0):
            raise RuntimeError("El recocido incumplió la cota o el costo de confirmación")
    return fila


def ajustar():
    """Elige la mayor precisión esperada media en las semillas de ajuste."""
    escenarios = {semilla: preparar(semilla) for semilla in AJUSTE}
    candidatos = []
    for valores in product(*MALLA.values()):
        parametros = dict(zip(MALLA, valores))
        replicas = [dict(semilla=s, **medir(recocido, parametros, s, *escenario))
                    for s, escenario in escenarios.items()]
        candidatos.append(dict(parametros=parametros, replicas=replicas,
                               precision_esperada_media=mean(r["precision_esperada"] for r in replicas),
                               consultas_medias=mean(r["consultas"] for r in replicas)))
    eleccion = max(candidatos, key=lambda c: (c["precision_esperada_media"], -c["consultas_medias"]))
    return dict(parametros_elegidos=eleccion["parametros"], candidatos=candidatos)


def replicar(semilla, parametros):
    """Usa la misma raíz, lote, semilla de consulta y tope para ambos métodos."""
    inicio = perf_counter()
    oraculo, espacio, inicial = preparar(semilla)
    coord = medir(coordenadas, COORDENADAS, semilla, oraculo, espacio, inicial)
    reco = medir(recocido, parametros, semilla, oraculo, espacio, inicial)
    config_optima, optimo = oraculo.optimo_exacto()
    for fila in (coord, reco):
        fila["brecha_absoluta"] = optimo - fila["precision_esperada"]
    return dict(semilla=semilla, inicial=inicial, config_optima=config_optima, optimo=optimo,
                coordenadas=coord, recocido=reco, segundos=perf_counter() - inicio)


def resumir(parejas):
    metricas = ("precision_esperada", "brecha_absoluta", "consultas", "segundos")
    resumen = {metodo: {f"{m}_media": mean(p[metodo][m] for p in parejas) for m in metricas}
               for metodo in METODOS}
    diferencias = np.asarray([p["recocido"]["precision_esperada"] - p["coordenadas"]["precision_esperada"]
                              for p in parejas])
    rng = np.random.default_rng(SEMILLA_BOOTSTRAP)
    indices = rng.integers(len(parejas), size=(REMUESTREOS, len(parejas)))
    limites = np.quantile(diferencias[indices].mean(axis=1), (0.025, 0.975))
    return dict(metodos=resumen, optimo_medio=mean(p["optimo"] for p in parejas),
                diferencia_recocido_menos_coordenadas=float(diferencias.mean()),
                ic95_bootstrap=list(map(float, limites)))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, default=RAIZ / "resultados" / "segunda-entrega")
    parser.add_argument("--reanudar", action="store_true")
    args = parser.parse_args()
    ruta = args.salida / "comparacion_s2.json"
    if set(AJUSTE) & set(EVALUACION) or len(set(EVALUACION)) < 100:
        raise ValueError("Se necesitan al menos 100 semillas de evaluación distintas y ajenas al ajuste")

    diseno = dict(B=B, gamma=GAMMA, k=8, m=len(RANURAS), n=100, temperatura_llm=0.0,
                  coordenadas=COORDENADAS, semillas_ajuste=list(AJUSTE), semillas_evaluacion=list(EVALUACION),
                  semilla_bootstrap=SEMILLA_BOOTSTRAP, remuestreos_bootstrap=REMUESTREOS,
                  malla={k: list(v) for k, v in MALLA.items()})
    if args.reanudar and ruta.exists():
        evidencia = leer(ruta)
        if evidencia["diseno"] != diseno:
            raise ValueError("La ejecución anterior usa otro diseño experimental")
    else:
        inicio = perf_counter()
        ajuste = ajustar()
        segundos_ajuste = perf_counter() - inicio
        parametros = ajuste["parametros_elegidos"]
        # Las semillas de la proyección también quedan fuera de la comparación final.
        piloto = [replicar(semilla, parametros)["segundos"] for semilla in AJUSTE[:3]]
        proyeccion = segundos_ajuste + sum(piloto) + len(EVALUACION) * mean(piloto)
        print(f"Ajuste: {parametros}. Proyección total: {proyeccion:.1f} s.", flush=True)
        if proyeccion > 15 * 60:
            raise RuntimeError("El barrido supera 15 min proyectados. Reduzca la malla o sus iteraciones.")
        evidencia = dict(diseno=diseno, ajuste=ajuste, segundos_ajuste=segundos_ajuste,
                         piloto=dict(semillas=list(AJUSTE[:3]), segundos=piloto,
                                     segundos_proyectados=proyeccion), parejas=[])
        guardar(ruta, evidencia)

    parejas = evidencia["parejas"]
    if [p["semilla"] for p in parejas] != list(EVALUACION[:len(parejas)]):
        raise ValueError("El archivo previo no contiene un prefijo de semillas de evaluación")
    parametros = evidencia["ajuste"]["parametros_elegidos"]
    for semilla in EVALUACION[len(parejas):]:
        parejas.append(replicar(semilla, parametros))
        guardar(ruta, evidencia)
        if len(parejas) % 20 == 0:
            print(f"Comparación: {len(parejas)}/{len(EVALUACION)} parejas.", flush=True)
    evidencia["resumen"] = resumir(parejas)
    guardar(ruta, evidencia)
    print(f"Comparación guardada en {ruta}")


if __name__ == "__main__":
    main()
