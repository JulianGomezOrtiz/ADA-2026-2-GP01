"""Coteja el esquema, la configuración publicada y la evidencia original."""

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


def validar_config(config):
    """Exige los campos, tipos y valores del espacio de la corrida final."""
    if (not isinstance(config, dict)
            or any(type(config.get(campo)) is not int for campo in RANURAS)
            or type(config.get("temperatura")) not in (int, float)):
        raise ValueError("La configuración requiere cinco índices enteros y una temperatura numérica")
    Espacio().indice_de_config(config)
    return config


def validar_entrega(datos):
    """Devuelve la configuración de una entrega de GP01 para la semana 11."""
    if (not isinstance(datos, dict) or datos.keys() != {"grupo", "semana", "config"}
            or datos["grupo"] != GRUPO or type(datos["semana"]) is not int
            or datos["semana"] != SEMANA):
        raise ValueError(f"entrega.json requiere grupo {GRUPO}, semana entera {SEMANA} y config")
    return validar_config(datos["config"])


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
    except (ValueError, TypeError, KeyError, OSError, SyntaxError, CalledProcessError,
            ElementTree.ParseError, BadZipFile) as error:
        raise SystemExit(f"Error al verificar la entrega: {error}") from None
    print(f"Entrega verificada. Validación visible: {medida['aciertos']}/{medida['n']}.")


if __name__ == "__main__":
    main()
