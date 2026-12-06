# Segunda entrega — ADAG 2026-B

**Guía de requisitos | Grupos 1, 2 y 3**

> Transcripción a Markdown del PDF `Guia_Segunda_Entrega_ADAG_2026B_Resumen.pdf` enviado por el monitor. Si alguna fórmula o cifra difiere del PDF original, prevalece el PDF.

**Objetivo.** Implementar las variantes sobre el código de la primera entrega, con T(n), el argumento que corresponda y evidencia reproducible. La formalización y la reducción ya entregadas se conservan. El desarrollo, las cotas y los casos de control están en `Segunda_Entrega_2026B.pdf`.

## 1. Entregables obligatorios para todos

**Informe (un solo documento):** una sección por cada pieza que le toca al equipo. En cada una, tamaño de la entrada, deducción de T(n), la garantía citada o el contraejemplo, y la medición.

**Repositorio:** el mismo de la primera entrega. La solución base sigue ejecutándose. Dependencias, README con el comando de cada caso de control, y el manual técnico actualizado solo en los formatos y módulos nuevos.

**Evidencia:** resultado, tiempo y traza de cada caso de control, con semilla fija. El tiempo de cada pieza nueva se mide en al menos cinco tamaños y se contrasta con T(n).

## 2. Requisitos específicos por grupo

### G1 · Oráculo

Hay 32 768 configuraciones con temperatura 0.0, cinco ranuras de ocho opciones. La búsqueda usa las 100 instancias de búsqueda. Las 87 de validación no se usan para buscar.

Tres algoritmos que faltan: eliminación sucesiva, búsqueda local por coordenadas y reparto uniforme. Tres variantes: temperatura, metaheurística (recocido simulado o algoritmo genético) y UCB1. El equipo elige qué variante aplica a cada algoritmo. Cada uno recibe exactamente una, las tres variantes quedan cubiertas, y el emparejamiento se declara en el informe.

La eliminación sucesiva sobre las 32 768 reproduce 280 376 consultas, con n0 = 1 y n = 100: desde la ronda en que 2^r > 100 el consumo se topa en 100 instancias. La temperatura, en el algoritmo que la reciba, usa 0.0, 0.3 y 0.7, y el espacio pasa a 98 304. Si cae sobre la eliminación sucesiva, el total es 841 428 consultas. La metaheurística se compara contra el algoritmo que la recibe; si es la búsqueda local, incluye el contraejemplo que parte de (A1, B1) y se queda en 1. UCB1 se compara con el reparto uniforme, para varios B y al menos 100 repeticiones.

El backtracking de la primera entrega queda como referencia exacta.

### G1 · 3 integrantes

Además, una de las tres variantes, la que el equipo elija, sobre ese backtracking. Si eligen la temperatura, miden los nodos visitados con 32 768 y con 98 304 configuraciones. Esta corrida no reemplaza el consumo de la eliminación sucesiva.

### G2 · Red

Las tres variantes, igual para dos o tres integrantes.

1. Costos de participación distintos. Entregar el mejor entre el voraz por utilidad/costo y el mejor nodo individual, con la garantía (1/2)(1 − 1/e) de Khuller, Moss y Naor (1999).
2. T rondas con fallas de probabilidad q. Comparar gasto uniforme (⌊B/T⌋) y gasto concentrado al inicio (proporcional a T − t + 1); lo no gastado pasa a la ronda siguiente. Deducir O(T(N k τ + N + B log N)).
3. Nodos unidos por un grafo. En el caso aditivo, demostrar que el voraz de la Parte 1 sigue siendo óptimo. En el de competencia, reproducir el control: dos nodos, γ = 1, B = 2, uA = (0, 6, 7), uB = (0, 5, 9). El voraz da (2, 0) con utilidad 7; el óptimo es (0, 2) con utilidad 9. La heurística propuesta debe llegar a 9.

### G3 · Ruta

Las tres variantes sobre la cadena y la auditoría ya entregadas.

1. Auditoría ponderada por costo: cubrir todos los riesgos con el menor costo. Citar la cota H(d) y guardar la traza de cada elección.
2. Un solo presupuesto B para auditar y acelerar. La cobertura de costo mínimo deja el resto para la mochila. Con la última fila de la programación dinámica, reportar cuánta reducción de tiempo se pierde si la cobertura la hace el voraz.
3. Paralelo sin cruce: aristas A → B, A → C, B → C y C → D. La duración es la ruta más larga, en O(n + m). Caso de control, B = 4: la heurística devuelve {B} con duración 35; el óptimo es {C} con duración 28. Sobre una cadena, el resultado debe coincidir con la mochila de la primera entrega.

Desempate de la heurística, también en la variante 4: mayor razón di/ci; si empatan, mayor di y luego menor índice. Si hay varias rutas críticas, se toma la lexicográficamente menor.

### G3 · 3 integrantes

Si la auditoría ponderada ya cumple el punto anterior, se reutiliza. Además, el grafo en el que las ramas se cruzan: A → B, A → C, B → D, C → E, B → E, C → D, E → F, D → F.

Caso de control, B = 7: la heurística devuelve {B, F} con duración 22 y ruta final A → C → E → F; el óptimo es {A, E, F}, costo 7, duración 15 y ruta A → B → E → F. La mochila resuelta solo sobre A → C → E → F puede dar duración 14 cuando el flujo completo mide 20.

## 3. Condiciones de aceptación

**Reproducibilidad:** los resultados salen del código entregado, sin editar la lógica. El README indica el comando de cada caso de control.

**Controles:** el total, el subconjunto y la duración deben ser los de esta guía. Cambiar el desempate para forzar el número no cuenta.

**Consistencia:** informe, repositorio, manual y evidencias son de la misma versión, y la solución base de la primera entrega sigue corriendo.

**Nota de esta entrega:** implementación y controles, 40 %; deducción de T(n), 25 %; garantía o contraejemplo, 20 %; medición contra la teoría, 15 %. El 40 % se reparte en partes iguales entre las piezas del equipo. La sustentación del curso sigue la del enunciado general.

*Universidad de Caldas | Análisis y Diseño de Algoritmos | 2026-B*
