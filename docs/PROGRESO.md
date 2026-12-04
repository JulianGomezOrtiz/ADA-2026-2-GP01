# Progreso del Proyecto Oráculo

## 2026-12-04 — F0. Andamiaje y línea base

- Rama `proyecto-final`. La etiqueta `entrega-1` apunta a `eb063d1`.
- Commits `176deed` (andamiaje), `f7b5bc6` (integridad), `7742f2c` (decisiones y progreso iniciales), `3314ac8` (árbol completo) y `docs(f0): completar decisiones y cerrar la fase` (este registro).
- Se confirmó la presencia local de las tres fuentes solicitadas en `docs/fuentes/`. Los hashes del curso se derivaron de los blobs de `entrega-1` y se comprobaron con los saltos LF canónicos de Git.
- Se cotejó el árbol de carpetas con el §5 del plan. Los archivos de las fases siguientes se crearán cuando corresponda implementarlos.
- `docs/DECISIONES.md` registra las discrepancias D1–D8 del §2 del plan y las decisiones vigentes del calendario.
- `pytest -q tests/test_integridad.py` y `pytest -q` aprobaron seis pruebas cada uno, en CPU y sin red.
- Etiqueta de cierre `fase-0`. D6 quedó resuelta para la fase del informe. Cobertura Máxima será la demostración principal y se reutilizará la prueba de 3-SAT con correcciones puntuales.
- F0 se verifica en CPU. Las celdas de Colab corresponden a fases posteriores.
