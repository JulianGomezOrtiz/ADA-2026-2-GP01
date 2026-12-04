"""Campaña con el oráculo del curso. El cuaderno de Colab invoca estas funciones."""
import hashlib
import json
import os
import random
import tempfile
from collections import Counter
from pathlib import Path

CAMPOS = ("rol", "estrategia", "formato", "estilo", "cierre")
BASE = (5, 2, 0, 6, 0)
ORDEN = ("cierre", "rol", "estrategia", "formato", "estilo")
SEMILLA = 1
B_BUSQUEDA = 192
N_EXPLORA, N_CONFIRMA, N_VALIDA = 4, 16, 30


def escribir(ruta, valor):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=ruta.parent, delete=False, encoding="utf8") as f:
        temporal = f.name
        json.dump(valor, f, ensure_ascii=False, indent=2, allow_nan=False)
    os.replace(temporal, ruta)


def huella(valor):
    raw = json.dumps(valor, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf8")).hexdigest()


def config(tupla):
    return dict(zip(CAMPOS, tupla), temperatura=0.0)


def resumen(r, ids):
    fallos = {t["id"]: t for t in r.trazas}
    if len(ids) != r.n or len(set(ids)) != len(ids) or not set(fallos).issubset(ids):
        raise ValueError("Identificadores o tamaño incompatibles con la salida del oráculo.")
    aciertos = len(ids) - len(fallos)
    if len(fallos) != len(r.trazas) or abs(aciertos / len(ids) - r.precision) > 1e-8:
        raise ValueError("El conteo de las trazas difiere de la precisión devuelta.")
    return {"n": r.n, "aciertos": aciertos, "precision": r.precision, "ids": ids,
            "trazas": r.trazas, "familias": dict(Counter(t["violo"] for t in r.trazas))}


def campana(oraculo, busqueda, catalogo, carpeta, entorno):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    filas = list(busqueda)
    random.Random(2026).shuffle(filas)
    exp, conf = filas[:N_EXPLORA], filas[N_EXPLORA:N_EXPLORA + N_CONFIRMA]
    if len(conf) != N_CONFIRMA or len(oraculo.validacion) < N_VALIDA:
        raise ValueError("Particiones visibles insuficientes.")
    ids_bus = [r["id"] for r in filas]
    ids_val = [r["id"] for r in oraculo.validacion]
    if len(set(ids_bus)) != len(ids_bus) or len(set(ids_val)) != len(ids_val) or set(ids_bus) & set(ids_val):
        raise ValueError("Se necesitan identificadores únicos y particiones disjuntas.")
    plan = {"version": 1, "modelo": oraculo.nombre_modelo, "grupo": "GP01", "semana": 11,
            "base": config(BASE), "orden": ORDEN, "semilla_oraculo": SEMILLA,
            "semilla_muestra": 2026, "casos_busqueda": huella(filas),
            "casos_validacion": huella(oraculo.validacion), "presupuesto_busqueda": B_BUSQUEDA,
            "val_n": N_VALIDA, "n_explora": N_EXPLORA, "n_confirma": N_CONFIRMA,
            "catalogo": huella(catalogo), "entorno": entorno}
    firma = huella(plan)
    ruta = carpeta / "bitacora.json"
    if ruta.exists():
        estado = json.loads(ruta.read_text(encoding="utf8"))
        if estado["firma"] != firma:
            raise ValueError("La carpeta contiene otra campaña. Use un directorio nuevo.")
    else:
        estado = {"firma": firma, "plan": plan, "evaluaciones": {}, "orden_ejecucion": [],
                  "decisiones": [], "consultas_busqueda": 0}
        escribir(ruta, estado)
    evaluaciones = estado["evaluaciones"]
    decisiones = []
    def medir(tupla, fase, lote):
        k = fase + "/" + "-".join(map(str, tupla))
        if k not in evaluaciones:
            if estado["consultas_busqueda"] + len(lote) > B_BUSQUEDA:
                raise RuntimeError("Se alcanzó el presupuesto de consultas.")
            evaluaciones[k] = {"fase": fase, "config": config(tupla), "estado": "reservada",
                               "ids": [x["id"] for x in lote]}
            estado["orden_ejecucion"].append(k)
            estado["consultas_busqueda"] += len(lote)
            escribir(ruta, estado)
        registro = evaluaciones[k]
        if registro["estado"] == "reservada":
            resultado = oraculo.evaluar(config(tupla), lote, semilla=SEMILLA)
            registro.update(resumen(resultado, registro["ids"]), estado="completa")
            escribir(ruta, estado)
        return registro

    actual = BASE
    vistos = {}
    def explorar(t):
        if t not in vistos:
            vistos[t] = medir(t, "exploracion", exp)
        return vistos[t]
    explorar(actual)
    for campo in ORDEN:
        i = CAMPOS.index(campo)
        anterior = actual
        inicial = explorar(anterior)
        familia = min(inicial["familias"], key=lambda f: (-inicial["familias"][f], f), default=None)
        opciones = [anterior[:i] + (v,) + anterior[i+1:] for v in range(len(catalogo[campo]))]
        for t in opciones:
            explorar(t)
        def criterio(t):
            r = vistos[t]
            return (-r["aciertos"], r["familias"].get(familia, 0), t != anterior, t)
        actual = min(opciones, key=criterio)
        decisiones.append({"ranura": campo, "antes": config(anterior), "elegida": config(actual),
            "familia_desempate": familia, "opciones": [
                {"config": config(t), "aciertos": vistos[t]["aciertos"],
                 "fallos_de_esa_familia": vistos[t]["familias"].get(familia, 0)}
                for t in sorted(opciones, key=criterio)]})
        estado["decisiones"] = decisiones.copy()
        escribir(ruta, estado)
        print(campo, actual, "aciertos", vistos[actual]["aciertos"], "/", N_EXPLORA, flush=True)

    ranking = sorted(vistos, key=lambda t: (-vistos[t]["aciertos"], t != actual, t))
    finalistas = list(dict.fromkeys([BASE, actual, *ranking]))[:3]
    pruebas = {t: medir(t, "confirmacion", conf) for t in finalistas}
    ganador = min(finalistas, key=lambda t: (-pruebas[t]["aciertos"], -vistos[t]["aciertos"], t))
    estado["seleccion"] = {"config": config(ganador), "finalistas": [config(t) for t in finalistas],
                            "criterio": "Aciertos en confirmación, luego en exploración y orden lexicográfico."}
    escribir(ruta, estado)
    rv = carpeta / "validacion.json"
    if rv.exists():
        val = json.loads(rv.read_text(encoding="utf8"))
        if val["firma"] != firma or val["config"] != config(ganador):
            raise ValueError("La validación pertenece a otra selección.")
    else:
        resultado = oraculo.validar(config(ganador), n=N_VALIDA, semilla=SEMILLA)
        val = dict(resumen(resultado, ids_val[:N_VALIDA]), firma=firma, config=config(ganador),
                   particion="validacion_visible", metodo="Oraculo.validar", semilla=SEMILLA)
        escribir(rv, val)
    entrega = {"grupo": "GP01", "config": config(ganador), "semana": 11}
    escribir(carpeta / "entrega.json", entrega)
    print("Consultas lógicas de búsqueda:", estado["consultas_busqueda"], "/", B_BUSQUEDA)
    print("Confirmación:", pruebas[ganador]["aciertos"], "/", N_CONFIRMA,
          "| Validación visible:", val["aciertos"], "/", val["n"])
    print("Archivos de la campaña:", carpeta)
    return entrega, val
