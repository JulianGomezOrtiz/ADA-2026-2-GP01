"""E4. Contrasta la configuración final de coordenadas con sus vecinos y el óptimo."""

from pathlib import Path
from random import Random
from statistics import mean
from tempfile import TemporaryDirectory

from exp_comun import GAMMAS, REPLICAS, argumentos, escribir_csv, graficar

from oraculo_ada.algoritmos import coordenadas
from oraculo_ada.espacio import RANURAS, Espacio
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico


def replicar(gamma, semilla, ruta):
    n = 50
    espacio = Espacio((2,) * 5)
    oraculo = OraculoSintetico(5, 2, n, gamma=gamma, semilla=semilla)
    medidor = Medidor(oraculo, espacio.tamano * n, ruta, semilla=semilla)
    resultado = coordenadas.buscar(medidor, espacio, oraculo.datos,
                                   dict(n0=n, I=n + 1), Random(semilla))
    if resultado.metricas["parada"] != "pasada sin mejora":
        raise RuntimeError("Coordenadas debe llegar a una pasada sin mejora")
    config = resultado.config
    vecinos = [vecino for ranura in RANURAS for vecino in espacio.vecinos(config, ranura)]
    precision = oraculo.precision_exacta(config)
    _, optimo = oraculo.optimo_exacto()
    brecha = max(0, optimo - precision) / optimo
    local_esperado = all(oraculo.precision_exacta(v) <= precision + 1e-12 for v in vecinos)
    # Con n0 = n y dos opciones, la última pasada ya examinó todos estos vecinos.
    observadas = {espacio.indice_de_config(r["config"]): r["precision"] for r in resultado.historial}
    if any(observadas[espacio.indice_de_config(v)] > resultado.precision_estimada for v in vecinos):
        raise RuntimeError("La solución final tiene un vecino observado mejor")
    return dict(semilla=semilla, gamma=gamma, consultas=resultado.consultas,
                indice_inicial=espacio.indice_de_config(resultado.historial[0]["config"]),
                indice_final=espacio.indice_de_config(config),
                precision_observada=resultado.precision_estimada, precision_esperada=precision,
                optimo_esperado=optimo, brecha_relativa=brecha,
                suboptima=int(brecha > 1e-12), optimo_local_esperado=int(local_esperado),
                atrapada_en_optimo_local=int(local_esperado and brecha > 1e-12))


def main():
    args = argumentos(__doc__).parse_args()
    filas = []
    with TemporaryDirectory() as carpeta:
        for i, gamma in enumerate(GAMMAS):
            for semilla in range(args.semilla, args.semilla + REPLICAS):
                ruta = Path(carpeta) / str(i) / str(semilla) / "bitacora.jsonl"
                filas.append(replicar(gamma, semilla, ruta))
            print(f"E4: gamma={gamma}", flush=True)
    escribir_csv(args.salida / "e4.csv", filas)
    resumen = []
    for gamma in GAMMAS:
        grupo = [r for r in filas if r["gamma"] == gamma]
        resumen.append(dict(gamma=gamma, replicas=len(grupo),
                            tasa_suboptima=mean(r["suboptima"] for r in grupo),
                            tasa_atrapada=mean(r["atrapada_en_optimo_local"] for r in grupo),
                            brecha_relativa_media=mean(r["brecha_relativa"] for r in grupo)))
    escribir_csv(args.salida / "e4_resumen.csv", resumen)
    figura, ejes, ruta = graficar(args.figuras, "e4", columnas=2)
    for campo, etiqueta in (("tasa_suboptima", "Final subóptimo"),
                            ("tasa_atrapada", "Óptimo local subóptimo")):
        ejes[0].plot(GAMMAS, [r[campo] for r in resumen], "o-", label=etiqueta)
    ejes[0].set(xlabel="γ", ylabel="Fracción de réplicas", ylim=(0, 1.02))
    ejes[0].legend()
    ejes[1].plot(GAMMAS, [r["brecha_relativa_media"] for r in resumen], "o-")
    ejes[1].set(xlabel="γ", ylabel="Brecha relativa media", ylim=(0, 1.02))
    figura.savefig(ruta, dpi=150)


if __name__ == "__main__":
    main()
