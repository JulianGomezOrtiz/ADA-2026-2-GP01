"""Costos en consultas y cotas de muestreo, calculables sin GPU."""

from math import ceil, isfinite, log, sqrt
from operator import index


def nodos_arbol(k, m):
    """Cuenta raíz, prefijos y hojas de un árbol completo de profundidad m."""
    k, m = index(k), index(m)
    if k < 1 or m < 0:
        raise ValueError("Se requiere k ≥ 1 y m ≥ 0")
    return m + 1 if k == 1 else (k ** (m + 1) - 1) // (k - 1)


def T_backtracking_peor(k, m, n, *, temperaturas=1):
    """Cuenta n consultas por nodo sin poda, con un árbol por temperatura."""
    n, temperaturas = index(n), index(temperaturas)
    if n < 0 or temperaturas < 1:
        raise ValueError("Se requiere n ≥ 0 y al menos una temperatura")
    return temperaturas * nodos_arbol(k, m) * n


def T_halving(C0, n0, n, modo):
    """Suma rondas completas con tope n y presupuesto suficiente.

    Bruto cobra cada prefijo completo. Incremental cobra solo extensiones
    con bitácora inicialmente vacía, prefijos anidados y semilla fija.
    Guía cobra cada prefijo completo durante ⌊log₂ C0⌋ rondas.
    """
    candidatos, muestra, n = map(index, (C0, n0, n))
    if candidatos < 1 or not 1 <= muestra <= n:
        raise ValueError("Se requiere C0 ≥ 1 y 1 ≤ n0 ≤ n")
    if modo not in ("bruto", "incremental", "guia"):
        raise ValueError("Modo de costo desconocido")

    if modo == "guia":
        costo = 0
        for _ in range(candidatos.bit_length() - 1):
            costo += candidatos * muestra
            candidatos = (candidatos + 1) // 2
            muestra = min(2 * muestra, n)
        return costo

    costo = anterior = 0
    while True:
        costo += candidatos * (muestra - anterior if modo == "incremental" else muestra)
        if candidatos <= 2 or muestra == n:
            return costo
        candidatos = (candidatos + 1) // 2
        anterior, muestra = muestra, min(2 * muestra, n)


def T_coordenadas(k, m, n0, I, caché, *, n=None):
    """Acota I pasadas para un arranque y m ranuras de k opciones.

    Sin n cuenta únicamente el filtro. Con n incluye la evaluación inicial
    y la confirmación de hasta dos finalistas. Con caché, la incumbente se
    reutiliza y cada otro finalista cuesta a lo sumo la extensión del prefijo.
    """
    k, m, n0, I = map(index, (k, m, n0, I))
    if k < 1 or m < 0 or n0 < 1 or I < 0:
        raise ValueError("Se requiere k, n0 ≥ 1 y m, I ≥ 0")
    por_ranura = (k - int(caché)) * n0
    if n is None:
        return I * m * por_ranura
    n = index(n)
    if n < n0:
        raise ValueError("El lote completo debe contener el prefijo")
    if caché:
        por_ranura += min(2, k - 1) * (n - n0)
    else:
        por_ranura += min(2, k) * n
    return n + I * m * por_ranura


def T_uniforme(C, m):
    """Cuenta C configuraciones con m instancias cada una y bitácora vacía."""
    C, m = index(C), index(m)
    if C < 1 or m < 0:
        raise ValueError("Se requiere C ≥ 1 y m ≥ 0")
    return C * m


def hoeffding_m(eps, delta):
    """Entero mínimo de muestras que satisface la cota bilateral."""
    if not isfinite(eps) or eps <= 0 or not 0 < delta < 1:
        raise ValueError("Se requiere ε > 0 finito y 0 < δ < 1")
    return ceil((log(2) - log(delta)) / (2 * eps ** 2))


def hoeffding_eps(m, delta):
    """Radio bilateral de Hoeffding para m muestras y error δ."""
    m = index(m)
    if m < 1 or not 0 < delta < 1:
        raise ValueError("Se requiere m ≥ 1 y 0 < δ < 1")
    return sqrt((log(2) - log(delta)) / (2 * m))
