# Progreso del Proyecto Oráculo

## 2026-12-04 — F0. Andamiaje y línea base

- Rama `proyecto-final`. La etiqueta `entrega-1` apunta a `eb063d1`.
- Commits `176deed` (andamiaje), `f7b5bc6` (integridad) y `docs(f0): decisiones y progreso` (este registro).
- Se confirmó la presencia local de las tres fuentes solicitadas en `docs/fuentes/`. Los hashes del curso se derivaron de los blobs de `entrega-1` y se comprobaron con los saltos LF canónicos de Git.
- `pytest -q tests/test_integridad.py` y `pytest -q` aprobaron seis pruebas cada uno, en CPU y sin red.
- **PENDIENTE** cotejar el árbol con el §5 y completar la tabla del §2 de `PLAN_CODEX.md`, ambos referenciados por F0. La etiqueta `fase-0` queda pendiente hasta completar esos puntos.
- F0 se verifica en CPU. Las celdas de Colab corresponden a fases posteriores.
