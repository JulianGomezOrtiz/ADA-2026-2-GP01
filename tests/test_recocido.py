"""Comprueba el margen del lote final y la reanudación del recocido."""

from random import Random

from oraculo_ada.algoritmos import recocido
from oraculo_ada.espacio import Espacio
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico


def test_confirma_sin_exceder_el_tope_y_reanuda(tmp_path):
    oraculo = OraculoSintetico(5, 2, 10, semilla=47)
    espacio = Espacio((2,) * 5)
    ruta = tmp_path / "bitacora.jsonl"
    parametros = dict(n0=3, I=20, tau0=0.2, alfa=0.9, inicial=espacio.config_de_indice(0))
    medidor = Medidor(oraculo, 13, ruta, semilla=47)
    resultado = recocido.buscar(medidor, espacio, oraculo.datos, parametros, Random(3))
    assert resultado.metricas["parada"] == "presupuesto reservado para confirmar"
    assert resultado.metricas["consultas_busqueda"] == 6
    assert resultado.metricas["consultas_confirmacion"] == 7
    assert resultado.consultas == medidor.B

    mejor_prefijo = max(resultado.historial[:-1], key=lambda r: r["aciertos"])
    assert resultado.config == mejor_prefijo["config"]
    assert resultado.historial[-1]["n"] == 10
    assert resultado.precision_estimada == resultado.historial[-1]["precision"]
    assert len(resultado.decisiones) > 0
    for paso in resultado.decisiones:
        assert sum(a != b for a, b in zip(paso["desde"], paso["vecino"])) == 1

    restaurado = Medidor(oraculo, 13, ruta, semilla=47)
    reanudado = recocido.buscar(restaurado, espacio, oraculo.datos, parametros, Random(3))
    assert reanudado.config == resultado.config
    assert reanudado.historial == resultado.historial
    assert reanudado.decisiones == resultado.decisiones
    assert restaurado.historial == medidor.historial
    assert reanudado.metricas["consultas_busqueda"] == reanudado.metricas["consultas_confirmacion"] == 0


def test_presupuesto_menor_al_lote_y_espacio_sin_vecinos():
    oraculo = OraculoSintetico(5, 1, 10)
    espacio = Espacio((1,) * 5)
    parametros = dict(n0=3, I=20, tau0=0.2, alfa=0.9)
    escaso = recocido.buscar(Medidor(oraculo, 9, None), espacio, oraculo.datos, parametros, Random(3))
    assert escaso.config is None
    assert escaso.consultas == 0
    suficiente = recocido.buscar(Medidor(oraculo, 10, None), espacio, oraculo.datos, parametros, Random(3))
    assert suficiente.config == espacio.config_de_indice(0)
    assert suficiente.metricas["parada"] == "sin vecinos"
    assert suficiente.consultas == 10
    assert suficiente.decisiones == []
