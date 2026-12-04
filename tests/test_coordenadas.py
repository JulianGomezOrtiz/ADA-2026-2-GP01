"""Comprueba el filtro, la confirmación y el tope de coordenadas."""

from random import Random

import pytest

from oraculo_ada.algoritmos import coordenadas
from oraculo_ada.espacio import Espacio
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico


def test_dos_etapas_y_reanudacion(tmp_path):
    oraculo = OraculoSintetico(5, 3, 100, semilla=16)
    espacio = Espacio((3,) * 5)
    ruta = tmp_path / "bitacora.jsonl"
    parametros = {"I": 1, "reinicios": 1, "inicial": espacio.config_de_indice(0)}
    resultado = coordenadas.buscar(Medidor(oraculo, 5000, ruta), espacio, oraculo.datos,
                                   parametros, Random(17))
    assert resultado.metricas["cota_filtrado_sin_cache"] == 750
    assert resultado.metricas["cota_filtrado_incumbente_en_cache"] == 500
    assert len(resultado.decisiones) == 10
    for decision in resultado.decisiones:
        assert len(decision["filtrados"]) == 3
        assert all(r["n"] == 50 for r in decision["filtrados"])
        assert all(r["n"] == 100 for r in decision["comparadas"])
        for r in decision["filtrados"]:
            opcion = r["config"][decision["ranura"]]
            assert sum(f[opcion] for f in decision["familias"].values()) == 50 - r["aciertos"]
        assert decision["elegida"] not in decision["descartes"]
    reanudada = coordenadas.buscar(Medidor(oraculo, 5000, ruta), espacio, oraculo.datos,
                                   parametros, Random(17))
    assert reanudada.decisiones == resultado.decisiones
    assert reanudada.config == resultado.config
    assert reanudada.consultas == resultado.consultas


def test_presupuesto_insuficiente_no_cambia_la_incumbente(tmp_path):
    oraculo = OraculoSintetico.perfil_real()
    espacio = Espacio()
    inicial = espacio.config_de_indice(0)
    medidor = Medidor(oraculo, 175, tmp_path / "bitacora.jsonl")
    resultado = coordenadas.buscar(medidor, espacio, oraculo.datos, {"inicial": inicial}, Random(1))
    assert resultado.config == inicial
    assert resultado.precision_estimada == oraculo.evaluar(inicial).precision
    assert resultado.consultas == 150 <= medidor.B
    assert resultado.decisiones == []


def test_empate_conserva_incumbente_y_para_tras_la_pasada(tmp_path):
    oraculo = OraculoSintetico(5, 2, 50, gamma=750)
    espacio = Espacio((2,) * 5)
    inicial = espacio.config_de_indice(1)
    medidor = Medidor(oraculo, 400, tmp_path / "bitacora.jsonl")
    resultado = coordenadas.buscar(medidor, espacio, oraculo.datos,
                                   {"inicial": inicial, "orden": ["rol"]}, Random(1))
    assert resultado.config == inicial
    assert resultado.metricas["parada"] == "pasada sin mejora"
    assert resultado.decisiones[0]["descartes"] == {1: "empate favorable a la incumbente"}
    with pytest.raises(ValueError, match="50"):
        coordenadas.buscar(medidor, espacio, oraculo.datos, {"n0": 49}, Random(1))
