"""Coteja la regeneración de la evidencia S3 con el consolidado versionado."""

from csv import DictReader
from pathlib import Path
import subprocess
import sys

from PIL import Image
import pytest


RAIZ = Path(__file__).resolve().parents[1]


def test_regenerar_s3_desde_el_consolidado(tmp_path):
    datos = RAIZ / "resultados" / "segunda-entrega"
    resumen = tmp_path / "s3_resumen.csv"
    figura = tmp_path / "s3_reparto.png"
    subprocess.run(
        [sys.executable, RAIZ / "scripts" / "s3_resumen.py", "--entrada", datos / "s3_reparto.csv",
         "--salida-csv", resumen, "--salida-figura", figura, "--semilla", "20261205"],
        cwd=tmp_path, check=True,
    )
    with (datos / "s3_resumen.csv").open(encoding="utf-8", newline="") as original, \
            resumen.open(encoding="utf-8", newline="") as copia:
        referencia, regenerado = DictReader(original), DictReader(copia)
        assert regenerado.fieldnames == referencia.fieldnames
        for esperada, obtenida in zip(referencia, regenerado, strict=True):
            assert {k: float(v) for k, v in obtenida.items()} == pytest.approx(
                {k: float(v) for k, v in esperada.items()}, rel=0, abs=1e-9)
    with Image.open(figura) as imagen, Image.open(RAIZ / "informe/figuras/s3_reparto.png") as publicada:
        assert imagen.format == "PNG"
        assert imagen.size == publicada.size
        imagen.verify()
