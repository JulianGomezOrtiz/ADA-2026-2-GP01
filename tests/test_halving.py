"""Verifica rondas anidadas, costos y corte por presupuesto."""

from random import Random

import pytest

from oraculo_ada.algoritmos import halving
from oraculo_ada.espacio import Espacio
from oraculo_ada.medidor import Medidor, ResultadoMedido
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


class ContadorDeSolicitudes:
    """Doble del Medidor que registra las evaluaciones solicitadas, sin disco."""

    consultas_usadas = 0

    def __init__(self):
        self.bruto = 0

    def evaluar(self, config, instancias):
        n = len(instancias)
        self.bruto += n
        return ResultadoMedido(1.0, [], n)


@pytest.mark.parametrize("temperaturas,candidatos,bruto,rondas,finalistas", [
    ((0.0,), 32768, 280376, 15, 1),
    ((0.0, 0.3, 0.7), 98304, 841428, 16, 2),
])
def test_halving_guia_controles_exactos(temperaturas, candidatos, bruto, rondas, finalistas):
    espacio = Espacio(temperaturas=temperaturas)
    contador = ContadorDeSolicitudes()
    lote = [{"id": i} for i in range(100)]
    resultado = halving.buscar(contador, espacio, lote, {"modo": "guia", "n0": 1}, Random(20261205))

    assert espacio.tamano == candidatos
    assert len(resultado.decisiones) == rondas
    assert [r["n"] for r in resultado.decisiones] == [1, 2, 4, 8, 16, 32, 64] + [100] * (rondas - 7)
    assert resultado.metricas["costo_bruto"] == contador.bruto == bruto
    assert len(resultado.decisiones[-1]["sobreviven"]) == finalistas
    assert resultado.config == espacio.config_de_indice(0)


@pytest.mark.parametrize("B,consultas,bruto,rondas", [(11, 11, 15, 2), (9, 9, 7, 1)])
@pytest.mark.parametrize("persistente", [True, False])
def test_halving_guia_limita_consultas_unicas(tmp_path, B, consultas, bruto, rondas, persistente):
    oraculo = OraculoSintetico(5, 7, 2, semilla=3)
    espacio = Espacio((7, 1, 1, 1, 1))
    bitacora = tmp_path / "bitacora.jsonl" if persistente else None
    medidor = Medidor(oraculo, B, bitacora, semilla=3)
    resultado = halving.buscar(medidor, espacio, oraculo.datos,
                               {"modo": "guia", "n0": 1}, Random(3))

    assert resultado.consultas == consultas
    assert resultado.metricas["costo_bruto"] == bruto
    assert len(resultado.decisiones) == rondas
    assert resultado.config == resultado.decisiones[-1]["sobreviven"][0]
    reservas = (r for r in medidor.historial if r["tipo"] == "reserva")
    assert sum(len(r["ids"]) for r in reservas) == consultas


def test_halving_guia_un_candidato_sin_evaluar():
    espacio = Espacio((1, 1, 1, 1, 1))
    contador = ContadorDeSolicitudes()
    resultado = halving.buscar(contador, espacio, [{"id": 0}], {"modo": "guia"}, Random(3))

    assert resultado.config == espacio.config_de_indice(0)
    assert resultado.precision_estimada is None
    assert resultado.decisiones == []
    assert resultado.metricas["costo_bruto"] == contador.bruto == 0
