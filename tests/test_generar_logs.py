"""Verifica las entregas y que las trazas se puedan auditar y regenerar."""

from collections import Counter, defaultdict
from math import log, sqrt
import json
from pathlib import Path
from shutil import copytree
import subprocess
import sys

import pytest

from oraculo_ada.espacio import RANURAS


RAIZ = Path(__file__).resolve().parents[1]
SEMILLA = 20261205
ARCHIVOS = {
    "eliminacion_sucesiva_temperatura": ("halving_temperatura",),
    "coordenadas_recocido": ("recocido", "coordenadas"),
    "reparto_ucb1": ("ucb1", "uniforme"),
    "backtracking_referencia": ("backtracking",),
}


def ejecutar(script, *argumentos, check=True):
    return subprocess.run([sys.executable, str(RAIZ / "scripts" / script), *map(str, argumentos)],
                          cwd=RAIZ, capture_output=True, check=check, text=True, encoding="utf-8",
                          errors="replace")


@pytest.fixture(scope="module")
def evidencia(tmp_path_factory):
    salida = tmp_path_factory.mktemp("segunda-entrega")
    ejecutar("generar_logs.py", "--semilla", SEMILLA, "--salida", salida)
    return salida


def filas(salida, log):
    return [json.loads(linea) for linea in (salida / "logs" / f"{log}.jsonl").read_text(encoding="utf-8").splitlines()]


def test_entregas_validas(evidencia):
    ejecutar("verificar_entrega.py", "--variantes", evidencia)
    assert {p.stem for p in (evidencia / "entregas").glob("*.json")} == {f"entrega_{a}" for a in ARCHIVOS}
    for archivo, logs in ARCHIVOS.items():
        entrega = json.loads((evidencia / "entregas" / f"entrega_{archivo}.json").read_bytes())
        piezas = [entrega, entrega["comparacion"]] if len(logs) == 2 else [entrega]
        for pieza, log in zip(piezas, logs):
            assert (pieza["grupo"], pieza["semana"]) == ("GP01", 11)
            assert set(pieza["config"]) == {*RANURAS, "temperatura"}
            meta = pieza["metadatos"]
            assert meta["oraculo"] == "sintetico"
            assert meta["semilla"] == SEMILLA
            assert meta["ruta_log"] == f"logs/{log}.jsonl"
            assert 0 < meta["consultas_usadas"] <= meta["parametros"]["B"]
            assert 0 <= meta["precision_estimada"] <= 1


@pytest.mark.parametrize("campo,valor", [("rol", 8), ("temperatura", 0.3), ("temperatura", True)])
def test_rechaza_configuracion_fuera_del_catalogo(evidencia, tmp_path, campo, valor):
    copytree(evidencia, tmp_path, dirs_exist_ok=True)
    ruta = tmp_path / "entregas" / "entrega_coordenadas_recocido.json"
    datos = json.loads(ruta.read_bytes())
    datos["comparacion"]["config"][campo] = valor
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    error = ejecutar("verificar_entrega.py", "--variantes", tmp_path, check=False)
    assert error.returncode != 0
    assert ruta.name in error.stderr


def test_podas_y_camino_optimo(evidencia):
    *nodos, resumen = filas(evidencia, "backtracking")
    podas = [n for n in nodos if n["decision"] == "podar"]
    assert 0 < len(podas) == resumen["nodos_podados"]
    assert len(nodos) == resumen["nodos_visitados"] < sum(4 ** p for p in range(5))
    assert all(n["cota_U"] <= n["mejor_actual"] for n in podas)
    assert all(n["profundidad"] == len(n["prefijo"]) - 1 for n in nodos)
    camino = resumen["camino_optimo"]
    assert len(camino) == 5
    assert all(dict(camino[-1], **prefijo) == camino[-1] for prefijo in camino)
    assert all(any(n["prefijo"] == p and n["decision"] == "expandir" for n in nodos) for p in camino)
    assert resumen["precision_optima_observada"] == max(n["cota_U"] for n in nodos if n["hoja"])
    assert [n["consultas"] for n in nodos] == sorted(n["consultas"] for n in nodos)


def test_decisiones_de_eliminacion_y_busqueda_local(evidencia):
    rondas = filas(evidencia, "halving_temperatura")
    for anterior, actual in zip(rondas, rondas[1:]):
        assert actual["candidatos"] == len(anterior["sobrevivientes"])
        assert actual["n_r"] == 2 * anterior["n_r"]
        assert {s["id"] for s in actual["sobrevivientes"]} <= {s["id"] for s in anterior["sobrevivientes"]}
    for ronda in rondas:
        assert ronda["evaluaciones_brutas"] == ronda["n_r"] * ronda["candidatos"]
        assert ronda["descartados"] + len(ronda["sobrevivientes"]) == ronda["candidatos"]
    for paso in filas(evidencia, "coordenadas"):
        completas = {r["opcion"]: r["aciertos_lote"] for r in paso["opciones"] if r["aciertos_lote"] is not None}
        assert completas[paso["elegida"]] == max(completas.values())
        if paso["motivo"] == "empate conservando la incumbente":
            assert paso["elegida"] == paso["incumbente"]
    recocido = filas(evidencia, "recocido")
    assert {p["aceptada"] for p in recocido} == {False, True}
    for anterior, actual in zip(recocido, recocido[1:]):
        assert actual["iteracion"] == anterior["iteracion"] + 1
        assert actual["tau"] < anterior["tau"]
        assert actual["consultas_acumuladas"] >= anterior["consultas_acumuladas"]
        assert actual["mejor_hasta_ahora"]["precision"] >= anterior["mejor_hasta_ahora"]["precision"]


def test_repartos_comparten_brazos_y_prefijos(evidencia):
    uniforme = defaultdict(list)
    for fila in filas(evidencia, "uniforme"):
        uniforme[tuple(fila["candidato"].values())].append(fila["muestra"])
    ucb1 = defaultdict(list)
    aciertos = Counter()
    for fila in filas(evidencia, "ucb1"):
        brazo = tuple(fila["brazo"].values())
        n = len(ucb1[brazo])
        if n:
            assert fila["indice_ucb"] == pytest.approx(aciertos[brazo] / n + sqrt(2 * log(fila["tirada"] - 1) / n))
        else:
            assert fila["indice_ucb"] is None
        ucb1[brazo].append(fila["muestra"])
        assert fila["recompensa"] in (0, 1)
        aciertos[brazo] += fila["recompensa"]
    assert set(uniforme) == set(ucb1)
    assert sum(map(len, uniforme.values())) == sum(map(len, ucb1.values()))
    for brazo, muestras in ucb1.items():
        longitud = min(len(muestras), len(uniforme[brazo]))
        assert muestras[:longitud] == uniforme[brazo][:longitud]


def test_regeneracion_identica(evidencia, tmp_path):
    ejecutar("generar_logs.py", "--semilla", SEMILLA, "--salida", tmp_path)

    def contenido(salida):
        return {ruta.relative_to(salida): ruta.read_bytes() for ruta in salida.glob("*/*")}

    original = contenido(evidencia)
    assert contenido(tmp_path) == original
    assert sum(map(len, original.values())) < 10_000_000
