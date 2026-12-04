# Progreso del Proyecto Oráculo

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
