"""Reajusta E1 y mide el escalamiento de dos búsquedas exactas en CPU."""

import csv
from hashlib import sha256
import json
import os
from pathlib import Path
from random import Random
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from exp_comun import argumentos, escribir_csv, graficar

import numpy as np

from oraculo_ada.algoritmos import backtracking
from oraculo_ada.algoritmos.comun import Sesion
from oraculo_ada.espacio import Espacio
from oraculo_ada.medidor import Medidor, PresupuestoAgotado, ResultadoMedido
from oraculo_ada.sintetico import OraculoSintetico


TAMANOS = (100, 300, 1000, 3000, 10000)
REPETICIONES = 3
K = 4
M = 5
TOPE_SERIE = 300


class SimuladorPorLote(OraculoSintetico):
    """Comparte los umbrales del simulador original entre los nodos de un lote."""

    def preparar(self):
        self.instancias = {
            instancia["id"]: self._umbrales(instancia) for instancia in self.datos
        }
        self.familias_lote, self.umbrales_lote = map(np.array, zip(*self.instancias.values()))

    def _umbrales(self, instancia):
        identidad = [0.0, instancia["id"], self.semilla, self.semilla]
        clave = json.dumps(identidad, separators=(",", ":"), allow_nan=False).encode()
        rng = Random(sha256(clave).digest())
        familias = [self._indice_familia[f] for f in instancia["familias"]]
        umbrales = [rng.random() for _ in familias]
        relleno = len(self.familias) - len(familias)
        return familias + [0] * relleno, umbrales + [-1.0] * relleno

    def evaluar(self, config, instancias, semilla):
        """Evalúa el lote fijo y conserva el primer fallo según el orden original."""
        if instancias is not self.datos or semilla != self.semilla or config["temperatura"] != 0.0:
            raise ValueError("La evaluación rápida exige el lote, semilla y temperatura fijos")
        opciones = self._opciones(config, parcial=True)
        supervivencia = np.exp(-self._danos_totales(np.asarray([opciones]))[0])
        fallos = self.umbrales_lote >= supervivencia[self.familias_lote]
        filas = np.flatnonzero(fallos.any(axis=1))
        causas = self.familias_lote[filas, fallos[filas].argmax(axis=1)]
        trazas = [
            {"id": instancias[i]["id"], "violo": self.familias[causa]}
            for i, causa in zip(filas, causas)
        ]
        n = len(instancias)
        return ResultadoMedido((n - len(trazas)) / n, trazas, n)


class MedidorLote(Medidor):
    """Medidor experimental para un solo lote fijo, sin reevaluación ni caché."""

    def __init__(self, oraculo, B, ruta, plazo):
        self._oraculo = oraculo
        self.B = B
        self.semilla = oraculo.semilla
        self.ruta = ruta
        self.plazo = plazo
        self.reservas = set()
        self.consultas = 0

    @property
    def consultas_usadas(self):
        return self.consultas

    def evaluar(self, config, instancias):
        if perf_counter() >= self.plazo:
            raise TimeoutError("E1b superó el límite de tiempo por serie")
        lote = self._oraculo.datos
        if len(instancias) != len(lote) or any(x is not y for x, y in zip(instancias, lote)):
            raise ValueError("Se exige el mismo lote de instancias en cada evaluación")
        clave = tuple(sorted(config.items()))
        if clave in self.reservas:
            raise ValueError("El recorrido repitió una configuración")
        if self.consultas + len(lote) > self.B:
            raise PresupuestoAgotado("Se agotó el presupuesto de E1b")
        datos = dict(config=config, n=len(lote), semilla=self.semilla)
        with self.ruta.open("a", encoding="utf-8") as archivo:
            archivo.write(json.dumps(dict(datos, tipo="reserva")) + "\n")
            archivo.flush()
            os.fsync(archivo.fileno())
            self.reservas.add(clave)
            self.consultas += len(lote)
            medida = self._oraculo.evaluar(config, lote, self.semilla)
            archivo.write(json.dumps(dict(datos, tipo="resultado",
                                          aciertos=medida.n - len(medida.trazas))) + "\n")
            archivo.flush()
            os.fsync(archivo.fileno())
        return medida


def fuerza_bruta(medidor, espacio, instancias):
    """Evalúa cada hoja y conserva el máximo observado."""
    sesion = Sesion(medidor, instancias)
    mejor = None
    for indice in range(espacio.tamano):
        hoja = sesion.evaluar(espacio.config_de_indice(indice), sesion.instancias)
        if mejor is None or hoja["aciertos"] > mejor["aciertos"]:
            mejor = hoja
    return sesion.resultado(mejor)


def comprobar_simulador(oraculo, espacio, carpeta):
    """Contrasta aciertos y primer fallo con el simulador original."""
    original = OraculoSintetico(M, K, len(oraculo.datos), semilla=oraculo.semilla)
    hoja = espacio.config_de_indice(espacio.tamano - 1)
    configs = [{"temperatura": 0.0}, {"temperatura": 0.0, "rol": hoja["rol"]},
               espacio.config_de_indice(0), hoja]
    referencia = Medidor(original, len(configs) * len(original.datos),
                         carpeta / "referencia" / "bitacora.jsonl", oraculo.semilla)
    rapido = MedidorLote(oraculo, len(configs) * len(oraculo.datos),
                        carpeta / "comparacion.jsonl", float("inf"))
    for config in configs:
        esperado = referencia.evaluar(config, original.datos)
        medido = rapido.evaluar(config, oraculo.datos)
        fallos = [(traza["id"], traza["violo"]) for traza in esperado.trazas]
        if (medido.precision != esperado.precision or
                fallos != [(traza["id"], traza["violo"]) for traza in medido.trazas]):
            raise RuntimeError("La evaluación vectorizada discrepa del simulador original")


def medir_exactos(semilla):
    espacio = Espacio((K,) * M)
    nodos = {"fuerza bruta": espacio.tamano, "árbol completo": (K ** (M + 1) - 1) // (K - 1)}
    filas = []
    tiempos = dict.fromkeys(nodos, 0.0)
    for n in TAMANOS:
        oraculo = SimuladorPorLote(M, K, n, semilla=semilla)
        oraculo.preparar()
        with TemporaryDirectory() as carpeta:
            comprobar_simulador(oraculo, espacio, Path(carpeta))
        for repeticion in range(1, REPETICIONES + 1):
            precisiones = []
            for serie, total in nodos.items():
                teoricas = n * total
                with TemporaryDirectory() as carpeta:
                    plazo = perf_counter() + TOPE_SERIE - tiempos[serie]
                    medidor = MedidorLote(oraculo, teoricas, Path(carpeta) / "bitacora.jsonl", plazo)
                    inicio = perf_counter()
                    if serie == "fuerza bruta":
                        resultado = fuerza_bruta(medidor, espacio, oraculo.datos)
                    else:
                        resultado = backtracking.buscar(medidor, espacio, oraculo.datos,
                                                        {"poda": False}, Random(semilla))
                    segundos = perf_counter() - inicio
                    tiempos[serie] += segundos
                if tiempos[serie] >= TOPE_SERIE:
                    raise TimeoutError(f"E1b superó el límite de tiempo para {serie}")
                if resultado.consultas != teoricas or len(resultado.historial) != total:
                    raise RuntimeError(f"{serie} discrepa del conteo exacto")
                precisiones.append(resultado.precision_estimada)
                filas.append(dict(serie=serie, semilla=semilla, repeticion=repeticion,
                                  k=K, m=M, n=n, nodos=total, consultas=resultado.consultas,
                                  teoricas=teoricas, precision=resultado.precision_estimada,
                                  segundos=segundos))
            if precisiones[0] != precisiones[1]:
                raise RuntimeError("Los dos recorridos exactos discrepan en el máximo")
        print(f"E1b n={n}, segundos acumulados por serie: {tiempos}", flush=True)
    return filas


def ajuste_afin(filas):
    """Ajusta a + b·T por mínimos cuadrados sobre las medianas por n."""
    grupos = {}
    for fila in filas:
        grupos.setdefault(int(fila["n"]), []).append(fila)
    n = sorted(grupos)
    costos = np.array([int(grupos[tamano][0]["teoricas"]) for tamano in n])
    medianas = np.array([median(float(r["segundos"]) for r in grupos[tamano]) for tamano in n])
    escala = costos.max()
    diseno = np.column_stack((np.ones(len(n)), costos / escala))
    a, b_escalado = np.linalg.lstsq(diseno, medianas, rcond=None)[0]
    b = b_escalado / escala
    previsto = a + b * costos
    r2 = 1 - np.sum((medianas - previsto) ** 2) / np.sum((medianas - medianas.mean()) ** 2)
    return [dict(serie=filas[0]["serie"], n=tamano, consultas_teoricas=int(costo),
                 segundos_mediana=float(mediana), segundos_ajuste=float(ajuste),
                 a=float(a), b=float(b), r2=float(r2))
            for tamano, costo, mediana, ajuste in zip(n, costos, medianas, previsto)]


def guardar_ajustes(args, nombre, filas, proporcional=None):
    series = list(dict.fromkeys(fila["serie"] for fila in filas))
    figura, ejes, ruta = graficar(args.figuras, nombre, columnas=len(series))
    resumen = []
    for serie, eje in zip(series, np.atleast_1d(ejes)):
        puntos = ajuste_afin([fila for fila in filas if fila["serie"] == serie])
        resumen.extend(puntos)
        n = [fila["n"] for fila in puntos]
        eje.plot(n, [fila["segundos_mediana"] for fila in puntos], "o", label="Medianas")
        eje.plot(n, [fila["segundos_ajuste"] for fila in puntos], "-", label="Ajuste a + b · T")
        if proporcional:
            anterior = {int(fila["n"]): float(fila["segundos_ajuste"]) for fila in proporcional}
            eje.plot(n, [anterior[tamano] for tamano in n], "--", label="Ajuste c · T")
        eje.set(xlabel="Instancias (n)", ylabel="Tiempo de pared (s)",
                title=f"{serie if nombre == 'e1b' else 'Halving'} · R² afín = {puntos[0]['r2']:.3f}")
        eje.legend()
    sufijo = "ajuste_afin" if proporcional else "ajuste"
    escribir_csv(args.salida / f"{nombre}_{sufijo}.csv", resumen)
    figura.savefig(ruta, dpi=150)


def main():
    parser = argumentos(__doc__)
    parser.add_argument("experimento", choices=("e1", "e1b"))
    args = parser.parse_args()
    if args.experimento == "e1":
        with (args.salida / "e1.csv").open(encoding="utf-8", newline="") as archivo:
            filas = list(csv.DictReader(archivo))
        with (args.salida / "e1_ajuste.csv").open(encoding="utf-8", newline="") as archivo:
            proporcional = list(csv.DictReader(archivo))
        guardar_ajustes(args, "e1", filas, proporcional)
    else:
        filas = medir_exactos(args.semilla)
        escribir_csv(args.salida / "e1b.csv", filas)
        guardar_ajustes(args, "e1b", filas)


if __name__ == "__main__":
    main()
