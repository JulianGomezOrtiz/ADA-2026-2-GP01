"""Prueba de humo de los notebooks generados sin red ni acelerador."""

from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

import nbformat


RAIZ = Path(__file__).resolve().parents[1]


def cargar_notebook(nombre):
    ruta = RAIZ / "notebooks" / nombre
    notebook = nbformat.read(ruta, as_version=4)
    nbformat.validate(notebook)
    return {c.id: compile(c.source, f"{nombre}:{c.id}", "exec")
            for c in notebook.cells if c.cell_type == "code"}


def test_generacion_reproducible(tmp_path):
    nombre = "Busqueda_Final.ipynb"
    notebook = nbformat.read(RAIZ / "notebooks" / nombre, as_version=4)
    revision = re.search(r'REVISION = "([a-f0-9]{40})"', notebook.cells[1].source)[1]
    subprocess.run([sys.executable, str(RAIZ / "scripts" / "generar_notebooks.py"),
                    "--revision", revision, "--salida", str(tmp_path)], check=True)
    for nombre in ("Busqueda_Final.ipynb", "Evaluacion_Final.ipynb"):
        cargar_notebook(nombre)
        assert (RAIZ / "notebooks" / nombre).read_bytes() == (tmp_path / nombre).read_bytes()


def test_busqueda_y_evaluacion_en_cpu(tmp_path, monkeypatch):
    monkeypatch.setenv("MPLBACKEND", "Agg")
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "matplotlib"))
    import matplotlib.pyplot as plt

    monkeypatch.setattr(plt, "show", lambda: None)
    celdas = cargar_notebook("Busqueda_Final.ipynb")
    pantallas = []

    def ejecutar(*comando):
        subprocess.run(comando, check=True, capture_output=True)

    contexto = dict(sys=sys, REPO=RAIZ, DRIVE=tmp_path, display=lambda *datos: pantallas.append(datos),
                    ejecutar=ejecutar, HORAS_HALVING=0.0, HORAS_BACKTRACKING=0.0)
    for nombre in ("busqueda-base", "busqueda-secundarias", "busqueda-reportes",
                   "busqueda-validacion", "busqueda-exportar"):
        exec(celdas[nombre], contexto)
    ruta = contexto["RUTA"]
    assert contexto["reparto"]["uniforme"]["consultas"] == contexto["reparto"]["ucb1"]["consultas"]
    assert len(pantallas) >= 8
    assert (ruta / "curva.png").stat().st_size > 0

    with ZipFile(ruta / "evidencias.zip") as archivo:
        assert archivo.testzip() is None
        assert {"entrega.json", "seleccion.json", "validacion.json", "curva.png", "evaluaciones.csv",
                "descartes.csv", "familias_por_opcion.csv", "origen/validacion/trazas.jsonl",
                "origen/coordenadas/bitacora.jsonl"} <= set(archivo.namelist())

    eval_celdas = cargar_notebook("Evaluacion_Final.ipynb")
    eval_contexto = dict(contexto, ENTREGA=ruta / "entrega.json", DIRECTORIOS=(tmp_path,),
                         nombres_privados=("datos_privados.json",))
    exec(eval_celdas["evaluacion-instalar"], eval_contexto)
    exec(eval_celdas["evaluacion-ejecutar"], eval_contexto)
    assert (eval_contexto["RUTA"] / "validacion.json").read_bytes() == (ruta / "validacion.json").read_bytes()
