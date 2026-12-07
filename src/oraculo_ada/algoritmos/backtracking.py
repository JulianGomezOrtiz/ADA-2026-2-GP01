"""Explora prefijos y poda mediante su precisión bajo la hipótesis HMD."""

from oraculo_ada.algoritmos.comun import Sesion
from oraculo_ada.espacio import CAMPOS, RANURAS
from oraculo_ada.medidor import PresupuestoAgotado


def buscar(medidor, espacio, instancias, parametros, rng, *, registrar=None):
    """Recorre el árbol como un índice que permite saltar ramas enteras.

    Un evaluador reducido puede omitir ranuras fijas del orden y sus prefijos.
    """
    sesion = Sesion(medidor, instancias)
    orden = tuple(parametros.get("orden", RANURAS))
    base = espacio.config_de_indice(0)
    opciones = {
        campo: [base[campo], *(v[campo] for v in espacio.vecinos(base, campo))]
        for campo in CAMPOS
    }
    variables = {ranura for ranura in RANURAS if len(opciones[ranura]) > 1}
    if not orden or len(orden) != len(set(orden)) or not variables <= set(orden) <= set(RANURAS):
        raise ValueError("El orden debe incluir las ranuras variables sin repeticiones")
    mejor = None
    visitados = podados = 0
    poda = parametros.get("poda", True)

    def registrar_nodo(nodo, decision):
        if registrar is not None:
            registrar(dict(profundidad=nodo["profundidad"], prefijo=nodo["config"],
                           cota_U=nodo["precision"],
                           mejor_actual=mejor["precision"] if mejor is not None else None,
                           decision=decision, hoja=nodo["hoja"], consultas=medidor.consultas_usadas))

    def medir(config, profundidad):
        nonlocal mejor, visitados
        hoja = profundidad == len(orden)
        registro = sesion.evaluar(config, sesion.instancias, profundidad=profundidad, hoja=hoja)
        visitados += 1
        if hoja and (mejor is None or registro["aciertos"] > mejor["aciertos"]):
            mejor = registro
        if hoja:
            registrar_nodo(registro, "expandir")
        return registro

    def recorrer(nodo, profundidad):
        nonlocal podados
        if mejor is not None and poda and nodo["aciertos"] <= mejor["aciertos"]:
            podados += 1
            sesion.decisiones.append({"prefijo": nodo["config"], "cota": nodo["precision"],
                                     "incumbente": mejor["precision"]})
            registrar_nodo(nodo, "podar")
            return
        registrar_nodo(nodo, "expandir")
        ranura = orden[profundidad]
        hijos = [medir(dict(nodo["config"], **{ranura: opcion}), profundidad + 1)
                 for opcion in opciones[ranura]]
        if profundidad + 1 < len(orden):
            for hijo in sorted(hijos, key=lambda r: -r["aciertos"]):
                recorrer(hijo, profundidad + 1)

    completo = True
    inicial = parametros.get("incumbente")
    try:
        if inicial is not None:
            espacio.indice_de_config(inicial)
            prefijo = {campo: inicial[campo] for campo in (*orden, "temperatura")}
            mejor = sesion.evaluar(prefijo, sesion.instancias, etapa="incumbente")
        for temperatura in opciones["temperatura"]:
            recorrer(medir({"temperatura": temperatura}, 0), 0)
    except PresupuestoAgotado:
        completo = False
    return sesion.resultado(mejor, completo=completo, nodos_visitados=visitados,
                           nodos_podados=podados, requiere_HMD=bool(podados))
