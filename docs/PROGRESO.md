# Progreso del Proyecto Oráculo

## 2026-12-05 — F4. Análisis teórico ejecutable

- Commits `3d66113` (fórmulas), `a7e7f39` (pruebas de identidad) y `docs(f4): derivaciones` (este registro y el cierre con `fase-4` en `proyecto-final`).
- Las [derivaciones](../informe/derivaciones/) explican el tamaño de la entrada, el evaluador, los costos de búsqueda, el contraejemplo de F2, Hoeffding, la asignación y las garantías con sus supuestos. Se incluye una prueba propia del greedy por ranura para cobertura.
- [Evidencia reproducida en CPU](../resultados/f4-teoria/calculos.json). D5 se corrige a 92.160 para el producto del enunciado. Para 3.840 candidatos, el algoritmo con tope de 100 y prefijo inicial de 2 da 52.080 evaluaciones brutas y 29.040 consultas nuevas. Con esos mismos parámetros, el pool de 256 da 3.472 brutas y 1.936 nuevas. Tres temperaturas amplían el catálogo teórico a 98.304 configuraciones. Hoeffding da un radio de 0,135810 con 100 instancias y δ = 0,05 para una configuración fijada previamente.
- En CPU, `pytest -q tests/test_teoria.py` aprobó 31 pruebas en 18,54 s y `pytest -q` aprobó 76 en 30,47 s. Se cotejaron las fórmulas con las reservas del Medidor y con las solicitudes brutas en las trazas de búsqueda de prueba.
- Seguimiento del 2026-12-05. Se cotejaron las cinco referencias y se documentó el alcance de cada garantía en [las derivaciones](../informe/derivaciones/04-garantias.md). Para la parte II de Fisher, Nemhauser y Wolsey se consultó el resumen editorial y se conserva la prueba propia del caso de partición. `pytest -q` volvió a aprobar 76 pruebas en 29,67 s.
- PENDIENTE. Revisión personal de las referencias para la sustentación, según el plan de F4, y comparación empírica en F6. F4 no requiere celdas en Colab ni guardar archivos en Drive.

## 2026-12-04 — F3. Algoritmos

- Commits `1415f67` (coordenadas), `73e2ded` (notebook), `683889c` (halving), `eec7598` (backtracking), `0678e4f` (reparto) y `3d01d08` (reutilización de la calibración). El commit de este registro lleva la etiqueta `fase-3` en `proyecto-final`.
- Coordenadas ajusta un control a la vez. Cada ranura filtra con un prefijo fijo de 50 instancias y contrasta los dos finalistas con la incumbente en el lote completo. El empate conserva a la incumbente si alcanza la máxima precisión. Las decisiones guardan aciertos, familias de fallo y motivos de descarte. Por pasada, la cota del filtrado con la incumbente en caché es `Σ(kᵢ−1)n₀`. Sin caché es `Σkᵢn₀`. La confirmación añade hasta dos extensiones del prefijo por ranura.
- Halving funciona como una eliminatoria. Cada ronda duplica la muestra hasta el tope del lote y conserva la mitad superior, redondeada hacia arriba. Cierra cuando quedan como máximo dos contendientes en la ronda o se alcanza el tope de muestra. El costo bruto cobra el prefijo completo por candidato y el incremental cobra su extensión. En ambos modos el Medidor reutiliza los pares registrados y limita las consultas únicas.
- Backtracking recorre prefijos como un índice que permite saltar ramas. El simulador compara los daños de un prefijo y de sus extensiones con el mismo umbral aleatorio por instancia, familia y semilla. Así, el daño añadido conserva los fallos y la precisión del prefijo acota a sus extensiones. La prueba con `gamma = 0` obtuvo la configuración de `optimo_exacto()` y la misma precisión observada que la enumeración sin poda. La exactitud con el oráculo real queda condicionada a HMD. Para corridas sintéticas nuevas se debe usar una bitácora nueva, dado el cambio de muestreo respecto a F2.
- El reparto uniforme divide la muestra en partes iguales. UCB1 da el siguiente turno a la configuración según sus aciertos y la incertidumbre de su media. Ambos tienen el mismo tope y pueden medir el arrepentimiento como la diferencia entre la precisión esperada del óptimo conocido y la de la configuración elegida. El calendario prioriza estos dos métodos.
- En CPU y sin red, `pytest -q tests/test_coordenadas.py tests/test_halving.py tests/test_backtracking.py tests/test_reparto.py tests/test_sintetico.py` aprobó 23 pruebas y `pytest -q` aprobó 45 en 11,93 segundos. Las seis celdas del notebook compilaron. Un sustituto del oráculo verificó que la calibración se reutiliza y que una nueva ejecución conserva la bitácora y la selección congelada.
- Corrida real `f3-coordenadas`. La calibración midió 3,083 segundos por consulta. Coordenadas usó 3.700 de 3.736 consultas y paró cuando el saldo no alcanzó para otra evaluación. La mejor configuración encontrada fue rol 5, estrategia 0, formato 0, estilo 1, cierre 3 y temperatura 0,0, con 17 aciertos de 100 en búsqueda.
- La celda 7 de `notebooks/ejecutados/Busqueda_Final.ipynb` registra la validación visible de la selección congelada. Obtuvo 14 aciertos de 87 (16,1 %) en una única ejecución completa registrada por el Medidor. Se cotejaron la configuración, las consultas, las trazas y los resultados de ambas particiones en `resultados/f3-coordenadas/`. La comparación experimental de algoritmos corresponde a F6.

## 2026-12-04 — F2. Oráculo sintético

- Commits `9170b5f` (simulador), `5352da5` (pruebas) y `docs(f2): registrar el cierre de la fase` (este registro). Etiqueta de cierre `fase-2` en `proyecto-final`.
- `OraculoSintetico` funciona como un túnel de viento. Cada instancia exige que se cumplan todas sus familias. La evaluación usa un hash de la configuración, el ID, la semilla del simulador y la semilla de consulta para fijar cada muestreo. `Medidor` puede registrar los lotes y reutilizar las consultas confirmadas. El perfil real reproduce las dimensiones de búsqueda con datos generados y mantiene una lista de validación sintética con IDs distintos.
- Si una familia acumula daño `d`, su probabilidad de cumplimiento es `exp(-d)`. Al multiplicar los factores de las familias se obtiene `exp(-suma de daños)` para la instancia. `precision_exacta` promedia esos valores en el lote de búsqueda. `optimo_exacto` examina todas las configuraciones en bloques vectorizados y devuelve una configuración óptima y su precisión esperada.
- Con `gamma = 0`, cada ranura conserva el mismo orden de preferencia en todas las familias. Elegir su opción de menor daño maximiza la probabilidad de cada instancia para cualquier combinación de las demás ranuras. Un barrido de coordenadas alcanza así el óptimo global de la precisión esperada.
- Con `gamma > 0`, cada par de ranuras donde solo una elige su opción preferida añade `gamma` al daño por familia. En la prueba con `m = 2`, `k = 2`, `n = 12`, `gamma = 1` y `semilla = 21`, cambiar una opción desde `(0, 0)` reduce el daño base en menos de `gamma` y activa esa penalización. Cambiar ambas a `(1, 1)` elimina la penalización y minimiza el daño base. La enumeración confirma el óptimo local estricto y el óptimo global.
- Evidencia en CPU y sin red. `pytest -q tests/test_sintetico.py` aprobó 9 pruebas y `pytest -q` aprobó 31. F2 no requiere ejecutar celdas en Colab. Calibración y resultados con el oráculo real quedan PENDIENTE para la fase del notebook de búsqueda.

## 2026-12-04 — F1. Espacio, Medidor y bitácora

- Commits `6fe14f7` (espacio), `b142fef` (medidor), `682158b` (pruebas) y `docs(f1): registrar el cierre de la fase` (este registro). Etiqueta de cierre `fase-1` en `proyecto-final`.
- `Espacio` asigna un índice a cada configuración como un odómetro con una base por campo. Los subespacios conservan los índices de opción del catálogo y el muestreo usa el generador recibido.
- `Medidor` registra cada consulta como un tiquete. Reserva el par configuración, instancia y semilla en `bitacora.jsonl` antes de evaluar, incluso si el oráculo puede responder desde su caché. Reutiliza los pares confirmados y reintenta las reservas pendientes con el mismo cargo.
- Cada campaña usa su propia carpeta. La bitácora guarda los identificadores, aciertos, familias de fallo y segundos de cada lote ejecutado. `trazas.jsonl` guarda los fallos completos. Un corte de escritura se conserva marcado en el archivo y el medidor lo omite al reconstruir el estado.
- Evidencia en CPU y sin red. `pytest -q tests/test_espacio.py` aprobó 10 pruebas, `pytest -q tests/test_medidor.py` aprobó 6 y `pytest -q` aprobó 22. Se comprobó la reanudación tras una excepción y después de una escritura interrumpida, además del tope compartido entre dos medidores.
- F1 se verifica en CPU y no requiere celdas de Colab. Calibración y mediciones con el oráculo real: PENDIENTE para la fase que integre el notebook de búsqueda.

## 2026-12-04 — F0. Andamiaje y línea base

- Rama `proyecto-final`. La etiqueta `entrega-1` apunta a `eb063d1`.
- Commits `176deed` (andamiaje), `f7b5bc6` (integridad), `7742f2c` (decisiones y progreso iniciales), `3314ac8` (árbol completo) y `docs(f0): completar decisiones y cerrar la fase` (este registro).
- Se confirmó la presencia local de las tres fuentes solicitadas en `docs/fuentes/`. Los hashes del curso se derivaron de los blobs de `entrega-1` y se comprobaron con los saltos LF canónicos de Git.
- Se cotejó el árbol de carpetas con el §5 del plan. Los archivos de las fases siguientes se crearán cuando corresponda implementarlos.
- `docs/DECISIONES.md` registra las discrepancias D1–D8 del §2 del plan y las decisiones vigentes del calendario.
- `pytest -q tests/test_integridad.py` y `pytest -q` aprobaron seis pruebas cada uno, en CPU y sin red.
- Etiqueta de cierre `fase-0`. D6 quedó resuelta para la fase del informe. Cobertura Máxima será la demostración principal y se reutilizará la prueba de 3-SAT con correcciones puntuales.
- F0 se verifica en CPU. Las celdas de Colab corresponden a fases posteriores.
