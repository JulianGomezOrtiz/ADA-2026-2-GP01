"""Prueba de humo de los notebooks generados sin red ni acelerador."""

from pathlib import Path
import re
import subprocess
import sys
from types import SimpleNamespace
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
    def revision(nombre):
        notebook = nbformat.read(RAIZ / "notebooks" / nombre, as_version=4)
        return re.search(r'REVISION = "([a-f0-9]{40})"', notebook.cells[1].source)[1]

    subprocess.run([sys.executable, str(RAIZ / "scripts" / "generar_notebooks.py"),
                    "--revision", revision("Busqueda_Final.ipynb"),
                    "--revision-evaluacion", revision("Evaluacion_Final.ipynb"),
                    "--salida", str(tmp_path)], check=True)
    for nombre in ("Busqueda_Final.ipynb", "Evaluacion_Final.ipynb"):
        cargar_notebook(nombre)
        assert (RAIZ / "notebooks" / nombre).read_bytes() == (tmp_path / nombre).read_bytes()


def test_arranque_en_colab_fija_la_revision_del_bundle(tmp_path, monkeypatch):
    llamadas = []
    montajes = []

    def ejecutar(comando, **opciones):
        llamadas.append(comando)
        if comando[1] == "clone":
            (Path(comando[-1]) / ".git").mkdir(parents=True)
        return SimpleNamespace(returncode=0)

    monkeypatch.setitem(sys.modules, "google.colab", SimpleNamespace(drive=SimpleNamespace(mount=montajes.append)))
    monkeypatch.setattr(subprocess, "run", ejecutar)
    for nombre in ("Busqueda_Final.ipynb", "Evaluacion_Final.ipynb"):
        directorio = tmp_path / nombre
        directorio.mkdir()
        (directorio / "F5-Colab.bundle").touch()
        notebook = nbformat.read(RAIZ / "notebooks" / nombre, as_version=4)
        fuente = notebook.cells[1].source.replace('Path("/content/drive/MyDrive/Proyecto_Oraculo_G01")', 'DIRECTORIO')
        fuente = fuente.replace('Path("/content")', 'DIRECTORIO')
        variables = dict(DIRECTORIO=directorio)
        exec(compile(fuente, nombre, "exec"), variables)
        revision = variables["REVISION"]
        assert llamadas[0][:6] == ("git", "clone", "-q", "--no-checkout", "-b", "proyecto-final")
        assert llamadas[1][3:] == ("cat-file", "-e", revision + "^{commit}")
        assert llamadas[2][3:] == ("checkout", "-q", "--detach", revision)
        if nombre == "Evaluacion_Final.ipynb":
            assert variables["ENTREGA"] == variables["REPO"] / "entrega.json"
            assert variables["DIRECTORIOS"] == (directorio,)
            assert "DRIVE" not in variables
        llamadas.clear()
    assert montajes == ["/content/drive"]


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
    eval_contexto = dict(contexto, BASE=tmp_path, ENTREGA=RAIZ / "entrega.json", DIRECTORIOS=(tmp_path,),
                         nombres_privados=("datos_privados.json",))
    exec(eval_celdas["evaluacion-instalar"], eval_contexto)
    exec(eval_celdas["evaluacion-ejecutar"], eval_contexto)
    assert (eval_contexto["RUTA"] / "validacion.json").read_bytes() == (ruta / "validacion.json").read_bytes()
