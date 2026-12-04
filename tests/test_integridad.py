"""Comprueba la línea base del curso y el aislamiento de la búsqueda."""

import hashlib
import json
import re
from pathlib import Path

import pytest


RAIZ = Path(__file__).resolve().parents[1]
HASHES = json.loads(Path(__file__).with_name("hashes_curso.json").read_text(encoding="utf-8"))
NOMBRES_RESERVADOS = re.compile(rb"\b(?:LIMPIA|PESADA)\b")


@pytest.mark.parametrize("archivo", ("oraculo.py", "ayudas.py", "datos_visibles.json"))
def test_archivo_del_curso_conserva_su_hash(archivo):
    """Compara el contenido con entrega-1 usando los saltos LF de Git."""
    contenido = (RAIZ / archivo).read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(contenido).hexdigest() == HASHES[archivo]


@pytest.mark.parametrize("carpeta", ("src", "notebooks", "scripts"))
def test_el_codigo_no_menciona_nombres_reservados(carpeta):
    """Detecta los identificadores reservados en código, texto y notebooks."""
    directorio = RAIZ / carpeta
    assert directorio.is_dir()
    infracciones = [
        ruta.relative_to(RAIZ).as_posix()
        for ruta in sorted(directorio.rglob("*"))
        if ruta.is_file()
        and "__pycache__" not in ruta.parts
        and ".ipynb_checkpoints" not in ruta.parts
        and NOMBRES_RESERVADOS.search(ruta.read_bytes())
    ]
    assert not infracciones, f"Identificadores reservados en: {', '.join(infracciones)}"
