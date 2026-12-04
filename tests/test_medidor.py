"""Prueba el presupuesto y la reanudación sin importar el oráculo del curso."""

from concurrent.futures import ThreadPoolExecutor
import json
from threading import Barrier
from types import SimpleNamespace

import pytest

from oraculo_ada.medidor import Medidor, PresupuestoAgotado


class OraculoFalso:
    """Falla en las instancias marcadas y puede simular una desconexión."""

    def __init__(self, ruta, interrumpir=False):
        self.ruta = ruta
        self.interrumpir = interrumpir
        self.llamadas = []

    def evaluar(self, config, instancias, semilla):
        ids = [instancia["id"] for instancia in instancias]
        reservas = [r for r in _registros(self.ruta) if r["tipo"] == "reserva"]
        assert set(ids) <= {i for r in reservas if r["config"] == config
                            and r["semilla"] == semilla for i in r["ids"]}
        self.llamadas.append((config, ids, semilla))
        if self.interrumpir:
            self.interrumpir = False
            raise RuntimeError("desconexión")
        trazas = [dict(id=instancia["id"], violo="formato", salida="salida inválida")
                  for instancia in instancias if instancia.get("falla")]
        return SimpleNamespace(precision=1 - len(trazas) / len(ids), trazas=trazas, n=len(ids))


def _registros(ruta):
    return [json.loads(linea)
            for linea in ruta.read_text(encoding="utf-8").splitlines(keepends=True)
            if linea.endswith("\n") and not linea.endswith("\t# corte\n")]


def test_reusa_pares_confirmados_y_combina_trazas(tmp_path):
    ruta = tmp_path / "bitacora.jsonl"
    oraculo = OraculoFalso(ruta)
    medidor = Medidor(oraculo, 3, ruta)
    a, b, c = {"id": "a", "falla": True}, {"id": "b"}, {"id": "c", "falla": True}

    primera = medidor.evaluar({"rol": 1, "cierre": 0, "temperatura": 0}, [a, b, a])
    segunda = medidor.evaluar({"cierre": 0, "rol": 1}, [c, b, a])
    segunda.trazas[0]["salida"] = "edición externa"
    tercera = medidor.evaluar({"rol": 1, "temperatura": 0.0, "cierre": 0}, [a])

    assert (primera.n, primera.precision) == (2, 0.5)
    assert (segunda.n, segunda.precision) == (3, 1 / 3)
    assert [traza["id"] for traza in segunda.trazas] == ["c", "a"]
    assert tercera.trazas == primera.trazas
    assert [ids for _, ids, _ in oraculo.llamadas] == [["a", "b"], ["c"]]
    assert (medidor.consultas_usadas, medidor.consultas_restantes) == (3, 0)
    reserva, resultado, otra_reserva, otro_resultado = medidor.historial
    assert (reserva["tipo"], reserva["ids"]) == ("reserva", ["a", "b"])
    assert (resultado["aciertos"], resultado["n"], resultado["familias"]) == (1, 2, {"formato": 1})
    assert resultado["segundos"] >= 0
    assert otra_reserva["ids"] == otro_resultado["ids"] == ["c"]
    trazas = _registros(tmp_path / "trazas.jsonl")
    assert [(t["id"], t["violo"], t["salida"]) for t in trazas] == [
        ("a", "formato", "salida inválida"), ("c", "formato", "salida inválida")
    ]


def test_tope_rechaza_el_lote_completo_antes_de_reservar(tmp_path):
    ruta = tmp_path / "bitacora.jsonl"
    oraculo = OraculoFalso(ruta)
    medidor = Medidor(oraculo, 1, ruta)
    with pytest.raises(PresupuestoAgotado):
        medidor.evaluar({}, [{"id": "a"}, {"id": "b"}])
    assert medidor.consultas_usadas == 0
    assert medidor.historial == oraculo.llamadas == []
    assert not ruta.exists()
    assert medidor.evaluar({}, [{"id": "a"}]).precision == 1
    with pytest.raises(PresupuestoAgotado):
        medidor.evaluar({"rol": 0}, [{"id": "a"}])
    assert len(oraculo.llamadas) == 1


def test_reanuda_una_reserva_y_recupera_trazas_ya_confirmadas(tmp_path):
    ruta = tmp_path / "bitacora.jsonl"
    oraculo = OraculoFalso(ruta, interrumpir=True)
    instancias = [{"id": "a", "falla": True}, {"id": "b"}]
    medidor = Medidor(oraculo, 2, ruta, semilla=9)
    with pytest.raises(RuntimeError, match="desconexión"):
        medidor.evaluar({}, instancias)
    assert medidor.consultas_usadas == 2
    assert [r["tipo"] for r in medidor.historial] == ["reserva"]

    reanudado = Medidor(oraculo, 2, ruta, semilla=9)
    resultado = reanudado.evaluar({}, instancias)
    lector = Medidor(OraculoFalso(ruta), 2, ruta, semilla=9)
    assert lector.evaluar({}, instancias) == resultado
    assert resultado.precision == 0.5
    assert [r["tipo"] for r in lector.historial] == ["reserva", "resultado"]
    assert len(oraculo.llamadas) == 2
    assert lector.consultas_restantes == 0


def test_semillas_distintas_se_reservan_por_separado(tmp_path):
    ruta = tmp_path / "bitacora.jsonl"
    oraculo = OraculoFalso(ruta)
    primero = Medidor(oraculo, 2, ruta, semilla=1)
    segundo = Medidor(oraculo, 2, ruta, semilla=2)
    for medidor in (primero, segundo):
        medidor.evaluar({}, [{"id": "x"}])
    assert [semilla for _, _, semilla in oraculo.llamadas] == [1, 2]
    assert primero.consultas_usadas == segundo.consultas_usadas == 2


def test_recupera_un_final_truncado_y_descarta_trazas_sin_resultado(tmp_path, monkeypatch):
    from oraculo_ada import medidor as modulo

    ruta = tmp_path / "bitacora.jsonl"
    oraculo = OraculoFalso(ruta)
    medidor = Medidor(oraculo, 1, ruta)
    instancias = [{"id": "a", "falla": True}]
    anexar = modulo._anexar

    def escribir_hasta_el_corte(destino, registros):
        registros = list(registros)
        if destino == ruta and registros[0]["tipo"] == "resultado":
            with ruta.open("ab") as archivo:
                archivo.write(b'{"tipo":"result')
            raise OSError("escritura interrumpida")
        anexar(destino, registros)

    with monkeypatch.context() as parche:
        parche.setattr(modulo, "_anexar", escribir_hasta_el_corte)
        with pytest.raises(OSError, match="interrumpida"):
            medidor.evaluar({}, instancias)
    prefijo = ruta.read_bytes()
    reanudado = Medidor(oraculo, 1, ruta)
    resultado = reanudado.evaluar({}, instancias)
    assert ruta.read_bytes().startswith(prefijo)
    assert reanudado.consultas_usadas == 1
    assert resultado.precision == 0
    assert len(_registros(tmp_path / "trazas.jsonl")) == 2
    nuevo_lector = Medidor(oraculo, 1, ruta)
    assert nuevo_lector.evaluar({}, instancias) == resultado
    assert len(oraculo.llamadas) == 2


def test_dos_medidores_no_sobrepasan_el_tope_compartido(tmp_path):
    ruta = tmp_path / "bitacora.jsonl"
    oraculo = OraculoFalso(ruta)
    medidores = [Medidor(oraculo, 1, ruta) for _ in range(2)]
    barrera = Barrier(2)

    def intentar(i):
        barrera.wait(timeout=5)
        try:
            return medidores[i].evaluar({}, [{"id": str(i)}]).n
        except PresupuestoAgotado:
            return 0

    with ThreadPoolExecutor(max_workers=2) as ejecutor:
        assert sorted(ejecutor.map(intentar, range(2))) == [0, 1]
    assert len(oraculo.llamadas) == 1
    assert all(medidor.consultas_usadas == 1 for medidor in medidores)
