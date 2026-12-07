# Proyecto Oráculo · GP01

Universidad de Caldas · Análisis y Diseño de Algoritmos 2026-B

Julián Gómez Ortiz · Segunda entrega · Rama `segunda-entrega`

El proyecto busca una configuración de prompt para Qwen3-1.7B bajo un tope de generaciones. Para la segunda entrega, la eliminación sucesiva varía la temperatura del LLM, la búsqueda por coordenadas se compara con recocido simulado y el reparto uniforme con UCB1. Backtracking sirve de referencia exacta. [Informe](informe/informe.md) · [Manual técnico](MANUAL_TECNICO.md) · [Sustentación](docs/SUSTENTACION.md) · [Cambios para la etapa individual](docs/CAMBIOS_RAPIDOS.md).

## Entorno y verificación

Desde la raíz del repositorio, usa Git y Python 3.11 o posterior. La verificación local de S6 se ejecutó con Python 3.13.17. Las dependencias de CPU están en `requirements-dev.txt` e incluyen NumPy, SciPy, pandas, Matplotlib, pytest, nbformat y jsonschema.

```sh
python -m pip install -r requirements-dev.txt
pytest -q
python scripts/verificar_entrega.py
```

El verificador coteja `entrega.json`, la configuración congelada en el informe, el notebook y el registro archivado de validación.

## Controles en CPU

Cada comando usa la semilla `20261205` salvo que se indique otra mediante `--semilla`. Los controles escriben `controles.json` con el resultado, tiempo de pared y traza. Se recomienda indicar una carpeta nueva con `--salida` durante la sustentación. Una ejecución individual en la carpeta archivada sustituye el JSON por el resultado de ese control.

| Control | Comando | Resultado archivado |
| --- | --- | --- |
| Todos | `python scripts/controles.py --salida resultados/verificacion-s6` | Tres controles en OK |
| Eliminación sucesiva con temperatura fija | `python scripts/controles.py halving --salida resultados/verificacion-s6/halving` | 280.376 evaluaciones brutas |
| Eliminación sucesiva con tres temperaturas | `python scripts/controles.py halving-temperatura --salida resultados/verificacion-s6/halving-temperatura` | 841.428 evaluaciones brutas |
| Contraejemplo PROVISIONAL de coordenadas y recocido | `python scripts/controles.py recocido --salida resultados/verificacion-s6/recocido` | Coordenadas queda en 1 y recocido alcanza 3 |

El control guía cobra el prefijo completo por ronda. El Medidor lleva por separado los triples nuevos de configuración, instancia y semilla. [Controles archivados](resultados/segunda-entrega/controles.json).

## Trazas y entregas por algoritmo

Desde la raíz, regenera las trazas en CPU o elige otra carpeta para cotejar los archivos publicados.

```sh
python scripts/generar_logs.py --semilla 20261205
python scripts/generar_logs.py --semilla 20261205 --salida resultados/verificacion-s8
python scripts/verificar_entrega.py --variantes resultados/verificacion-s8
```

- [`logs/`](resultados/segunda-entrega/logs/) guarda una fila JSONL por ronda, paso, tirada o nodo visitado. Las trazas funcionan como un cuaderno de ruta que permite seguir qué opciones avanzaron, cuáles se descartaron y cuánto se consultó. Para mantener la carpeta por debajo de 10 MB, halving parte de 32 configuraciones muestreadas por cada una de las tres temperaturas, reparto comparte ocho brazos y backtracking usa cuatro ranuras de cuatro opciones. Las trazas contienen todos los pasos de esas ejecuciones reducidas. Los controles de tamaño completo se reproducen con `scripts/controles.py`.
- [`entregas/`](resultados/segunda-entrega/entregas/) guarda las cuatro piezas sintéticas con su configuración, precisión observada, consultas únicas, semilla y ruta de la traza. Coordenadas y reparto incluyen su ejecución de comparación. El [`entrega.json` raíz](entrega.json) registra la mejor configuración encontrada con el oráculo real.

Las observaciones de la primera entrega se cotejan con los cambios y archivos de evidencia. [Tabla de correcciones](docs/CORRECCION_FEEDBACK.md).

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

## Experimentos en CPU

| Experimento | Comando desde la raíz | Evidencia o salida |
| --- | --- | --- |
| S2 · Coordenadas y recocido | `python scripts/exp_recocido.py --reanudar` | [comparacion_s2.json](resultados/segunda-entrega/comparacion_s2.json) |
| S3 · Uniforme y UCB1 | `python scripts/exp_s3_reparto.py --repeticiones 100 --presupuestos 16 32 64 128 256 --semilla 20261205 --salida resultados/segunda-entrega/s3_parcial --reanudar` | Unos 15 minutos para el barrido completo (100 parejas por B). [Datos](resultados/segunda-entrega/s3_reparto.csv) · [Resumen e IC](resultados/segunda-entrega/s3_resumen.csv) · [Figura](informe/figuras/s3_reparto.png) |
| S3 · Regenerar resumen y figura | `python scripts/s3_resumen.py --entrada resultados/segunda-entrega/s3_reparto.csv --salida-csv resultados/repeticion-s3/s3_resumen.csv --salida-figura resultados/repeticion-s3/s3_reparto.png --semilla 20261205` | En segundos, desde el CSV consolidado versionado. Escribe ambas copias en `resultados/repeticion-s3/`. |
| S5 · Tiempos por tamaño de las piezas nuevas | `python scripts/exp_s5_tiempos.py --semilla 20261205 --salida resultados/repeticion-s5 --figuras resultados/repeticion-s5/figuras` | [Réplicas](resultados/segunda-entrega/s5_mediciones.csv) · [Medianas y residuos](resultados/segunda-entrega/s5_medianas.csv) · [Ajustes](resultados/segunda-entrega/s5_ajustes.csv) |
| E1 · Escala en el tamaño del lote | `python scripts/exp_escala.py e1 --semilla 20261205` y `python scripts/exp_escala_exacta.py e1 --semilla 20261205` | [e1.csv](resultados/f6-complejidad/e1.csv) y ajustes |
| E1b · Fuerza bruta y árbol completo | `python scripts/exp_escala_exacta.py e1b --semilla 20261205` | [e1b.csv](resultados/f6-complejidad/e1b.csv) y ajustes |
| E2 · Escala en el catálogo | `python scripts/exp_escala.py e2 --semilla 20261205` | [e2.csv](resultados/f6-complejidad/e2.csv) y ajustes |
| E3 · Poda | `python scripts/exp_poda.py --semilla 20261205` | [e3.csv](resultados/f6-complejidad/e3.csv) y resumen |
| E4 · Óptimos locales | `python scripts/exp_locales.py --semilla 20261205` | [e4.csv](resultados/f6-complejidad/e4.csv) y resumen |
| E5 · Reparto en la campaña original | `python scripts/exp_reparto.py --semilla 20261205` | [e5.csv](resultados/f6-complejidad/e5.csv) y resumen |
| E6 · Contraste de monotonía archivado | `python scripts/exp_hmd.py --semilla 20261205 --presupuesto 1500` | Recupera [medidas.json](resultados/f6-hmd/medidas.json) y regenera los CSV y la figura. [Celda para una corrida nueva en Colab](notebooks/E6_Colab.py). |

S2 guarda las semillas de ajuste `20262000` a `20262007`, de evaluación `20263000` a `20263099` y de bootstrap `20264000` en su JSON. Para repetir S2 desde cero, ejecuta `python scripts/exp_recocido.py --salida resultados/repeticion-s2`. Si se interrumpe, repite con `--reanudar` y la misma salida. S3 continúa desde el último bloque completo del CSV y recupera las consultas confirmadas con la misma semilla, presupuestos y carpeta.

En B = 256, el arrepentimiento medio fue 9,655 pp para uniforme y 9,484 pp para UCB1. La diferencia emparejada fue −0,171 pp con IC del 95 % [−0,431 a 0,009] pp. Los intervalos de todos los B incluyen cero, por lo que el barrido deja sin demostrar una ventaja de UCB1 en la selección final. [Resultados por presupuesto](resultados/segunda-entrega/s3_resumen.csv).

S5 verificó los conteos exactos en las 75 corridas. El ajuste proporcional fue pobre al variar el lote de halving ($R^2=-0{,}523$), con catálogo fijo y tiempos cercanos entre sí. En recocido se observa curvatura en los residuos. Uniforme se explica mejor con un término fijo, y UCB1 tarda más por el trabajo de elegir cada turno con igual presupuesto. Ejecuta el barrido con la CPU en reposo. [Halving](informe/figuras/s5_halving.png) · [Recocido](informe/figuras/s5_recocido.png) · [Reparto](informe/figuras/s5_reparto.png).

## Solución base en Colab

- **Búsqueda final.** Ejecuta las celdas de código 1 a 6 y autoriza montar Drive. Con las horas secundarias en cero, reconstruye la evidencia y ejecuta el reparto sintético en CPU. El ZIP queda en `Mi unidad/Proyecto_Oraculo_G01/resultados/f5-final/evidencias.zip`. [Búsqueda Final en Colab](https://colab.research.google.com/github/JulianGomezOrtiz/ADA-2026-2-GP01/blob/proyecto-final/notebooks/Busqueda_Final.ipynb).
- **Evaluación final.** Ejecuta las celdas de código 1 a 3 sin editar parámetros. En CPU recupera la validación visible archivada. Para evaluar el lote privado, el docente activa T4 y sube `datos_privados.json` a `/content/`. La salida queda en `/content/resultados/evaluacion-f5/`. [Evaluación Final en Colab](https://colab.research.google.com/github/JulianGomezOrtiz/ADA-2026-2-GP01/blob/proyecto-final/notebooks/Evaluacion_Final.ipynb).

El reinicio aleatorio de coordenadas queda PENDIENTE (run `f3-coordenadas`). Halving real, backtracking real y el pico de VRAM durante la generación siguen PENDIENTE (run `f5-final`). El barrido de tamaños en GPU queda PENDIENTE (run `f6-real-n`) y la evaluación privada del docente, PENDIENTE (run `evaluacion-f5`).
