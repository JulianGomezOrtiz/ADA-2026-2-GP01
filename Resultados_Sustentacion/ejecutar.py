"""Prepara la salida de la sustentación invocando los algoritmos de la entrega."""

import argparse
import json
from pathlib import Path
from random import Random
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


CARPETA = Path(__file__).resolve().parent
REVISION = "8dabbcd39bcb345948243caea843f89eee00178c"


def ejecutar(repo, destino, variante, tope_individual=None):
    """Reproduce coordenadas o ejecuta la variante seleccionada en su propio directorio."""
    sys.path[:0] = [str(repo / "scripts"), str(repo / "src"), str(repo)]
    from evidencia_f5 import SoloRegistro, copiar, guardar, leer, particiones
    from oraculo_ada.algoritmos import coordenadas, halving, reparto
    from oraculo_ada.espacio import Espacio
    from oraculo_ada.medidor import Medidor

    revision = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    individual = tope_individual is not None
    if individual:
        if variante not in ("halving", "halving-pool") or tope_individual <= 0:
            raise ValueError("El tope individual corresponde a la eliminación y debe ser positivo.")
        subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", REVISION, revision], check=True)
        cambios = subprocess.check_output(["git", "-C", str(repo), "diff", "--name-only", REVISION, revision,
                                          "--", "src", "scripts", "oraculo.py", "ayudas.py", "datos_visibles.json",
                                          "resultados"], text=True).splitlines()
        if cambios != ["src/oraculo_ada/algoritmos/halving.py"]:
            raise ValueError("Primero confirma en tu rama el cambio individual en halving.py.")
    elif revision != REVISION:
        raise ValueError("La revisión del repositorio difiere de la enviada a Moodle.")
    subprocess.run(["git", "-C", str(repo), "diff", "--quiet", "HEAD", "--", "src", "scripts",
                    "oraculo.py", "ayudas.py", "datos_visibles.json", "resultados"], check=True)
    espacio = Espacio()
    lote, _ = particiones(repo)
    origen = repo / "resultados"
    if destino.is_relative_to(origen):
        raise ValueError("El destino de sustentación debe quedar fuera de los resultados originales.")
    nombre_run = f"individual-{variante}-{revision[:12]}" if individual else variante
    ruta = destino / "resultados" / nombre_run
    evidencia = dict(integrante="Julián Gómez Ortiz", grupo="GP01", revision=revision,
                     variante=variante, espacio=espacio.tamano, temperatura=0.0)
    if variante == "coordenadas":
        archivo = origen / "f3-coordenadas"
        campana = leer(archivo / "campana.json")
        presupuesto = leer(archivo / "calibracion.json")["B_coordenadas"]
        anterior = leer(archivo / "coordenadas" / "resultado.json")
        with TemporaryDirectory() as temporal:
            for nombre in ("bitacora.jsonl", "trazas.jsonl"):
                shutil.copyfile(archivo / "coordenadas" / nombre, Path(temporal) / nombre)
            medidor = Medidor(SoloRegistro(), presupuesto, Path(temporal) / "bitacora.jsonl",
                              semilla=campana["semilla_consulta"])
            resultado = coordenadas.buscar(medidor, espacio, lote, campana["parametros"],
                                           Random(campana["semilla_mezcla"]))
            if (resultado.config != anterior["config"] or resultado.historial != anterior["historial"]
                    or json.loads(json.dumps(resultado.decisiones)) != anterior["decisiones"]
                    or resultado.consultas != anterior["consultas"]):
                raise ValueError("La reproducción difiere de la trayectoria archivada.")
            medida = medidor.evaluar(resultado.config, lote)
        evidencia.update(fuente="Qwen3-1.7B · reproducción con bitácora real f3-coordenadas",
                         semilla=campana["semilla_consulta"], semilla_mezcla=campana["semilla_mezcla"],
                         consultas_originales=resultado.consultas, generaciones_nuevas=0)
    elif variante == "ensayo-halving":
        from controles import ejecutar as ejecutar_control

        referencia = leer(origen / "segunda-entrega" / "controles.json")
        control = ejecutar_control("halving", referencia["semilla"])
        esperado = next(c for c in referencia["controles"] if c["control"] == "halving")
        for clave in ("mejor_config", "precision_estimada", "traza", "consultas_unicas"):
            if control["estado"] != "OK" or control[clave] != esperado[clave]:
                raise ValueError("El ensayo difiere del control archivado.")
        evidencia.update(fuente="SIMULADOR · ensayo en CPU con instancias sintéticas",
                         semilla=referencia["semilla"], config=control["mejor_config"],
                         n=control["traza"][-1]["n"], precision=control["precision_estimada"],
                         consultas=control["consultas_unicas"])
    else:
        from ayudas import cargar_modelo
        from oraculo import Oraculo

        controles = leer(origen / "segunda-entrega" / "controles.json")
        control = next(c for c in controles["controles"] if c["control"] == "halving")
        semilla = controles["semilla"]
        if variante in ("halving", "halving-pool"):
            modulo = halving
            parametros = dict(modo="guia", n0=control["n0"], n=len(lote))
            presupuesto = control["consultas_unicas"]
            candidatos = espacio.tamano
            if variante == "halving-pool":
                entrega = leer(origen / "segunda-entrega/entregas/entrega_eliminacion_sucesiva_temperatura.json")
                ajuste = entrega["metadatos"]["parametros"]
                catalogo = Espacio(temperaturas=ajuste["temperaturas"])
                pool = [catalogo.config_de_indice(i) for i in ajuste["ids_pool"]]
                parametros["pool"] = [c for c in pool if c["temperatura"] == 0.0]
                candidatos = len(parametros["pool"])
                presupuesto = candidatos * len(lote)
            if individual:
                presupuesto = tope_individual
                parametros["regla_individual"] = 1
        else:
            archivo = origen / "segunda-entrega" / "entregas" / "entrega_reparto_ucb1.json"
            meta = leer(archivo)["metadatos"]
            semilla = meta["semilla"]
            ajuste = meta["parametros"]
            pool = [espacio.config_de_indice(i) for i in ajuste["ids_pool"]]
            modulo = reparto
            parametros = dict(modo="ucb1", pool=pool)
            presupuesto = ajuste["B"]
            candidatos = len(pool)
        ruta.mkdir(parents=True, exist_ok=True)
        if individual:
            grupal = destino / "resultados" / variante
            if (grupal / "salida.json").is_file():
                if tope_individual < leer(grupal / "salida.json")["consultas_totales"]:
                    raise ValueError("El tope debe cubrir las consultas grupales que se reutilizan.")
                for nombre in ("bitacora.jsonl", "trazas.jsonl"):
                    if (grupal / nombre).is_file():
                        copiar(grupal / nombre, ruta / nombre)
        oraculo = Oraculo(cargar_modelo("qwen17b"), lote, cache=str(ruta / "cache_oraculo.json"), lote=8)
        bitacora = ruta / "bitacora.jsonl"
        medidor = Medidor(oraculo, presupuesto, bitacora, semilla=semilla)
        if individual and medidor.consultas_usadas > presupuesto:
            raise ValueError(f"La bitácora ya registra {medidor.consultas_usadas} consultas. Revisa B.")
        resultado = modulo.buscar(medidor, espacio, lote, parametros, Random(semilla))
        if individual:
            guardar(ruta / "mejora_local.json", dict(config=resultado.config, metricas=resultado.metricas,
                    decisiones=[d for d in resultado.decisiones if "sobreviven" not in d]))
            if "presupuesto" in resultado.metricas["parada"]:
                print("Corrida parcial:", resultado.metricas["parada"], "| Evidencia en", ruta)
                return 3
        if resultado.config is None or resultado.metricas["parada"] not in (
                "eliminatoria completada", "reparto completado"):
            raise RuntimeError("La búsqueda quedó incompleta. Conserva la carpeta para reanudar.")
        # UCB1 selecciona con B tiradas. Ampliar B antes de seleccionar cambiaría el reparto.
        confirmacion = Medidor(oraculo, presupuesto + len(lote), bitacora, semilla=semilla)
        medida = confirmacion.evaluar(resultado.config, lote)
        evidencia.update(fuente="Qwen3-1.7B · datos_visibles.json · partición de búsqueda",
                         semilla=semilla, candidatos=candidatos, B_seleccion=presupuesto,
                         consultas_totales=confirmacion.consultas_usadas, individual=individual)
    if variante != "ensayo-halving":
        if medida.n != 100:
            raise ValueError("La confirmación requiere las 100 instancias de búsqueda.")
        evidencia.update(datos="datos_visibles.json", particion="busqueda",
                         config=resultado.config, n=medida.n, precision=medida.precision,
                         aciertos=medida.n - len(medida.trazas))
    else:
        evidencia["aciertos"] = round(evidencia["precision"] * evidencia["n"])
    guardar(ruta / "salida.json", evidencia)
    print(f"{evidencia['integrante']} | GP01 | {nombre_run}")
    print(evidencia["fuente"])
    if "particion" in evidencia:
        print("Datos: datos_visibles.json | Partición: búsqueda | Instancias:", evidencia["n"])
    print(f"Espacio: {espacio.tamano} configuraciones | Temperatura: 0.0")
    if "candidatos" in evidencia:
        print(f"Candidatos iniciales: {evidencia['candidatos']}")
    print("Mejor configuración encontrada:", json.dumps(evidencia["config"], ensure_ascii=False))
    print(f"Precisión: {evidencia['aciertos']}/{evidencia['n']} = {evidencia['precision']:.0%}")
    print("Evidencia:", ruta / "salida.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variante", choices=("coordenadas", "ensayo-halving", "halving", "halving-pool", "ucb1"))
    parser.add_argument("--repo", type=Path, default=CARPETA.parent)
    parser.add_argument("--destino", type=Path, default=CARPETA)
    parser.add_argument("--tope-individual", type=int, help="B autorizado para la selección y la mejora individual.")
    opciones = parser.parse_args()
    sys.exit(ejecutar(opciones.repo.resolve(), opciones.destino.resolve(), opciones.variante, opciones.tope_individual))
