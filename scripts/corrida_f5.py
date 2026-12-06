"""Ejecuta las etapas de F5 en procesos separados del kernel de Colab."""

from argparse import ArgumentParser
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from math import floor, isfinite
from pathlib import Path
from random import Random
import re
import sys
from tempfile import mkdtemp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from evidencia_f5 import (GRUPO, ORIGEN, PENDIENTE, RAIZ, RUN_ID, SEMANA, SoloRegistro,
                          ValidacionCompleta, copiar, empaquetar, fijar, guardar, leer,
                          particiones, recuperar, reportar)
from oraculo_ada.algoritmos import backtracking, halving, reparto
from oraculo_ada.espacio import CAMPOS, Espacio
from oraculo_ada.medidor import Medidor, _bloquear
from oraculo_ada.teoria import T_halving


SEMILLA = 1
SEMILLA_MEZCLA = 20261204
POOL = 256
N0 = 2
B_CALIBRACION_GPU = 16
B_REPARTO = 80


def base_real(destino):
    """Recupera las mediciones de la primera sesión, incluida la memoria del modelo."""
    busqueda, visible = particiones(RAIZ)
    datos = (RAIZ / "datos_visibles.json").read_bytes().replace(b"\r\n", b"\n")
    campana = leer(ORIGEN / "campana.json")
    huellas = {sha256(b).hexdigest() for b in (datos, datos.replace(b"\n", b"\r\n"))}
    if campana["datos_sha256"] not in huellas or campana["semilla_consulta"] != SEMILLA:
        raise ValueError("La campaña original se hizo con otros datos o semilla")
    validacion = recuperar(destino, ORIGEN, busqueda, visible)
    calibracion = leer(ORIGEN / "calibracion.json")
    notebook = RAIZ / "notebooks" / "ejecutados" / "Busqueda_Final.ipynb"
    registro = leer(notebook)
    mensajes = "".join("".join(o.get("text", [])) for c in registro["cells"]
                       for o in c.get("outputs", []))
    memoria = re.search(re.escape(campana["modelo"]) + r"  VRAM: ([\d.]+) GB", mensajes)
    calibracion = dict(calibracion, run_origen=campana["run_id"],
                       vram_modelo_GB=float(memoria[1]) if memoria else PENDIENTE,
                       vram_pico_generacion_bytes=PENDIENTE,
                       fuente_vram_modelo=notebook.relative_to(RAIZ).as_posix())
    fijar(destino / "calibracion.json", calibracion)
    print(f"Validación visible recuperada: {validacion['aciertos']}/{validacion['n']} "
          f"({validacion['precision']:.1%}). Evalúa la configuración congelada sobre datos "
          "visibles reservados. La prueba privada del docente se realiza por separado.")
    return busqueda, calibracion


def capacidad(horas, segundos):
    """Reserva una quinta parte de la ventana para variación y otros costos."""
    if not isfinite(horas) or horas < 0:
        raise ValueError("La ventana GPU debe ser finita y no negativa")
    return floor(0.8 * horas * 3600 / segundos)


def presupuestos(calibracion, n, n_visible, ajustes=None):
    ajustes = ajustes or {}
    return dict(run_id=RUN_ID, coordenadas=calibracion["B_coordenadas"], validacion=n_visible,
                calibracion_reutilizada=calibracion["consultas"],
                calibracion_gpu=ajustes.get("B_calibracion", PENDIENTE),
                halving=ajustes.get("B_halving", PENDIENTE),
                backtracking=ajustes.get("B_backtracking", PENDIENTE),
                reparto_simulador_por_metodo=B_REPARTO,
                halving_pool_maximo=POOL, halving_n0=N0,
                halving_cota_bruta=T_halving(POOL, N0, n, "bruto"),
                halving_cota_incremental=T_halving(POOL, N0, n, "incremental"),
                segundos_por_consulta_f3=calibracion["segundos_por_consulta"])


def comparar_reparto(destino, simulador, espacio):
    """Ejecuta ambos repartos con lote, pool y tope iguales en el simulador."""
    pool = espacio.muestra(min(4, espacio.tamano), Random(SEMILLA_MEZCLA))
    optimo = simulador.optimo_exacto()[1]
    resultados = {}
    for modo in ("uniforme", "ucb1"):
        carpeta = destino / "reparto_simulador" / modo
        ruta = carpeta / "resultado.json"
        if not ruta.exists():
            medidor = Medidor(simulador, B_REPARTO, carpeta / "bitacora.jsonl", semilla=SEMILLA)
            parametros = dict(pool=pool, modo=modo, precision_exacta=simulador.precision_exacta,
                              precision_optima=optimo)
            resultado = reparto.buscar(medidor, espacio, simulador.datos, parametros, Random(SEMILLA_MEZCLA))
            guardar(ruta, asdict(resultado))
        resultados[modo] = leer(ruta)
    return resultados


class MedirPico:
    """Anota el pico de VRAM antes de confirmar el lote en el Medidor."""

    def __init__(self, oraculo, cuda, ruta):
        self.oraculo, self.cuda, self.ruta = oraculo, cuda, ruta

    def evaluar(self, config, instancias, semilla):
        self.cuda.reset_peak_memory_stats()
        medida = self.oraculo.evaluar(config, instancias, semilla=semilla)
        anterior = leer(self.ruta) if self.ruta.exists() else 0
        guardar(self.ruta, max(anterior, self.cuda.max_memory_allocated()))
        return medida


def calibrar_gpu(destino, oraculo, bitacora, anteriores, busqueda, config, cuda):
    ruta = destino / "calibracion_gpu.json"
    if ruta.exists():
        return leer(ruta)
    lote = list(busqueda)
    Random(SEMILLA_MEZCLA).shuffle(lote)
    lote = lote[:B_CALIBRACION_GPU]
    memoria = destino / "calibracion_gpu_memoria.json"
    medidor = Medidor(MedirPico(oraculo, cuda, memoria), anteriores + len(lote), bitacora, semilla=SEMILLA)
    medidor.evaluar(config, lote)
    consultas = medidor.consultas_usadas - anteriores
    registros = [r for r in medidor.historial if r["tipo"] == "resultado" and r["config"] == config]
    segundos = sum(r["segundos"] for r in registros)
    resultado = dict(consultas=consultas, config=config, semilla=SEMILLA, ids=[i["id"] for i in lote],
                     segundos=segundos, segundos_por_consulta=segundos / consultas,
                     vram_pico_generacion_bytes=leer(memoria), gpu=cuda.get_device_name())
    guardar(ruta, resultado)
    return resultado


def ejecutar_secundarias(destino, busqueda, calibracion, horas_halving, horas_backtracking):
    """Mantiene una sola bitácora real y fija cada tope antes de gastar la etapa."""
    carpeta = destino / "busqueda_secundaria"
    carpeta.mkdir(exist_ok=True)
    with _bloquear(carpeta / "etapas.lock"):
        return _secundarias(destino, carpeta, busqueda, calibracion, horas_halving, horas_backtracking)


def _secundarias(destino, carpeta, busqueda, calibracion, horas_halving, horas_backtracking):
    bitacora = carpeta / "bitacora.jsonl"
    cache = carpeta / "cache_oraculo.json"
    for nombre in (bitacora.name, cache.name, "trazas.jsonl"):
        copiar(ORIGEN / "coordenadas" / nombre, carpeta / nombre)
    origen = Medidor(SoloRegistro(), 0, ORIGEN / "coordenadas" / bitacora.name, semilla=SEMILLA)
    anteriores = origen.consultas_usadas
    espacio = Espacio()
    usados = {espacio.indice_de_config(r["config"]) for r in origen.historial if r["tipo"] == "reserva"}
    indices = [i for i in range(espacio.tamano) if i not in usados]
    pool = [espacio.config_de_indice(i) for i in Random(SEMILLA_MEZCLA).sample(indices, POOL)]
    segundos_f3 = calibracion["segundos_por_consulta"]
    if max(capacidad(horas_halving, segundos_f3), capacidad(horas_backtracking, segundos_f3)) < B_CALIBRACION_GPU:
        raise ValueError("La ventana GPU indicada no cubre la calibración")
    fijar(destino / "ventana_gpu.json", dict(halving=horas_halving, backtracking=horas_backtracking))
    ruta_ajustes = destino / "ajustes_gpu.json"
    if ruta_ajustes.exists():
        ajustes = leer(ruta_ajustes)
    else:
        ajustes = None

    def abrir_oraculo():
        import torch
        sys.path.insert(0, str(RAIZ))
        from ayudas import cargar_modelo
        from oraculo import Oraculo

        return Oraculo(cargar_modelo("qwen17b"), busqueda, cache=str(cache), lote=8), torch.cuda

    oraculo = None
    if ajustes is None:
        oraculo, cuda = abrir_oraculo()
        gpu = calibrar_gpu(destino, oraculo, bitacora, anteriores, busqueda, pool[0], cuda)
        segundos = max(segundos_f3, gpu["segundos_por_consulta"])
        b_cal = gpu["consultas"]
        margen_h = max(0, capacidad(horas_halving, segundos) - b_cal)
        margen_b = max(0, capacidad(horas_backtracking, segundos) - (b_cal if not horas_halving else 0))
        candidatos = max((p for p in range(2, POOL + 1)
                          if T_halving(p, N0, len(busqueda), "incremental") <= margen_h), default=0)
        b_h = T_halving(candidatos, N0, len(busqueda), "incremental") if candidatos else 0
        ajustes = dict(B_calibracion=b_cal, B_halving=b_h, B_backtracking=min(margen_b, 1500),
                       candidatos=candidatos, segundos_presupuesto=segundos,
                       semilla_mezcla=SEMILLA_MEZCLA, semilla_consulta=SEMILLA)
        fijar(ruta_ajustes, ajustes)

    inicio = anteriores + ajustes["B_calibracion"]
    config = leer(destino / "seleccion.json")["config"]
    subespacio = espacio.subespacio({r: [config[r], (config[r] + 1) % 8] if r in ("estilo", "cierre")
                                    else [config[r]] for r in CAMPOS})
    etapas = (
        (halving, espacio, dict(pool=pool[:ajustes["candidatos"]], n0=N0, modo="incremental")),
        (backtracking, subespacio, dict(incumbente=config, poda=True)),
    )
    for modulo, espacio_etapa, parametros in etapas:
        etapa = modulo.__name__.rsplit(".", 1)[-1]
        presupuesto = ajustes[f"B_{etapa}"]
        ruta = destino / etapa / "resultado.json"
        if not presupuesto:
            print(f"{etapa}: {PENDIENTE}")
            continue
        if not ruta.exists():
            if oraculo is None:
                oraculo, _ = abrir_oraculo()
            medidor = Medidor(oraculo, inicio + presupuesto, bitacora, semilla=SEMILLA)
            resultado = asdict(modulo.buscar(medidor, espacio_etapa, busqueda, parametros, Random(SEMILLA_MEZCLA)))
            resultado["consultas_nuevas"] = resultado["consultas"] - inicio
            if etapa == "halving":
                resultado["metricas"]["consultas_nuevas"] = resultado["consultas_nuevas"]
            guardar(ruta, resultado)
        resultado = leer(ruta)
        inicio = resultado["consultas"]
        print(f"{etapa}: {resultado['consultas_nuevas']}/{presupuesto} consultas nuevas. "
              f"Mejor configuración encontrada: {resultado['config']}")
    return ajustes


def evaluar_entrega(entrega, directorios, resultados):
    """Usa la prueba del docente cuando está disponible y conserva la evidencia visible."""
    datos_entrega = leer(entrega)
    config = datos_entrega["config"]
    Espacio().indice_de_config(config)
    if datos_entrega["grupo"] != GRUPO or datos_entrega["semana"] != SEMANA:
        raise ValueError("Se requiere la entrega final de GP01, semana 11")
    nombres = ("datos_privados.json", "test_privado.json", "datos_evaluacion.json", "evaluacion.json", "test.json")
    privado = next((d / nombre for d in directorios for nombre in nombres if (d / nombre).is_file()), None)
    if privado is None:
        busqueda, visible = particiones(RAIZ)
        medida = recuperar(resultados, ORIGEN, busqueda, visible)
        if config != medida["config"]:
            raise ValueError("La entrega cargada difiere de la selección validada")
        print("Validación visible recuperada de la bitácora de la búsqueda final.")
    else:
        sys.path.insert(0, str(RAIZ))
        from ayudas import cargar_datos, cargar_modelo
        from ifbench.instructions_registry import INSTRUCTION_DICT
        from oraculo import Oraculo

        instancias = cargar_datos(privado)
        if not instancias or len({i["id"] for i in instancias}) != len(instancias):
            raise ValueError("Los datos privados necesitan identificadores únicos y al menos una instancia")
        lote = resultados / "privada" / sha256(privado.read_bytes()).hexdigest()[:16]
        lote.mkdir(parents=True, exist_ok=True)
        carpeta = Path(mkdtemp(prefix="ejecucion-", dir=lote))
        fijar(carpeta / "entrega.json", datos_entrega)
        oraculo = Oraculo(cargar_modelo("qwen17b"), instancias, validacion=instancias,
                          cache=None, lote=8, registros=[INSTRUCTION_DICT])
        medidor = Medidor(ValidacionCompleta(oraculo), len(instancias), carpeta / "bitacora.jsonl", semilla=SEMILLA)
        resultado = medidor.evaluar(config, oraculo.validacion)
        medida = dict(n=resultado.n, precision=resultado.precision, aciertos=resultado.n - len(resultado.trazas),
                      familias=dict(Counter(t["violo"] for t in resultado.trazas)))
        guardar(carpeta / "resultado.json", medida)
        print(f"Evaluación privada del docente: {privado.name}")
        print(f"Resultados: {carpeta}")
        print(f"Familias registradas en las trazas: {medida['familias']}")
    print(f"{datos_entrega['grupo']} · semana {datos_entrega['semana']} · {config}")
    print(f"Precisión: {medida['aciertos']}/{medida['n']} ({medida['precision']:.2%})")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("etapa", choices=("base", "secundarias", "reportes", "zip", "evaluar"))
    parser.add_argument("destino", type=Path)
    parser.add_argument("--horas-halving", type=float, default=0.0)
    parser.add_argument("--horas-backtracking", type=float, default=0.0)
    parser.add_argument("--entrega", type=Path, default=RAIZ / "entrega.json")
    parser.add_argument("--buscar-privados", type=Path, action="append", default=[])
    args = parser.parse_args()
    destino = args.destino.resolve()
    if args.etapa == "evaluar":
        evaluar_entrega(args.entrega, [*args.buscar_privados, args.entrega.parent, RAIZ], destino)
        return
    if args.etapa == "zip":
        empaquetar(destino)
        return

    busqueda, calibracion = base_real(destino)
    ruta_ajustes = destino / "ajustes_gpu.json"
    if args.etapa == "secundarias":
        horas = (args.horas_halving, args.horas_backtracking)
        for hora in horas:
            capacidad(hora, calibracion["segundos_por_consulta"])
        if any(horas):
            ejecutar_secundarias(destino, busqueda, calibracion, *horas)
        from oraculo_ada.sintetico import OraculoSintetico

        simulador = OraculoSintetico(5, 2, 50, gamma=0.1, semilla=SEMILLA_MEZCLA)
        resultados = comparar_reparto(destino, simulador, Espacio((2,) * 5))
        print("Demostración sintética de reparto:", {m: r["consultas"] for m, r in resultados.items()})
    if args.etapa == "reportes":
        reportar(destino, ORIGEN, busqueda)
    ajustes = leer(ruta_ajustes) if ruta_ajustes.exists() else None
    guardar(destino / "configs" / "presupuestos.json", presupuestos(calibracion, len(busqueda), 87, ajustes))


if __name__ == "__main__":
    main()
