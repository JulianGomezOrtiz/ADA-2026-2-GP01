"""Genera entregas y trazas sintéticas de la segunda entrega en CPU."""

from argparse import ArgumentParser
import json
from pathlib import Path
from random import Random
from tempfile import NamedTemporaryFile

from exp_comun import RAIZ, SEMILLA
from evidencia_f5 import GRUPO, SEMANA, guardar
from oraculo_ada.algoritmos import backtracking, coordenadas, halving, recocido, reparto
from oraculo_ada.espacio import RANURAS, Espacio
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico


SALIDA = RAIZ / "resultados" / "segunda-entrega"
TEMPERATURAS = (0.0, 0.3, 0.7)
GAMMA = 0.15


def guardar_log(ruta, filas):
    """Publica un JSONL íntegro con una fila por decisión o tirada."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", newline="\n", dir=ruta.parent,
                            delete=False) as temporal:
        for fila in filas:
            temporal.write(json.dumps(fila, ensure_ascii=False, allow_nan=False) + "\n")
    Path(temporal.name).replace(ruta)


def rondas_halving(resultado, espacio):
    """Une las decisiones de la eliminatoria con las precisiones observadas."""
    precisiones = {(r["ronda"], espacio.indice_de_config(r["config"])): r["precision"]
                  for r in resultado.historial}
    for ronda in resultado.decisiones:
        ids = [espacio.indice_de_config(config) for config in ronda["sobreviven"]]
        yield dict(ronda=ronda["ronda"], candidatos=ronda["candidatos"], n_r=ronda["n"],
                   evaluaciones_brutas=ronda["bruto"], descartados=ronda["candidatos"] - len(ids),
                   sobrevivientes=[dict(id=i, precision=precisiones[ronda["ronda"], i]) for i in ids])


def pasos_coordenadas(resultado):
    """Muestra los aciertos del filtro y del lote completo por separado."""
    for paso in resultado.decisiones:
        ranura = paso["ranura"]
        completas = {r["config"][ranura]: r["aciertos"] for r in paso["comparadas"]}
        opciones = [dict(opcion=r["config"][ranura], aciertos_filtro=r["aciertos"],
                         aciertos_lote=completas.get(r["config"][ranura])) for r in paso["filtrados"]]
        elegida = paso["elegida"]
        empate = (elegida == paso["incumbente"] and
                  sum(aciertos == completas[elegida] for aciertos in completas.values()) > 1)
        yield dict(pasada=paso["pasada"], ranura=ranura, opciones=opciones, elegida=elegida,
                   incumbente=paso["incumbente"],
                   motivo="empate conservando la incumbente" if empate else "mejor precisión")


def generar(semilla, salida):
    """Ejecuta las piezas con un Medidor independiente para cada método."""
    def ejecutar(modulo, espacio, oraculo, lote, B, parametros, **opciones):
        resultado = modulo.buscar(Medidor(oraculo, B, None, semilla), espacio, lote,
                                  parametros, Random(semilla), **opciones)
        if resultado.config is None:
            raise RuntimeError(f"{modulo.__name__} no obtuvo una configuración")
        return resultado

    def entrega(resultado, algoritmo, variante, log, parametros, **fijas):
        return dict(grupo=GRUPO, semana=SEMANA, config=dict(resultado.config, **fijas),
                    metadatos=dict(algoritmo=algoritmo, variante=variante, oraculo="sintetico",
                                   semilla=semilla, consultas_usadas=resultado.consultas,
                                   precision_estimada=resultado.precision_estimada,
                                   parametros=parametros, ruta_log=f"logs/{log}.jsonl"))

    logs, entregas = salida / "logs", salida / "entregas"
    espacio = Espacio()
    espacio_temp = Espacio(temperaturas=TEMPERATURAS)
    oraculo = OraculoSintetico.perfil_real(gamma=GAMMA, semilla=semilla)
    lote = oraculo.datos
    n = len(lote)

    pool = [dict(config, temperatura=t) for config in espacio.muestra(32, Random(semilla))
            for t in TEMPERATURAS]
    parametros = dict(modo="guia", n0=1, n=n)
    B = len(pool) * n
    resultado = ejecutar(halving, espacio_temp, oraculo, lote, B, dict(parametros, pool=pool))
    log = "halving_temperatura"
    guardar_log(logs / f"{log}.jsonl", rondas_halving(resultado, espacio_temp))
    diseno = dict(parametros, B=B, gamma=GAMMA, temperaturas=TEMPERATURAS,
                  ids_pool=sorted(map(espacio_temp.indice_de_config, pool)))
    guardar(entregas / "entrega_eliminacion_sucesiva_temperatura.json",
            entrega(resultado, "eliminacion_sucesiva", "temperatura", log, diseno))

    B = 3736
    inicial = espacio.muestra(1, Random(semilla))[0]
    parametros = dict(n0=50, I=2, inicial=inicial)
    resultado = ejecutar(coordenadas, espacio, oraculo, lote, B, parametros)
    guardar_log(logs / "coordenadas.jsonl", pasos_coordenadas(resultado))
    base = entrega(resultado, "coordenadas", "base", "coordenadas",
                   dict(parametros, B=B, n=n, gamma=GAMMA, orden=RANURAS))

    parametros = dict(n0=50, I=120, tau0=0.02, alfa=0.90, inicial=inicial)
    pasos = []
    resultado = ejecutar(recocido, espacio, oraculo, lote, B, parametros, registrar=pasos.append)
    guardar_log(logs / "recocido.jsonl", pasos)
    variante = entrega(resultado, "coordenadas", "recocido", "recocido",
                       dict(parametros, B=B, n=n, gamma=GAMMA))
    guardar(entregas / "entrega_coordenadas_recocido.json", dict(variante, comparacion=base))

    pool = espacio.muestra(8, Random(semilla))
    lote_reparto = lote[:32]
    B = 64
    diseno = dict(B=B, n=len(lote_reparto), gamma=GAMMA,
                  ids_pool=sorted(map(espacio.indice_de_config, pool)),
                  instancias=[instancia["id"] for instancia in lote_reparto])
    repartos = {}
    for modo in ("uniforme", "ucb1"):
        tiradas = []
        resultado = ejecutar(reparto, espacio, oraculo, lote_reparto, B,
                             dict(modo=modo, pool=pool), registrar=tiradas.append)
        guardar_log(logs / f"{modo}.jsonl", tiradas)
        repartos[modo] = entrega(resultado, "reparto", modo, modo, dict(diseno, modo=modo))
    guardar(entregas / "entrega_reparto_ucb1.json", dict(repartos["ucb1"], comparacion=repartos["uniforme"]))

    k, m, n = 4, 4, 40
    orden = RANURAS[:m]
    espacio_reducido = Espacio((k,) * m + (1,))
    reducido = OraculoSintetico(m=m, k=k, n=n, gamma=0.0, semilla=semilla)
    B = n * sum(k ** profundidad for profundidad in range(m + 1))
    nodos = []
    resultado = ejecutar(backtracking, espacio_reducido, reducido, reducido.datos, B,
                         dict(orden=orden), registrar=nodos.append)
    if not resultado.metricas["completo"]:
        raise RuntimeError("El recorrido de referencia quedó incompleto")
    camino = [dict(temperatura=0.0, **{r: resultado.config[r] for r in orden[:profundidad]})
              for profundidad in range(m + 1)]
    nodos.append(dict(tipo="resumen", nodos_visitados=resultado.metricas["nodos_visitados"],
                      nodos_podados=resultado.metricas["nodos_podados"], camino_optimo=camino,
                      precision_optima_observada=resultado.precision_estimada, consultas=resultado.consultas))
    guardar_log(logs / "backtracking.jsonl", nodos)
    diseno = dict(B=B, n=n, k=k, m=m, orden=orden, gamma=0.0, poda=True, cierre_fijo=0)
    guardar(entregas / "entrega_backtracking_referencia.json",
            entrega(resultado, "backtracking", "referencia", "backtracking", diseno, cierre=0))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--semilla", type=int, default=SEMILLA)
    parser.add_argument("--salida", type=Path, default=SALIDA)
    args = parser.parse_args()
    if args.semilla < 0:
        parser.error("--semilla debe ser no negativa")
    generar(args.semilla, args.salida)
    print(f"Trazas y entregas sintéticas guardadas en {args.salida}")


if __name__ == "__main__":
    main()
