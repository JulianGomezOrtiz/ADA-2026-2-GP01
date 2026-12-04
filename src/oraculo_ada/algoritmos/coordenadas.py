"""Filtra vecinos por ranura y confirma los finalistas en el lote completo."""

from oraculo_ada.algoritmos.comun import Sesion
from oraculo_ada.espacio import CAMPOS, RANURAS
from oraculo_ada.medidor import PresupuestoAgotado


def buscar(medidor, espacio, instancias, parametros, rng):
    """Recorre ranuras como los controles de un tablero, uno a la vez."""
    sesion = Sesion(medidor, instancias)
    orden = tuple(parametros.get("orden", RANURAS))
    n0 = parametros.get("n0", 50)
    pasadas = parametros.get("I", 2)
    reinicios = parametros.get("reinicios", 0)
    inicial = parametros.get("inicial")
    if not 50 <= n0 <= len(sesion.instancias):
        raise ValueError("Cada evaluación de filtrado requiere entre 50 y n instancias")
    if not orden or len(set(orden)) != len(orden) or not set(orden) <= set(CAMPOS):
        raise ValueError("El orden requiere campos válidos sin repeticiones")
    if pasadas < 1 or reinicios < 0:
        raise ValueError("Se requiere al menos una pasada y reinicios no negativos")
    if inicial is None:
        inicial = espacio.muestra(1, rng)[0]
    espacio.indice_de_config(inicial)
    lote = sesion.instancias
    rng.shuffle(lote)
    inicios = [inicial, *espacio.muestra(reinicios, rng)]
    cantidades = [len(espacio.vecinos(inicial, ranura)) for ranura in orden]
    mejor = None
    parada = "límite de pasadas"
    try:
        for reinicio, config in enumerate(inicios):
            actual = sesion.evaluar(config, lote, reinicio=reinicio, etapa="inicial")
            if mejor is None or actual["aciertos"] > mejor["aciertos"]:
                mejor = actual
            parada = "límite de pasadas"
            for pasada in range(1, pasadas + 1):
                anterior = actual
                for ranura in orden:
                    contexto = dict(reinicio=reinicio, pasada=pasada, ranura=ranura)
                    actual = _recorrer_ranura(sesion, espacio, actual, n0, contexto)
                    if actual["aciertos"] > mejor["aciertos"]:
                        mejor = actual
                if actual["aciertos"] == anterior["aciertos"]:
                    parada = "pasada sin mejora"
                    break
    except PresupuestoAgotado:
        parada = "presupuesto insuficiente"
    return sesion.resultado(mejor, parada=parada,
                           cota_filtrado_sin_cache=sum(k + 1 for k in cantidades) * n0,
                           cota_filtrado_incumbente_en_cache=sum(cantidades) * n0)


def _recorrer_ranura(sesion, espacio, actual, n0, contexto):
    ranura = contexto["ranura"]
    config = actual["config"]
    candidatos = [config, *espacio.vecinos(config, ranura)]
    lote = sesion.instancias
    filtrados = [sesion.evaluar(c, lote[:n0], etapa="filtro", **contexto) for c in candidatos]
    finalistas = sorted(filtrados, key=lambda r: -r["aciertos"])[:2]
    confirmados = [sesion.evaluar(r["config"], lote, etapa="confirmación", **contexto)
                   for r in finalistas]
    # La incumbente ya tiene una evaluación completa, aunque quede fuera del filtro.
    mejor = max([actual, *confirmados], key=lambda r: r["aciertos"])
    comparadas = {r["config"][ranura]: r for r in [actual, *confirmados]}
    descartes = {}
    for candidato in filtrados:
        opcion = candidato["config"][ranura]
        if opcion == mejor["config"][ranura]:
            continue
        if opcion not in comparadas:
            descartes[opcion] = "fuera de los dos primeros en el filtro"
        elif comparadas[opcion]["aciertos"] == mejor["aciertos"]:
            descartes[opcion] = ("empate favorable a la incumbente"
                                  if mejor is actual else "empate resuelto por orden del filtro")
        else:
            descartes[opcion] = "menos aciertos en el lote completo"
    familias = sorted(set().union(*(r["familias"] for r in filtrados)))
    tabla = {familia: {r["config"][ranura]: r["familias"].get(familia, 0) for r in filtrados}
             for familia in familias}
    sesion.decisiones.append(dict(contexto, incumbente=config[ranura],
                                 elegida=mejor["config"][ranura], filtrados=filtrados,
                                 comparadas=list(comparadas.values()), familias=tabla,
                                 descartes=descartes))
    return mejor
