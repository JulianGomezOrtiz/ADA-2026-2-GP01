"""Pruebas de integración del registro, el presupuesto y la reanudación de F5."""

import csv
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest


RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import corrida_f5 as corrida
from evidencia_f5 import ORIGEN, SoloRegistro, leer, particiones, reconstruir_validacion, reportar
from oraculo_ada.medidor import Medidor
from oraculo_ada.sintetico import OraculoSintetico


def test_la_entrega_se_reconstruye_sin_gpu_y_detecta_una_seleccion_alterada(tmp_path):
    busqueda, calibracion = corrida.base_real(tmp_path)
    _, visible = particiones(RAIZ)
    resultado = leer(ORIGEN / "coordenadas" / "resultado.json")
    historial = tmp_path / "origen" / "validacion" / "bitacora.jsonl"
    registrado = historial.read_bytes()
    corrida.base_real(tmp_path)
    assert historial.read_bytes() == registrado
    assert calibracion["vram_modelo_GB"] > 0

    reportar(tmp_path, ORIGEN, busqueda)
    with (tmp_path / "evaluaciones.csv").open(encoding="utf-8", newline="") as archivo:
        assert len(list(csv.DictReader(archivo))) == len(resultado["historial"])
    with (tmp_path / "curva.csv").open(encoding="utf-8", newline="") as archivo:
        consultas = list(csv.DictReader(archivo))
    assert float(consultas[-1]["mejor_precision"]) == resultado["precision_estimada"]
    assert int(consultas[-1]["consultas"]) == resultado["consultas"]

    comando = [sys.executable, str(RAIZ / "scripts" / "verificar_entrega.py"), str(tmp_path)]
    subprocess.run(comando, check=True, capture_output=True)
    entrega = tmp_path / "entrega.json"
    original = entrega.read_text(encoding="utf-8")
    datos = json.loads(original)
    datos["semana"] = float(datos["semana"])
    entrega.write_text(json.dumps(datos), encoding="utf-8")
    invalida = subprocess.run(comando, capture_output=True)
    assert invalida.returncode != 0
    assert b"semana entera 11" in invalida.stderr
    entrega.write_text(original, encoding="utf-8")
    seleccion = tmp_path / "seleccion.json"
    seleccion.write_text(seleccion.read_text(encoding="utf-8").replace('"rol": 5', '"rol": 0'), encoding="utf-8")
    with pytest.raises(ValueError, match="huella"):
        reconstruir_validacion(tmp_path, tmp_path / "origen", busqueda, visible)


def test_evaluacion_privada_inicia_una_bitacora_nueva_sin_cache(tmp_path, monkeypatch):
    (tmp_path / "datos_privados.json").write_text("[]", encoding="utf-8")
    instancias = [{"id": "privada"}]
    llamadas = []

    class Oraculo:
        def __init__(self, modelo, datos, *, validacion, cache, **opciones):
            assert cache is None
            self.validacion = validacion

        def validar(self, config, n, semilla):
            llamadas.append(config)
            return SimpleNamespace(n=1, precision=1.0, trazas=[])

    monkeypatch.setitem(sys.modules, "ayudas", SimpleNamespace(cargar_modelo=lambda _: None,
                                                             cargar_datos=lambda _: instancias))
    monkeypatch.setitem(sys.modules, "ifbench.instructions_registry", SimpleNamespace(INSTRUCTION_DICT={}))
    monkeypatch.setitem(sys.modules, "oraculo", SimpleNamespace(Oraculo=Oraculo))
    entrega = RAIZ / "entrega.json"
    resultados = tmp_path / "resultados"
    for _ in range(2):
        corrida.evaluar_entrega(entrega, [tmp_path], resultados)
    assert llamadas == [leer(entrega)["config"]] * 2
    assert len(list(resultados.glob("privada/*/ejecucion-*/resultado.json"))) == 2
    assert not list(resultados.rglob("cache_oraculo.json"))


def test_halving_reanuda_reservas_y_respeta_el_total_con_un_oraculo_sintetico(tmp_path, monkeypatch):
    busqueda, calibracion = corrida.base_real(tmp_path)
    sintetico = OraculoSintetico.perfil_real(semilla=17)
    equivalentes = {real["id"]: dict(sim, id=real["id"]) for real, sim in zip(busqueda, sintetico.datos)}
    llamadas = []

    class Oraculo:
        def __init__(self, *args, **kwargs):
            pass

        def evaluar(self, config, instancias, semilla):
            llamadas.extend((config, i["id"]) for i in instancias)
            if len(llamadas) == corrida.B_CALIBRACION_GPU + corrida.N0:
                raise RuntimeError("Se desconectó el entorno")
            return sintetico.evaluar(config, [equivalentes[i["id"]] for i in instancias], semilla)

    cuda = SimpleNamespace(reset_peak_memory_stats=lambda: None, max_memory_allocated=lambda: 1024,
                           get_device_name=lambda: "GPU simulada")
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(cuda=cuda))
    monkeypatch.setitem(sys.modules, "ayudas", SimpleNamespace(cargar_modelo=lambda modelo: None))
    monkeypatch.setitem(sys.modules, "oraculo", SimpleNamespace(Oraculo=Oraculo))
    with pytest.raises(RuntimeError, match="desconectó"):
        corrida.ejecutar_secundarias(tmp_path, busqueda, calibracion, 0.05, 0.0)

    ruta = tmp_path / "busqueda_secundaria" / "bitacora.jsonl"
    prefijo = ruta.read_bytes()
    ajustes = corrida.ejecutar_secundarias(tmp_path, busqueda, calibracion, 0.05, 0.0)
    assert ruta.read_bytes().startswith(prefijo)
    halving = leer(tmp_path / "halving" / "resultado.json")
    assert 0 < halving["consultas_nuevas"] <= ajustes["B_halving"]
    assert halving["metricas"]["parada"] == "eliminatoria completada"
    medidor = Medidor(SoloRegistro(), 0, ruta)
    assert medidor.consultas_usadas == halving["consultas"]
    assert halving["consultas"] == (leer(tmp_path / "seleccion.json")["consultas_busqueda"]
                                     + ajustes["B_calibracion"] + halving["consultas_nuevas"])
    assert leer(tmp_path / "calibracion_gpu.json")["vram_pico_generacion_bytes"] == 1024
    antes = list(llamadas)
    corrida.ejecutar_secundarias(tmp_path, busqueda, calibracion, 0.05, 0.0)
    assert llamadas == antes
