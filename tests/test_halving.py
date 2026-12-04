"""Verifica rondas anidadas, costos y corte por presupuesto."""

from random import Random

import pytest

from oraculo_ada.algoritmos import halving
from oraculo_ada.espacio import Espacio
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico


@pytest.mark.parametrize(("modo", "B", "bruto", "incremental"), [
    ("incremental", 32, 48, 32),
    ("bruto", 48, 48, 32),
    ("bruto", 32, 32, 24),
])
def test_halving_costos_y_prefijos(tmp_path, modo, B, bruto, incremental):
    oraculo = OraculoSintetico(5, 2, 10, semilla=10)
    espacio = Espacio((2, 2, 2, 1, 1))
    medidor = Medidor(oraculo, B, tmp_path / "bitacora.jsonl")
    resultado = halving.buscar(medidor, espacio, oraculo.datos,
                               {"modo": modo, "n0": 2}, Random(3))
    assert resultado.consultas == incremental <= B
    assert resultado.metricas["costo_incremental"] == incremental
    assert resultado.metricas["costo_bruto"] == bruto
    assert [r["n"] for r in resultado.decisiones] == [2, 4, 8][:bruto // 16]
    ids = {}
    for reserva in (r for r in medidor.historial if r["tipo"] == "reserva"):
        ids.setdefault(reserva["id_config"], []).extend(reserva["ids"])
    lote = list(oraculo.datos)
    Random(3).shuffle(lote)
    for secuencia in ids.values():
        assert secuencia == [i["id"] for i in lote[:len(secuencia)]]


def test_halving_conserva_el_resultado_de_ultima_ronda_completa(tmp_path):
    oraculo = OraculoSintetico(5, 2, 8)
    espacio = Espacio((2, 2, 2, 1, 1))
    ruta = tmp_path / "bitacora.jsonl"
    parametros = {"P0": 5, "n0": 2}
    parcial = halving.buscar(Medidor(oraculo, 12, ruta), espacio, oraculo.datos,
                              parametros, Random(2))
    assert parcial.consultas == 12
    assert len(parcial.decisiones) == 1
    assert parcial.config == parcial.decisiones[0]["sobreviven"][0]
    completa = halving.buscar(Medidor(oraculo, 30, ruta), espacio, oraculo.datos,
                               parametros, Random(2))
    assert completa.consultas == 24
    assert completa.decisiones[0] == parcial.decisiones[0]
    assert len(completa.decisiones[-1]["sobreviven"]) == 1
