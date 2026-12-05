"""Reconstruye la entrega y los reportes desde las evaluaciones registradas."""

from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

from oraculo_ada.espacio import CAMPOS, Espacio
from oraculo_ada.medidor import Medidor


RAIZ = Path(__file__).resolve().parents[1]
ORIGEN = RAIZ / "resultados" / "f3-coordenadas"
RUN_ID = "f5-final"
PENDIENTE = f"PENDIENTE (run {RUN_ID})"
GRUPO = "GP01"
SEMANA = 11


def leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def guardar(ruta, datos):
    """Publica el JSON completo en el mismo sistema de archivos."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=ruta.parent,
                            delete=False) as temporal:
        json.dump(datos, temporal, indent=2, ensure_ascii=False, allow_nan=False)
        temporal.write("\n")
        temporal.flush()
        os.fsync(temporal.fileno())
    os.replace(temporal.name, ruta)


def fijar(ruta, datos):
    """Conserva el registro de una decisión al reanudar la campaña."""
    if ruta.exists():
        if leer(ruta) != datos:
            raise ValueError(f"La evidencia existente difiere de {ruta}")
    else:
        guardar(ruta, datos)


def copiar(ruta, destino):
    if destino.exists():
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destino.parent, delete=False) as temporal, ruta.open("rb") as fuente:
        shutil.copyfileobj(fuente, temporal)
        temporal.flush()
        os.fsync(temporal.fileno())
    os.replace(temporal.name, destino)


def huella(datos):
    texto = json.dumps(datos, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(texto.encode("utf-8")).hexdigest()


def particiones(raiz):
    datos = leer(raiz / "datos_visibles.json")
    busqueda = [x for x in datos if x["split"] == "busqueda"]
    validacion = [x for x in datos if x["split"] == "validacion"]
    if (len(busqueda), len(validacion)) != (100, 87):
        raise ValueError("El archivo visible cambió de particiones")
    return busqueda, validacion


class SoloRegistro:
    """Falla si una reconstrucción intenta pedir una generación nueva."""

    def evaluar(self, config, instancias, semilla):
        raise ValueError("Faltan consultas confirmadas en la evidencia original")


class ValidacionCompleta:
    """Adapta la validación del curso al protocolo del Medidor."""

    def __init__(self, oraculo):
        self.oraculo = oraculo

    def evaluar(self, config, instancias, semilla):
        oraculo = self.oraculo
        if [x["id"] for x in instancias] != [x["id"] for x in oraculo.validacion]:
            raise ValueError("La validación requiere el lote completo y en el orden del oráculo")
        return oraculo.validar(config, n=None, semilla=semilla)


def reconstruir_validacion(destino, origen, busqueda, visible):
    """Coteja selección, entrega y validación con las reservas y trazas reales."""
    seleccion = leer(destino / "seleccion.json")
    firma = seleccion.pop("sha256")
    if firma != huella(seleccion) or seleccion["run_id"] != RUN_ID:
        raise ValueError("La selección congelada tiene una huella incorrecta")
    config = seleccion["config"]
    Espacio().indice_de_config(config)
    if any(type(config[campo]) is not int for campo in CAMPOS[:-1]):
        raise ValueError("Los índices de la configuración deben ser enteros")
    base = leer(origen / "seleccion_congelada.json")
    if seleccion != dict(base, run_id=RUN_ID, run_origen=base["run_id"]):
        raise ValueError("La selección difiere de la congelada antes de la validación real")
    if leer(destino / "entrega.json") != dict(grupo=GRUPO, semana=SEMANA, config=config):
        raise ValueError("entrega.json difiere de la selección o de los datos del grupo")

    informe = leer(origen / "coordenadas" / "resultado.json")
    calibracion = leer(origen / "calibracion.json")
    semilla = leer(origen / "campana.json")["semilla_consulta"]
    b_busqueda = origen / "coordenadas" / "bitacora.jsonl"
    busqueda_medida = Medidor(SoloRegistro(), 0, b_busqueda, semilla=semilla)
    medida = busqueda_medida.evaluar(config, busqueda)
    completas = [r["precision"] for r in informe["historial"] if r["n"] == len(busqueda)]
    if (informe["config"] != config or medida.precision != base["precision_busqueda"]
            or max(completas) != medida.precision or medida.precision != informe["precision_estimada"]
            or busqueda_medida.consultas_usadas != base["consultas_busqueda"]
            or not base["consultas_busqueda"] == informe["consultas"] <= calibracion["B_coordenadas"]):
        raise ValueError("La bitácora de búsqueda difiere de la selección")

    b_validacion = origen / "validacion" / "bitacora.jsonl"
    medidor = Medidor(SoloRegistro(), 0, b_validacion, semilla=semilla)
    registros = medidor.historial
    if ([r["tipo"] for r in registros] != ["reserva", "resultado"]
            or any(r["config"] != config or r["semilla"] != semilla
                   or set(r["ids"]) != {i["id"] for i in visible} for r in registros)):
        raise ValueError("La bitácora debe documentar la validación completa de la selección")
    medida = medidor.evaluar(config, visible)
    original = dict(run_id=base["run_id"], config=config, semilla=semilla, n=medida.n,
                    aciertos=medida.n - len(medida.trazas), precision=medida.precision,
                    consultas=medidor.consultas_usadas)
    if original != leer(origen / "validacion.json"):
        raise ValueError("El resumen de validación difiere de la bitácora y las trazas")
    return dict(original, run_id=RUN_ID, run_origen=original["run_id"], seleccion_sha256=firma)


def recuperar(destino, origen, busqueda, visible):
    """Recupera la campaña ya validada y registra su procedencia."""
    base = leer(origen / "seleccion_congelada.json")
    seleccion = dict(base, run_id=RUN_ID, run_origen=base["run_id"])
    fijar(destino / "seleccion.json", dict(seleccion, sha256=huella(seleccion)))
    fijar(destino / "entrega.json", dict(grupo=GRUPO, semana=SEMANA, config=base["config"]))
    verificacion = reconstruir_validacion(destino, origen, busqueda, visible)
    fijar(destino / "validacion.json", verificacion)
    for nombre in ("campana.json", "calibracion.json", "seleccion_congelada.json", "validacion.json",
                   "coordenadas/resultado.json"):
        fijar(destino / "origen" / nombre, leer(origen / nombre))
    for etapa in ("coordenadas", "validacion"):
        for nombre in ("bitacora.jsonl", "trazas.jsonl"):
            copiar(origen / etapa / nombre, destino / "origen" / etapa / nombre)
    return verificacion


def escribir_csv(ruta, columnas, filas):
    with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=ruta.parent,
                            delete=False) as temporal:
        escritor = csv.DictWriter(temporal, fieldnames=columnas, extrasaction="ignore")
        escritor.writeheader()
        escritor.writerows(filas)
    os.replace(temporal.name, ruta)


def reportar(destino, origen, busqueda):
    """Publica cada evaluación, las decisiones por ranura y la curva comparable."""
    coordenadas = leer(origen / "coordenadas" / "resultado.json")
    resultados = {"coordenadas": coordenadas}
    for etapa in ("halving", "backtracking"):
        ruta = destino / etapa / "resultado.json"
        if ruta.exists():
            resultados[etapa] = leer(ruta)
    filas = [dict(r, **r["config"], metodo=etapa, evaluacion=i)
             for etapa, resultado in resultados.items()
             for i, r in enumerate(resultado["historial"], 1)]
    escribir_csv(destino / "evaluaciones.csv",
                 ("metodo", "evaluacion", *CAMPOS, "n", "aciertos", "precision", "reinicio",
                  "pasada", "ranura", "etapa", "ronda", "profundidad", "hoja"), filas)

    familias, descartes = [], []
    for d in coordenadas["decisiones"]:
        ranura = d["ranura"]
        contexto = {k: d[k] for k in ("reinicio", "pasada", "ranura", "incumbente", "elegida")}
        filtrados = {str(r["config"][ranura]): r for r in d["filtrados"]}
        comparadas = {str(r["config"][ranura]): r for r in d["comparadas"]}
        opciones = sorted(filtrados)
        for familia in sorted(set().union(*(r["familias"] for r in filtrados.values()))):
            for opcion in opciones:
                filtro = filtrados[opcion]
                familias.append(dict(contexto, familia=familia, opcion=opcion, n=filtro["n"],
                                     fallos=filtro["familias"].get(familia, 0)))
        for opcion, motivo in d["descartes"].items():
            completa = comparadas.get(opcion, {})
            descartes.append(dict(contexto, opcion=opcion, motivo=motivo,
                                  aciertos_filtro=filtrados[opcion]["aciertos"],
                                  n_filtro=filtrados[opcion]["n"],
                                  aciertos_completo=completa.get("aciertos"),
                                  n_completo=completa.get("n")))
    contexto = ("reinicio", "pasada", "ranura", "incumbente", "elegida")
    escribir_csv(destino / "familias_por_opcion.csv", (*contexto, "familia", "opcion", "n", "fallos"), familias)
    escribir_csv(destino / "descartes.csv", (*contexto, "opcion", "motivo", "aciertos_filtro",
                 "n_filtro", "aciertos_completo", "n_completo"), descartes)

    directorio = destino / "busqueda_secundaria"
    if not (directorio / "bitacora.jsonl").exists():
        directorio = origen / "coordenadas"
    medidor = Medidor(SoloRegistro(), 0, directorio / "bitacora.jsonl")
    ids = {i["id"] for i in busqueda}
    reservas, cubiertas, aciertos = set(), defaultdict(set), Counter()
    mejor, curva = None, []
    for r in medidor.historial:
        clave = (r["id_config"], r["semilla"])
        if r["tipo"] == "reserva":
            reservas.update((clave, i) for i in r["ids"])
        elif set(r["config"]) == set(CAMPOS):
            cubiertas[clave].update(r["ids"])
            aciertos[clave] += r["aciertos"]
            if cubiertas[clave] == ids:
                precision = aciertos[clave] / len(ids)
                mejor = precision if mejor is None else max(mejor, precision)
        if r["tipo"] == "resultado" and mejor is not None:
            curva.append(dict(consultas=len(reservas), mejor_precision=mejor))
    escribir_csv(destino / "curva.csv", ("consultas", "mejor_precision"), curva)


def empaquetar(destino):
    """Reúne la evidencia y el archivo de entrega en un ZIP reemplazable."""
    ruta = destino / "evidencias.zip"
    with NamedTemporaryFile(dir=destino, delete=False) as temporal:
        provisional = Path(temporal.name)
    with ZipFile(provisional, "w", compression=ZIP_DEFLATED) as zip_evidencias:
        for archivo in sorted(destino.rglob("*")):
            if archivo.is_file() and archivo not in (ruta, provisional) and archivo.suffix != ".lock":
                zip_evidencias.write(archivo, archivo.relative_to(destino))
    os.replace(provisional, ruta)
