# Decisiones del Proyecto Oráculo

## Discrepancias del enunciado

| ID | Enunciado o antecedente | Situación del proyecto | Decisión |
| --- | --- | --- | --- |
| D1 | El enunciado indica \|C\| = 3 840 y menciona 144 en el apartado de halving. | Cinco ranuras con ocho opciones dan 8⁵ = 32 768 configuraciones. Tres temperaturas elevan el espacio teórico a 98 304. | Parametrizar el tamaño como kᵐ para m ranuras de k opciones. Multiplicar por el número de temperaturas cuando se incluyan en el espacio. |
| D2 | El enunciado fija n = 150 instancias de búsqueda. | Hay 100 instancias de búsqueda y 87 de validación visible. | Usar las 100 de búsqueda para elegir la configuración. Reservar las 87 para validar una vez, después de congelar la selección. |
| D3 | Las categorías del enunciado son Rol, Estrategia, Formato, Verificación y Recordatorio. | Las ranuras del oráculo son `rol`, `estrategia`, `formato`, `estilo` y `cierre`. | Usar los identificadores del oráculo en el código y en el informe. |
| D4 | El enunciado da O(\|C\|·n) para backtracking y describe el peor caso como exponencial. | Como \|C\| = kᵐ, el costo es lineal en la cantidad de candidatos y exponencial en m para k fijo. | Expresar el peor caso como O(kᵐ·n). Para k > 1, el árbol completo tiene menos de k/(k−1) veces su número de hojas, contando los nodos internos. |
| D5 | El enunciado afirma que 3 840 × 2 × ⌈log₂(3 840)⌉ da 91 444 consultas. | ⌈log₂(3 840)⌉ = 12 y el producto da 92 160. Con n₀ = 2, el lote sin tope alcanza 128 en la ronda r = 6 y supera las 100 instancias disponibles. | Usar nᵣ = min(n₀·2ʳ, n) y Cᵣ₊₁ = ⌈Cᵣ/2⌉ para el número de candidatos por ronda. Documentar la diferencia entre el producto del enunciado y el conteo con tope y redondeo. |
| D6 | El enunciado pide una reducción desde Cobertura Máxima. La guía de la primera entrega pedía una desde 3-SAT. | La primera entrega incluyó la reducción desde 3-SAT y recibió observaciones. | Usar Cobertura Máxima como reducción principal y 3-SAT corregida como complemento. Si el plazo impide rehacer la segunda, aplicar las correcciones puntuales. Confirmación docente PENDIENTE. |
| D7 | El informe anterior llamó «presupuesto de atención» a 32 millones de tokens². | Esa medida corresponde al límite de memoria indicado por lote × largo². | Expresar B en consultas y distinguirlo del parámetro `presupuesto` del oráculo. |
| D8 | El enunciado pide elegir una variante en las primeras semanas. | El calendario fija la variante para esta entrega. | Analizar tres niveles de temperatura solo en teoría y usar UCB1 para el reparto adaptativo en el simulador. |

La tabla se basa en el enunciado, la guía y la retroalimentación de `docs/fuentes/`, el §2 de `PLAN_CODEX.md` y `CALENDARIO_LUNES.md`.

El espacio de configuraciones se cuenta como un menú de varias secciones. Cada elección en una ranura se puede combinar con las opciones de las demás.

## Acuerdos operativos

| Tema | Decisión | Fuente |
| --- | --- | --- |
| Entrega final | Usar el grupo `GP01` y la semana `11` en `entrega.json`. | Calendario del lunes |
| Inicio de la búsqueda real | Partir de la primera entrega (rol 5, estrategia 2, formato 0, estilo 6, cierre 0, temperatura 0.0) y hacer un reinicio aleatorio con semilla registrada. | Calendario del lunes |
| Presupuesto de consultas | Contar una consulta por cada combinación única de configuración, instancia y semilla que requiere generar texto. Reservarla en la bitácora antes de llamar al modelo. | AGENTS.md |

El presupuesto se contabiliza como un tiquete por generación. La bitácora registra el tiquete antes de usarlo.

La validación visible funciona como un examen final. La configuración queda fijada antes de conocer la calificación.
