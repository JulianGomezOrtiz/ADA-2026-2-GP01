"""Eliminación por rondas con prefijos de un mismo lote mezclado."""

from oraculo_ada.algoritmos.comun import Sesion, preparar_pool
from oraculo_ada.medidor import PresupuestoAgotado


def buscar(medidor, espacio, instancias, parametros, rng):
    """Reduce el pool como una eliminatoria y duplica la muestra por ronda."""
    sesion = Sesion(medidor, instancias)
    candidatos = preparar_pool(espacio, parametros, rng)
    lote = sesion.instancias
    rng.shuffle(lote)
    n = parametros.get("n", len(lote))
    muestra = parametros.get("n0", min(2, n))
    modo = parametros.get("modo", "incremental")
    if not 1 <= muestra <= n <= len(lote) or parametros.get("factor", 2) != 2:
        raise ValueError("Se requiere 1 ≤ n0 ≤ n ≤ tamaño del lote y factor 2")
    if modo not in ("bruto", "incremental"):
        raise ValueError("Modo de costo desconocido")

    mejor = None
    bruto = incremental = anterior = 0
    parada = "eliminatoria completada"
    consultas_inicio = medidor.consultas_usadas
    while True:
        ronda = len(sesion.decisiones) + 1
        costo_bruto = len(candidatos) * muestra
        if modo == "bruto" and bruto + costo_bruto > medidor.B:
            parada = "presupuesto bruto insuficiente"
            break
        try:
            evaluadas = [sesion.evaluar(config, lote[:muestra], ronda=ronda)
                         for config in candidatos]
        except PresupuestoAgotado:
            parada = "presupuesto insuficiente para completar la ronda"
            break
        evaluadas.sort(key=lambda r: (-r["aciertos"], espacio.indice_de_config(r["config"])))
        mejor = evaluadas[0]
        final = len(candidatos) <= 2 or muestra == n
        cantidad = 1 if final else (len(candidatos) + 1) // 2
        candidatos = [r["config"] for r in evaluadas[:cantidad]]
        costo_incremental = len(evaluadas) * (muestra - anterior)
        bruto += costo_bruto
        incremental += costo_incremental
        sesion.decisiones.append(dict(ronda=ronda, n=muestra, candidatos=len(evaluadas),
                                     sobreviven=candidatos, bruto=costo_bruto,
                                     incremental=costo_incremental))
        if final:
            break
        anterior, muestra = muestra, min(2 * muestra, n)
    return sesion.resultado(mejor, modo=modo, parada=parada, costo_bruto=bruto,
                           costo_incremental=incremental,
                           consultas_nuevas=medidor.consultas_usadas - consultas_inicio)
