"""Genera los notebooks de F5 a partir de una revisión fija del código de corrida."""

from argparse import ArgumentParser
from pathlib import Path
import re
from textwrap import dedent

import nbformat as nb


RAIZ = Path(__file__).resolve().parents[1]
REPOSITORIO = "https://github.com/JulianGomezOrtiz/ADA-2026-2-GP01.git"
REVISION_IFEVALG = "c1342e93c019b553fca6a86b8565c55b251ca865"
REVISION_IFBENCH = "36e538d6c7fd293a810c662db36f2e359f87855d"


def codigo(identificador, fuente):
    return nb.v4.new_code_cell(dedent(fuente).strip(), id=identificador)


def texto(identificador, fuente):
    return nb.v4.new_markdown_cell(dedent(fuente).strip(), id=identificador)


def fuentes(revision):
    return dedent(f'''
        REVISION = "{revision}"
        REMOTO = "{REPOSITORIO}"
        REPO = Path("/content") / f"oraculo-{{REVISION[:12]}}"

        def ejecutar(*comando):
            run(comando, check=True)

        def fijar_revision(carpeta, remoto, revision):
            if not (carpeta / ".git").exists():
                ejecutar("git", "init", "-q", str(carpeta))
            comando_git = ("git", "-C", str(carpeta))
            consulta = run((*comando_git, "cat-file", "-e", revision + "^{{commit}}"),
                           capture_output=True)
            if consulta.returncode:
                ejecutar(*comando_git, "fetch", "-q", "--depth=1", remoto, revision)
            ejecutar(*comando_git, "checkout", "-q", "--detach", revision)

        def preparar_fuentes(*directorios):
            opciones = [d / "F5-Colab.bundle" for d in directorios]
            bundle = next((p for p in opciones if p.is_file()), None)
            if bundle and not (REPO / ".git").exists():
                ejecutar("git", "clone", "-q", "--no-checkout", "-b", "proyecto-final",
                         str(bundle), str(REPO))
            fijar_revision(REPO, REMOTO, REVISION)
            print(f"Revisión de corrida: {{REVISION}}")

        def preparar_gpu(privada=False):
            paquetes = ["bitsandbytes>=0.46.1", "transformers", "accelerate", "nltk", "spacy",
                        "emoji", "langdetect", "immutabledict", "absl-py", "pandas"]
            if privada:
                paquetes.append("ifbench @ git+https://github.com/allenai/IFBench.git@{REVISION_IFBENCH}")
            ejecutar(sys.executable, "-m", "pip", "install", "-q", *paquetes)
            verificadores = Path("/content/open-instruct")
            fijar_revision(verificadores, "https://github.com/allenai/open-instruct.git",
                           "{REVISION_IFEVALG}")
            ejecutar(sys.executable, "-m", "spacy", "download", "en_core_web_sm", "-q")
            ejecutar(sys.executable, "-m", "nltk.downloader", "-q", "punkt", "punkt_tab",
                     "averaged_perceptron_tagger", "averaged_perceptron_tagger_eng")
    ''').strip()


def busqueda(revision):
    return [
        texto("busqueda-intro", """
            # Búsqueda final del Proyecto Oráculo

            GP01 · Semana 11

            En Colab, sube `F5-Colab.bundle` a `Mi unidad/Proyecto_Oraculo_G01/` si la revisión
            todavía no está publicada. Usa **Entorno de ejecución → Ejecutar todo** y autoriza
            el montaje de Drive. Para las corridas secundarias reales, selecciona T4 y asigna
            horas en la celda 1 antes de empezar. Si se interrumpe, repite desde la celda 1
            con las mismas horas y la misma carpeta de Drive.

            La campaña real de coordenadas ya está registrada. Ajustó un control del prompt
            por vez, filtró con 50 instancias y confirmó con las 100 de búsqueda. La validación
            visible se ejecutó una vez, después de fijar la selección. Halving funciona como
            una eliminatoria. Backtracking recorre ramas en un subespacio con la incumbente
            como referencia y usa HMD como hipótesis de poda. Ambos son secundarios.
        """),
        codigo("busqueda-fuentes", dedent("""
            # 1. Montaje de Drive y revisión fija. La GPU se activa solo para las etapas reales opcionales.
            from pathlib import Path
            from subprocess import run
            import sys
            from google.colab import drive

            HORAS_HALVING = 0.0
            HORAS_BACKTRACKING = 0.0
            DRIVE = Path("/content/drive/MyDrive/Proyecto_Oraculo_G01")
            drive.mount("/content/drive")
        """) + "\n\n" + fuentes(revision) + "\n\n" + dedent("""
            preparar_fuentes(DRIVE, Path("/content"))
            if HORAS_HALVING or HORAS_BACKTRACKING:
                preparar_gpu()
        """)),
        codigo("busqueda-base", """
            # 2. Calibración registrada y evidencia real por coordenadas
            import json

            RUTA = DRIVE / "resultados" / "f5-final"

            def corrida(etapa, *opciones):
                ejecutar(sys.executable, str(REPO / "scripts" / "corrida_f5.py"),
                         etapa, str(RUTA), *opciones)

            def registro(nombre):
                return json.loads((RUTA / nombre).read_text(encoding="utf-8"))

            corrida("base")
            display(registro("calibracion.json"), registro("configs/presupuestos.json"))
        """),
        codigo("busqueda-secundarias", """
            # 3. Halving, backtracking y reparto en el simulador
            corrida("secundarias", "--horas-halving", str(HORAS_HALVING),
                    "--horas-backtracking", str(HORAS_BACKTRACKING))
            if (RUTA / "calibracion_gpu.json").exists():
                display(registro("calibracion_gpu.json"))
            display(registro("configs/presupuestos.json"))
            for metodo in ("halving", "backtracking"):
                nombre = f"{metodo}/resultado.json"
                if (RUTA / nombre).is_file():
                    resultado = registro(nombre)
                    print(metodo, resultado["config"], resultado["precision_estimada"], resultado["metricas"])
                else:
                    print(f"{metodo}: PENDIENTE (run f5-final)")
            reparto = {}
            for modo in ("uniforme", "ucb1"):
                resultado = registro(f"reparto_simulador/{modo}/resultado.json")
                reparto[modo] = {k: resultado[k] for k in ("consultas", "config", "precision_estimada")}
                reparto[modo]["arrepentimiento"] = resultado["metricas"]["arrepentimiento"]
            display(reparto)
        """),
        codigo("busqueda-reportes", """
            # 4. Tabla de evaluaciones, curva, familias de fallo y descartes
            import matplotlib.pyplot as plt
            from matplotlib.ticker import PercentFormatter
            import pandas as pd

            corrida("reportes")
            evaluaciones = pd.read_csv(RUTA / "evaluaciones.csv")
            with pd.option_context("display.max_rows", None):
                display(evaluaciones)

            curva = pd.read_csv(RUTA / "curva.csv")
            fig, ax = plt.subplots(figsize=(8, 4))
            ax.step(curva["consultas"], curva["mejor_precision"], where="post")
            ax.set(xlabel="Consultas reales acumuladas", ylabel="Mejor precisión en el lote completo")
            ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
            fig.tight_layout()
            fig.savefig(RUTA / "curva.png", dpi=150)
            plt.show()
            plt.close(fig)

            familias = pd.read_csv(RUTA / "familias_por_opcion.csv")
            if not familias.empty:
                tabla = familias.pivot(index=["reinicio", "pasada", "ranura", "familia"],
                                       columns="opcion", values="fallos")
                display(tabla)
            display(pd.read_csv(RUTA / "descartes.csv"))
        """),
        texto("busqueda-validacion-nota", """
            El notebook ejecutado de la campaña de origen registra la llamada
            `oraculo.validar(config, n=None, semilla=semilla)`. Pasó por el Medidor con el lote
            visible completo, después de congelar la selección. La siguiente celda muestra
            ese resultado a partir de la bitácora y las trazas. El test privado del docente
            se evalúa por separado en `Evaluacion_Final.ipynb`.
        """),
        codigo("busqueda-validacion", """
            # 5. Verificación de la selección congelada y de la validación visible
            ejecutar(sys.executable, str(REPO / "scripts" / "verificar_entrega.py"), str(RUTA))
            display(registro("seleccion.json"), registro("validacion.json"))
        """),
        codigo("busqueda-exportar", """
            # 6. Entrega y ZIP de evidencias
            corrida("zip")
            display(registro("entrega.json"))
            print(RUTA / "evidencias.zip")
        """),
    ]


def evaluacion(revision):
    return [
        texto("evaluacion-intro", """
            # Evaluación final del Proyecto Oráculo

            GP01 · Semana 11

            En Colab, ejecuta las tres celdas en orden. Para evaluar un archivo privado, activa
            T4 y súbelo al directorio de trabajo con un nombre reconocido, por ejemplo
            `datos_privados.json` o `test_privado.json`. La configuración se lee de `entrega.json`.
            Si la revisión aún no está publicada, sube `F5-Colab.bundle` a `/content/` o ejecútalo
            desde una sesión con Drive ya montado. Sin archivo privado, se muestra la validación
            visible ya registrada para esa entrega.
        """),
        codigo("evaluacion-fuentes", dedent("""
            # 1. Fuentes y búsqueda automática de los archivos de evaluación
            from pathlib import Path
            from subprocess import run
            import sys

            DRIVE = Path("/content/drive/MyDrive/Proyecto_Oraculo_G01")
            DIRECTORIOS = (Path.cwd(), Path("/content"), DRIVE)
        """) + "\n\n" + fuentes(revision) + "\n\n" + dedent("""
            preparar_fuentes(*DIRECTORIOS)
            nombres_privados = ("datos_privados.json", "test_privado.json", "datos_evaluacion.json",
                                "evaluacion.json", "test.json")
            candidatos_entrega = [d / "entrega.json" for d in DIRECTORIOS[:2]]
            candidatos_entrega.extend([DRIVE / "resultados/f5-final/entrega.json", REPO / "entrega.json"])
            ENTREGA = next(p for p in candidatos_entrega if p.is_file())
            DIRECTORIOS = (*DIRECTORIOS, ENTREGA.parent, REPO)
        """)),
        codigo("evaluacion-instalar", """
            # 2. Instalar dependencias en un proceso separado si hay datos privados
            if any((d / nombre).is_file() for d in DIRECTORIOS for nombre in nombres_privados):
                preparar_gpu(privada=True)
        """),
        codigo("evaluacion-ejecutar", """
            # 3. Evaluar la configuración de entrega
            BASE = DRIVE if DRIVE.is_dir() else Path("/content")
            RUTA = BASE / "resultados" / "evaluacion-f5"
            opciones = [v for d in DIRECTORIOS for v in ("--buscar-privados", str(d))]
            ejecutar(sys.executable, str(REPO / "scripts" / "corrida_f5.py"), "evaluar", str(RUTA),
                     "--entrega", str(ENTREGA), *opciones)
        """),
    ]


def generar(revision, carpeta):
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Se requiere el hash completo del commit de corrida")
    carpeta.mkdir(parents=True, exist_ok=True)
    metadatos = dict(accelerator="GPU", colab={"gpuType": "T4"},
                     kernelspec=dict(display_name="Python 3", name="python3"),
                     language_info=dict(name="python"))
    for nombre, crear in (("Busqueda_Final.ipynb", busqueda), ("Evaluacion_Final.ipynb", evaluacion)):
        notebook = nb.v4.new_notebook(cells=crear(revision), metadata=metadatos)
        nb.validate(notebook)
        nb.write(notebook, carpeta / nombre)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True, help="Hash completo del commit de corrida")
    parser.add_argument("--salida", type=Path, default=RAIZ / "notebooks")
    args = parser.parse_args()
    generar(args.revision, args.salida)
