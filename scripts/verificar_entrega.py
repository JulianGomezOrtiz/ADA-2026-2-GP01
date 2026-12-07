"""Verifica la entrega real archivada y las entregas sintéticas por algoritmo."""

from argparse import ArgumentParser
import ast
import json
from pathlib import Path
import re
from subprocess import CalledProcessError, run
import sys
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from evidencia_f5 import GRUPO, ORIGEN, RAIZ, RUN_ID, SEMANA, leer, particiones, reconstruir_validacion
from oraculo_ada.espacio import RANURAS, Espacio


VARIANTES = (
    ("eliminacion_sucesiva_temperatura", "eliminacion_sucesiva", "temperatura", "halving_temperatura", None),
    ("coordenadas_recocido", "coordenadas", "recocido", "recocido", ("base", "coordenadas")),
    ("reparto_ucb1", "reparto", "ucb1", "ucb1", ("uniforme", "uniforme")),
    ("backtracking_referencia", "backtracking", "referencia", "backtracking", None),
)


def validar_config(config, temperaturas=(0.0,)):
    """Exige los campos, tipos y valores del espacio de la corrida final."""
    if (not isinstance(config, dict)
            or any(type(config.get(campo)) is not int for campo in RANURAS)
            or type(config.get("temperatura")) not in (int, float)):
        raise ValueError("La configuración requiere cinco índices enteros y una temperatura numérica")
    Espacio(temperaturas=temperaturas).indice_de_config(config)
    return config


def validar_entrega(datos, *, temperaturas=(0.0,), campos_adicionales=()):
    """Devuelve la configuración de una entrega de GP01 para la semana 11."""
    if (not isinstance(datos, dict) or datos.keys() != {"grupo", "semana", "config", *campos_adicionales}
            or datos["grupo"] != GRUPO or type(datos["semana"]) is not int
            or datos["semana"] != SEMANA):
        raise ValueError(f"entrega.json requiere grupo {GRUPO}, semana entera {SEMANA} y config")
    return validar_config(datos["config"], temperaturas)


def validar_variante(datos, algoritmo, variante, log, comparacion=None):
    """Comprueba el contrato de una pieza y el de su base emparejada, si existe."""
    adicionales = ("metadatos", "comparacion") if comparacion else ("metadatos",)
    temperaturas = (0.0, 0.3, 0.7) if variante == "temperatura" else (0.0,)
    validar_entrega(datos, temperaturas=temperaturas, campos_adicionales=adicionales)
    meta = datos["metadatos"]
    if (not isinstance(meta, dict) or meta.keys() != {
            "algoritmo", "variante", "oraculo", "ruta_log", "semilla", "consultas_usadas",
            "precision_estimada", "parametros"}
            or (meta["algoritmo"], meta["variante"], meta["oraculo"], meta["ruta_log"])
            != (algoritmo, variante, "sintetico", f"logs/{log}.jsonl")
            or type(meta["semilla"]) is not int or meta["semilla"] < 0
            or type(meta["consultas_usadas"]) is not int or meta["consultas_usadas"] <= 0
            or type(meta["precision_estimada"]) not in (int, float)
            or not 0 <= meta["precision_estimada"] <= 1
            or not isinstance(meta["parametros"], dict) or not meta["parametros"]):
        raise ValueError(f"Metadatos inválidos en {algoritmo} ({variante})")
    if comparacion:
        validar_variante(datos["comparacion"], algoritmo, *comparacion)
        if datos["comparacion"]["metadatos"]["semilla"] != meta["semilla"]:
            raise ValueError(f"Las dos piezas de {algoritmo} requieren la misma semilla")


def comprobar_variantes(salida):
    """Revisa las cuatro entregas y la existencia de los seis logs indicados."""
    for archivo, algoritmo, variante, log, comparacion in VARIANTES:
        ruta = salida / "entregas" / f"entrega_{archivo}.json"
        try:
            datos = leer(ruta)
            validar_variante(datos, algoritmo, variante, log, comparacion)
            piezas = (datos, datos["comparacion"]) if comparacion else (datos,)
            for pieza in piezas:
                traza = salida / pieza["metadatos"]["ruta_log"]
                if not traza.is_file() or not traza.stat().st_size:
                    raise ValueError(f"Falta una traza con datos en {traza}")
        except (ValueError, OSError) as error:
            raise ValueError(f"{ruta.name}: {error}") from error


def config_informe(texto, nombre):
    """Lee la declaración de la configuración final en la sección de validación."""
    indices = ", ".join(rf"{campo} (\d+)" for campo in RANURAS)
    patron = rf"La entrega de {GRUPO} para la semana {SEMANA} usa {indices} y temperatura (\d+[,.]\d+),"
    coincidencias = re.findall(patron, texto.replace("**", ""))
    if len(coincidencias) != 1:
        raise ValueError(f"{nombre}: se esperaba una declaración de la configuración final")
    *opciones, temperatura = coincidencias[0]
    return validar_config(dict(zip(RANURAS, map(int, opciones)), temperatura=float(temperatura.replace(",", "."))))


def comprobar_informe(config):
    ruta_md = RAIZ / "informe" / "informe.md"
    texto = ruta_md.read_text(encoding="utf-8")
    _, _, seccion = texto.partition("### Configuración congelada y validación\n")
    seccion = seccion.split("\n##", 1)[0]
    ruta_word = RAIZ / "informe" / "Informe_Final.docx"
    with ZipFile(ruta_word) as archivo:
        xml = ElementTree.fromstring(archivo.read("word/document.xml"))
    word = "\n".join("".join(t.text or "" for t in p.findall(".//{*}t"))
                     for p in xml.findall(".//{*}p"))
    for nombre, contenido in ((ruta_md.name, seccion), (ruta_word.name, word)):
        if config_informe(contenido, nombre) != config:
            raise ValueError(f"{nombre}: la configuración difiere de entrega.json")


def comprobar_notebook(config):
    """Inspecciona la carga y lee el JSON de la revisión que ejecuta Colab."""
    nombre = "Evaluacion_Final.ipynb"
    notebook = leer(RAIZ / "notebooks" / nombre)
    celdas = {c["id"]: ast.parse("".join(c["source"])) for c in notebook["cells"]
              if c["cell_type"] == "code"}
    fuentes = celdas["evaluacion-fuentes"]
    ejecutar = celdas["evaluacion-ejecutar"]
    carga = ast.parse('ENTREGA = REPO / "entrega.json"').body[0]
    llamada = ast.parse(
        'ejecutar(sys.executable, str(REPO / "scripts" / "corrida_f5.py"), '
        '"evaluar", str(RUTA), "--entrega", str(ENTREGA), *opciones)'
    ).body[0]
    if (not fuentes.body or ast.dump(carga) != ast.dump(fuentes.body[-1])
            or not ejecutar.body or ast.dump(llamada) != ast.dump(ejecutar.body[-1])):
        raise ValueError(f"{nombre}: cambió la forma de cargar o evaluar entrega.json")
    revisiones = [ast.literal_eval(n.value) for n in fuentes.body if isinstance(n, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == "REVISION" for t in n.targets)]
    if len(revisiones) != 1 or not re.fullmatch(r"[0-9a-f]{40}", revisiones[0]):
        raise ValueError(f"{nombre}: falta una revisión Git fija")
    archivo = run(["git", "show", f"{revisiones[0]}:entrega.json"], cwd=RAIZ, check=True,
                  capture_output=True)
    if validar_entrega(json.loads(archivo.stdout)) != config:
        raise ValueError(f"{nombre}: la entrega de la revisión fijada difiere de entrega.json")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("destino", nargs="?", type=Path, default=RAIZ / "resultados" / RUN_ID)
    parser.add_argument("--variantes", type=Path, default=RAIZ / "resultados" / "segunda-entrega",
                        help="carpeta que contiene entregas/ y logs/ sintéticos")
    args = parser.parse_args()
    destino = args.destino
    try:
        config = validar_entrega(leer(RAIZ / "entrega.json"))
        if (validar_entrega(leer(destino / "entrega.json")) != config
                or validar_config(leer(destino / "seleccion.json")["config"]) != config):
            raise ValueError("La selección o la entrega de la corrida difiere de entrega.json")
        comprobar_informe(config)
        comprobar_notebook(config)
        origen = destino / "origen"
        if not origen.exists():
            origen = ORIGEN
        medida = reconstruir_validacion(destino, origen, *particiones(RAIZ))
        if leer(destino / "validacion.json") != medida:
            raise ValueError("validacion.json difiere de las consultas registradas")
        comprobar_variantes(args.variantes)
    except (ValueError, TypeError, KeyError, OSError, SyntaxError, CalledProcessError,
            ElementTree.ParseError, BadZipFile) as error:
        raise SystemExit(f"Error al verificar la entrega: {error}") from None
    print(f"Entrega verificada. Validación visible: {medida['aciertos']}/{medida['n']}.")
    print("Cuatro entregas sintéticas verificadas, con sus comparaciones y logs.")


if __name__ == "__main__":
    main()
