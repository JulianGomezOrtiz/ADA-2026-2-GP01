"""Registro compartido de las búsquedas sobre una campaña del Medidor."""

from collections import Counter
from dataclasses import dataclass
from time import process_time


@dataclass
class ResultadoBusqueda:
    """Mejor configuración encontrada y evidencia de la campaña."""

    config: dict | None
    precision_estimada: float | None
    consultas: int
    historial: list[dict]
    decisiones: list[dict]
    tiempo_cpu: float
    metricas: dict


class Sesion:
    """Resume las evaluaciones sin duplicar las salidas de la bitácora."""

    def __init__(self, medidor, instancias):
        self.inicio = process_time()
        self.medidor = medidor
        self.instancias = list(instancias)
        if not self.instancias or len({i["id"] for i in self.instancias}) != len(self.instancias):
            raise ValueError("Se necesita un lote con identificadores únicos")
        self.historial = []
        self.decisiones = []

    def evaluar(self, config, instancias, *, margen=0, **contexto):
        opciones = {"margen": margen} if margen else {}
        medida = self.medidor.evaluar(config, instancias, **opciones)
        registro = dict(contexto, config=dict(config), n=medida.n,
                        aciertos=medida.n - len(medida.trazas), precision=medida.precision,
                        familias=dict(Counter(traza["violo"] for traza in medida.trazas)))
        self.historial.append(registro)
        return registro

    def resultado(self, mejor, **metricas):
        config, precision = (mejor["config"], mejor["precision"]) if mejor else (None, None)
        return ResultadoBusqueda(config, precision, self.medidor.consultas_usadas,
                                 self.historial, self.decisiones,
                                 process_time() - self.inicio, metricas)


def preparar_pool(espacio, parametros, rng):
    """Usa un pool explícito, una muestra aleatoria o todo el espacio."""
    pool = parametros.get("pool")
    tamano = parametros.get("P0")
    if pool is None:
        pool = (espacio.muestra(tamano, rng) if tamano is not None else
                [espacio.config_de_indice(i) for i in range(espacio.tamano)])
    pool = [dict(config) for config in pool]
    if not pool or len({espacio.indice_de_config(c) for c in pool}) != len(pool):
        raise ValueError("El pool debe contener configuraciones distintas")
    return sorted(pool, key=espacio.indice_de_config)
