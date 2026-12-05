# Celda E6. Pega este bloque en Colab después de seleccionar T4.
from pathlib import Path
from subprocess import run
import sys

from google.colab import drive


DRIVE = Path("/content/drive/MyDrive/Proyecto_Oraculo_G01")
BUNDLE = DRIVE / "F6-Colab.bundle"
REPO = Path("/content/oraculo-fase-6")
RUTA = DRIVE / "resultados" / "f6-hmd"
SEMILLA = 20261205
PRESUPUESTO = 1500


def ejecutar(*comando):
    run(comando, check=True)


# Un cuaderno puede conservar el montaje de una cuenta usada en la sesión anterior.
if not Path("/content/drive/MyDrive").is_dir():
    drive.mount("/content/drive")

if not BUNDLE.is_file():
    raise FileNotFoundError(f"Sube F6-Colab.bundle a {DRIVE} antes de ejecutar esta celda")

if not (REPO / ".git").exists():
    ejecutar("git", "clone", "-q", "--no-checkout", "-b", "proyecto-final",
             str(BUNDLE), str(REPO))

ejecutar("git", "-C", str(REPO), "checkout", "-q", "--detach", "fase-6")

RUTA.mkdir(parents=True, exist_ok=True)
ejecutar(sys.executable, "-m", "pip", "install", "-q",
         "bitsandbytes>=0.46.1", "transformers", "accelerate", "nltk", "spacy",
         "emoji", "langdetect", "immutabledict", "absl-py", "pandas")
VERIFICADORES = Path("/content/open-instruct")
if not VERIFICADORES.exists():
    ejecutar("git", "clone", "-q",
             "https://github.com/allenai/open-instruct.git", str(VERIFICADORES))
ejecutar("git", "-C", str(VERIFICADORES), "checkout", "-q", "--detach",
         "c1342e93c019b553fca6a86b8565c55b251ca865")
ejecutar(sys.executable, "-m", "spacy", "download", "en_core_web_sm", "-q")
ejecutar(sys.executable, "-m", "nltk.downloader", "-q", "punkt", "punkt_tab",
         "averaged_perceptron_tagger", "averaged_perceptron_tagger_eng")

ejecutar(sys.executable, str(REPO / "scripts" / "exp_hmd.py"),
         "--semilla", str(SEMILLA), "--presupuesto", str(PRESUPUESTO),
         "--salida", str(RUTA), "--figuras", str(RUTA / "figuras"))
print(f"Resultados E6 guardados en {RUTA}")
