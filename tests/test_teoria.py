"""Coteja las fórmulas con las consultas reservadas por el Medidor."""

from random import Random
from types import SimpleNamespace

import pytest

from oraculo_ada import teoria
from oraculo_ada.algoritmos import backtracking, coordenadas, halving, reparto
from oraculo_ada.espacio import Espacio, RANURAS
from oraculo_ada.medidor import Medidor


class OraculoDePrueba:
    """Siempre acierta y cuenta cada instancia que recibe para evaluar."""

    def __init__(self):
        self.generadas = 0

    def evaluar(self, config, instancias, semilla):
        n = len(instancias)
        self.generadas += n
        return SimpleNamespace(n=n, precision=1.0, trazas=[])


@pytest.fixture
def campaña(tmp_path):
    oraculo = OraculoDePrueba()

    def preparar(n, B):
        return Medidor(oraculo, B, tmp_path / "bitacora.jsonl"), [
            {"id": f"i{i}"} for i in range(n)
        ]

    yield preparar
    assert oraculo.generadas == sum(
        len(r["ids"]) for r in Medidor(oraculo, 10**9, tmp_path / "bitacora.jsonl").historial
        if r["tipo"] == "reserva"
    )


@pytest.mark.parametrize("k,n,t", [(1, 2, 1), (2, 3, 1), (2, 4, 3), (3, 2, 1)])
def test_backtracking_sin_poda(campaña, k, n, t):
    m = len(RANURAS)
    espacio = Espacio((k,) * m, tuple(range(t)))
    esperado = teoria.T_backtracking_peor(k, m, n, temperaturas=t)
    medidor, lote = campaña(n, esperado)
    resultado = backtracking.buscar(medidor, espacio, lote, {"poda": False}, Random(5))
    assert resultado.metricas["completo"]
    assert resultado.metricas["nodos_visitados"] == t * teoria.nodos_arbol(k, m)
    assert resultado.consultas == esperado


@pytest.mark.parametrize("C0,n0,n", [(1, 2, 10), (2, 2, 11), (3, 2, 3),
                                     (5, 3, 3), (7, 2, 11), (16, 1, 20), (17, 2, 5)])
@pytest.mark.parametrize("modo", ["bruto", "incremental"])
def test_halving_con_redondeo_y_tope(campaña, C0, n0, n, modo):
    bruto = teoria.T_halving(C0, n0, n, "bruto")
    incremental = teoria.T_halving(C0, n0, n, "incremental")
    medidor, lote = campaña(n, bruto if modo == "bruto" else incremental)
    resultado = halving.buscar(medidor, Espacio((C0, 1, 1, 1, 1)), lote,
                               {"n0": n0, "modo": modo}, Random(5))
    assert resultado.metricas["parada"] == "eliminatoria completada"
    assert sum(r["n"] for r in resultado.historial) == bruto
    assert resultado.consultas == incremental


@pytest.mark.parametrize("C0,n0,n,esperado", [
    (1, 1, 100, 0),
    (3, 1, 100, 3),
    (7, 1, 1, 11),
    (32768, 1, 100, 280376),
    (98304, 1, 100, 841428),
])
def test_T_halving_guia(C0, n0, n, esperado):
    assert teoria.T_halving(C0, n0, n, "guia") == esperado


@pytest.mark.parametrize("k,m,n0,n", [(1, 3, 50, 56), (2, 2, 50, 57),
                                     (2, 5, 51, 51), (3, 3, 52, 52)])
def test_coordenadas_primera_pasada(campaña, k, m, n0, n):
    orden = RANURAS[:m]
    espacio = Espacio((k,) * m + (1,) * (len(RANURAS) - m))
    bruto = teoria.T_coordenadas(k, m, n0, 1, False, n=n)
    medidor, lote = campaña(n, bruto)
    resultado = coordenadas.buscar(medidor, espacio, lote, {"n0": n0, "I": 1, "orden": orden},
                                   Random(5))
    assert len(resultado.decisiones) == m
    assert sum(r["n"] for r in resultado.historial) == bruto
    assert resultado.consultas == teoria.T_coordenadas(k, m, n0, 1, True, n=n)
    assert resultado.metricas["cota_filtrado_sin_cache"] == teoria.T_coordenadas(k, m, n0, 1, False)
    assert resultado.metricas["cota_filtrado_incumbente_en_cache"] == teoria.T_coordenadas(k, m, n0, 1, True)


@pytest.mark.parametrize("C,n,B", [(3, 7, 2), (5, 7, 17), (3, 2, 15), (7, 4, 28)])
@pytest.mark.parametrize("modo", ["uniforme", "ucb1"])
def test_reparto_bajo_presupuesto(campaña, C, n, B, modo):
    medidor, lote = campaña(n, B)
    resultado = reparto.buscar(medidor, Espacio((C, 1, 1, 1, 1)), lote, {"modo": modo}, Random(5))
    asignacion = resultado.decisiones[0]["asignacion"]
    uniforme = teoria.T_uniforme(C, min(n, B // C))
    esperado = min(B, C * n) if modo == "ucb1" and B >= C else uniforme
    assert resultado.consultas == sum(b["n"] for b in asignacion) == esperado <= B


def test_cifras_derivadas_de_d5_y_hoeffding():
    assert 3840 * 2 * (3840 - 1).bit_length() == 92160 != 91444
    assert teoria.T_halving(3840, 2, 100, "bruto") == 52080
    assert teoria.T_halving(3840, 2, 100, "incremental") == 29040
    assert teoria.hoeffding_eps(100, 0.05) == pytest.approx(0.13581, abs=0.00001)
    for eps, delta in [(0.1, 0.05), (0.015, 0.01), (0.25, 0.1)]:
        m = teoria.hoeffding_m(eps, delta)
        assert teoria.hoeffding_eps(m, delta) <= eps < teoria.hoeffding_eps(m - 1, delta)
