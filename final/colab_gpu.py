"""Lanzador del cuaderno de Colab. Usa los tres archivos originales del curso."""
import argparse
import hashlib
import importlib.metadata
import json
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
REV_VERIFICADOR = "67bf7ca61b5092e66cd31de87c962b47d74d1755"
REV_BASE = "eb063d1be14661724dac787b7fb804c09218c93b"
sys.path.insert(0, str(RAIZ))
from campana import CAMPOS, campana, escribir, huella, resumen


def preparar():
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError("Seleccione T4 GPU en Colab y vuelva a ejecutar el cuaderno.")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers==4.57.3",
                    "accelerate>=1,<2", "spacy>=3.7,<4", "nltk>=3.9,<4", "emoji>=2,<3",
                    "langdetect==1.0.9", "immutabledict>=4,<5", "absl-py>=1,<3"], check=True)
    # El proceso de inferencia se lanza después de la instalación y tiene importaciones limpias.
    verif = Path("/content/open-instruct")
    if not verif.exists():
        verif.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(verif)], check=True)
    if not (verif / ".git").is_dir():
        raise ValueError("La ruta de verificadores existente debe ser un repositorio Git.")
    revision = subprocess.run(["git", "-C", str(verif), "rev-parse", "HEAD"],
                              capture_output=True, text=True).stdout.strip()
    if revision != REV_VERIFICADOR:
        subprocess.run(["git", "-C", str(verif), "fetch", "-q", "--depth", "1",
                        "https://github.com/allenai/open-instruct.git", REV_VERIFICADOR], check=True)
        subprocess.run(["git", "-C", str(verif), "checkout", "-q", "--detach", "FETCH_HEAD"], check=True)
    import nltk
    for nombre in ("punkt", "punkt_tab", "averaged_perceptron_tagger", "averaged_perceptron_tagger_eng"):
        nltk.download(nombre, quiet=True, raise_on_error=True)
    import spacy
    if not spacy.util.is_package("en_core_web_sm"):
        subprocess.run([sys.executable, "-m", "spacy", "download", "en_core_web_sm"], check=True)


def ejecutar(accion, carpeta, archivo_entrega=None, archivo_privado=None, registros=None):
    import torch
    from ayudas import cargar_modelo, cargar_datos, dividir
    from oraculo import CATALOGO, Oraculo, TEMPERATURAS
    from open_instruct.IFEvalG.instructions_registry import INSTRUCTION_DICT
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    origen = RAIZ / "datos_visibles.json"
    bus, val = dividir(cargar_datos(str(origen)))
    if accion == "buscar":
        cfg, casos, extra = None, bus, []
        nombre_cache = "cache_busqueda_y_validacion.json"
    else:
        entrega = json.loads(Path(archivo_entrega or carpeta/"entrega.json").read_text(encoding="utf8"))
        cfg = entrega["config"]
        if entrega.get("semana") != 11 or entrega.get("grupo") != "GP01":
            raise ValueError("Se espera la entrega final GP01 de la semana 11.")
        if (set(cfg) != set(CAMPOS) | {"temperatura"}
                or any(type(cfg[c]) is not int or not 0 <= cfg[c] < len(CATALOGO[c]) for c in CAMPOS)
                or cfg["temperatura"] not in TEMPERATURAS):
            raise ValueError("Configuración fuera del catálogo.")
        casos = json.loads(Path(archivo_privado).read_text(encoding="utf8")) if archivo_privado else val
        if not isinstance(casos, list) or not casos:
            raise ValueError("El conjunto de evaluación debe ser una lista de casos.")
        ids = [r["id"] for r in casos]
        if len(ids) != len(set(ids)) or any(not r.get("prompt") or not r["ids"] or len(r["ids"]) != len(r["kwargs"]) for r in casos):
            raise ValueError("Revise los IDs únicos, el prompt y las parejas ids/kwargs.")
        extra = list(registros or [])
        desconocidas = {iid for r in casos for iid in r["ids"]} - set().union(INSTRUCTION_DICT, *extra)
        if desconocidas:
            raise ValueError("La prueba requiere verificadores adicionales del docente: " + str(sorted(desconocidas)))
        nombre_cache = "cache_evaluacion_" + huella(casos)[:16] + ".json"
    modelo = cargar_modelo("qwen17b")
    oracle = Oraculo(modelo, casos, val if accion == "buscar" else casos,
                    cache=str(carpeta / nombre_cache), lote=8, presupuesto=8_000_000, registros=extra)
    if accion == "buscar":
        entorno = {"modelo": modelo.nombre, "revision_modelo": getattr(modelo.red.config, "_commit_hash", None),
                   "verificadores": REV_VERIFICADOR, "revision_base": REV_BASE, "gpu": torch.cuda.get_device_name(0),
                   "versiones": {p: importlib.metadata.version(p) for p in
                                ("torch", "transformers", "accelerate", "nltk", "spacy", "langdetect")},
                   "codigo_campana": hashlib.sha256((Path(__file__).parent/"campana.py").read_bytes()).hexdigest(),
                   "archivos_base": {n: hashlib.sha256((RAIZ/n).read_bytes()).hexdigest()
                                    for n in ("oraculo.py", "ayudas.py", "datos_visibles.json")},
                   "lote": 8, "tokens2_memoria": 8_000_000, "max_new_tokens": 384}
        return campana(oracle, bus, CATALOGO, carpeta, entorno)
    r = oracle.evaluar(cfg, casos, semilla=1)
    tipo = "privada" if archivo_privado else "visible_completa"
    dato = dict(resumen(r, ids), particion=tipo, config=cfg, modelo=modelo.nombre)
    escribir(carpeta / ("evaluacion_" + tipo + ".json"), dato)
    print(tipo, dato["aciertos"], "/", r.n, f"({r.precision:.2%})")
    return dato


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("accion", choices=["instalar", "buscar", "evaluar"])
    p.add_argument("carpeta", nargs="?")
    p.add_argument("--entrega")
    p.add_argument("--privado")
    a = p.parse_args()
    if a.accion == "instalar":
        preparar()
    else:
        if not a.carpeta:
            p.error("Indique la carpeta de resultados.")
        ejecutar(a.accion, a.carpeta, a.entrega, a.privado)
