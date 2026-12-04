"""Verifica asignaciones justas, exploración y arrepentimiento sintético."""

from random import Random

import pytest

from oraculo_ada.algoritmos import reparto
from oraculo_ada.espacio import Espacio
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico


@pytest.mark.parametrize(("modo", "consultas"), [("uniforme", 20), ("ucb1", 23)])
def test_reparto_con_mismo_B(tmp_path, modo, consultas):
    oraculo = OraculoSintetico(5, 2, 30, semilla=21)
    espacio = Espacio((2, 2, 1, 1, 1))
    _, precision = oraculo.optimo_exacto()
    medidor = Medidor(oraculo, 23, tmp_path / "bitacora.jsonl")
    parametros = {"modo": modo, "precision_exacta": oraculo.precision_exacta,
                  "precision_optima": precision}
    resultado = reparto.buscar(medidor, espacio, oraculo.datos, parametros, Random(5))
    assert resultado.consultas == consultas <= medidor.B
    asignacion = resultado.decisiones[0]["asignacion"]
    cantidades = [r["n"] for r in asignacion]
    if modo == "uniforme":
        assert cantidades == [5] * 4
    else:
        assert all(cantidades) and len(set(cantidades)) > 1
        assert [r["desde"] for r in resultado.historial[:4]] == [0] * 4
    ganador = max(asignacion, key=lambda r: r["aciertos"] / r["n"])
    assert resultado.config == ganador["config"]
    assert resultado.metricas["arrepentimiento"] == pytest.approx(
        precision - oraculo.precision_exacta(resultado.config))


@pytest.mark.parametrize("modo", ["uniforme", "ucb1"])
def test_sin_muestra_suficiente_y_con_lote_agotado(tmp_path, modo):
    oraculo = OraculoSintetico(5, 2, 2)
    espacio = Espacio((2, 2, 1, 1, 1))
    for B, esperadas in [(3, 0), (100, 8)]:
        medidor = Medidor(oraculo, B, tmp_path / str(B) / "bitacora.jsonl")
        resultado = reparto.buscar(medidor, espacio, oraculo.datos, {"modo": modo}, Random(2))
        assert resultado.consultas == esperadas <= B
        assert (resultado.config is None) == (esperadas == 0)
        assert resultado.metricas["arrepentimiento"] is None
