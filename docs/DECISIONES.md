# Decisiones del Proyecto Oráculo

| Tema | Decisión | Fuente |
| --- | --- | --- |
| Variante (D8) | Analizar la temperatura en teoría con un espacio de 98 304 configuraciones y usar UCB1 para el reparto adaptativo en el simulador. | Calendario del lunes |
| Reducción (D6) | Usar Cobertura Máxima como reducción principal y complementar con la reducción corregida de 3-SAT. Si el tiempo impide rehacer esta última, aplicar las correcciones puntuales a la primera entrega. | Calendario del lunes |
| Entrega final | Usar el grupo `GP01` y la semana `11` en `entrega.json`. | Calendario del lunes |
| Inicio de la búsqueda real | Partir de la primera entrega (rol 5, estrategia 2, formato 0, estilo 6, cierre 0, temperatura 0.0) y hacer un reinicio aleatorio con semilla registrada. | Calendario del lunes |
| Presupuesto de consultas | Contar una consulta por cada combinación única de configuración, instancia y semilla que requiere generar texto. Reservarla en la bitácora antes de llamar al modelo. | AGENTS.md |
| Validación visible | Ejecutar la validación una sola vez con la configuración congelada. | AGENTS.md y calendario del lunes |

El presupuesto se contabiliza como un tiquete por generación. La bitácora registra el tiquete antes de usarlo.

La validación visible funciona como un examen final. La configuración queda fijada antes de conocer la calificación.

**PENDIENTE** incorporar la tabla de decisiones del §2 de `PLAN_CODEX.md`, referenciada por F0.
