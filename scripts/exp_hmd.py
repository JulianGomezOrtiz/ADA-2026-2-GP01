"""E6 opcional en T4. Contrasta HMD con prefijos y sus completados."""

from hashlib import sha256
from random import Random

from exp_comun import RAIZ, argumentos, escribir_csv, graficar
from evidencia_f5 import fijar, guardar, leer, particiones

from oraculo_ada.espacio import RANURAS
from oraculo_ada.medidor import Medidor, _bloquear


def muestrear(busqueda, B, semilla):
    """Comparte lote y raíz entre cadenas y asigna una primera opción distinta."""
    if not 16 <= B <= 1500:
        raise ValueError("Se requiere un presupuesto de 16 a 1500 consultas")
    rng = Random(semilla)
    cadenas = [dict(zip(RANURAS, (rol, *(rng.randrange(8) for _ in RANURAS[1:]))),
                    temperatura=0.0) for rol in rng.sample(range(8), 3)]
    nodos = 1 + len(RANURAS) * len(cadenas)
    lote = rng.sample(busqueda, min(len(busqueda), B // nodos))
    return cadenas, lote


def abrir_oraculo(destino, busqueda):
    import sys
    sys.path.insert(0, str(RAIZ))
    from ayudas import cargar_modelo
    from oraculo import Oraculo

    return Oraculo(cargar_modelo("qwen17b"), busqueda,
                   cache=str(destino / "cache_oraculo.json"), lote=8)


def medir(destino, busqueda, B, semilla, abrir=abrir_oraculo):
    """Fija la muestra y permite reconstruir resultados sin volver a generar."""
    cadenas, lote = muestrear(busqueda, B, semilla)
    destino.mkdir(parents=True, exist_ok=True)
    with _bloquear(destino / "campana.lock"):
        fijar(destino / "campana.json",
              dict(B=B, semilla_muestra=semilla, semilla_consulta=semilla, modelo="qwen17b",
                   datos_sha256=sha256((RAIZ / "datos_visibles.json").read_bytes()
                                       .replace(b"\r\n", b"\n")).hexdigest(),
                   orden=list(RANURAS), cadenas=cadenas, ids=[i["id"] for i in lote]))
        ruta = destino / "medidas.json"
        if ruta.exists():
            return leer(ruta)
        # La primera evaluación pendiente carga el modelo. La bitácora recupera las demás.
        class GPU:
            oraculo = None

            def evaluar(self, config, instancias, semilla):
                if self.oraculo is None:
                    self.oraculo = abrir(destino, busqueda)
                return self.oraculo.evaluar(config, instancias, semilla)

        medidor = Medidor(GPU(), B, destino / "bitacora.jsonl", semilla=semilla)
        filas = []
        for indice, config in enumerate(cadenas, 1):
            fallos = []
            for profundidad in range(len(RANURAS) + 1):
                prefijo = {r: config[r] for r in RANURAS[:profundidad]}
                medida = medidor.evaluar(dict(prefijo, temperatura=0.0), lote)
                fallos.append({t["id"] for t in medida.trazas})
            final = fallos[-1]
            for profundidad, prefijo in enumerate(fallos[:-1]):
                filas.append(dict(semilla=semilla, cadena=indice, profundidad=profundidad,
                                  n=len(lote), aciertos_prefijo=len(lote) - len(prefijo),
                                  aciertos_completado=len(lote) - len(final),
                                  violacion_hmd=int(len(final) < len(prefijo)),
                                  reparadas=len(prefijo - final), deterioradas=len(final - prefijo)))
        esperadas = (1 + len(RANURAS) * len(cadenas)) * len(lote)
        if medidor.consultas_usadas != esperadas:
            raise RuntimeError("El cargo de la campaña difiere de la muestra fijada")
        violaciones = sum(r["violacion_hmd"] for r in filas)
        medidas = dict(consultas=medidor.consultas_usadas, B=B, comparaciones=len(filas),
                       violaciones=violaciones, tasa_violacion=violaciones / len(filas), filas=filas)
        guardar(ruta, medidas)
        return medidas


def resumir(filas):
    """Cuenta aumentos de precisión agregada para cada longitud de prefijo."""
    resumen = []
    for profundidad in range(len(RANURAS)):
        grupo = [r for r in filas if r["profundidad"] == profundidad]
        violaciones = sum(r["violacion_hmd"] for r in grupo)
        resumen.append(dict(profundidad=profundidad, comparaciones=len(grupo),
                            violaciones=violaciones, tasa=violaciones / len(grupo)))
    return resumen


def dibujar(filas, resumen, carpeta):
    """Distingue las reparaciones individuales de los aumentos de precisión."""
    figura, eje, ruta = graficar(carpeta, "e6")
    profundidades = [r["profundidad"] for r in resumen]
    tasas_reparacion = [
        sum(fila["reparadas"] > 0 for fila in filas if fila["profundidad"] == r["profundidad"])
        / r["comparaciones"] for r in resumen
    ]
    eje.plot(profundidades, [r["tasa"] for r in resumen], "o-", label="Aumentó la precisión agregada")
    eje.plot(profundidades, tasas_reparacion, "s-", label="Se reparó al menos una instancia")
    eje.set(xlabel="Longitud del prefijo", ylabel="Fracción de comparaciones",
            xticks=profundidades, ylim=(-0.06, 1.06))
    eje.legend(loc="center")
    figura.savefig(ruta, dpi=150)


def main():
    parser = argumentos(__doc__)
    parser.set_defaults(salida=RAIZ / "resultados" / "f6-hmd")
    parser.add_argument("--presupuesto", type=int, default=1500)
    args = parser.parse_args()
    busqueda, _ = particiones(RAIZ)
    medidas = medir(args.salida, busqueda, args.presupuesto, args.semilla)
    filas = medidas["filas"]
    escribir_csv(args.salida / "e6.csv", filas)
    resumen = resumir(filas)
    escribir_csv(args.salida / "e6_resumen.csv", resumen)
    dibujar(filas, resumen, args.figuras)
    print(f"E6: {medidas['consultas']}/{medidas['B']} consultas registradas")


if __name__ == "__main__":
    main()
