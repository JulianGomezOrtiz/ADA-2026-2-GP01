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

La implementación evalúa $n$ instancias por nodo nuevo. Sin poda y con bitácora vacía, $T_{\mathrm{bt}}(n)=tnN$. Una incumbente precalculada dentro del árbol se reutiliza al visitar su hoja. Para $k\ge 2$, $N<k^m k/(k-1)\le 2k^m$, de donde $T_{\mathrm{bt}}(n)=O(tk^m n)$. Para $k=1$ queda $O(t(m+1)n)$. Con poda válida se cobra $n$ por nodo nuevo visitado. El tiempo secuencial de evaluación es $O(tN(h+ng))$ en el peor caso, más el ordenamiento de hijos y la gestión del recorrido. Con el catálogo real y lote de búsqueda fijo, el cálculo sin poda da 3.744.900 consultas para una temperatura y 11.234.700 para tres. [Cálculos](../resultados/f4-teoria/calculos.json) · [Derivación del árbol](derivaciones/01-entrada-y-backtracking.md).

## 5. Heurísticas y garantías

### Coordenadas

Se ajusta un control a la vez manteniendo las otras ranuras fijas. Por ranura, se ordenan las opciones tras un filtro común de $n_0$ instancias y se mide a los dos primeros en las $n$ de búsqueda. La incumbente entra en la decisión con su medición completa. Si iguala el máximo, se conserva. Entre mejoras empatadas se aplica el orden del filtro. Se detiene al quedar una pasada sin mejora, alcanzar el máximo de pasadas o agotar el saldo requerido para seguir.

Una incumbente inicial cuesta $n$ consultas. Por ranura, el filtro agrega a lo sumo $(k-1)n_0$ consultas nuevas porque la incumbente ya fue medida. La confirmación agrega a lo sumo $\min(2,k-1)(n-n_0)$ porque los finalistas tienen el prefijo medido y la incumbente ya tiene el lote completo. Para $I$ pasadas con un arranque, esto da

$$
T_{\mathrm{coord}}(n)\le n+Im\big[(k-1)n_0+\min(2,k-1)(n-n_0)\big].
$$

Si se cargara cada solicitud completa, una pasada pediría $m(kn_0+\min(2,k)n)$ evaluaciones de instancia. Se pueden sumar las cotas por arranque y por ranura. La unión de triples nuevos da el cargo real. El costo de consultas queda en $O(n+Im(kn_0+n))$. Con $n_0=50$ y $n=100$, la cota para una pasada y un arranque es 2.350 consultas. Tratar las tres temperaturas como una ranura adicional la eleva a 2.550. [Cálculos](../resultados/f4-teoria/calculos.json) · [Derivación](derivaciones/02-halving-y-coordenadas.md).

Un óptimo local puede ser como una cima con laderas descendentes aunque haya otra cima más alta. En el contraejemplo de F2 hay dos ranuras binarias. Desde $(0,0)$, cambiar una sola opción reduce el daño base en menos que la penalización $\gamma$ que introduce el par desalineado. Por ello cada vecino disminuye la precisión esperada. Cambiar ambas a $(1,1)$ elimina la penalización y minimiza el daño base. El filtro finito agrega otra causa de parada: un vecino que mejora en el lote completo puede quedar fuera antes de confirmarse. Una pasada sin mejora certifica la condición de parada del procedimiento. [Contraejemplo y derivación](derivaciones/02-halving-y-coordenadas.md) · [Experimento E4](../resultados/f6-complejidad/e4.csv).

### Halving

Como en una eliminatoria, se retiene la mitad mejor puntuada en cada ronda que continúa. Con $C_0$ candidatos, $C_{r+1}=\lceil C_r/2\rceil$, luego $C_r=\lceil C_0/2^r\rceil$. La igualdad sigue porque para un entero $z$, $\lceil\lceil x\rceil/2\rceil\le z$ equivale a $x\le 2z$. El prefijo alcanza $n_r=\min(n_0 2^r,n)$. Se evalúa hasta la primera ronda con a lo sumo dos candidatos o con el lote completo, siempre que alcance el presupuesto. Su índice es $R=\min(\max(0,\lceil\log_2 C_0\rceil-1),\lceil\log_2(n/n_0)\rceil)$.

Pedir todo el prefijo en cada ronda representa $\sum_{r=0}^R C_r n_r$ evaluaciones brutas. Con prefijos anidados, semilla fija y caché inicialmente vacía, cada superviviente solo agrega $n_r-n_{r-1}$ consultas, con $n_{-1}=0$. Así $T_{\mathrm{half}}(n)=\sum_{r=0}^R C_r(n_r-n_{r-1})$. Para acotar ambas sumas, $C_rn_r\le n_0(C_0+2^r)$. Como $2^R\le C_0$, sumar da $O(C_0n_0(R+1))$. Un corte devuelve la selección de la última ronda completa si existe.

| Candidatos | Evaluaciones brutas | Consultas incrementales |
| ---: | ---: | ---: |
| 256 | 3.472 | 1.936 |
| 3.840 | 52.080 | 29.040 |
| 32.768 | 444.416 | 247.808 |
| 98.304 | 1.333.248 | 743.424 |

Los valores de la tabla son predicciones para $n=100$ y $n_0=2$, con el tope y el redondeo efectivos. El producto del enunciado $3840\cdot2\cdot\lceil\log_2 3840\rceil$ da 92.160. Con la variante de temperatura exclusivamente teórica, cada una de las tres temperaturas replica el catálogo base y las 98.304 configuraciones entran en la última fila. [Cálculos](../resultados/f4-teoria/calculos.json) · [Discrepancias D1, D5 y D8](../docs/DECISIONES.md).

El teorema 4.1 de Sequential Halving publicado acota el error por $3\ell\exp[-T/(8H_2\ell)]$ para $K=2^\ell$ brazos con recompensas independientes e idénticamente distribuidas dentro de cada brazo, mejor brazo único y $H_2=\max_{i\ge2}i/\Delta_i^2$, donde $\Delta_i$ es su brecha. El algoritmo del artículo reparte $T$ en muestras nuevas por ronda. Aquí las medias se calculan acumulando prefijos del mismo lote finito y la ronda puede cerrarse al alcanzar el tope. La cota corresponde al algoritmo y modelo del artículo. [Karnin, Koren y Somekh, 2013](https://proceedings.mlr.press/v28/karnin13.pdf).

### Reparto uniforme y UCB1

En un pool fijo de $K$ configuraciones con hasta $n$ instancias cada una, el uniforme asigna turnos iguales. De $Kq\le B$ y $q\le n$ se obtiene $q=\min(n,\lfloor B/K\rfloor)$. El costo es $T_{\mathrm{unif}}(n)=Kq$ con bitácora vacía y $B\ge K$. Si todos reciben al menos un turno, la igualdad maximiza el tamaño de la muestra más pequeña y minimiza su mayor radio de Hoeffding para un nivel fijo por candidato. Bajo independencia, una opción con media $a$ puede obtener cero aciertos con probabilidad $(1-a)^q$.

UCB1 da un turno inicial a cada brazo y luego elige entre los que tienen instancias nuevas maximizando $\widehat a_c+\sqrt{2\ln(t)/q_c}$, donde $t$ cuenta turnos asignados y $q_c$ los del brazo. Como quedan turnos factibles siempre que $t<\min(B,Kn)$, el costo es $T_{\mathrm{UCB1}}(n)=\min(B,Kn)$ en ese régimen. Si $B<K$, ambas políticas se detienen sin elección. La elección de turno escanea a lo sumo $K$ índices. La recomendación final usa la mejor media observada. El teorema 1 de UCB1 da arrepentimiento **acumulado** esperado $O(\log T)$ para un conjunto fijo de brazos i.i.d. y brechas positivas fijas. E5 mide el arrepentimiento **simple** de la recomendación, $a^\star-a(\hat c)$, con un lote finito compartido. [Auer, Cesa-Bianchi y Fischer, 2002](https://people.eecs.berkeley.edu/~russell/classes/cs294/s11/readings/Auer%2Bal%3A2002.pdf) · [Derivaciones](derivaciones/03-muestreo-y-asignacion.md).

### Garantía de aproximación en cobertura

En el modelo de la sección 3, el valor $f(S)$ cuenta elementos cubiertos por la unión de las opciones de $S$. Cada opción nueva aporta los elementos que aún faltan por cubrir, como al colorear capas superpuestas de un mapa. Por ello $f$ es monótona y su ganancia marginal decrece al crecer $S$. Un greedy que construye desde vacío escoge en cada ranura la opción $g_i$ de mayor ganancia marginal dada la selección parcial $S_{i-1}$. Sea $O=\{o_1,\ldots,o_m\}$ una solución óptima, con $o_i$ en la ranura $i$.

Al añadir $O$ sobre la solución greedy completa $S_m$, el aumento de cada $o_i$ es a lo sumo $\Delta(o_i\mid S_{i-1})$, por submodularidad. La elección greedy acota este término por $f(S_i)-f(S_{i-1})$. Sumando se obtiene $f(O)\le f(S_m\cup O)\le f(S_m)+f(S_m)=2f(S_m)$. El greedy por ranuras logra al menos la mitad del óptimo exacto de cobertura y pide $\sum_i k_i$ ganancias. Con vectores de cobertura, el tiempo es $O(|U|\sum_i k_i)$. La demostración usa ganancias exactas y una construcción por adiciones. La búsqueda por coordenadas del modelo usa reemplazos con un filtro y su puntaje puede presentar interacciones como en E4. [Fisher, Nemhauser y Wolsey, 1978](https://doi.org/10.1007/BFb0121195) · [Prueba y garantía clásica de cardinalidad](derivaciones/04-garantias.md).

## 6. Validación experimental

El simulador funciona como un túnel de viento. Permite variar el tamaño del lote y el acoplamiento $\gamma$ sin usar la GPU. En E1 y E2, el tiempo de pared en CPU incluye la preparación interna de la búsqueda y la escritura de trazas y bitácora. E1 conserva el ajuste proporcional $cT(n)$ y añade el ajuste afín $a+bT(n)$ a las mismas medianas. E1b contrasta los dos recorridos exactos con una bitácora temporal compacta. Las pendientes log-log describen el intervalo medido. E3 a E5 usan 50 réplicas por condición. E6 contrasta un supuesto del exacto en el modelo real. [Réplicas E1](../resultados/f6-complejidad/e1.csv) · [E2](../resultados/f6-complejidad/e2.csv) · [E3](../resultados/f6-complejidad/e3.csv) · [E4](../resultados/f6-complejidad/e4.csv) · [E5](../resultados/f6-complejidad/e5.csv).

### E1 Escalamiento con el lote

Con cuatro candidatos de halving, se usaron cinco tamaños de lote entre 100 y 10.000. Las consultas incrementales coincidieron con las predichas y pasaron de 300 a 30.000. El ajuste proporcional de tiempo dio $R^2=0{,}788$ y la pendiente log-log observada fue 0,375. Al ajustar por mínimos cuadrados $t=a+bT(n)$ a las mismas medianas se obtuvo $a=0{,}18082$ s, $b=2{,}80453\times10^{-5}$ s por consulta y $R^2=0{,}99749$.

Como $T(n)$ es proporcional a $n$ en este diseño, la pendiente log-log local del modelo afín es $bT(n)/(a+bT(n))$. El intercepto positivo hace que la pendiente sea pequeña mientras domina el costo fijo y que se acerque a uno cuando domina el costo variable. Es como pagar un cargo de apertura más un precio por unidad. Esto explica que una pendiente observada de 0,375 sea compatible con el conteo lineal. El intercepto estima el costo fijo conjunto de la ejecución y el ajuste corresponde a CPU. PENDIENTE (run `f6-real-n`) para el barrido opcional en GPU. [Ajuste proporcional](../resultados/f6-complejidad/e1_ajuste.csv) · [Ajuste afín](../resultados/f6-complejidad/e1_ajuste_afin.csv).

![E1 Tiempo de pared al variar n](figuras/e1.png){width=95%}

### E1b Escalamiento de los recorridos exactos

En CPU se usaron $k=4$, $m=5$, temperatura fija y lotes de 100, 300, 1.000, 3.000 y 10.000 instancias sintéticas. Se hicieron tres repeticiones por tamaño con semilla fija 20261205. Las series acumularon 54,06 s de búsqueda en fuerza bruta y 70,33 s en árbol completo, dentro de cinco minutos por serie. La fuerza bruta midió las 1.024 hojas y verificó $T(n)=|C|n=1\,024n$. Ramificación y poda con la poda desactivada midió la raíz, los prefijos y las hojas, y verificó $T(n)=n(k^{m+1}-1)/(k-1)=1\,365n$. En las 30 corridas, las consultas medidas coincidieron con las predichas y cada pareja de recorridos alcanzó el mismo máximo de aciertos en su lote y semilla. El árbol completo paga por los niveles intermedios, como al inspeccionar cada pasillo además de cada puerta.

El cronómetro de pared cubrió desde la entrada al recorrido hasta su retorno. Incluyó enumerar y ordenar nodos según el algoritmo, evaluar en el simulador vectorizado, contar fallos, actualizar la mejor hoja y reservar y confirmar cada evaluación en una bitácora temporal local con sincronización a disco. La bitácora compacta registra configuración, semilla, tamaño del lote y, al confirmar, aciertos. Así se limita el efecto de serializar trazas individuales para millones de consultas. Quedaron fuera del cronómetro la creación del simulador y del lote, el precálculo de umbrales aleatorios por instancia, el cotejo con el simulador original y la eliminación de las bitácoras. El cotejo comprobó la precisión y el primer fallo por instancia para una raíz, un prefijo y dos hojas en cada tamaño de lote. Los tiempos corresponden a este protocolo de CPU.

| Recorrido exacto | $a$ (s) | $b$ (s por consulta) | $R^2$ |
| --- | ---: | ---: | ---: |
| Fuerza bruta | 1,44420 | $7{,}03492\times10^{-7}$ | 0,99881 |
| Árbol completo | 1,93693 | $6{,}77382\times10^{-7}$ | 0,99921 |

Los ajustes afines sobre las medianas son coherentes con el crecimiento lineal en $n$ de los dos conteos a catálogo fijo. Al llegar a 10.000 instancias, las medianas fueron 8,70 s para 10.240.000 consultas de fuerza bruta y 11,23 s para 13.650.000 consultas del árbol completo. [Réplicas](../resultados/f6-complejidad/e1b.csv) · [Ajustes](../resultados/f6-complejidad/e1b_ajuste.csv).

![E1b Tiempo de fuerza bruta y del árbol completo al variar n](figuras/e1b.png){width=95%}

### E2 Escalamiento con el catálogo

Una pasada de coordenadas usa el lote completo en el filtro. Cada ranura nueva añade $k-1$ vecinos nuevos y reutiliza la incumbente. Por tanto, el conteo esperado es $n[1+m(k-1)]$, que coincidió con las observaciones. Al variar $k$ y al variar $m$, el ajuste de tiempo dio, respectivamente, $R^2=0{,}998$ y $0{,}999$. Las pendientes frente a $|C|$ fueron 0,256 y 0,185. Son dos maneras diferentes de aumentar $k^m$, mientras el costo de una pasada depende de $m(k-1)$. [Ajuste](../resultados/f6-complejidad/e2_ajuste.csv).

![E2 Escalamiento de coordenadas al variar k y m](figuras/e2.png){width=95%}

### E3 Beneficio de la poda

Se comparó con el árbol completo por semilla y se ordenaron las incumbentes por su precisión esperada inicial. Con $\gamma=0{,}60$ e incumbente alta se visitaron en promedio 17 de 31 nodos. La fracción omitida se calcula dividiendo los nodos que no se visitaron por el total del árbol. Las búsquedas con poda obtuvieron la precisión observada del recorrido completo en estas réplicas. La coincidencia comprueba el resultado experimental para esas instancias y semillas. La exactitud del procedimiento requiere la cota de la sección 4. [Réplicas](../resultados/f6-complejidad/e3.csv) · [Resumen](../resultados/f6-complejidad/e3_resumen.csv).

![E3 Fracción del árbol omitida por calidad inicial e interacción](figuras/e3.png){width=95%}

### E4 Óptimos locales

Al terminar coordenadas se comparó su precisión esperada con la de cada vecino y con el máximo esperado enumerado. Con $\gamma=0$, el 52 % de las recomendaciones fue subóptimo en esperanza y ninguna fue un óptimo local de esa función. Por tanto, parar en la muestra puede dejar una mejora esperada incluso sin el acoplamiento simulado. Con $\gamma=0{,}30$ se observó el mayor porcentaje de estancamiento en óptimos locales esperados, 18 %. [Réplicas](../resultados/f6-complejidad/e4.csv) · [Resumen](../resultados/f6-complejidad/e4_resumen.csv).

![E4 Resultados subóptimos y estancamiento en óptimos locales](figuras/e4.png){width=95%}

### E5 Reparto a igual presupuesto

Por semilla, ambas políticas compartieron pool, instancias, orden inicial y presupuesto. Se midió la brecha en precisión esperada frente al óptimo enumerado del catálogo y se conservó la referencia al mejor candidato del pool. Se mantuvieron las 50 réplicas por condición. El piloto en CPU cronometró tres semillas completas con la misma bitácora y proyectó unos 51,4 minutos para 200 semillas, frente al límite de 15 minutos. PENDIENTE (run `f6-e5-200`).

Con $B=256$, la brecha media fue 0,10244 para uniforme y 0,09904 para UCB1. La diferencia emparejada media UCB1 menos uniforme fue $-0{,}00341$, con intervalo bootstrap del 95 % de $[-0{,}00872;\,0{,}00017]$. El intervalo incluyó el cero en todos los presupuestos ensayados, así que los datos dejan abierta la ventaja de UCB1 a igual presupuesto. [Piloto](../resultados/f6-complejidad/e5_piloto.csv) · [Réplicas](../resultados/f6-complejidad/e5.csv) · [Resumen](../resultados/f6-complejidad/e5_resumen.csv).

![E5 Arrepentimiento simple de ambos repartos frente al presupuesto](figuras/e5.png){width=95%}

### E6 Contraste real de HMD

En el modelo real se midieron tres cadenas con raíz y lote comunes de 93 instancias de búsqueda. Se usaron 1.488 de 1.500 consultas. En las 15 comparaciones ninguna completación aumentó los aciertos agregados del prefijo correspondiente. Sin embargo, cada comparación tuvo al menos una reparación de fallo a acierto. Las sumas fueron 40 reparaciones y 107 deterioros, contando eventos por comparación con instancias compartidas. Los deterioros pueden compensar las reparaciones en el total, como dos cambios de signo distinto en un saldo. Las reparaciones refutan HMD por instancia en la muestra. La monotonía agregada observada describe solo estas comparaciones y se necesitaría una cota válida para certificar poda real. [Medidas](../resultados/f6-hmd/medidas.json) · [Comparaciones](../resultados/f6-hmd/e6.csv) · [Bitácora](../resultados/f6-hmd/bitacora.jsonl).

![E6 Precisión agregada y transiciones de acierto por profundidad](figuras/e6.png){width=95%}

## 7. Resultados con el oráculo real

La calibración de Qwen3-1.7B en Colab consumió 50 consultas en 154,151 s, un promedio de 3,083 s por consulta, y registró 3,44 GB de VRAM al cargar el modelo. El pico de VRAM de generación queda PENDIENTE (run `f5-final`). La calibración permite estimar horas disponibles como en una prueba piloto. El promedio mide el lote ensayado y puede cambiar con la longitud de salida y el agrupamiento. [Calibración](../resultados/f5-final/calibracion.json).

Se eligieron coordenadas para pagar solamente la exploración de vecinos, con el lote de 100 instancias reservado para puntuar candidatos relevantes. El orden fue rol, estrategia, formato, estilo y cierre. Se registraron la semilla de mezcla 20261204 y la semilla de consulta 1. Se programaron hasta dos pasadas por arranque, con un reinicio aleatorio. La corrida arrancó con $(5,2,0,6,0)$ a temperatura 0,0 y obtuvo 10 aciertos de 100. Consumió 3.700 de las 3.736 consultas de búsqueda autorizadas y se detuvo por presupuesto insuficiente durante el filtro de estilo de la segunda pasada. El historial registra el arranque inicial únicamente. El reinicio aleatorio queda PENDIENTE (run `f3-coordenadas`). [Campaña y parámetros](../resultados/f3-coordenadas/campana.json) · [Historial y parada](../resultados/f3-coordenadas/coordenadas/resultado.json) · [Bitácora](../resultados/f3-coordenadas/coordenadas/bitacora.jsonl) · [Tope registrado](../resultados/f5-final/calibracion.json).

### Configuraciones evaluadas y descartes

La tabla da todas las comparaciones cerradas en el lote completo. Cada fila cambia solo la ranura indicada con respecto a la tupla de entrada. El resto de índices se mantiene fijo y la temperatura es 0,0. La columna «opción y aciertos» permite reconstruir cada configuración comparada sustituyendo el índice de esa ranura. El historial incluye las mediciones del filtro y del filtro interrumpido. La celda 4 de Búsqueda Final exporta el registro íntegro como `evaluaciones.csv`, junto con `curva.csv`, `familias_por_opcion.csv` y `descartes.csv`. [Historial y decisiones](../resultados/f3-coordenadas/coordenadas/resultado.json) · [ZIP con tablas](../resultados/f5-final/evidencias.zip).

| Pasada | Ranura | Tupla de entrada | Opción y aciertos de 100 | Elegida |
| ---: | --- | --- | --- | ---: |
| 1 | rol | (5,2,0,6,0) | 5 → 10 · 1 → 10 | 5 |
| 1 | estrategia | (5,2,0,6,0) | 2 → 10 · 1 → 11 · 5 → 9 | 1 |
| 1 | formato | (5,1,0,6,0) | 0 → 11 · 6 → 11 | 0 |
| 1 | estilo | (5,1,0,6,0) | 6 → 11 · 1 → 13 · 0 → 13 | 1 |
| 1 | cierre | (5,1,0,1,0) | 0 → 13 · 3 → 16 | 3 |
| 2 | rol | (5,1,0,1,3) | 5 → 16 · 4 → 13 | 5 |
| 2 | estrategia | (5,1,0,1,3) | 1 → 16 · 0 → 17 | 0 |
| 2 | formato | (5,0,0,1,3) | 0 → 17 · 6 → 10 | 0 |

En la primera comparación de rol se retuvo la incumbente por empate. En estilo, las dos mejores opciones empataron en el lote completo y se aplicó su orden del filtro. En la segunda comparación de formato, la alternativa confirmada logró 10 aciertos frente a 17 de la incumbente. Otras opciones quedaron fuera por su posición en el filtro. Su precisión sobre las 100 instancias quedó sin medir en ese contexto. [Motivos de descarte](../resultados/f3-coordenadas/coordenadas/resultado.json).

### Relación entre trazas y decisiones

Cada fila compara opciones en las mismas 100 instancias de búsqueda, con semilla 1 y las demás ranuras fijas en el estado de esa pasada. Cada celda indica el índice de opción, los aciertos y todas las etiquetas de fallo empatadas en la frecuencia máxima. Para reconstruir el conteo, se unen los resultados de `bitacora.jsonl` con `trazas.jsonl` por identificador de evaluación y se recuperan los lotes parciales del mismo par configuración–semilla. La configuración inicial, que corresponde a la primera entrega, obtuvo **10/100 (10 %)**. [Bitácora, trazas e historial archivados](../resultados/f5-final/evidencias.zip) · [Selección congelada](../resultados/f5-final/seleccion.json).

| Pasada | Ranura | Elegida · aciertos · fallos dominantes | Descartada · aciertos · fallos dominantes |
| ---: | --- | --- | --- |
| 1 | Rol | 5 · 10 · `last_word:last_word_sent` (7) | 1 · 10 · `last_word:last_word_sent` (7) |
| 1 | Estrategia | 1 · 11 · `copy:copy` (6), `last_word:last_word_sent` (6) | 2 · 10 · `last_word:last_word_sent` (7) |
| 1 | Estrategia | 1 · 11 · `copy:copy` (6), `last_word:last_word_sent` (6) | 5 · 9 · `copy:copy` (6), `last_word:last_word_sent` (6) |
| 1 | Formato | 0 · 11 · `copy:copy` (6), `last_word:last_word_sent` (6) | 6 · 11 · `copy:copy` (6), `last_word:last_word_sent` (6) |
| 1 | Estilo | 1 · 13 · `copy:copy` (6) | 0 · 13 · `copy:copy` (6), `last_word:last_word_sent` (6) |
| 1 | Estilo | 1 · 13 · `copy:copy` (6) | 6 · 11 · `copy:copy` (6), `last_word:last_word_sent` (6) |
| 1 | Cierre | 3 · 16 · `last_word:last_word_sent` (7) | 0 · 13 · `copy:copy` (6) |
| 2 | Rol | 5 · 16 · `last_word:last_word_sent` (7) | 4 · 13 · `last_word:last_word_sent` (7) |
| 2 | Estrategia | 0 · 17 · `last_word:last_word_sent` (8) | 1 · 16 · `last_word:last_word_sent` (7) |
| 2 | Formato | 0 · 17 · `last_word:last_word_sent` (8) | 6 · 10 · `last_word:last_word_sent` (8) |

El número de aciertos decidió el filtro y las comparaciones en el lote completo. En la primera pasada se conservó la incumbente en los empates de rol y formato. En el empate de estilo prevaleció el orden del filtro entre las finalistas. El filtro de estilo de la segunda pasada se interrumpió antes de confirmar alternativas y la temperatura quedó fija durante la búsqueda, así que no hubo un descarte confirmado para esos casos.

Las trazas sirvieron como diagnóstico posterior del primer incumplimiento observable, sin intervenir en el puntaje ni en el desempate. Funcionan como el primer indicador que se enciende en un tablero: una respuesta puede incumplir otras reglas después de la primera detectada. En formato, durante la segunda pasada, ambas opciones registraron 8 fallos de `last_word:last_word_sent`. Al emparejar las instancias, la opción elegida acertó 10 casos que la descartada falló y falló 3 que la descartada acertó. Ese saldo explica la diferencia de 7 aciertos. La etiqueta dominante por sí sola no explica esa diferencia ni establece su causa.

### Configuración congelada y validación

La entrega de GP01 para la semana 11 usa **rol 5, estrategia 0, formato 0, estilo 1, cierre 3 y temperatura 0,0**, con 17/100 aciertos en búsqueda. La configuración y el puntaje se congelaron antes de llamar a `oraculo.validar(config, n=None, semilla=1)` una vez a través del Medidor. El lote visible aportó 14/87 aciertos, equivalentes al 16,09 %. La bitácora conserva la reserva y el resultado y el resumen enlaza la huella de la selección. La validación funciona como un examen posterior: comprueba el desempeño en el lote reservado para una configuración ya fijada. [Entrega archivada](../resultados/f5-final/entrega.json) · [Selección congelada](../resultados/f5-final/seleccion.json) · [Validación](../resultados/f5-final/validacion.json) · [Bitácora de validación](../resultados/f3-coordenadas/validacion/bitacora.jsonl).

La evaluación privada queda a cargo del docente. PENDIENTE (run `evaluacion-f5`). Las corridas complementarias de halving y backtracking reales quedan PENDIENTE (run `f5-final`). El resultado de coordenadas queda condicionado al catálogo recorrido, el filtro, el arranque alcanzado, la semilla y el tope medido.

## 8. Reproducibilidad

La raíz contiene [la entrega](../entrega.json). [Búsqueda Final](../notebooks/Busqueda_Final.ipynb) reconstruye resultados desde registros de la campaña, como volver a calcular un libro contable desde sus asientos. Sus celdas 1 a 6 preparan fuentes y Drive, recuperan la calibración y coordenadas, muestran las corridas secundarias y el reparto, generan tablas y curva, verifican selección y validación, y exportan el ZIP. Para ese flujo se usa CPU y se conservan `HORAS_HALVING = 0.0` y `HORAS_BACKTRACKING = 0.0`. Los reportes salen en `/content/drive/MyDrive/Proyecto_Oraculo_G01/resultados/f5-final/`. Las ejecuciones guardadas documentan la llamada original y la reconstrucción. [Campaña original](../notebooks/ejecutados/Busqueda_Final.ipynb) · [Reconstrucción en Colab](../notebooks/ejecutados/Busqueda_Final_F5.ipynb) · [ZIP archivado](../resultados/f5-final/evidencias.zip).

[Evaluación Final](../notebooks/Evaluacion_Final.ipynb) abre las fuentes y localiza los archivos en su primera celda, prepara las dependencias en la segunda si hay datos privados y evalúa en la tercera. Con los archivos visibles recupera la validación registrada. Con un archivo privado reconocido y una sesión T4 ejecuta la evaluación privada con la configuración de `entrega.json`. Escribe en `resultados/evaluacion-f5/` bajo `/content`.

En CPU, instala las dependencias de `requirements-dev.txt` y ejecuta `pytest -q` y `python scripts/verificar_entrega.py` desde la raíz. El verificador coteja la selección con `entrega.json` y con la evidencia de validación. Para regenerar E1 a E5 se usan, respectivamente, `scripts/exp_escala.py e1`, `scripts/exp_escala.py e2`, `scripts/exp_poda.py`, `scripts/exp_locales.py` y `scripts/exp_reparto.py`, ejecutados con Python y `--semilla 20261205`. Para recuperar E6 y regenerar la figura desde la campaña archivada, ejecuta `python scripts/exp_hmd.py --semilla 20261205 --presupuesto 1500`. Los datos se mantienen en las carpetas de cada corrida y se guardan semillas y bitácoras para reanudar. [Registros E1–E5](../resultados/f6-complejidad/) · [Campaña E6](../resultados/f6-hmd/campana.json).

### Correspondencia con la guía §7.4

| Criterio | Evidencia en el informe |
| --- | --- |
| Planteamiento específico | Secciones 1 y 2. Objetivo, catálogo, lote y precisión. |
| Modelo y dificultad | Secciones 2 y 3. Costo, evaluador exacto explícito, reducciones y muestreo. |
| Proceso de optimización | Secciones 4, 5 y 7. Elección del método, parámetros, presupuesto, parada y registros. |
| Resultados y razonamiento | Sección 7. Configuración, aciertos, comparaciones, trazas y descartes. |
| Validación y reproducibilidad | Secciones 7 y 8. Lote visible reservado, evaluación privada, entrega y notebooks. |

## 9. Conclusiones y discrepancias

La campaña mejoró de 10 a 17 aciertos sobre el lote de búsqueda y la configuración congelada obtuvo 14 aciertos en las 87 instancias visibles. Coordenadas redujo el trabajo al explorar vecindades y su corrida terminó por presupuesto, con etapas pendientes. El simulador muestra ahorro por poda en los casos medidos y exhibe estancamientos bajo interacción entre ranuras. E6 muestra que el prefijo puede fallar donde la completación acierta, por lo que usarlo como cota por instancia requiere una justificación adicional. Las cotas de muestreo dependen del protocolo y la generalización al lote privado sigue PENDIENTE (run `evaluacion-f5`). [Búsqueda](../resultados/f3-coordenadas/coordenadas/resultado.json) · [Validación](../resultados/f5-final/validacion.json) · [E3](../resultados/f6-complejidad/e3_resumen.csv) · [E4](../resultados/f6-complejidad/e4_resumen.csv) · [E6](../resultados/f6-hmd/medidas.json).

| ID | Discrepancia y resolución |
| --- | --- |
| D1 | El enunciado cita tamaños de catálogo distintos. La cuenta operativa parte de las ranuras y las opciones del catálogo real. |
| D2 | El lote de búsqueda y el visible tienen los tamaños registrados en la sección 2. El visible se reservó para la validación final. |
| D3 | Se usan los nombres reales de las ranuras, incluidos estilo y cierre. |
| D4 | El peor caso de backtracking es lineal en el número de configuraciones y exponencial en el número de ranuras con un catálogo homogéneo fijo. |
| D5 | Se corrige el producto del enunciado y se cuentan por separado solicitudes brutas y consultas nuevas, con redondeo y tope de lote. |
| D6 | Se usa Cobertura Máxima como reducción principal y 3 SAT como complemento, ambas con el contrato exacto explícito. |
| D7 | El límite de memoria del oráculo usa lote × largo². El tope de búsqueda se mide en generaciones nuevas. |
| D8 | La temperatura amplía el catálogo solo en los cálculos teóricos. El reparto UCB1 se estudió en el simulador. |

[Registro completo de discrepancias](../docs/DECISIONES.md) · [Cálculos](../resultados/f4-teoria/calculos.json) · [E5](../resultados/f6-complejidad/e5_resumen.csv).
