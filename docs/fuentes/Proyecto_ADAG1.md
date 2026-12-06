**Proyecto Semestral 2026-2**

**Análisis y Diseño de Algoritmos**

# 1. Presentación

Este documento formula un proyecto de optimización algorítmica, que no depende de ninguna tecnología propietaria, y puede formularse, resolverse y evaluarse íntegramente con las herramientas del curso.

Recuerden que no basta con programar algo que funcione. Cada equipo debe demostrar formalmente qué tan eficiente es su solución, tanto para el caso exacto como para cualquier aproximación o heurística que proponga.

# 2. Qué significa "eficiente"

Esto es lo que se exige demostrar — no es opcional ni queda a discreción del equipo:

**Deben demostrar:** la definición precisa del tamaño de entrada n del problema (qué está creciendo cuando el problema se vuelve más grande).

**Deben demostrar:** la función de eficiencia T(n) del algoritmo exacto, obtenida contando operaciones o resolviendo una recurrencia (no una estimación intuitiva: una deducción explícita, paso a paso, con su notación resultante).

**Deben demostrar:** para cualquier algoritmo aproximado o heurístico: su propia función de eficiencia T(n), y — cuando exista una garantía demostrable conocida (por ejemplo, una razón de aproximación) — su demostración o su aplicación correcta citando el resultado del que proviene.

**Deben demostrar:** una validación experimental, esto implica medir el tiempo real de ejecución para valores crecientes de n, graficar los resultados, y contrastar el crecimiento observado contra el crecimiento que predice la función T(n) deducida teóricamente, como lo hemos hecho en clase.

Un informe que solo reporte "......tardó X segundos" sin la formalidad requerida, no cumple el nivel del curso, sin importar qué tan bien funcione el código.

# 3. Estructura general

| **Problema**                                                   | **Técnica central**              | **Tipo de dificultad**                                                                       |
| -------------------------------------------------------------- | -------------------------------- | -------------------------------------------------------------------------------------------- |
| Busqueda del prompt optimo para mejorar la respuesta de un LLM | 3 de las 4 técnicas mencionadas. | NP-difícil (optimizar el tiempo de uso en GPU evitando buscar entre todas las combinaciones) |

# 4. Proyecto Oráculo — Búsqueda Algorítmica y Optimización bajo Presupuesto Limitado para la Configuración de Prompts

4.1 Escenario

Un sistema conversacional debe responder $n$ solicitudes cumpliendo reglas de formato y restricciones estricta de contenido. Para mejorar la tasa de éxito sin reentrenar el modelo, se concatena texto instruccional distribuido en 5 categorías discretas (_Rol_, _Estrategia_, _Formato_, _Verificación_, _Recordatorio_). La combinación de estas instrucciones genera un espacio discreto de configuraciones candidatas $C$.

Debido a que la evaluación de una configuración sobre una solicitud requiere tiempo de cómputo en GPU (ya que esos modelos solo ejercen de manera eficaz su función, generar texto, dentro del entorno limitado de GPU en colab), el problema consiste en encontrar la mejor configuración minimizando el número total de consultas al modelo.

4.2 Formalización

- **Tamaño de la entrada:** $\vert C\vert$, el número total de configuraciones candidatas ($\vert C\vert =3840$), y $n$, el número total de instancias de prueba disponibles para búsqueda ($n=150$).
- **Entrada:** Un conjunto de configuraciones $C=\left\{c_1,c_2,\ldots,c_{\vert C\vert}\right\}$, un conjunto de instancias $I=\left\{i_1,i_2,\ldots,i_n\right\}$ y un presupuesto máximo de consultas al modelo $B$.
- **Salida:** Una asignación de $m_j$ consultas por configuración $c_j$ y la selección de una configuración ganadora $c^{\ast}\in C$.
- **Objetivo:** Maximizar la precisión esperada $\text{Acc}\left(c^{\ast}\right)$ sobre las instancias de prueba, sujeto a no exceder el presupuesto total de consultas:

$$
\sum_{j=1}^{\vert C\vert} m_j\le B
$$

4.3 Algoritmos a Evaluar y sus Funciones de Eficiencia

Cada equipo debe implementar, analizar teóricamente y comparar analíticamente **al menos 3** de los siguientes algoritmos:

- **Algoritmo 1: Backtracking con poda por cota superior (Exacto / Referencia)**
  - _Mecánica:_ Explora el árbol de decisiones de las 5 categorías de instrucción. En cada nodo interno, calcula una cota superior optimista de precisión y corta la rama si no supera la mejor solución encontrada hasta el momento.
  - _Función de eficiencia:_ En el peor caso (cuando no hay independencia entre instrucciones y la poda no logra descartar ramas), explora las $\vert C\vert$ configuraciones evaluándolas en las $n$ instancias:

$$
T\left(\vert C\vert,n\right) =O\left(\vert C\vert \cdot n\right)
$$

Se exige derivar formalmente esta cota y medir el comportamiento empírico de la poda frente a este peor caso exponencial.

- **Algoritmo 2: Divide y Vencerás por rondas (Successive Halving)**
  - _Mecánica:_ Organiza la búsqueda en $R$ rondas. En la primera ronda asigna una muestra pequeña $n_0$ de preguntas a las $\vert C\vert$ configuraciones. Al final de cada ronda descarta la mitad peor evaluada y duplica el número de preguntas para las configuraciones sobrevivientes ($n_r=n_0\cdot 2^r$).
  - _Función de eficiencia y presupuesto:_ Con $R=\log_2{\left(\vert C\vert\right)}$ rondas, el número de candidatos en la ronda $r$ es $\vert C_r\vert =\frac{\vert C\vert}{2^r}$. El costo total exacto $T\left(\vert C\vert,n_0\right)$ deducido paso a paso es:

$$
T\left(\vert C\vert,n_0\right) =\sum_{r=0}^{\log_2{\left(\vert C\vert\right)}-1} \left(\frac{\vert C\vert}{2^r}\right)\cdot \left(n_0\cdot 2^r\right) =\vert C\vert \cdot n_0\cdot \log_2{\left(\vert C\vert\right)}
$$

Para $\vert C\vert =144$ y $n_0=2$, se exige demostrar que el algoritmo consume exactamente $T\left(3840,2\right) =3840\cdot 2\cdot \left\lceil \log_2{\left(3840\right)}\right\rceil =91444$ consultas, logrando una complejidad $O\left(\vert C\vert \log{\vert}C\vert\right)$ independiente de $n$.

- **Algoritmo 3: Búsqueda local por descenso de coordenadas (Coordinate Search)**
  - _Mecánica:_ Partiendo de una configuración inicial, fija 4 categorías y evalúa exhaustivamente las opciones de la quinta. Selecciona la mejor opción y pasa de forma secuencial a la siguiente categoría hasta alcanzar convergencia o un límite de iteraciones.
  - _Función de eficiencia:_ Si cada categoría tiene a lo sumo $k_{\max}=4$ opciones y se utiliza una muestra de $n_0$ preguntas por evaluación, una pasada completa realiza $\sum_{i=1}^5 k_i$ evaluaciones. Para $I$ iteraciones:

$$
T\left(n_0\right) =O\left(I\cdot k_{\max}\cdot n_0\right)
$$

Esta heurística reduce drásticamente el uso de consultas, pero se exige analizar analíticamente el riesgo de quedar atrapado en óptimos locales cuando las instrucciones no son independientes.

- **Algoritmo 4: Análisis Comparativo del Reparto de Presupuesto**

Se exige comparar cuantitativamente al menos dos formas de distribuir el presupuesto total de consultas $B$:

- **Reparto Uniforme:** Asigna exactamente el mismo número de preguntas $m$ a cada una de las $\vert C\vert$ configuraciones ($B=\vert C\vert \cdot m$).
  - _Función de eficiencia:_ $T\left(\vert C\vert,m\right) =O\left(\vert C\vert \cdot m\right)$.
  - _Limitación analítica:_ Si $m$ es pequeño, la varianza es alta debido a la evaluación todo-o-nada (muchas configuraciones buenas parecen tener 0.0% por puro ruido).
- **Reparto Inteligente / Adaptativo:** Invierte más consultas en las configuraciones que van mostrando mayor potencial y menos en las claramente deficientes. Reduce la redundancia de información marginal al no gastar consultas adicionales en configuraciones cuya precisión ya es incierta o irrelevante.
  - _Requisito formal:_ Se debe demostrar con datos y gráficas empíricas cuál de los dos esquemas aprovecha mejor un mismo presupuesto $B$

4.4 Reducción Formal

Se pide demostrar la dificultad computacional del problema mediante una reducción en tiempo polinomial desde **Cobertura Máxima (Maximum Coverage)**:

- **Definición de Cobertura Máxima:** Dado un universo de elementos $U$, una colección de subconjuntos $S$ y un entero $k$, seleccionar $k$ subconjuntos que maximicen el número de elementos cubiertos en su unión.
- **Reducción:** Mapeemos las reglas de formato de las $n$ instancias como el universo de elementos a cubrir. Cada elección de instrucción dentro de las categorías del prompt actúa como un subconjunto de reglas que logra satisfacer. La selección óptima de decisiones instruccionales que maximice la precisión conjunta (instancias con 100% de reglas cumplidas) bajo un presupuesto restringido $B$ es isomórfica a Cobertura Máxima. Dado que Cobertura Máxima es NP-difícil, la optimización de configuraciones de prompt bajo presupuesto de consultas es **NP-difícil**.

4.5 Variantes

- **Espacio extendido con temperatura:** Incorporar la temperatura de generación como una decisión adicional con 3 niveles, expandiendo el espacio de búsqueda a $\vert C\vert =432$ y recalculando la deducción de $T\left(\vert C\vert\right)$.
- **Asignación adaptativa por Bandidos Multi-Brazo (UCB1):** Formular la asignación de presupuesto como un problema de _Multi-Armed Bandit_, distribuyendo las consultas dinámicamente según intervalos de confianza superior (_Upper Confidence Bound_).
- **Metaheurística de Recocido Simulado o Algoritmo Genético:** Formular operadores de mutación y cruce sobre la tupla de 5 instrucciones, evaluando experimentalmente la convergencia frente a las cotas de la búsqueda local y del divide y vencerás.

5\. Entregables

- Informe técnico, con una sección de análisis de complejidad: definición de n, deducción de T(n) para el algoritmo exacto, prueba de NP-dureza por reducción, algoritmo aproximado con su cota (demostrada o correctamente citada y aplicada), y validación experimental que compare el crecimiento medido contra el crecimiento teórico (Más adelante se darán los detalles de este informe)
- Implementación: código reproducible con generación de instancias sintéticas de tamaño creciente (al menos 5 tamaños distintos de n, en un rango suficiente para observar el crecimiento asintótico), medición de tiempos, y gráfica de tiempo contra n.
- Sustentación grupal de 15 a 20 minutos, donde el equipo debe poder explicar y defender, sin ayuda de notas, la reducción de NP-dureza de su problema y la deducción de la función de eficiencia de su algoritmo exacto.
- Sustentación individual donde cada estudiante debe desarrollar lo que se le indique.

# 6. Cronograma (11 semanas)

| **Semanas** | **Hito**                                                                                                                                             |
| ----------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1 - 2       | Formación de equipos y elección de la variante; entrega escrita de la formalización del problema (n, entrada, salida, objetivo) — sin código todavía |
| 3 - 4       | Prueba formal de NP-dureza por reducción (entrega parcial, revisada por el docente antes de continuar)                                               |
| 5 - 6       | Algoritmo exacto (fuerza bruta o programación dinámica) + deducción formal de su T(n)                                                                |
| 7 - 8       | Algoritmo aproximado o heurístico + su propia función de eficiencia + cota de aproximación cuando exista                                             |
| 9 - 10      | Experimentación: generación de instancias, medición de tiempos, comparación contra la función teórica                                                |
| 11          | Entrega final y sustentaciones                                                                                                                       |

# 7. Criterios de evaluación

| **Componente**                                                                        | **Peso** |
| ------------------------------------------------------------------------------------- | -------- |
| Formalización del problema (n, entrada, salida, objetivo)                             | 10%      |
| Prueba de NP-dureza por reducción, correcta y completa                                | 10%      |
| Deducción formal de función de eficiencia del algoritmo exacto                        | 10%      |
| Algoritmo aproximado/heurístico: diseño, función de eficiencia y cota de aproximación | 15%      |
| Validación experimental (medición y comparación contra la teoría)                     | 10%      |
| Sustentación                                                                          | 45%      |

# 8. Notas finales

El proyecto no requiere datos reales de ningún proyecto externo: todas las instancias son sintéticas, generadas por los propios estudiantes según los parámetros descritos en cada sección. El criterio de éxito de este proyecto no es "que el código corra", sino que cada equipo pueda, al final del semestre, sostener con rigor por qué su solución es eficiente — y qué tan eficiente es, exactamente, en el lenguaje formal del curso.