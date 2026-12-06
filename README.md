# Proyecto Oráculo · GP01

- **Curso:** Análisis y Diseño de Algoritmos, Universidad de Caldas (2026-B)
- **Subproyecto:** ADAG1 · **Integrante:** Julián Gómez Ortiz
- **Entrega:** semana 11 · **Rama:** `proyecto-final` · [Repositorio](https://github.com/JulianGomezOrtiz/ADA-2026-2-GP01/tree/proyecto-final)

El proyecto ajusta cinco ranuras del prompt de Qwen3-1.7B para maximizar la proporción de respuestas que cumplen todas las restricciones. El Medidor lleva un registro de tiquetes y aplica el tope de consultas. Cada consulta corresponde a una generación para un triple único de configuración, instancia y semilla.

La mejor configuración encontrada tiene rol 5, estrategia 0, formato 0, estilo 1, cierre 3 y temperatura 0,0. Obtuvo 17/100 aciertos en búsqueda y, una vez congelada, 14/87 en validación visible. El resultado corresponde a una exploración bajo presupuesto. [Entrega](entrega.json) · [Selección](resultados/f5-final/seleccion.json) · [Validación](resultados/f5-final/validacion.json)

## Entorno y uso

Desde la raíz del repositorio, con Python y Git, instala las dependencias de desarrollo y ejecuta las comprobaciones en CPU.

```sh
python -m pip install -r requirements-dev.txt
pytest -q
python scripts/verificar_entrega.py
```

- **Búsqueda final.** Ejecuta las celdas de código 1 a 6 en Colab y autoriza montar Drive. Con las horas secundarias en cero reconstruye la evidencia y ejecuta el reparto sintético en CPU. Guarda el ZIP en `Mi unidad/Proyecto_Oraculo_G01/resultados/f5-final/evidencias.zip`. [Búsqueda Final en Colab](https://colab.research.google.com/github/JulianGomezOrtiz/ADA-2026-2-GP01/blob/proyecto-final/notebooks/Busqueda_Final.ipynb)
- **Evaluación final.** Ejecuta las celdas de código 1 a 3 en Colab sin editar parámetros. En CPU recupera la validación visible archivada. Para la evaluación privada, el docente activa T4 y sube `datos_privados.json` a `/content/` antes de ejecutar. Los resultados quedan en `/content/resultados/evaluacion-f5/`. [Evaluación Final en Colab](https://colab.research.google.com/github/JulianGomezOrtiz/ADA-2026-2-GP01/blob/proyecto-final/notebooks/Evaluacion_Final.ipynb)

## Arquitectura y límites

`src/oraculo_ada/` reúne el espacio, el Medidor, el simulador, los algoritmos y las fórmulas de costo. `scripts/` conecta los notebooks con el oráculo del curso, reconstruye los reportes y verifica la entrega. `resultados/` conserva las campañas. [Manual técnico](MANUAL_TECNICO.md) · [Informe](informe/informe.md)

| Medición | Estado |
| --- | --- |
| Reinicio aleatorio de coordenadas | PENDIENTE (run `f3-coordenadas`) |
| Halving real, backtracking real y pico de VRAM de generación | PENDIENTE (run `f5-final`) |
| Barrido opcional de tamaños de muestra en GPU | PENDIENTE (run `f6-real-n`) |
| Evaluación privada a cargo del docente | PENDIENTE (run `evaluacion-f5`) |

La variante de temperatura amplía el catálogo en los cálculos teóricos. UCB1 se ejecutó en el simulador. [Cálculos](resultados/f4-teoria/calculos.json) · [Experimento de reparto](resultados/f6-complejidad/e5_resumen.csv)
