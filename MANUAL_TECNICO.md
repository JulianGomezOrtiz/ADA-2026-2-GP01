# Manual técnico · Proyecto Oráculo

- **Curso:** Análisis y Diseño de Algoritmos, Universidad de Caldas (2026-B)
- **Subproyecto:** ADAG1 · **Grupo:** GP01 · **Integrante:** Julián Gómez Ortiz
- **Entrega:** segunda entrega · **Rama:** `segunda-entrega` · [Repositorio](https://github.com/JulianGomezOrtiz/ADA-2026-2-GP01/tree/segunda-entrega)

## 1. Entorno y comprobaciones

Usa Python 3.11 y Git para las comprobaciones locales. Las dependencias de `requirements-dev.txt` cubren pruebas, notebooks y experimentos en CPU. Para inferencia con Qwen3-1.7B se usó Colab T4. Las celdas de arranque preparan las dependencias de inferencia y la revisión de open-instruct cuando se necesita GPU. La evaluación privada también instala el registro de verificadores de IFBench.

```sh
python -m pip install -r requirements-dev.txt
pytest -q
python scripts/verificar_entrega.py
```

El verificador requiere un clon con el commit que fija Evaluación Final. Comprueba grupo, semana, tipos y valores de la configuración. Coteja el JSON raíz con la entrega archivada, la selección de la corrida, el informe en Markdown y Word, y el JSON que carga el notebook. Reconstruye la validación desde los registros y devuelve un código distinto de cero si detecta una discrepancia.

## 2. Arquitectura y flujo

| Componente | Responsabilidad |
| --- | --- |
| `oraculo.py`, `ayudas.py`, `datos_visibles.json` | Archivos del curso. Definen el catálogo, preparan el modelo y los datos, arman prompts, generan texto y aplican los verificadores. |
| `src/oraculo_ada/espacio.py` | Indexa configuraciones como un odómetro con una base por campo. Enumera y muestrea subespacios conservando los índices originales. |
| `src/oraculo_ada/medidor.py` | Reserva consultas antes de generar, aplica el tope `B` y guarda resultados y trazas. |
| `src/oraculo_ada/sintetico.py` | Simulador de CPU que funciona como un túnel de viento. Controla la interacción entre ranuras y puede enumerar el óptimo de la precisión esperada. |
| `src/oraculo_ada/algoritmos/` y `src/oraculo_ada/teoria.py` | Algoritmos de búsqueda y reparto, y fórmulas de costo en consultas. |
| `scripts/corrida_f5.py` y `scripts/evidencia_f5.py` | Ejecutan las etapas de Colab y reconstruyen medidas, CSV y ZIP desde los registros. |
| `notebooks/`, `configs/`, `resultados/` e `informe/` | Entradas de ejecución, presupuestos, campañas e interpretación académica. |

El algoritmo propone una configuración y un lote. El Medidor reserva los triples nuevos de configuración, instancia y semilla en `bitacora.jsonl` y llama al evaluador. Cada instancia aporta un acierto si cumple todas sus restricciones. La precisión divide los aciertos por las instancias evaluadas. Las trazas guardan la primera familia incumplida y la salida de cada fallo.

La bitácora es de solo añadir, como un registro de tiquetes. Al reanudar la búsqueda, el Medidor reutiliza los resultados confirmados y conserva el cargo de las reservas pendientes. La búsqueda puede guardar bitácoras y caché del oráculo en Drive. El tope `B` controla el número de triples nuevos reservados. El parámetro `presupuesto` del oráculo controla la memoria del procesamiento por lotes con el criterio lote × largo². [Campaña de origen](resultados/f3-coordenadas/campana.json) · [Presupuestos](configs/presupuestos.json)

## 3. Algoritmos y parada

| Método | Procedimiento y parada |
| --- | --- |
| Coordenadas | Ajusta una ranura a la vez como los controles de una consola. Filtra con 50 instancias y confirma hasta dos finalistas en las 100 de búsqueda, con la incumbente como referencia. Conserva la incumbente en empates al máximo. Se detiene al completar una pasada sin mejora, alcanzar el límite de pasadas por arranque o quedarse sin presupuesto. |
| Halving | Funciona como una eliminatoria. Conserva la mitad superior redondeada hacia arriba y duplica el prefijo de muestra hasta el tope. En los modos base termina al medir una ronda con hasta dos candidatos, alcanzar el tope de muestra o faltar presupuesto para otra ronda. El modo guía se describe en la sección 6. |
| Backtracking | Recorre prefijos como los niveles de un índice. Puede omitir ramas cuya cota no supera a la incumbente. Termina al agotar las ramas visitables o el presupuesto. La garantía del recorrido con poda requiere una cota válida. E6 registró reparaciones por instancia al extender prefijos en el oráculo real. |
| Uniforme y UCB1 | Reparten turnos de muestreo. El uniforme asigna el mismo número a cada candidato. UCB1 da un turno inicial a cada candidato y elige los restantes por media observada más un término de exploración hasta llegar al tope o agotar las instancias. Ambos requieren presupuesto para medir inicialmente todo el pool. |

La búsqueda de coordenadas partió de la configuración de la primera entrega, fijó la temperatura en 0,0 y se detuvo por presupuesto. [Historial](resultados/f3-coordenadas/coordenadas/resultado.json) · [E6](resultados/f6-hmd/medidas.json)

## 4. Uso y salidas

### Búsqueda Final

Abre `notebooks/Busqueda_Final.ipynb` en Colab. Ejecuta las celdas de código 1 a 6 y autoriza montar Drive. Las horas de corridas secundarias vienen en cero para reconstruir el cierre en CPU. Las etapas reales opcionales requieren T4 y horas asignadas en la primera celda. Para reanudarlas, repite desde la primera celda con los mismos parámetros y la misma carpeta.

La carpeta `Mi unidad/Proyecto_Oraculo_G01/resultados/f5-final/` recibe `evidencias.zip`. Dentro, `evaluaciones.csv` registra configuraciones, tamaños de muestra y aciertos. `curva.csv` sigue la mejor precisión en el lote completo según las consultas acumuladas. `familias_por_opcion.csv` resume primeras familias de fallo y `descartes.csv` conserva motivos y mediciones. `seleccion.json` identifica la corrida y lleva una huella SHA-256. `validacion.json` conserva la medida visible. [ZIP archivado](resultados/f5-final/evidencias.zip)

### Evaluación Final

Abre `notebooks/Evaluacion_Final.ipynb` en Colab y ejecuta las tres celdas de código sin cambios. La primera trae la revisión fija y toma su `entrega.json`. La segunda instala dependencias de inferencia si encuentra el lote privado. La tercera evalúa ese lote o reconstruye en CPU la validación visible registrada. Para la prueba privada, el docente activa T4 y sube `datos_privados.json` a `/content/`. El archivo requiere al menos una instancia en el formato del curso y los identificadores deben ser únicos.

Los resultados quedan en `/content/resultados/evaluacion-f5/`. Cada prueba privada usa una carpeta nueva dentro de `privada/<huella-del-lote>/` y guarda la entrega, la bitácora, las trazas y `resultado.json`. El notebook trabaja en `/content/` y la evaluación privada genera todas sus respuestas sin caché persistente. Descarga el resultado antes de cerrar la sesión de Colab.

### Entrega y validación

```json
{
  "grupo": "GP01",
  "semana": 11,
  "config": {
    "rol": 5,
    "estrategia": 0,
    "formato": 0,
    "estilo": 1,
    "cierre": 3,
    "temperatura": 0.0
  }
}
```

Es la mejor configuración encontrada, con 17/100 aciertos en búsqueda. Se congeló antes de la única validación visible del lote completo a través del Medidor. Los 14/87 aciertos miden el desempeño de la selección en el lote reservado, como un examen posterior a la preparación. Una garantía de óptimo global requeriría una demostración sobre el espacio completo. [Entrega](entrega.json) · [Selección](resultados/f5-final/seleccion.json) · [Validación](resultados/f5-final/validacion.json)

## 5. Límites registrados

| Medición | Estado |
| --- | --- |
| Reinicio aleatorio de coordenadas | PENDIENTE (run `f3-coordenadas`) |
| Halving real | PENDIENTE (run `f5-final`) |
| Backtracking real | PENDIENTE (run `f5-final`) |
| Pico de VRAM de generación | PENDIENTE (run `f5-final`) |
| Barrido opcional de tamaños de muestra en GPU | PENDIENTE (run `f6-real-n`) |
| Evaluación privada a cargo del docente | PENDIENTE (run `evaluacion-f5`) |

La calibración registró el tiempo de referencia por consulta y la VRAM al cargar el modelo. El costo por consulta puede variar con la longitud de salida y el agrupamiento de instancias. [Calibración](resultados/f5-final/calibracion.json) · [Informe](informe/informe.md)

## 6. Módulos y formatos de segunda entrega

La eliminación sucesiva varía la temperatura del LLM. Coordenadas se compara con recocido simulado y el reparto uniforme con UCB1.

| Módulo o punto de entrada | Contrato nuevo |
| --- | --- |
| `src/oraculo_ada/algoritmos/halving.py`, `buscar` | `modo="guia"` usa `n0`, `n`, `factor=2` y el catálogo de `Espacio`. Ejecuta el piso del logaritmo en base dos del tamaño inicial del pool. Tras llenar el lote, mantiene el prefijo en las rondas restantes. Ordena primero por aciertos descendentes y después por índice ascendente. |
| `src/oraculo_ada/teoria.py`, `T_halving` | `modo="guia"` reproduce el costo bruto con las rondas y el tope anteriores. `buscar` registra `costo_bruto`, `costo_incremental` y `consultas_nuevas`. El costo incremental teórico por ronda supone un lote anidado. El cargo efectivo sale del Medidor y puede reutilizar consultas previas. |
| `src/oraculo_ada/algoritmos/recocido.py`, `buscar` | Recibe `n0`, `I`, `tau0`, `alfa` e `inicial` opcional. Propone un cambio de ranura, compara en el mismo prefijo y guarda la primera visita con el mejor puntaje. Reserva saldo para confirmarla sobre el lote completo. |
| `src/oraculo_ada/algoritmos/comun.py`, `Sesion.evaluar` y `src/oraculo_ada/medidor.py`, `Medidor.evaluar` | El parámetro `margen` conserva consultas disponibles antes de reservar una evaluación de prefijo. El recocido lo usa como un saldo apartado para la confirmación final. |
| `scripts/controles.py`, `main` | Selecciona `halving`, `halving-temperatura` o `recocido`. Sin selector ejecuta los tres. `--semilla` fija el simulador, el orden del lote y las consultas. Guarda el JSON en la carpeta indicada por `--salida`. |
| `scripts/exp_recocido.py`, `main` | Ajusta parámetros con un grupo de semillas y evalúa con un grupo disjunto. Cada pareja comparte simulador, lote, orden, configuración inicial y presupuesto. `--reanudar` coteja el diseño y recupera las parejas ya escritas. |
| `scripts/exp_s3_reparto.py`, `barrer` y `scripts/exp_reparto.py`, `replicar` | Reutilizan el protocolo E5. Fijan pool y lote para cada semilla y dan el mismo presupuesto a ambos métodos. El barrido acepta al menos cuatro presupuestos distintos, múltiplos del tamaño del pool y dentro de su capacidad. Así ambos métodos gastan exactamente el mismo B. |
| `scripts/s3_resumen.py`, `main` | Lee el consolidado indicado por `--entrada`. Exige una fila por semilla, presupuesto y política (100 parejas por cada uno de cinco presupuestos). `--semilla` fija el bootstrap emparejado de 10.000 remuestreos. Escribe el resumen de 23 columnas en `--salida-csv` y la figura con los IC del 95 % en `--salida-figura`. Por defecto usa las rutas publicadas y la semilla 20261205. |
| `scripts/exp_s5_tiempos.py`, `main` | Ejecuta tres réplicas secuenciales por tamaño, reinicia el Medidor en memoria y fija semilla, lote base y demás parámetros. Verifica los conteos y publica las réplicas, las medianas, los ajustes y una figura por pieza. `--salida` y `--figuras` permiten repetir el barrido sin sustituir la evidencia archivada. |

### Evidencia y reanudación

- `resultados/segunda-entrega/controles.json` guarda la semilla y la lista `controles`. En halving incluye esperado, obtenido, observado en el historial, cálculo teórico, consultas únicas, tiempo de pared y traza de candidatos, tamaño del prefijo y bruto por ronda. En recocido incluye la tabla PROVISIONAL y las trazas de ambas búsquedas. La del recocido anota `tau`, `delta`, `probabilidad`, `sorteo` y `aceptada` por propuesta, además de la evaluación de confirmación. Una ejecución individual reemplaza el JSON del directorio elegido.
- `resultados/segunda-entrega/comparacion_s2.json` guarda `diseno`, `ajuste`, `piloto`, `parejas` y `resumen`. Cada pareja distingue precisión confirmada y esperada, consultas, tiempo y brecha frente al óptimo esperado enumerado. El resumen incluye la diferencia recocido menos coordenadas y su intervalo bootstrap emparejado.
- `resultados/segunda-entrega/s3_parcial/` guarda `campana.json` con semilla, presupuestos y dimensiones, `parcial.csv` con filas por semilla, B y modo, y `bitacoras/` para recuperar consultas confirmadas. La publicación de un bloque del CSV exige completar ambos métodos para todos los presupuestos de la repetición. Para reanudar, conserva la carpeta y los parámetros y usa `--reanudar`. `--repeticiones` es el total objetivo e incluye las ya guardadas. El barrido completó 100 parejas por presupuesto con semilla base `20261205`. La carpeta de reanudación queda en el entorno local. [Datos publicados](resultados/segunda-entrega/s3_reparto.csv).
- `s3_reparto.csv` conserva una fila por semilla, presupuesto y política. `s3_resumen.csv` registra por presupuesto las medias de precisión esperada, arrepentimiento simple y consultas de cada política. La comparación usa UCB1 menos uniforme. `resumir` en `scripts/exp_reparto.py` toma 10.000 muestras bootstrap de las parejas completas para el IC del 95 %. En B = 256, el arrepentimiento medio fue 9,655 pp para uniforme y 9,484 pp para UCB1. La diferencia emparejada fue −0,171 pp con IC del 95 % [−0,431 a 0,009] pp. Todos los IC de la diferencia incluyen cero. [Resumen](resultados/segunda-entrega/s3_resumen.csv).
- En S5, `s5_mediciones.csv` guarda la semilla, el tiempo y los conteos observados y teóricos por réplica. `s5_medianas.csv` guarda los extremos, las medianas y los residuos. `s5_ajustes.csv` guarda los coeficientes en segundos y los dos $R^2$ centrados. El reloj incluye crear el Medidor y ejecutar la búsqueda con caché y registros en memoria. Los datos sintéticos se preparan antes y los archivos se escriben después. [Réplicas](resultados/segunda-entrega/s5_mediciones.csv) · [Medianas](resultados/segunda-entrega/s5_medianas.csv) · [Ajustes](resultados/segunda-entrega/s5_ajustes.csv).
- Halving usa el costo bruto en el ajuste y coteja aparte las consultas únicas. Al variar el lote, el costo fijo del catálogo y la dispersión pesan en el resultado ($R^2$ proporcional −0,523 y afín 0,869). Recocido usa el costo exacto con $D$ visitas distintas y muestra curvatura porque incluso las propuestas repetidas requieren trabajo. Uniforme mejora con el intercepto, y UCB1 tiene un costo por turno mayor con el mismo pool fijo. [Lectura en el informe](informe/informe.md#ajustes-de-tiempo-de-las-tres-piezas).

Para la etapa individual, consulta los puntos de edición y las comprobaciones en [Cambios rápidos](docs/CAMBIOS_RAPIDOS.md). Los comandos de ejecución están en el [README](README.md).

### Generador de trazas y entregas por algoritmo

`scripts/generar_logs.py` toma `--semilla` (20261205 por defecto) y `--salida` (`resultados/segunda-entrega` por defecto). Fija con esa semilla el simulador, el orden de las propuestas y las consultas. Cada método parte de su propio Medidor en memoria. Como en un cuaderno de ruta, el JSONL registra decisiones en el orden en que se toman. Se escribe cada archivo completo antes de reemplazar su copia en el destino.

| Log | Cómo leer una fila |
| --- | --- |
| `halving_temperatura.jsonl` | `n_r` es el largo del prefijo. `evaluaciones_brutas` cuenta el prefijo completo para cada candidato. Los IDs de `sobrevivientes` son índices de `Espacio` sobre el catálogo completo con tres temperaturas. |
| `coordenadas.jsonl` | `aciertos_filtro` cuenta el prefijo. `aciertos_lote` incluye a la incumbente y a las opciones confirmadas. Un valor `null` indica que la opción quedó fuera de la comparación sobre el lote completo. |
| `recocido.jsonl` | `delta` y `mejor_hasta_ahora` se miden en el prefijo. `aceptada` indica si el vecino se convierte en el estado actual. La precisión y las consultas de la entrega incluyen la confirmación final. |
| `ucb1.jsonl` y `uniforme.jsonl` | Una fila por asignación de una instancia a una configuración. `muestra` contiene su ID. El arranque de UCB1 tiene `indice_ucb: null` porque se inicializa cada brazo antes de calcular índices. `recompensa` vale 1 para un acierto y 0 para un fallo. |
| `backtracking.jsonl` | `cota_U` es la precisión del prefijo. Un nodo interno se poda cuando `cota_U` es menor o igual que `mejor_actual`. `expandir` con `hoja: true` registra la evaluación terminal. La última fila resume los cortes y los prefijos desde la raíz hasta un óptimo observado en el lote. El campo `cierre` se fija en 0 al exportar el JSON de entrega. |

`entregas/` guarda `grupo`, `semana` y `config`, con `metadatos` que describen el algoritmo, la variante, el oráculo sintético, la semilla, el consumo, la precisión y los parámetros. `ruta_log` es relativa a `--salida`. Cuando se incluye `comparacion`, tiene el mismo esquema para el método base. `scripts/verificar_entrega.py --variantes <salida>` valida estas piezas junto con la evidencia archivada del JSON raíz.
