"""Verifica el emparejamiento y el punto de control del barrido S3a."""

from collections import Counter
from csv import DictReader
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import exp_reparto
import exp_s3_reparto


def test_reparto_s3_comparte_pool_instancias_y_semilla(tmp_path, monkeypatch):
    buscar = exp_reparto.reparto.buscar
    llamadas = {}

    def registrar(medidor, espacio, instancias, parametros, rng):
        llamadas[parametros["modo"]] = (parametros["pool"], instancias, medidor.semilla, rng.getstate())
        return buscar(medidor, espacio, instancias, parametros, rng)

    monkeypatch.setattr(exp_reparto.reparto, "buscar", registrar)
    filas = exp_reparto.replicar(27, tmp_path, (16,))
    assert llamadas["uniforme"] == llamadas["ucb1"]
    assert llamadas["uniforme"][2] == 27
    assert [fila["consultas"] for fila in filas] == [16, 16]


def test_barrido_s3_reanuda_sin_repetir_consultas_confirmadas(tmp_path, monkeypatch):
    presupuestos = (8, 16, 24, 32)
    consulta = exp_reparto.OraculoSintetico.evaluar
    replicar = exp_s3_reparto.replicar
    generadas = Counter()
    intentos = []
    interrumpir = True

    def consultar(oraculo, config, instancias, semilla):
        nonlocal interrumpir
        if interrumpir and semilla == 8 and generadas[semilla] == 11:
            interrumpir = False
            raise KeyboardInterrupt
        generadas[semilla] += len(instancias)
        return consulta(oraculo, config, instancias, semilla)

    def registrar(semilla, carpeta, valores):
        intentos.append(semilla)
        return replicar(semilla, carpeta, valores)

    monkeypatch.setattr(exp_reparto.OraculoSintetico, "evaluar", consultar)
    monkeypatch.setattr(exp_s3_reparto, "replicar", registrar)
    with pytest.raises(KeyboardInterrupt):
        exp_s3_reparto.barrer(tmp_path, 2, presupuestos, 7)

    parcial = tmp_path / "parcial.csv"
    guardado = parcial.read_bytes()
    assert len(guardado.splitlines()) == 1 + 2 * len(presupuestos)
    with pytest.raises(ValueError, match="--reanudar"):
        exp_s3_reparto.barrer(tmp_path, 2, presupuestos, 7)
    with pytest.raises(ValueError, match="evidencia existente difiere"):
        exp_s3_reparto.barrer(tmp_path, 2, presupuestos, 8, reanudar=True)

    exp_s3_reparto.barrer(tmp_path, 2, presupuestos, 7, reanudar=True)
    assert parcial.read_bytes().startswith(guardado)
    assert intentos == [7, 8, 8]
    assert generadas == {semilla: 2 * sum(presupuestos) for semilla in (7, 8)}
    with parcial.open(encoding="utf-8", newline="") as archivo:
        filas = list(DictReader(archivo))
    assert Counter(fila["semilla"] for fila in filas) == {"7": 8, "8": 8}
    assert all(int(fila["consultas"]) == int(fila["B"]) for fila in filas)

    completo = parcial.read_bytes()
    exp_s3_reparto.barrer(tmp_path, 2, presupuestos, 7, reanudar=True)
    assert intentos == [7, 8, 8]
    assert parcial.read_bytes() == completo
