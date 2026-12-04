"""Simulador de precisión todo-o-nada con interacciones entre ranuras."""

from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from itertools import islice, product
import json
from math import isfinite
from operator import index
from random import Random

import numpy as np

from oraculo_ada.espacio import RANURAS


FAMILIAS = ("contenido", "formato", "longitud", "estilo", "estructura")


@dataclass
class ResultadoSintetico:
    """Precisión observada, trazas de fallo y tamaño del lote."""

    precision: float
    trazas: list[dict]
    n: int


class OraculoSintetico:
    """Túnel de viento para comparar búsquedas sin generar texto en GPU.

    Cada daño d aporta un factor de supervivencia exp(-d). Cada ranura
    comparte su orden de opciones entre todas las familias, aunque los daños
    pueden variar. Cada par con una opción preferida y otra no preferida añade
    gamma al daño de cada familia. La instancia pasa si cumplen sus familias.
    """

    def __init__(self, m, k, n, familias=FAMILIAS, gamma=0.0, semilla=1):
        m, k, n = map(index, (m, k, n))
        if min(m, k, n) < 1:
            raise ValueError("m, k y n deben ser positivos")
        self.ranuras = RANURAS[:m] + tuple(f"ranura_{i + 1}" for i in range(len(RANURAS), m))
        self.k = k
        self.gamma = float(gamma)
        if not isfinite(self.gamma) or self.gamma < 0:
            raise ValueError("gamma debe ser finito y no negativo")
        self.semilla = index(semilla)
        if isinstance(familias, int):
            familias = (f"familia_{i + 1}" for i in range(familias))
        self.familias = tuple(familias)
        self._indice_familia = {familia: i for i, familia in enumerate(self.familias)}
        if not self.familias or len(self._indice_familia) != len(self.familias):
            raise ValueError("Se necesitan familias distintas y al menos una")

        rng = np.random.default_rng(self.semilla)
        rangos = np.stack([rng.permutation(k) for _ in self.ranuras])
        danos = np.sort(rng.uniform(0.05, 0.35, (m, k, len(self.familias))), axis=1)
        self._danos = danos[np.arange(m)[:, None], rangos]
        self._preferidas = rangos == 0
        self.datos = self._instancias(n, "busqueda", rng)
        self.validacion = self._instancias(n, "validacion", rng)

        patrones = Counter(instancia["familias"] for instancia in self.datos)
        self._mascaras = np.zeros((len(patrones), len(self.familias)))
        for fila, patron in enumerate(patrones):
            self._mascaras[fila, [self._indice_familia[f] for f in patron]] = 1
        self._frecuencias = np.asarray(list(patrones.values())) / n

    @classmethod
    def perfil_real(cls, *, gamma=0.0, semilla=1):
        """Usa las dimensiones de búsqueda del curso con instancias sintéticas."""
        return cls(m=5, k=8, n=100, gamma=gamma, semilla=semilla)

    def _instancias(self, n, conjunto, rng):
        maximo = min(5, len(self.familias))
        instancias = []
        for i, cantidad in enumerate(rng.integers(1, maximo + 1, size=n)):
            indices = sorted(rng.choice(len(self.familias), size=cantidad, replace=False))
            instancias.append({"id": f"{conjunto}-{i}",
                               "familias": tuple(self.familias[j] for j in indices)})
        return instancias

    def _opciones(self, config, *, parcial=False):
        presentes = [r for r in self.ranuras if r in config]
        if config.keys() - {*self.ranuras, "temperatura"}:
            raise ValueError("La configuración incluye campos desconocidos")
        if not parcial and len(presentes) != len(self.ranuras):
            raise ValueError("La configuración debe incluir todas las ranuras del simulador")
        opciones = {ranura: index(config[ranura]) for ranura in presentes}
        if any(not 0 <= opcion < self.k for opcion in opciones.values()):
            raise ValueError("Opción fuera del espacio sintético")
        return tuple(opciones.get(r, -1) for r in self.ranuras)

    def _danos_totales(self, opciones):
        filas = np.arange(len(self.ranuras))
        presentes = opciones >= 0
        totales = (self._danos[filas, opciones] * presentes[:, :, None]).sum(axis=1)
        if self.gamma:
            preferidas = (self._preferidas[filas, opciones] & presentes).sum(axis=1)
            pares = preferidas * (presentes.sum(axis=1) - preferidas)
            # A partir de este daño, la supervivencia ya redondea a cero.
            totales += min(self.gamma, 750.0) * pares[:, None]
        return totales

    def evaluar(self, config, instancias=None, semilla=1, *, desc="evaluando"):
        """Compara daños con el mismo umbral aleatorio por instancia y semilla."""
        opciones = self._opciones(config, parcial=True)
        temperatura = float(config.get("temperatura", 0.0)) or 0.0
        semilla = index(semilla)
        supervivencia = np.exp(-self._danos_totales(np.asarray([opciones]))[0])
        trazas = []
        n = 0
        for instancia in self.datos if instancias is None else instancias:
            n += 1
            # Con el mismo umbral por familia, aumentar el daño no repara fallos.
            identidad = [temperatura, instancia["id"], self.semilla, semilla]
            clave = json.dumps(identidad, separators=(",", ":"), allow_nan=False).encode()
            rng = Random(sha256(clave).digest())
            for familia in instancia["familias"]:
                if rng.random() >= supervivencia[self._indice_familia[familia]]:
                    trazas.append({"id": instancia["id"], "violo": familia,
                                   "salida": f"Salida sintética con fallo de {familia}"})
                    break
        return ResultadoSintetico((n - len(trazas)) / n if n else 0.0, trazas, n)

    def _precisiones(self, opciones):
        danos = self._danos_totales(opciones)
        return np.exp(-(danos @ self._mascaras.T)) @ self._frecuencias

    def precision_exacta(self, config):
        """Calcula la esperanza de la precisión sobre el lote de búsqueda."""
        return float(self._precisiones(np.asarray([self._opciones(config)]))[0])

    def optimo_exacto(self):
        """Devuelve (config, precisión esperada) tras enumerar todo el espacio."""
        candidatos = product(range(self.k), repeat=len(self.ranuras))
        ancho = max(len(self._mascaras), len(self.familias) * len(self.ranuras))
        bloque = max(1, 262_144 // ancho)
        mejor_precision = -1.0
        while lote := list(islice(candidatos, bloque)):
            precisiones = self._precisiones(np.asarray(lote))
            posicion = int(np.argmax(precisiones))
            if precisiones[posicion] > mejor_precision:
                mejor = lote[posicion]
                mejor_precision = float(precisiones[posicion])
        config = dict(zip(self.ranuras, mejor), temperatura=0.0)
        return config, self.precision_exacta(config)
