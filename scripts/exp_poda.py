"""E3. Compara la poda con el recorrido completo del mismo árbol."""

from pathlib import Path
from random import Random
from statistics import mean
from tempfile import TemporaryDirectory

from exp_comun import GAMMAS, REPLICAS, argumentos, escribir_csv, graficar

from oraculo_ada.algoritmos import backtracking
from oraculo_ada.espacio import Espacio
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico


CALIDADES = ("baja", "mediana", "alta")


def replicar(gamma, semilla, carpeta):
    opciones = (2, 2, 2, 1, 1)
    espacio = Espacio(opciones)
    oraculo = OraculoSintetico(5, 2, 24, gamma=gamma, semilla=semilla)
    hojas = [espacio.config_de_indice(i) for i in range(espacio.tamano)]
    hojas.sort(key=oraculo.precision_exacta)
    acumulado = peor = 1
    for k in opciones:
        acumulado *= k
        peor += acumulado

    def buscar(nombre, **parametros):
        ruta = carpeta / nombre / "bitacora.jsonl"
        medidor = Medidor(oraculo, peor * len(oraculo.datos), ruta, semilla=semilla)
        resultado = backtracking.buscar(medidor, espacio, oraculo.datos, parametros, Random(semilla))
        if not resultado.metricas["completo"]:
            raise RuntimeError("El recorrido debe terminar con el presupuesto del árbol completo")
        return resultado

    base = buscar("sin_poda", poda=False)
    if base.metricas["nodos_visitados"] != peor or base.consultas != peor * len(oraculo.datos):
        raise RuntimeError("El recorrido sin poda discrepa del peor caso")
    filas = []
    for calidad, inicial in zip(CALIDADES, (hojas[0], hojas[(len(hojas) - 1) // 2], hojas[-1])):
        resultado = buscar(calidad, incumbente=inicial)
        if resultado.precision_estimada != base.precision_estimada:
            raise RuntimeError("La poda eliminó un óptimo observado")
        nodos = resultado.metricas["nodos_visitados"]
        podas = resultado.metricas["nodos_podados"]
        filas.append(dict(semilla=semilla, gamma=gamma, calidad=calidad,
                          precision_esperada_inicial=oraculo.precision_exacta(inicial),
                          precision_observada_inicial=resultado.historial[0]["precision"],
                          precision_optima_observada=base.precision_estimada,
                          visitados=nodos, cortes=podas, peor_caso=peor,
                          fraccion_omitida=(peor - nodos) / peor, consultas=resultado.consultas,
                          consultas_sin_poda=base.consultas))
    return filas


def main():
    args = argumentos(__doc__).parse_args()
    filas = []
    with TemporaryDirectory() as carpeta:
        for i, gamma in enumerate(GAMMAS):
            for semilla in range(args.semilla, args.semilla + REPLICAS):
                filas.extend(replicar(gamma, semilla, Path(carpeta) / str(i) / str(semilla)))
            print(f"E3: gamma={gamma}", flush=True)
    escribir_csv(args.salida / "e3.csv", filas)
    figura, ejes, ruta = graficar(args.figuras, "e3", columnas=2)
    resumen = []
    for calidad in CALIDADES:
        for gamma in GAMMAS:
            grupo = [r for r in filas if r["calidad"] == calidad and r["gamma"] == gamma]
            resumen.append(dict(calidad=calidad, gamma=gamma, replicas=len(grupo),
                                fraccion_omitida=mean(r["fraccion_omitida"] for r in grupo),
                                visitados=mean(r["visitados"] for r in grupo),
                                peor_caso=grupo[0]["peor_caso"]))
        puntos = [r for r in resumen if r["calidad"] == calidad]
        for eje, campo in zip(ejes, ("fraccion_omitida", "visitados")):
            eje.plot(GAMMAS, [r[campo] for r in puntos], "o-", label=calidad)
    ejes[0].set(xlabel="γ", ylabel="Fracción media de nodos omitidos", ylim=(0, 1))
    ejes[1].axhline(resumen[0]["peor_caso"], color="black", ls="--", label="Sin poda")
    ejes[1].set(xlabel="γ", ylabel="Nodos visitados (media)")
    for eje in ejes:
        eje.legend(title="Incumbente inicial")
    escribir_csv(args.salida / "e3_resumen.csv", resumen)
    figura.savefig(ruta, dpi=150)


if __name__ == "__main__":
    main()
