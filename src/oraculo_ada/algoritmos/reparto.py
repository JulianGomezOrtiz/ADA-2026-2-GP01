"""Compara reparto uniforme y UCB1 con el mismo tope de consultas."""

from dataclasses import dataclass
from math import log, sqrt

from oraculo_ada.algoritmos.comun import Sesion, preparar_pool
from oraculo_ada.medidor import PresupuestoAgotado


@dataclass
class Brazo:
    """Configuración, aciertos y tamaño de su muestra."""

    config: dict
    n: int = 0
    aciertos: int = 0

    @property
    def media(self):
        return self.aciertos / self.n


def buscar(medidor, espacio, instancias, parametros, rng):
    """Distribuye la muestra en partes iguales o da más turnos a brazos prometedores."""
    sesion = Sesion(medidor, instancias)
    brazos = [Brazo(config) for config in preparar_pool(espacio, parametros, rng)]
    modo = parametros.get("modo", "uniforme")
    if modo not in ("uniforme", "ucb1"):
        raise ValueError("Modo de reparto desconocido")
    precision_exacta = parametros.get("precision_exacta")
    precision_optima = parametros.get("precision_optima")
    if (precision_exacta is None) != (precision_optima is None):
        raise ValueError("El arrepentimiento exige una referencia óptima y su función de precisión")
    lote = sesion.instancias
    rng.shuffle(lote)
    B = medidor.B
    m = min(len(lote), B // len(brazos))
    parada = "reparto completado"

    def medir(brazo, cantidad):
        muestra = lote[brazo.n:brazo.n + cantidad]
        registro = sesion.evaluar(brazo.config, muestra, desde=brazo.n)
        brazo.n += registro["n"]
        brazo.aciertos += registro["aciertos"]

    mejor = None
    if m:
        try:
            for brazo in brazos:
                medir(brazo, m if modo == "uniforme" else 1)
            if modo == "ucb1":
                for total in range(len(brazos), min(B, len(brazos) * len(lote))):
                    disponibles = (b for b in brazos if b.n < len(lote))
                    exploracion = 2 * log(total)
                    brazo = max(disponibles, key=lambda b: b.media + sqrt(exploracion / b.n))
                    medir(brazo, 1)
        except PresupuestoAgotado:
            parada = "presupuesto restante insuficiente"
        if all(b.n for b in brazos):
            elegido = max(brazos, key=lambda b: b.media)
            mejor = {"config": elegido.config, "precision": elegido.media}
    else:
        parada = "presupuesto insuficiente para medir todo el pool"

    asignacion = [dict(config=b.config, n=b.n, aciertos=b.aciertos) for b in brazos]
    sesion.decisiones.append(dict(modo=modo, asignacion=asignacion))
    arrepentimiento = (precision_optima - precision_exacta(mejor["config"])
                       if mejor is not None and precision_exacta is not None else None)
    return sesion.resultado(mejor, modo=modo, parada=parada, arrepentimiento=arrepentimiento)
