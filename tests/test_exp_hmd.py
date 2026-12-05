"""Comprueba la campaña opcional sin cargar el modelo ni acceder a la red."""

from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from exp_hmd import medir, muestrear


def test_muestra_hmd_respeta_tope_y_comparte_raiz():
    busqueda = [{"id": i} for i in range(100)]
    cadenas, lote = muestrear(busqueda, 1500, 7)
    assert len({c["rol"] for c in cadenas}) == 3
    assert len({i["id"] for i in lote}) == len(lote) == 93
    assert (1 + 5 * len(cadenas)) * len(lote) == 1488
    with pytest.raises(ValueError, match="1500"):
        muestrear(busqueda, 1501, 7)


def test_reanuda_hmd_y_distingue_violaciones_de_reparaciones(tmp_path):
    busqueda = [{"id": i} for i in range(5)]
    n_llamadas = 0
    n_generadas = 0

    class OraculoFalso:
        def evaluar(self, config, instancias, semilla):
            nonlocal n_llamadas, n_generadas
            n_llamadas += 1
            if n_llamadas == 3:
                raise RuntimeError("interrupción")
            n_generadas += len(instancias)
            profundidad = len(config) - 1
            fallos = (instancias[:1] if profundidad == 0 else
                      instancias[1:] if profundidad == 5 else instancias)
            trazas = [dict(id=i["id"], violo="formato", salida="") for i in fallos]
            return SimpleNamespace(n=len(instancias), trazas=trazas,
                                   precision=(len(instancias) - len(trazas)) / len(instancias))

    with pytest.raises(RuntimeError, match="interrupción"):
        medir(tmp_path, busqueda, 32, 7, lambda *_: OraculoFalso())
    medidas = medir(tmp_path, busqueda, 32, 7, lambda *_: OraculoFalso())
    assert n_generadas == medidas["consultas"] == 32
    assert medidas["comparaciones"] == 15
    assert medidas["violaciones"] == 12
    raices = [r for r in medidas["filas"] if r["profundidad"] == 0]
    assert all(r["reparadas"] == r["deterioradas"] == 1 and r["violacion_hmd"] == 0 for r in raices)
    assert medir(tmp_path, busqueda, 32, 7, lambda *_: pytest.fail("Carga GPU innecesaria")) == medidas
    with pytest.raises(ValueError, match="evidencia existente"):
        medir(tmp_path, busqueda, 32, 8)
