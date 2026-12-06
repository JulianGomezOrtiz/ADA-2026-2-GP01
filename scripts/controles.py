"""Ejecuta los controles de halving en CPU con el oráculo sintético.

Ambos controles: python scripts/controles.py
Temperatura 0.0: python scripts/controles.py halving
Tres temperaturas: python scripts/controles.py halving-temperatura

--semilla fija el simulador, el orden del lote y las consultas del Medidor.
--salida elige la carpeta para controles.json con la traza de cada ronda.
"""

from argparse import ArgumentParser
from pathlib import Path
from random import Random
from time import perf_counter

from exp_comun import RAIZ, SEMILLA
from evidencia_f5 import guardar
from oraculo_ada.algoritmos import halving
from oraculo_ada.espacio import Espacio
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico
from oraculo_ada.teoria import T_halving


CONTROLES = {
    "halving": ((0.0,), 32768, 280376),
    "halving-temperatura": ((0.0, 0.3, 0.7), 98304, 841428),
}


def ejecutar(nombre, semilla):
    """Coteja el contador bruto de la búsqueda, su historial y la fórmula."""
    temperaturas, tamano_esperado, esperado = CONTROLES[nombre]
    espacio = Espacio(temperaturas=temperaturas)
    oraculo = OraculoSintetico.perfil_real(semilla=semilla)
    n0, n = 1, len(oraculo.datos)
    inicio = perf_counter()
    medidor = Medidor(oraculo, espacio.tamano * n, None, semilla)
    resultado = halving.buscar(medidor, espacio, oraculo.datos,
                               {"modo": "guia", "n0": n0, "n": n}, Random(semilla))
    segundos = perf_counter() - inicio

    obtenido = resultado.metricas["costo_bruto"]
    observado = sum(evaluacion["n"] for evaluacion in resultado.historial)
    teorico = T_halving(espacio.tamano, n0, n, "guia")
    ok = (espacio.tamano == tamano_esperado and n == 100
          and resultado.metricas["parada"] == "eliminatoria completada"
          and obtenido == observado == teorico == esperado)
    traza = [dict(ronda=r["ronda"], n=r["n"], candidatos=r["candidatos"],
                  sobreviven=len(r["sobreviven"]), mejor_config=r["sobreviven"][0],
                  bruto=r["bruto"], incremental=r["incremental"])
             for r in resultado.decisiones]
    return dict(control=nombre, semilla=semilla, temperaturas=temperaturas,
                candidatos=espacio.tamano, n0=n0, n=n, esperado=esperado, obtenido=obtenido,
                observado_en_historial=observado, teorico=teorico,
                estado="OK" if ok else "FALLA", segundos=segundos,
                consultas_unicas=resultado.consultas,
                mejor_config=resultado.config, precision_estimada=resultado.precision_estimada,
                traza=traza)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("control", nargs="?", choices=tuple(CONTROLES))
    parser.add_argument("--semilla", type=int, default=SEMILLA)
    parser.add_argument("--salida", type=Path, default=RAIZ / "resultados" / "segunda-entrega")
    args = parser.parse_args()
    if args.semilla < 0:
        parser.error("--semilla debe ser no negativa")

    nombres = (args.control,) if args.control else CONTROLES
    filas = []
    ruta = args.salida / "controles.json"
    print(f"{'Control':<22} {'Esperado':>9} {'Obtenido':>9}  Estado", flush=True)
    for nombre in nombres:
        fila = ejecutar(nombre, args.semilla)
        filas.append(fila)
        guardar(ruta, dict(semilla=args.semilla, controles=filas))
        print(f"{nombre:<22} {fila['esperado']:>9} {fila['obtenido']:>9}  {fila['estado']}",
              flush=True)

    print(f"Evidencia guardada en {ruta}")
    return int(any(fila["estado"] == "FALLA" for fila in filas))


if __name__ == "__main__":
    raise SystemExit(main())
