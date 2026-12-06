"""Ejecuta los controles de halving y el contraejemplo local en CPU.

Todos los controles: python scripts/controles.py
Temperatura 0.0: python scripts/controles.py halving
Tres temperaturas: python scripts/controles.py halving-temperatura
Contraejemplo provisional: python scripts/controles.py recocido

--semilla fija el simulador, el orden del lote y las consultas del Medidor.
--salida elige la carpeta para controles.json con la traza de cada ronda.
"""

from argparse import ArgumentParser
from pathlib import Path
from random import Random
from time import perf_counter

from exp_comun import RAIZ, SEMILLA
from evidencia_f5 import guardar
from oraculo_ada.algoritmos import coordenadas, halving, recocido
from oraculo_ada.espacio import Espacio
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico, ResultadoSintetico
from oraculo_ada.teoria import T_halving


CONTROLES = {
    "halving": ((0.0,), 32768, 280376),
    "halving-temperatura": ((0.0, 0.3, 0.7), 98304, 841428),
}
UTILIDADES = ((1, 0), (0, 3))


class OraculoTabla:
    """Representa cada unidad de utilidad como un bloque de aciertos."""

    def evaluar(self, config, instancias, semilla):
        utilidad = UTILIDADES[config["rol"]][config["estrategia"]]
        trazas = [dict(id=i["id"], violo="tabla") for i in instancias if i["bloque"] >= utilidad]
        return ResultadoSintetico(1 - len(trazas) / len(instancias), trazas, len(instancias))


def contraejemplo(semilla):
    """Comprueba ambos recorridos desde (A1, B1) con la tabla provisional."""
    espacio = Espacio((2, 2, 1, 1, 1))
    inicial = espacio.config_de_indice(0)
    optimo = max(map(max, UTILIDADES))
    lote = [dict(id=i, bloque=i % optimo) for i in range(60)]
    n, B = len(lote), espacio.tamano * len(lote)
    oraculo = OraculoTabla()
    casos = (("coordenadas", coordenadas, dict(n0=n, I=2, orden=("rol", "estrategia"))),
             ("recocido", recocido, dict(n0=n, I=12, tau0=1.0, alfa=0.95)))
    metodos = {}
    inicio = perf_counter()
    for nombre, algoritmo, parametros in casos:
        inicio_metodo = perf_counter()
        resultado = algoritmo.buscar(Medidor(oraculo, B, None, semilla), espacio,
                                     lote, dict(parametros, inicial=inicial), Random(semilla))
        segundos = perf_counter() - inicio_metodo
        estado = (f"A{resultado.config['rol'] + 1}", f"B{resultado.config['estrategia'] + 1}")
        utilidad = round(resultado.precision_estimada * optimo)
        metodos[nombre] = dict(estado_final=estado, utilidad=utilidad, segundos=segundos,
                               consultas_unicas=resultado.consultas, parametros=parametros,
                               traza=resultado.decisiones, evaluaciones=resultado.historial)
    coord, reco = (metodos[nombre] for nombre, _, _ in casos)
    ok = (coord["estado_final"] == ("A1", "B1") and coord["utilidad"] == 1
          and reco["estado_final"] == ("A2", "B2") and reco["utilidad"] == optimo)
    return dict(control="recocido", provisional=True, semilla=semilla, B=B, n=n,
                tabla=UTILIDADES, filas=("A1", "A2"), columnas=("B1", "B2"),
                estado_inicial=("A1", "B1"), esperado="1 / 3",
                obtenido=f"{coord['utilidad']} / {reco['utilidad']}",
                estado="OK" if ok else "FALLA", segundos=perf_counter() - inicio,
                traza=metodos)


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
    opciones = (*CONTROLES, "recocido")
    parser.add_argument("control", nargs="?", choices=opciones)
    parser.add_argument("--semilla", type=int, default=SEMILLA)
    parser.add_argument("--salida", type=Path, default=RAIZ / "resultados" / "segunda-entrega")
    args = parser.parse_args()
    if args.semilla < 0:
        parser.error("--semilla debe ser no negativa")

    nombres = (args.control,) if args.control else opciones
    filas = []
    ruta = args.salida / "controles.json"
    print(f"{'Control':<22} {'Esperado':>9} {'Obtenido':>9}  Estado", flush=True)
    for nombre in nombres:
        fila = contraejemplo(args.semilla) if nombre == "recocido" else ejecutar(nombre, args.semilla)
        filas.append(fila)
        guardar(ruta, dict(semilla=args.semilla, controles=filas))
        print(f"{nombre:<22} {fila['esperado']:>9} {fila['obtenido']:>9}  {fila['estado']}",
              flush=True)

    print(f"Evidencia guardada en {ruta}")
    return int(any(fila["estado"] == "FALLA" for fila in filas))


if __name__ == "__main__":
    raise SystemExit(main())
