"""Presupuesto de consultas y registro persistente de una campaña."""

from collections import Counter, defaultdict
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from errno import EACCES
from hashlib import sha256
import json
from math import isclose
from operator import index
import os
from pathlib import Path
from threading import RLock
from time import perf_counter
from uuid import uuid4

if os.name == "nt":
    import msvcrt
else:
    import fcntl


class PresupuestoAgotado(RuntimeError):
    """La evaluación solicitada excedería el tope de la campaña."""


@dataclass
class ResultadoMedido:
    """Resultado de las instancias solicitadas, incluidas las recuperadas."""

    precision: float
    trazas: list[dict]
    n: int


_CORTE = b"\t# corte\n"


@contextmanager
def _bloquear(ruta):
    """Serializa la reserva y la evaluación entre procesos de una campaña."""
    with ruta.open("a+b") as archivo:
        if os.name == "nt":
            archivo.seek(0)
            while True:
                try:
                    msvcrt.locking(archivo.fileno(), msvcrt.LK_LOCK, 1)
                    break
                except OSError as error:
                    if error.errno != EACCES:
                        raise
        else:
            fcntl.flock(archivo, fcntl.LOCK_EX)
        yield  # Cerrar el descriptor también libera el bloqueo tras una excepción.


def _anexar(ruta, registros):
    datos = b"".join(
        json.dumps(registro, ensure_ascii=False, allow_nan=False).encode("utf-8") + b"\n"
        for registro in registros
    )
    if not datos:
        return
    with ruta.open("a+b") as archivo:
        if archivo.seek(0, os.SEEK_END):
            archivo.seek(-1, os.SEEK_END)
            if archivo.read(1) != b"\n":
                archivo.write(_CORTE)
        archivo.write(datos)
        archivo.flush()
        os.fsync(archivo.fileno())


def _leer(ruta):
    if not ruta.exists():
        return
    with ruta.open("rb") as archivo:
        for numero, linea in enumerate(archivo, 1):
            if not linea.endswith(b"\n"):
                break  # La siguiente escritura marcará este corte sin borrar bytes.
            if linea.endswith(_CORTE):
                continue
            try:
                yield json.loads(linea)
            except (json.JSONDecodeError, UnicodeDecodeError) as causa:
                raise ValueError(f"Registro inválido en {ruta}, línea {numero}") from causa


def _id_config(config):
    texto = json.dumps(config, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(texto.encode("utf-8")).hexdigest()


class Medidor:
    """Reserva consultas como tiquetes y confirma su resultado tras evaluarlas.

    Cada campaña usa una carpeta propia. La ruta indicada es la bitácora y
    las trazas se guardan a su lado en ``trazas.jsonl``. Los identificadores de
    instancia deben ser estables y únicos dentro de la campaña.
    Una ruta ``None`` conserva las reservas y los resultados en memoria para
    controles sintéticos de una sola ejecución.
    """

    def __init__(self, oraculo, B, ruta_bitacora, semilla=1):
        self.B = index(B)
        if self.B < 0:
            raise ValueError("El presupuesto debe ser no negativo")
        self.semilla = index(semilla)
        self._oraculo = oraculo
        self._ruta = Path(ruta_bitacora) if ruta_bitacora is not None else None
        if self._ruta is None:
            self._bloqueo_memoria = RLock()
            self._historial = []
            self._reservadas = set()
            self._resultados = {}
            return

        self._ruta.parent.mkdir(parents=True, exist_ok=True)
        self._ruta_trazas = self._ruta.with_name("trazas.jsonl")
        if self._ruta == self._ruta_trazas:
            raise ValueError("La bitácora y el archivo de trazas deben ser distintos")
        self._ruta_bloqueo = self._ruta.with_suffix(self._ruta.suffix + ".lock")
        self._bytes_bitacora = None
        with self._bloquear_campana():
            self._sincronizar()

    def _bloquear_campana(self):
        if self._ruta is None:
            return self._bloqueo_memoria
        return _bloquear(self._ruta_bloqueo)

    def _tamano_bitacora(self):
        return self._ruta.stat().st_size if self._ruta.exists() else 0

    def _sincronizar(self):
        if self._ruta is None:
            return
        tamano = self._tamano_bitacora()
        if tamano == self._bytes_bitacora:
            return
        historial = list(_leer(self._ruta))
        confirmadas = {r["evaluacion"] for r in historial if r["tipo"] == "resultado"}
        trazas = defaultdict(dict)
        if confirmadas:
            for registro in _leer(self._ruta_trazas):
                evaluacion = registro.pop("evaluacion")
                if evaluacion in confirmadas:
                    trazas[evaluacion][registro["id"]] = registro

        self._historial = []
        self._reservadas = set()
        self._resultados = {}
        for registro in historial:
            self._incorporar(registro, trazas.get(registro.get("evaluacion"), {}))
        self._bytes_bitacora = tamano

    def _incorporar(self, registro, trazas):
        claves = [(registro["id_config"], id_instancia, registro["semilla"])
                  for id_instancia in registro["ids"]]
        if registro["tipo"] == "reserva":
            self._reservadas.update(claves)
        elif registro["tipo"] == "resultado":
            if len(trazas) != registro["n"] - registro["aciertos"]:
                raise ValueError("El resultado confirmado no tiene todas sus trazas")
            self._resultados.update((clave, trazas.get(clave[1])) for clave in claves)
        else:
            raise ValueError(f"Tipo de registro desconocido: {registro['tipo']}")
        self._historial.append(registro)

    def _registrar(self, registro, trazas):
        if self._ruta is not None:
            _anexar(self._ruta, (registro,))
        self._incorporar(registro, trazas)
        if self._ruta is not None:
            self._bytes_bitacora = self._tamano_bitacora()

    @property
    def consultas_usadas(self):
        with self._bloquear_campana():
            self._sincronizar()
            return len(self._reservadas)

    @property
    def consultas_restantes(self):
        return max(0, self.B - self.consultas_usadas)

    @property
    def historial(self):
        with self._bloquear_campana():
            self._sincronizar()
            return deepcopy(self._historial)

    def evaluar(self, config, instancias, *, margen=0):
        """Evalúa el lote dejando margen para consultas futuras si reserva pares nuevos."""
        margen = index(margen)
        if margen < 0:
            raise ValueError("El margen de consultas debe ser no negativo")
        config = dict(config)
        config["temperatura"] = float(config.get("temperatura", 0.0)) or 0.0
        identidad = _id_config(config)
        semilla = self.semilla
        por_clave = {}
        for instancia in instancias:
            clave = (identidad, instancia["id"], semilla)
            por_clave.setdefault(clave, instancia)

        with self._bloquear_campana():
            self._sincronizar()
            nuevas = [clave for clave in por_clave if clave not in self._reservadas]
            restantes = max(0, self.B - len(self._reservadas))
            if nuevas and len(nuevas) + margen > restantes:
                raise PresupuestoAgotado(
                    f"Se necesitan {len(nuevas)} consultas y un margen de {margen}; quedan {restantes}")
            datos = dict(id_config=identidad, config=config, semilla=semilla)
            if nuevas:
                self._registrar(dict(datos, tipo="reserva", ids=[c[1] for c in nuevas]), {})
            pendientes = [instancia for clave, instancia in por_clave.items()
                          if clave not in self._resultados]
            if pendientes:
                self._evaluar_pendientes(datos, pendientes)
            fallos = [self._resultados[clave] for clave in por_clave
                      if self._resultados[clave] is not None]
            n = len(por_clave)
            return ResultadoMedido((n - len(fallos)) / n if n else 0.0, deepcopy(fallos), n)

    def _evaluar_pendientes(self, datos, instancias):
        ids = [instancia["id"] for instancia in instancias]
        inicio = perf_counter()
        resultado = self._oraculo.evaluar(datos["config"].copy(), instancias, datos["semilla"])
        segundos = perf_counter() - inicio
        trazas = {traza["id"]: dict(traza) for traza in resultado.trazas}
        aciertos = len(ids) - len(trazas)
        if (resultado.n != len(ids) or len(trazas) != len(resultado.trazas)
                or not trazas.keys() <= set(ids)
                or not isclose(resultado.precision, aciertos / len(ids), abs_tol=1e-9)):
            raise ValueError("El resultado del oráculo no coincide con las instancias o sus trazas")

        evaluacion = uuid4().hex
        familias = Counter(traza["violo"] for traza in trazas.values())
        if self._ruta is not None:
            _anexar(self._ruta_trazas, (dict(traza, evaluacion=evaluacion) for traza in trazas.values()))
        registro = dict(datos, tipo="resultado", evaluacion=evaluacion, aciertos=aciertos,
                        n=len(ids), ids=ids, familias=dict(familias), segundos=segundos)
        self._registrar(registro, trazas)
