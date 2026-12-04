"""Comprueba la hipótesis sintética y el corte del árbol por presupuesto."""

from random import Random

from oraculo_ada.algoritmos import backtracking
from oraculo_ada.espacio import Espacio
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico


def test_prefijo_no_pierde_aciertos_de_sus_extensiones(tmp_path):
    oraculo = OraculoSintetico(5, 2, 70, gamma=0, semilla=11)
    espacio = Espacio((2,) * 5)
    medidor = Medidor(oraculo, 70 * 6, tmp_path / "bitacora.jsonl")
    completa = espacio.config_de_indice(11)
    fallos = set()
    for profundidad in range(6):
        prefijo = dict(list(completa.items())[:profundidad], temperatura=0.0)
        nuevos = {t["id"] for t in medidor.evaluar(prefijo, oraculo.datos).trazas}
        assert fallos <= nuevos
        fallos = nuevos


def test_backtracking_coincide_con_optimo_exacto_gamma_cero(tmp_path):
    oraculo = OraculoSintetico(5, 2, 160, gamma=0, semilla=11)
    espacio = Espacio((2,) * 5)
    optimo, precision = oraculo.optimo_exacto()
    medidor = Medidor(oraculo, 63 * 160, tmp_path / "poda" / "bitacora.jsonl")
    resultado = backtracking.buscar(medidor, espacio, oraculo.datos, {}, Random(2))
    completo = backtracking.buscar(
        Medidor(oraculo, medidor.B, tmp_path / "completo" / "bitacora.jsonl"),
        espacio, oraculo.datos, {"poda": False}, Random(2))
    assert resultado.config == optimo
    assert oraculo.precision_exacta(resultado.config) == precision
    assert resultado.precision_estimada == completo.precision_estimada
    assert resultado.metricas["completo"]
    assert completo.metricas["nodos_visitados"] == 63
    assert 0 < resultado.metricas["nodos_podados"]
    assert resultado.consultas < completo.consultas <= medidor.B


def test_backtracking_conserva_incumbente_si_no_cabe_el_arbol(tmp_path):
    oraculo = OraculoSintetico(5, 2, 20)
    espacio = Espacio((2,) * 5)
    medidor = Medidor(oraculo, 43, tmp_path / "bitacora.jsonl")
    inicial = espacio.config_de_indice(0)
    resultado = backtracking.buscar(medidor, espacio, oraculo.datos,
                                     {"incumbente": inicial}, Random(2))
    assert resultado.config == inicial
    assert resultado.consultas == 40 <= medidor.B
    assert not resultado.metricas["completo"]
