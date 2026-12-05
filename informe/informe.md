# Optimización de prompts bajo presupuesto de consultas

Universidad de Caldas · Análisis y Diseño de Algoritmos · GP01

## 1. Introducción y alcance

Buscamos una configuración de instrucciones para Qwen3-1.7B que aumente la proporción de respuestas que cumplen todas las reglas de su solicitud. Consultar al modelo es como reservar un turno de laboratorio: cada generación nueva consume parte del presupuesto, aunque se agrupe con otras en un lote. Medimos el costo en consultas únicas y distinguimos ese conteo del tiempo de pared y de la memoria de GPU. [Campaña real](../resultados/f3-coordenadas/campana.json).

La búsqueda por coordenadas encontró una configuración con **17 aciertos de 100** en búsqueda. Una vez congelada, obtuvo **14 aciertos de 87** en la validación visible. La primera cifra describe la mejor configuración encontrada en la corrida. Probar un óptimo exige enumerar todo el espacio pertinente o certificar las ramas descartadas con cotas válidas. La prueba de complejidad usa un evaluador exacto de un problema generalizado. El simulador permite aislar causas como la interacción entre ranuras, y la campaña en GPU mide el comportamiento del modelo fijo. [Selección](../resultados/f5-final/seleccion.json) · [Resultado de búsqueda](../resultados/f3-coordenadas/coordenadas/resultado.json) · [Validación](../resultados/f5-final/validacion.json).

## 2. Formalización

Sea $m$ el número de ranuras y $k_i$ el número de opciones enumeradas en la ranura $i$. Si todas tienen igual tamaño, usamos $k_i=k$. La entrada contiene esos catálogos, un lote de búsqueda $I=(x_1,\ldots,x_n)$ con solicitudes y verificadores, un evaluador, una semilla $s$ y el tope de consultas $B$. Las configuraciones se forman como un menú con una elección por sección. El principio multiplicativo da $|C|=\prod_{i=1}^m k_i=k^m$ en el caso homogéneo. La corrida fijó la temperatura en 0,0. El catálogo de cinco ranuras con ocho opciones da 32.768 combinaciones. Las 100 instancias de búsqueda son distintas de las 87 de validación visible. [Catálogo y lote](../resultados/f4-teoria/calculos.json) · [Campaña](../resultados/f3-coordenadas/campana.json) · [Validación](../resultados/f5-final/validacion.json).

Sea $b_s(c,x)\in\{0,1\}$ el resultado de comprobar todas las reglas tras generar texto. En un lote y semilla fijos se maximiza $\widehat a_s(c)=\sum_{x\in I}b_s(c,x)/n$. En la población de solicitudes interesa $a(c)=\mathbb E[b_s(c,X)]$, con la expectativa sobre solicitudes y, si el protocolo varía la semilla, también sobre ella. La salida bajo presupuesto es una configuración $\hat c$ y los conteos $m_c$ de consultas nuevas por configuración, con $\sum_{c\in C}m_c\le B$. El objetivo de una política de selección es maximizar $\mathbb E[a(\hat c)]$ sobre sus posibles historiales. La bitácora es un talonario: el Medidor reserva cada triple nuevo $(c,x,s)$ antes de la llamada y reutiliza lo registrado cuando coincide la clave.

Si $L_{ij}$ mide el largo codificado de una opción y $D_\ell$ el de una instancia con sus reglas, el catálogo y el lote se representan con $\Theta(\sum_{i,j}(1+L_{ij})+\sum_{\ell=1}^n(1+D_\ell)+\log(B+1))$ unidades de codificación. Se agregan las descripciones de la semilla y del evaluador cuando son variables. Con longitudes acotadas y evaluador fijo, el tamaño se reduce a $O(mk+n+\log(B+1))$. Si se enumeran explícitamente las tuplas, hay que agregar el tamaño de esa lista. El tamaño compacto del catálogo explica por qué evaluarlo exhaustivamente puede costar un número exponencial de consultas en $m$.

Evaluar un lote $J$ desde cero cuesta $|J|$ consultas con semilla fija y una instancia distinta en cada posición. El costo secuencial es $h+\sum_{x\in J}(A(c,x)+G(c,x)+V(c,x)+a_0)$, donde $h$ prepara el lote, $A$ arma y tokeniza el prompt, $G$ genera, $V$ verifica y registra, y $a_0$ agrega el acierto. Si cada sumando es a lo sumo $g$, el tiempo es $O(h+|J|g)$. En GPU, la longitud y el agrupamiento cambian el tiempo por consulta. El parámetro `presupuesto` del oráculo limita memoria según lote × largo². [Derivación del costo](derivaciones/01-entrada-y-backtracking.md) · [Calibración](../resultados/f5-final/calibracion.json).

## 3. NP-dureza del modelo exacto generalizado

### Problema de decisión y verificador

Dado un catálogo explícito, un lote de $n$ instancias y un umbral entero $u$, preguntamos si existe una configuración que satisface al menos $u$ instancias. El evaluador exacto se entrega como una tabla explícita de bits $A[i,j,\ell]$ que indica si la opción $j$ de la ranura $i$ satisface por sí sola la instancia $\ell$. Para esta familia, una instancia se satisface si al menos una de las opciones elegidas tiene bit uno. La tabla es como un mapa de cobertura por capas: basta que una capa elegida cubra un punto para que ese punto cuente.

Sea $L$ el tamaño en bits de la entrada explícita. El certificado contiene un índice por ranura, de longitud total $O(\sum_i\lceil\log_2(k_i+1)\rceil)\subseteq O(L)$. Se validan los rangos y se hace una disyunción de $m$ bits por instancia. Luego se suman los resultados y se comparan con $u$. Con acceso indexado se leen $nm$ bits. Incluso si se recorre la tabla completa por cada acceso, el tiempo de lectura y direccionamiento está acotado conservadoramente por $O(L^3)$ en un modelo de bits, pues $nm\le L$ para catálogos no vacíos y los índices tienen longitud a lo sumo $L$. El contador requiere $O(\log(n+1))$ bits. Por tanto, la decisión pertenece a NP con este contrato.

### Reducción principal desde Cobertura Máxima

La versión de decisión recibe un universo enumerado $U$, una familia enumerada $S=(S_1,\ldots,S_p)$, un máximo $q$ de conjuntos y un umbral $u$. Pregunta si la unión de hasta $q$ conjuntos cubre al menos $u$ elementos. Con $u=|U|$ se obtiene Cobertura de Conjuntos con límite $q$, por lo cual esta familia es NP-difícil. [Feige, 1998, sección 5](https://doi.org/10.1145/285055.285059).

**Construcción.** Se reemplaza $q$ por $q'=\min(q,p)$ para que su codificación binaria nunca obligue a crear un número exponencial de ranuras. Para $q'=0$ la respuesta se decide comparando $u$ con el tamaño de la unión vacía y se emite la instancia constante afirmativa o negativa correspondiente. Para $q'>0$, se crean $q'$ ranuras idénticas con una opción por conjunto más una opción vacía. Cada elemento de $U$ pasa a ser una instancia. La tabla escribe uno cuando el elemento pertenece al conjunto asociado y cero en la opción vacía. Se conserva $u$.

**Polinomialidad.** Con los conjuntos convertidos a una matriz de incidencias mediante lectura de sus listas, copiarla y añadir los bits de la opción vacía cuesta $O(q'(p+1)|U|)$ escrituras. Los nombres e índices de catálogo agregan a lo sumo un factor logarítmico de codificación. Cada dimensión está acotada por la entrada explícita de Cobertura Máxima, por lo que construcción y salida son polinomiales.

**Ida.** Si se eligen hasta $q$ conjuntos con cobertura al menos $u$, se asigna uno por ranura y se rellenan las sobrantes con la opción vacía. La disyunción de bits reproduce exactamente la unión y alcanza el umbral.

**Vuelta.** Si una configuración alcanza $u$, se quitan las opciones vacías y se conservan una sola vez los conjuntos repetidos. Quedan a lo sumo $q'$ conjuntos y su unión sigue cubriendo los mismos elementos, de modo que la instancia de origen es afirmativa.

La decisión con esta representación es NP-completa. Un optimizador exacto resolvería la decisión comparando su valor con $u$, por lo cual la optimización es NP-difícil.

### Reducción complementaria desde 3 SAT

Dada una fórmula de $v$ variables y $w$ cláusulas con hasta tres literales, se crea una ranura por variable con opciones falso y verdadero, una instancia por cláusula y el umbral $u=w$. La entrada $A[i,j,\ell]$ vale uno si la asignación $j$ hace verdadero algún literal de la variable $i$ en la cláusula $\ell$. Crear la tabla cuesta $O(vw)$ operaciones de inicialización y marcado con índices, más la lectura de la fórmula. La tabla y los catálogos tienen tamaño polinomial incluso contando los índices.

**Ida.** Una asignación que satisface la fórmula aporta al menos un literal verdadero a cada cláusula. Sus opciones activan al menos un bit por instancia y alcanzan $w$.

**Vuelta.** Una configuración que alcanza $w$ activa al menos un literal en cada cláusula. Como el certificado escoge un único valor por variable, sus elecciones forman una asignación consistente que satisface la fórmula. La prueba usa el mismo evaluador polinomial de la decisión.

### Consultas limitadas y muestreo

La dureza demostrada corresponde al modelo generalizado con tabla exacta. El estudio del modelo real mantiene fijo el LLM y usa sus textos y verificadores observados. Para generalizar sobre solicitudes nuevas, supongamos que los aciertos de una configuración fijada de antemano son observaciones independientes en $[0,1]$ con media $a$. Hoeffding da $\Pr(|\widehat a-a|\ge\varepsilon)\le 2\exp(-2n\varepsilon^2)$. Al exigir que la derecha sea $\le\delta$, tomar logaritmos y despejar, se obtiene $n\ge\lceil\ln(2/\delta)/(2\varepsilon^2)\rceil$. Es la incertidumbre de una encuesta: ampliar la muestra mejora la resolución. Con $n=100$ y $\delta=0{,}05$, el radio para esa configuración fija es 0,135810. Para un conjunto fijo de $K$ candidatos se puede usar la unión de eventos con $\delta/K$ por candidato. Usar el radio individual como si cubriera una selección adaptativa exigiría un argumento adicional. [Cálculo](../resultados/f4-teoria/calculos.json) · [Derivación y supuestos](derivaciones/03-muestreo-y-asignacion.md).

## 4. Algoritmos exactos y costo

### Fuerza bruta

Se recorre una configuración completa a la vez y se retiene la que logra más aciertos. Tras recorrer cualquier prefijo de la lista, la incumbente es un máximo sobre las hojas ya medidas. Por inducción, tras recorrer todas, es un máximo para ese lote y semilla. Con caché vacía, cada hoja usa $n$ consultas. Para $t$ temperaturas, hay $tk^m$ hojas y el costo exacto es $T(n)=ntk^m$. El tiempo secuencial de evaluación es $O(tk^m(h+ng))$.

### Ramificación y poda

Cada nivel fija una ranura adicional, como un índice que va de capítulos a apartados. A profundidad $d$ hay $k^d$ prefijos, incluida la raíz en profundidad cero. Por temperatura, $N=\sum_{d=0}^m k^d$. Restar $N$ de $kN$ cancela los términos intermedios, dejando $(k-1)N=k^{m+1}-1$. Para $k>1$, $N=(k^{m+1}-1)/(k-1)$. Para $k=1$, $N=m+1$. Si los catálogos son heterogéneos se reemplaza $k^d$ por $\prod_{i=1}^{d}k_i$.

La hipótesis de monotonía del daño (HMD) por instancia exige $b_s(c,x)\le b_s(p,x)$ para toda completación $c$ de un prefijo $p$. Al sumar, los aciertos del prefijo son una cota superior para cualquier hoja descendiente en el mismo lote y semilla. Si esa cota es a lo sumo el puntaje de una hoja incumbente, toda hoja de la rama puede omitirse al buscar un máximo. Cada hoja se evalúa o queda bajo una cota válida que no supera la incumbente final. Esto prueba exactitud si se completa el recorrido certificado. Con presupuesto agotado se conserva la mejor hoja medida. E6 examina HMD con datos reales en la sección 6.

La implementación evalúa $n$ instancias por nodo nuevo. Sin poda y con bitácora vacía, $T_{\rm bt}(n)=tnN$. Una incumbente precalculada dentro del árbol se reutiliza al visitar su hoja. Para $k\ge 2$, $N<k^m k/(k-1)\le 2k^m$, de donde $T_{\rm bt}(n)=O(tk^m n)$. Para $k=1$ queda $O(t(m+1)n)$. Con poda válida se cobra $n$ por nodo nuevo visitado. El tiempo secuencial de evaluación es $O(tN(h+ng))$ en el peor caso, más el ordenamiento de hijos y la gestión del recorrido. Con el catálogo real y lote de búsqueda fijo, el cálculo sin poda da 3.744.900 consultas para una temperatura y 11.234.700 para tres. [Cálculos](../resultados/f4-teoria/calculos.json) · [Derivación del árbol](derivaciones/01-entrada-y-backtracking.md).
