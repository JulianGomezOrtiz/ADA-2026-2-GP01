# Cambios rápidos para la sustentación individual

Cada fila indica el punto de edición y cómo comprobar el efecto. Ejecuta los ejemplos desde la raíz. Usa una carpeta nueva de salida para cada diseño. Los totales oficiales corresponden al diseño publicado y sirven como referencia para juzgar el cambio. [Evidencia de control](../resultados/segunda-entrega/controles.json).

| Si te piden cambiar | Archivo y función | Comando para comprobar | Conteo o evidencia que cambia |
| --- | --- | --- | --- |
| Prefijo inicial `n0` | `scripts/controles.py::ejecutar` pasa `n0` a `halving.buscar`. Para un caso alternativo, ajusta también la expectativa de `CONTROLES` a partir de la fórmula, comprobada aparte. | `python scripts/controles.py halving --salida resultados/ensayo-n0` y `python -m pytest -q tests/test_halving.py tests/test_teoria.py` | La primera ronda cuesta $C_0n_0$. Con $n_0$ mayor se llega antes al tope. Reconstruye los productos $C_rn_r$ y los incrementos $C_r(n_r-n_{r-1})$ y coteja historial, teoría y Medidor. |
| Factor de eliminación | `src/oraculo_ada/algoritmos/halving.py::buscar` valida el factor y fija supervivientes, expansión del prefijo y rondas. Actualiza `src/oraculo_ada/teoria.py::T_halving` si cambia el contrato del factor, y pasa el parámetro desde el control de ensayo. | `python -m pytest -q tests/test_halving.py tests/test_teoria.py` y `python scripts/controles.py halving --salida resultados/ensayo-factor` | Para un factor entero $f$ que gobierna ambos pasos, deduce $C_{r+1}=\lceil C_r/f\rceil$ y $n_r=\min(n_0f^r,n)$. Si se generaliza la regla guía, usa el piso del logaritmo en base $f$ para las rondas. Cambian candidatos por ronda, tramos y totales. |
| Niveles de temperatura del LLM | `scripts/controles.py::CONTROLES` define los niveles. `ejecutar` los pasa a `Espacio.__init__`. Recalcula el caso de ensayo con esas dimensiones. | `python scripts/controles.py halving-temperatura --salida resultados/ensayo-temperaturas` | $t$ niveles distintos dan $t\prod_i k_i$ candidatos. Si cambia $t$, pueden cambiar el número de rondas y ambos costos. Con igual $t$, cambiar los valores puede cambiar aciertos y selección. |
| Desempate | `src/oraculo_ada/algoritmos/halving.py::buscar`, clave de `evaluadas.sort`. Hoy ordena por aciertos descendentes e índice ascendente. Para UCB1 el empate de `max` en `reparto.buscar` favorece el primer brazo elegible del pool. | `python -m pytest -q tests/test_halving.py tests/test_reparto.py` y `python scripts/controles.py --salida resultados/ensayo-desempate` | Pueden variar sobrevivientes, mejor configuración y asignación del reparto. Con tamaño y parada fijos, se conservan los conteos del control completo. |
| Enfriamiento `tau0`, `alfa` o `I` | `scripts/controles.py::contraejemplo` fija el contraejemplo PROVISIONAL. `scripts/exp_recocido.py::MALLA` fija los valores que recorre `ajustar`. Para otra regla, edita la actualización de `tau` dentro de `recocido.buscar`. | `python -m pytest -q tests/test_recocido.py` y `python scripts/controles.py recocido --salida resultados/ensayo-tau` | Cambian probabilidades de aceptar descensos, camino y configuraciones distintas visitadas. A igual $\Delta<0$, un $\tau$ mayor aumenta la probabilidad. Aumentar $I$ aumenta la cota $n+In_0$, limitada por $B$. Revisa la confirmación y si la traza todavía llega a utilidad 3. |
| Constante de exploración de UCB1 | `src/oraculo_ada/algoritmos/reparto.py::buscar` calcula `exploracion = 2 * log(total)`. Si haces el coeficiente configurable, pásalo desde `scripts/exp_reparto.py::replicar` y registra el nuevo valor para reproducirlo. | `python -m pytest -q tests/test_reparto.py tests/test_exp_s3_reparto.py` y `python scripts/exp_s3_reparto.py --repeticiones 1 --salida resultados/ensayo-ucb1` | Una constante mayor aumenta el bono de exploración y puede modificar turnos, aciertos, recomendación y arrepentimiento. El total de consultas sigue determinado por $B$ y la capacidad del lote. El ensayo de una repetición verifica el flujo. |
| Presupuesto $B$ o semillas | `scripts/exp_s3_reparto.py::main` admite `--presupuestos` y `--semilla`. Para S2, cambia `B`, `AJUSTE` o `EVALUACION` en `scripts/exp_recocido.py` y revisa `medir` y `main`. | `python scripts/exp_s3_reparto.py --presupuestos 16 32 64 128 --semilla 20261206 --repeticiones 1 --salida resultados/ensayo-B` | S3 exige al menos cuatro presupuestos distintos que sean múltiplos de $K$ y estén entre $K$ y $Kn$. Los turnos de ambos métodos cambian con $B$. Con otra semilla pueden cambiar lote, orden, aciertos y selección. Conserva el emparejamiento y separa semillas de ajuste y evaluación. |
| Opciones por ranura | `src/oraculo_ada/espacio.py::Espacio.__init__` acepta `n_opciones`. Pásalo desde `scripts/controles.py::ejecutar` y ajusta el simulador sintético al catálogo de ensayo. | `python -m pytest -q tests/test_espacio.py tests/test_sintetico.py` y `python scripts/controles.py halving --salida resultados/ensayo-catalogo` | El producto $t\prod_i k_i$ da los nuevos candidatos y cambia $C_r$. Una pasada por coordenadas tiene hasta $k_i-1$ vecinos nuevos en la ranura $i$. |
| Regla de parada de halving | `src/oraculo_ada/algoritmos/halving.py::buscar`, condición del bucle y variable `final`. Refleja la regla en `src/oraculo_ada/teoria.py::T_halving`. | `python -m pytest -q tests/test_halving.py tests/test_teoria.py` y `python scripts/controles.py --salida resultados/ensayo-parada` | Si se decide parar al evaluar el primer prefijo completo, se conserva esa ronda y se pierde la cola de rondas posteriores. Desciende el bruto. Como esas rondas reutilizaban el mismo prefijo confirmado, el total único se conserva en ese caso. |
| Sustituir recocido por un genético | Añade `src/oraculo_ada/algoritmos/genetico.py::buscar` con el contrato común. Codifica como cromosoma una opción por ranura. Define población, selección, cruce, mutación y generaciones con el RNG del llamador. Cambia la llamada en `scripts/controles.py::contraejemplo` y adapta `scripts/exp_recocido.py::medir` y `replicar` al nuevo recorrido. | Tras implementar el cambio, ejecuta `python -m pytest -q`, `python scripts/controles.py recocido --salida resultados/ensayo-genetico` y `python scripts/exp_recocido.py --salida resultados/comparacion-genetico`. El selector del control y el nombre de la salida siguen vigentes hasta que se renombren. | Si se puntúa cada individuo en el mismo prefijo y se confirma el mejor con saldo reservado, $D$ genotipos distintos cuestan $Dn_0+n-n_0$ consultas. Registra padres, cruces, mutaciones, aptitud y confirmación. Verifica que la población de ensayo pueda alcanzar el valor 3 y registra lo observado. |

Si cambias el diseño, guarda la traza del caso nuevo y deduce su expectativa antes de ejecutarlo. Un fallo frente al valor publicado significa que el diseño modificado requiere su propio caso de comprobación. Para reanudar un experimento, conserva diseño, semilla y ruta.

Al terminar, ejecuta `pytest -q`, el control afectado y `python scripts/verificar_entrega.py` para comprobar la solución base. El [resumen del reparto](../resultados/segunda-entrega/s3_resumen.csv) y los [ajustes de tiempo](../resultados/segunda-entrega/s5_ajustes.csv) recogen las mediciones de S3 y S5.

## Etapa grupal: ejecución en vivo

En Windows, abre PowerShell en la raíz del repositorio. Si ya tienes `.venv-f0` con las dependencias instaladas, pasa directamente al bloque **Ejecutar y guardar**.

**Preparar un clon limpio.** Una vez publicada la rama, ejecuta este bloque con Git y Python 3.11 o posterior.

```powershell
$clon = Join-Path $env:TEMP ("oraculo-gp01-" + [guid]::NewGuid())
git clone --origin origin --branch segunda-entrega https://github.com/JulianGomezOrtiz/ADA-2026-2-GP01.git $clon
if ($LASTEXITCODE -ne 0) { throw "Falló el clon de segunda-entrega." }
Set-Location -LiteralPath $clon
py -3 -m venv .venv-f0
if ($LASTEXITCODE -ne 0) { throw "Falló la creación del entorno." }
& .\.venv-f0\Scripts\python.exe -m pip install -r .\requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw "Falló la instalación de las dependencias." }
```

**Ejecutar y guardar.** El mismo bloque sirve en ambos entornos. Los controles usan el simulador en CPU y la semilla archivada. Como referencia, halving tardó unos 7,5 s con una temperatura y 24,9 s con tres. El contraejemplo PROVISIONAL tardó menos de un segundo. Los tiempos dependen del equipo.

```powershell
$sesion = Join-Path $env:TEMP ("gp01-en-vivo-" + [guid]::NewGuid())
$salida = Join-Path $sesion 'resultados\segunda-entrega'
New-Item -ItemType Directory -Path $salida -Force -ErrorAction Stop | Out-Null
$log = Join-Path $sesion 'consola.log'
& .\.venv-f0\Scripts\python.exe -u .\scripts\controles.py --semilla 20261205 --salida $salida 2>&1 | Tee-Object -FilePath $log
if ($LASTEXITCODE -ne 0) { throw "Falló un control. Revisa $log." }
$json = Join-Path $salida 'controles.json'
$zip = Join-Path $sesion 'GP01-controles.zip'
Compress-Archive -LiteralPath $json,$log -DestinationPath $zip -ErrorAction Stop
Get-Item -LiteralPath $zip | Select-Object -ExpandProperty FullName
```

Comprueba que la consola muestra **OK** para 280376, 841428 y 1 / 3. Envía al docente el ZIP de la ruta impresa. Contiene el `resultados/segunda-entrega/controles.json` de esta ejecución y `consola.log`. Cada ejecución usa su propia carpeta temporal.
