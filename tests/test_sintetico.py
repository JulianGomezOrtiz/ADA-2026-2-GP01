"""Verifica el protocolo, la separabilidad y el acoplamiento del simulador."""

from itertools import product
from math import exp

import pytest

from oraculo_ada.espacio import Espacio
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico


def test_perfil_real_y_protocolo_con_el_medidor(tmp_path):
    oraculo = OraculoSintetico.perfil_real(gamma=0.2, semilla=12)
    config = Espacio().config_de_indice(123)
    assert len(oraculo.datos) == 100
    assert all(1 <= len(instancia["familias"]) <= 5 for instancia in oraculo.datos)
    assert {i["id"] for i in oraculo.datos}.isdisjoint(i["id"] for i in oraculo.validacion)
    assert oraculo.evaluar(config, oraculo.validacion).n == len(oraculo.validacion)
    assert oraculo.evaluar(config, []).n == 0

    esperado = oraculo.evaluar(config, semilla=4)
    medidor = Medidor(oraculo, len(oraculo.datos), tmp_path / "bitacora.jsonl", semilla=4)
    resultado = medidor.evaluar(config, oraculo.datos)
    assert resultado.trazas == esperado.trazas
    assert resultado.precision == esperado.precision == (esperado.n - len(esperado.trazas)) / esperado.n
    assert resultado.n == esperado.n
    assert medidor.evaluar(config, oraculo.datos) == resultado
    assert medidor.consultas_usadas == esperado.n
    assert all(traza["violo"] in oraculo.familias and traza["salida"] for traza in resultado.trazas)


def test_muestreo_determinista_por_config_instancia_y_semilla():
    primero = OraculoSintetico.perfil_real(semilla=3)
    segundo = OraculoSintetico.perfil_real(semilla=3)
    config = Espacio().config_de_indice(10)
    resultado = primero.evaluar(config, semilla=8)
    reordenada = dict(reversed(tuple(config.items())))
    assert segundo.evaluar(reordenada, semilla=8) == resultado

    invertido = segundo.evaluar(config, reversed(segundo.datos), semilla=8)
    assert invertido.trazas == list(reversed(resultado.trazas))
    assert invertido.precision == resultado.precision
    assert primero.evaluar(config, semilla=9).trazas != resultado.trazas


def test_precision_exacta_es_la_media_de_las_probabilidades_de_cumplimiento():
    oraculo = OraculoSintetico(2, 2, 30, ("alfa", "beta"), gamma=0.4, semilla=21)
    config = {"rol": 0, "estrategia": 1}
    probable = []
    for instancia in oraculo.datos:
        danos = []
        for familia in instancia["familias"]:
            j = oraculo.familias.index(familia)
            danos.append(oraculo._danos[0, 0, j] + oraculo._danos[1, 1, j] + 0.4)
        probable.append(exp(-sum(danos)))
    assert oraculo.precision_exacta(config) == pytest.approx(sum(probable) / len(probable))


@pytest.mark.parametrize("semilla", [1, 21])
def test_sin_acoplamiento_un_barrido_alcanza_el_optimo_desde_cualquier_inicio(semilla):
    oraculo = OraculoSintetico(3, 3, 25, gamma=0, semilla=semilla)
    optimo, precision = oraculo.optimo_exacto()
    for opciones in product(range(oraculo.k), repeat=len(oraculo.ranuras)):
        config = dict(zip(oraculo.ranuras, opciones), temperatura=0.0)
        for ranura in oraculo.ranuras:
            vecinos = (dict(config, **{ranura: opcion}) for opcion in range(oraculo.k))
            config = max(vecinos, key=oraculo.precision_exacta)
        assert config == optimo
        assert oraculo.precision_exacta(config) == precision


def test_acoplamiento_crea_un_optimo_local_estricto_y_suboptimo():
    oraculo = OraculoSintetico(2, 2, 12, gamma=1, semilla=21)
    local = {"rol": 0, "estrategia": 0, "temperatura": 0.0}
    global_ = {"rol": 1, "estrategia": 1, "temperatura": 0.0}
    precision_local = oraculo.precision_exacta(local)
    for ranura in oraculo.ranuras:
        vecino = dict(local, **{ranura: 1})
        assert oraculo.precision_exacta(vecino) < precision_local

    optimo, precision = oraculo.optimo_exacto()
    assert optimo == global_
    assert precision == oraculo.precision_exacta(global_) > precision_local


@pytest.mark.parametrize(("m", "k", "n"), [(1, 19, 3), (6, 2, 127), (5, 8, 100)])
def test_fuerza_bruta_vectorizada_con_dimensiones_variables(m, k, n):
    oraculo = OraculoSintetico(m, k, n, familias=7, gamma=0.2, semilla=5)
    config, precision = oraculo.optimo_exacto()
    assert len(oraculo.datos) == n
    assert len(oraculo.ranuras) == m
    assert all(0 <= config[ranura] < k for ranura in oraculo.ranuras)
    assert oraculo.evaluar(config).n == n
    candidatos = (dict(zip(oraculo.ranuras, opciones))
                  for opciones in product(range(k), repeat=m))
    assert precision == pytest.approx(max(map(oraculo.precision_exacta, candidatos)))
