"""Eliminación por rondas con prefijos de un mismo lote mezclado."""

from oraculo_ada.algoritmos.comun import Sesion, preparar_pool
from oraculo_ada.medidor import PresupuestoAgotado


def buscar(medidor, espacio, instancias, parametros, rng):
    """Reduce el pool como una eliminatoria y duplica la muestra por ronda.

    En modo guía, el tope de muestra se mantiene durante las rondas restantes
    hasta completar ⌊log₂ C0⌋ rondas. El Medidor limita las consultas únicas.
    Un candidato inicial único queda seleccionado sin estimar su precisión.
    """
    sesion = Sesion(medidor, instancias)
    candidatos = preparar_pool(espacio, parametros, rng)
    lote = sesion.instancias
    rng.shuffle(lote)
    n = parametros.get("n", len(lote))
    muestra = parametros.get("n0", min(2, n))
    modo = parametros.get("modo", "incremental")
    if not 1 <= muestra <= n <= len(lote) or parametros.get("factor", 2) != 2:
        raise ValueError("Se requiere 1 ≤ n0 ≤ n ≤ tamaño del lote y factor 2")
    if modo not in ("bruto", "incremental", "guia"):
        raise ValueError("Modo de costo desconocido")

    rondas_guia = len(candidatos).bit_length() - 1 if modo == "guia" else None
    mejor = dict(config=candidatos[0], precision=None) if rondas_guia == 0 else None
    bruto = incremental = anterior = 0
    parada = "eliminatoria completada"
    consultas_inicio = medidor.consultas_usadas
    while rondas_guia is None or len(sesion.decisiones) < rondas_guia:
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
        final = modo != "guia" and (len(candidatos) <= 2 or muestra == n)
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
    if parametros.get("regla_individual") == 1 and parada == "eliminatoria completada":
        from oraculo_ada.espacio import RANURAS

        try:
            mejor = sesion.evaluar(mejor["config"], lote)
            sesion.decisiones.append(dict(etapa="inicio", config=mejor["config"],
                                          aciertos=mejor["aciertos"], n=mejor["n"]))
            while True:
                vecinos = ((ranura, config) for ranura in RANURAS
                           for config in espacio.vecinos(mejor["config"], ranura))
                examinados = 0
                for ranura, config in vecinos:
                    propuesta = sesion.evaluar(config, lote)
                    examinados += 1
                    if propuesta["aciertos"] > mejor["aciertos"]:
                        sesion.decisiones.append(dict(
                            etapa="mejora", ranura=ranura, anterior=mejor["config"],
                            nueva=config, antes=mejor["aciertos"], despues=propuesta["aciertos"]))
                        mejor = propuesta
                        break
                else:
                    sesion.decisiones.append(dict(
                        etapa="barrido sin mejora", vecinos=examinados,
                        config=mejor["config"], aciertos=mejor["aciertos"]))
                    break
        except PresupuestoAgotado:
            parada = "presupuesto insuficiente para completar la regla 1"
    return sesion.resultado(mejor, modo=modo, parada=parada, costo_bruto=bruto,
                           costo_incremental=incremental,
                           consultas_nuevas=medidor.consultas_usadas - consultas_inicio)
