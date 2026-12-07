"""Busca por recocido geométrico y confirma la mejor visita en el lote completo."""

from math import exp, isfinite
from operator import index

from oraculo_ada.algoritmos.comun import Sesion
from oraculo_ada.espacio import RANURAS
from oraculo_ada.medidor import PresupuestoAgotado


def buscar(medidor, espacio, instancias, parametros, rng, *, registrar=None):
    """Cambia una ranura por paso y a veces acepta un descenso para explorar otra cima.

    El RNG fijado por el llamador controla el prefijo, las propuestas y la aceptación.
    El Medidor fija la semilla de consulta y B. Use una bitácora por búsqueda y
    los mismos parámetros, datos y semillas para reanudarla.
    """
    sesion = Sesion(medidor, instancias)
    lote = sesion.instancias
    n0 = index(parametros["n0"])
    I = index(parametros["I"])
    tau = float(parametros["tau0"])
    alfa = float(parametros["alfa"])
    if not 1 <= n0 <= len(lote) or I < 0:
        raise ValueError("Se requiere 1 <= n0 <= n e I no negativo")
    if not isfinite(tau) or tau <= 0 or not 0 < alfa < 1:
        raise ValueError("Se requiere tau0 finito y positivo, y 0 < alfa < 1")

    inicial = parametros.get("inicial")
    if inicial is None:
        inicial = espacio.muestra(1, rng)[0]
    espacio.indice_de_config(inicial)
    estado = tuple(inicial[ranura] for ranura in RANURAS)
    opciones = {}
    for i, ranura in enumerate(RANURAS):
        vecinos = espacio.vecinos(inicial, ranura)
        if vecinos:
            opciones[i] = (estado[i], *(vecino[ranura] for vecino in vecinos))
    modificables = tuple(opciones)
    rng.shuffle(lote)
    prefijo = lote[:n0]
    margen = len(lote) - n0
    cota = n0 * (1 + I) + margen
    consultas_previas = medidor.consultas_usadas

    try:
        actual = sesion.evaluar(inicial, prefijo, margen=margen, etapa="inicial")
    except PresupuestoAgotado:
        return sesion.resultado(None, parada="presupuesto insuficiente para iniciar",
                                iteraciones=0, cota_consultas=cota)

    mejor = actual
    parada = "límite de iteraciones" if modificables else "sin vecinos"
    propuestas = I if modificables else 0
    for iteracion in range(1, propuestas + 1):
        i = rng.choice(modificables)
        opcion = rng.choice([valor for valor in opciones[i] if valor != estado[i]])
        vecino = (*estado[:i], opcion, *estado[i + 1:])
        config = dict(zip(RANURAS, vecino), temperatura=inicial["temperatura"])
        try:
            propuesta = sesion.evaluar(config, prefijo, margen=margen, etapa="vecino",
                                       iteracion=iteracion)
        except PresupuestoAgotado:
            parada = "presupuesto reservado para confirmar"
            break
        delta = (propuesta["aciertos"] - actual["aciertos"]) / n0
        probabilidad, sorteo = 1.0, None
        if delta < 0:
            probabilidad = exp(delta / tau) if tau > 0 else 0.0
            sorteo = rng.random()
        aceptada = sorteo is None or sorteo < probabilidad
        decision = dict(iteracion=iteracion, tau=tau, desde=estado, vecino=vecino,
                        ranura=RANURAS[i], delta=delta, probabilidad=probabilidad,
                        sorteo=sorteo, aceptada=aceptada)
        sesion.decisiones.append(decision)
        if aceptada:
            estado, actual = vecino, propuesta
            if actual["aciertos"] > mejor["aciertos"]:
                mejor = actual
        if registrar is not None:
            registrar(dict(decision, vecino=propuesta["config"],
                           mejor_hasta_ahora=dict(config=mejor["config"], precision=mejor["precision"]),
                           consultas_acumuladas=medidor.consultas_usadas - consultas_previas))
        tau *= alfa

    fin_busqueda = medidor.consultas_usadas
    try:
        confirmacion = sesion.evaluar(mejor["config"], lote, etapa="confirmación")
    except PresupuestoAgotado:
        confirmacion = None
        parada = "presupuesto insuficiente para confirmar"
    return sesion.resultado(confirmacion, parada=parada, iteraciones=len(sesion.decisiones),
                            cota_consultas=cota, consultas_busqueda=fin_busqueda - consultas_previas,
                            consultas_confirmacion=medidor.consultas_usadas - fin_busqueda)
