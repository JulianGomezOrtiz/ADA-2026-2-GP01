"""Verifica la indexación, la restricción y el muestreo del espacio."""

from itertools import product
from random import Random

import pytest

from oraculo_ada.espacio import CAMPOS, Espacio


@pytest.mark.parametrize("k", range(2, 9))
def test_biyeccion_en_orden_de_base_mixta(k):
    temperaturas = (0.0, 0.3, 0.7)
    espacio = Espacio((k,) * 5, temperaturas)
    assert espacio.tamano == k**5 * len(temperaturas)
    for i, valores in enumerate(product(*(range(k),) * 5, temperaturas)):
        config = dict(zip(CAMPOS, valores))
        assert espacio.config_de_indice(i) == config
        assert espacio.indice_de_config(config) == i


def test_subespacio_anidado_y_vecinos_conservan_indices_del_catalogo():
    espacio = Espacio((4, 1, 2, 1, 2), (0.0, 0.7))
    subespacio = espacio.subespacio({"rol": [3, 1], "temperatura": [0.7]})
    subespacio = subespacio.subespacio({"cierre": [1], "formato": [1]})
    assert subespacio.tamano == 2
    primera, segunda = (subespacio.config_de_indice(i) for i in range(2))
    assert primera == dict(rol=3, estrategia=0, formato=1, estilo=0, cierre=1, temperatura=0.7)
    assert segunda == dict(primera, rol=1)
    assert subespacio.indice_de_config(segunda) == 1
    assert subespacio.vecinos(primera, "rol") == [segunda]
    assert subespacio.vecinos(primera, "temperatura") == []


def test_muestra_reproducible_sin_reemplazo():
    espacio = Espacio((2, 1, 1, 2, 2))
    muestra = espacio.muestra(espacio.tamano, Random(12))
    assert muestra == espacio.muestra(espacio.tamano, Random(12))
    assert set(map(espacio.indice_de_config, muestra)) == set(range(espacio.tamano))


def test_rechaza_indices_y_subespacios_invalidos():
    espacio = Espacio()
    for i in (-1, espacio.tamano):
        with pytest.raises(IndexError):
            espacio.config_de_indice(i)
    with pytest.raises(ValueError):
        espacio.indice_de_config({"rol": 0})
    with pytest.raises(ValueError):
        espacio.indice_de_config(dict(espacio.config_de_indice(0), rol=8))
    for opciones in ({"rol": []}, {"rol": [0, 0]}, {"rol": [8]}, {"otra": [0]}):
        with pytest.raises(ValueError):
            espacio.subespacio(opciones)
