# Optimización de prompts bajo presupuesto de consultas

Universidad de Caldas · Análisis y Diseño de Algoritmos · GP01
Julián Gómez Ortiz · Segunda entrega

## 1. Alcance y emparejamiento

Buscamos una configuración de instrucciones para Qwen3-1.7B que aumente la proporción de respuestas que cumplen todas las reglas de su solicitud. Cada generación nueva consume un turno de presupuesto, aunque se agrupe con otras en un lote. Los dos controles de eliminación sucesiva reproducen el costo bruto de la guía. El recocido supera la barrera del contraejemplo y su comparación emparejada con coordenadas deja la ventaja media sin demostrar.

| Algoritmo base | Variante asignada |
| --- | --- |
| Eliminación sucesiva | Temperatura del LLM |
| Búsqueda local por coordenadas | Recocido simulado |
| Reparto uniforme | UCB1 |

Backtracking queda como referencia exacta cuando se completa el recorrido o se poda con una cota válida. GP01 tiene un integrante. [Guía de segunda entrega](../docs/fuentes/Guia_Segunda_Entrega_ADAG_2026B_Resumen.md).

## 2. Formalización

Sea $m$ el número de ranuras y $k_i$ el número de opciones enumeradas en la ranura $i$. Si todas tienen igual tamaño, usamos $k_i=k$. La entrada contiene esos catálogos, un lote de búsqueda $I=(x_1,\ldots,x_n)$ con solicitudes y verificadores, un evaluador, una semilla $s$ y el tope de consultas $B$. Las configuraciones se forman como un menú con una elección por sección. Si la temperatura del LLM queda fija, el principio multiplicativo da $|C|=\prod_{i=1}^m k_i=k^m$ en el caso homogéneo. Con $t$ niveles de temperatura, se multiplica por $t$ y se añade el catálogo de temperatura al tamaño de la entrada.

Sea $b_s(c,x)\in\{0,1\}$ el resultado de comprobar todas las reglas tras generar texto. En un lote y semilla fijos se maximiza $\widehat a_s(c)=\sum_{x\in I}b_s(c,x)/n$. En la población de solicitudes interesa $a(c)=\mathbb E[b_s(c,X)]$, con la expectativa sobre solicitudes y, si el protocolo varía la semilla, también sobre ella. La salida bajo presupuesto es una configuración $\hat c$ y los conteos $m_c$ de consultas nuevas por configuración, con $\sum_{c\in C}m_c\le B$. El objetivo de una política de selección es maximizar $\mathbb E[a(\hat c)]$ sobre sus posibles historiales. La bitácora es un talonario: el Medidor reserva cada triple nuevo $(c,x,s)$ antes de la llamada y reutiliza lo registrado cuando coincide la clave.

Si $L_{ij}$ mide el largo codificado de una opción y $D_\ell$ el de una instancia con sus reglas, el catálogo y el lote se representan con $\Theta(\sum_{i,j}(1+L_{ij})+\sum_{\ell=1}^n(1+D_\ell)+\log(B+1))$ unidades de codificación. Se agregan las descripciones de la semilla y del evaluador cuando son variables. Con longitudes acotadas y evaluador fijo, el tamaño se reduce a $O(mk+n+\log(B+1))$. Si se enumeran explícitamente las tuplas, hay que agregar el tamaño de esa lista. El tamaño compacto del catálogo explica por qué evaluarlo exhaustivamente puede costar un número exponencial de consultas en $m$.

Evaluar un lote $J$ desde cero cuesta $|J|$ consultas con semilla fija y una instancia distinta en cada posición. El costo secuencial es $h+\sum_{x\in J}(A(c,x)+G(c,x)+V(c,x)+a_0)$, donde $h$ prepara el lote, $A$ arma y tokeniza el prompt, $G$ genera, $V$ verifica y registra, y $a_0$ agrega el acierto. Si cada sumando es a lo sumo $g$, el tiempo es $O(h+|J|g)$. En GPU, la longitud y el agrupamiento cambian el tiempo por consulta. El parámetro `presupuesto` del oráculo limita memoria según lote × largo². [Derivación del costo](derivaciones/01-entrada-y-backtracking.md).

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

La dureza demostrada corresponde al modelo generalizado con tabla exacta. El estudio del modelo real mantiene fijo el LLM y usa sus textos y verificadores observados. Para generalizar sobre solicitudes nuevas, supongamos que los aciertos de una configuración fijada de antemano son observaciones independientes en $[0,1]$ con media $a$. Hoeffding da $\Pr(|\widehat a-a|\ge\varepsilon)\le 2\exp(-2n\varepsilon^2)$. Al exigir que la derecha sea $\le\delta$, tomar logaritmos y despejar, se obtiene $n\ge\lceil\ln(2/\delta)/(2\varepsilon^2)\rceil$. Es la incertidumbre de una encuesta: ampliar la muestra mejora la resolución. Para un conjunto fijo de $K$ candidatos se puede usar la unión de eventos con $\delta/K$ por candidato. Usar el radio individual como si cubriera una selección adaptativa exigiría un argumento adicional. [Derivación y supuestos](derivaciones/03-muestreo-y-asignacion.md).

## 4. Algoritmos exactos y costo

### Fuerza bruta

Se recorre una configuración completa a la vez y se retiene la que logra más aciertos. Tras recorrer cualquier prefijo de la lista, la incumbente es un máximo sobre las hojas ya medidas. Por inducción, tras recorrer todas, es un máximo para ese lote y semilla. Con caché vacía, cada hoja usa $n$ consultas. Para $t$ temperaturas, hay $tk^m$ hojas y el costo exacto es $T(n)=ntk^m$. El tiempo secuencial de evaluación es $O(tk^m(h+ng))$.

### Ramificación y poda

Cada nivel fija una ranura adicional, como un índice que va de capítulos a apartados. A profundidad $d$ hay $k^d$ prefijos, incluida la raíz en profundidad cero. Por temperatura, $N=\sum_{d=0}^m k^d$. Restar $N$ de $kN$ cancela los términos intermedios, dejando $(k-1)N=k^{m+1}-1$. Para $k>1$, $N=(k^{m+1}-1)/(k-1)$. Para $k=1$, $N=m+1$. Si los catálogos son heterogéneos se reemplaza $k^d$ por $\prod_{i=1}^{d}k_i$.

La hipótesis de monotonía del daño (HMD) por instancia exige $b_s(c,x)\le b_s(p,x)$ para toda completación $c$ de un prefijo $p$. Al sumar, los aciertos del prefijo son una cota superior para cualquier hoja descendiente en el mismo lote y semilla. Si esa cota es a lo sumo el puntaje de una hoja incumbente, toda hoja de la rama puede omitirse al buscar un máximo. Cada hoja se evalúa o queda bajo una cota válida que no supera la incumbente final. Esto prueba exactitud si se completa el recorrido certificado. Con presupuesto agotado se conserva la mejor hoja medida.

La implementación evalúa $n$ instancias por nodo nuevo. Sin poda y con bitácora vacía, $T_{\mathrm{bt}}(n)=tnN$. Una incumbente precalculada dentro del árbol se reutiliza al visitar su hoja. Para $k\ge 2$, $N<k^m k/(k-1)\le 2k^m$, de donde $T_{\mathrm{bt}}(n)=O(tk^m n)$. Para $k=1$ queda $O(t(m+1)n)$. Con poda válida se cobra $n$ por nodo nuevo visitado. El tiempo secuencial de evaluación es $O(tN(h+ng))$ en el peor caso, más el ordenamiento de hijos y la gestión del recorrido. [Derivación del árbol](derivaciones/01-entrada-y-backtracking.md).

### Medición de referencia

En E1b se variaron los tamaños del lote en CPU con catálogo y semilla fijos. En todas las corridas, las consultas coincidieron con las fórmulas de fuerza bruta y árbol completo, y ambos alcanzaron el mismo máximo por lote. A 10.000 instancias se observaron 10.240.000 consultas y una mediana de 8,70 s para fuerza bruta, y 13.650.000 consultas y una mediana de 11,23 s para el árbol completo. Los ajustes afines sobre las medianas dieron $R^2$ de 0,99881 y 0,99921, respectivamente. El árbol también mide nodos internos, como inspeccionar cada pasillo además de cada puerta. [Réplicas E1b](../resultados/f6-complejidad/e1b.csv) · [Ajustes E1b](../resultados/f6-complejidad/e1b_ajuste.csv).

## 5. Eliminación sucesiva con temperatura del modelo

### Tamaño de entrada

Se recibe un catálogo de $m$ ranuras con $k_i$ opciones por ranura, una lista de $t$ temperaturas del LLM, un lote de $n$ instancias, un prefijo inicial $n_0$, una semilla y el presupuesto $B$. El producto $C_0=t\prod_i k_i$ cuenta los candidatos. En los controles, cinco ranuras con ocho opciones dan $8^5=32\,768$ candidatos con temperatura 0,0 y $3\cdot8^5=98\,304$ con 0,0, 0,3 y 0,7. Cada nivel es parte de la configuración que identifica una consulta. [Controles](../resultados/segunda-entrega/controles.json).

### Deducción de T(n)

1. Como en una eliminatoria, cada ronda conserva la mitad superior redondeada hacia arriba. Así $C_{r+1}=\lceil C_r/2\rceil$ y, al aplicar la misma división sucesivamente, $C_r=\lceil C_0/2^r\rceil$.
2. En modo guía se ejecutan $R=\lfloor\log_2 C_0\rfloor$ rondas, numeradas aquí desde cero. Cada candidato se puntúa en un prefijo de $n_r=\min(n_0 2^r,n)$ instancias. Al alcanzar $n$, las rondas restantes usan ese mismo lote. La última ronda completa decide la recomendación.
3. Cada ronda solicita $C_r n_r$ evaluaciones de instancia. Con presupuesto suficiente, $T_{\mathrm{bruto}}(n)=\sum_{r=0}^{R-1}C_r n_r$. Para una bitácora vacía y prefijos y semilla fijos, cada superviviente tiene el prefijo anterior confirmado. Entonces $T_{\mathrm{único}}(n)=\sum_{r=0}^{R-1} C_r(n_r-n_{r-1})$ con $n_{-1}=0$. Tras alcanzar $n$, las rondas siguientes suman costo bruto y reutilizan las consultas registradas. $B$ limita los triples nuevos.
4. Sea $j=\min(R,\lceil\log_2(n/n_0)\rceil)$. Para $r<j$, $C_rn_r\le C_0n_0+n_0 2^r\le 2C_0n_0$. Para $r\ge j$, $C_r n_r\le C_0n/2^r+n$. La suma de la parte geométrica es a lo sumo $2C_0n_0$ cuando hay cola, pues $n\le n_0 2^j$. Los términos de redondeo en esa cola cuestan a lo sumo $n(R-j)\le n_0 2^R\le C_0n_0$, usando $R-j\le 2^{R-j}$. Para $C_0\ge2$ resulta $O(C_0n_0(1+j))$ evaluaciones brutas. El ordenamiento agrega hasta $O(\sum_{r=0}^{R-1} C_r\log C_r)$ comparaciones con índice de configuración de costo fijo.
5. Con $n_0=1$ y $n=100$, $2^6=64<100<128=2^7$. Las rondas 0 a 6 cuestan $C_0$ evaluaciones cada una. Con 32.768 candidatos hay 15 rondas. La cola de 7 a 14 tiene $256,128,\ldots,2$ candidatos, por lo que aporta $100(2^9-2)=51\,000$. El total bruto es $7\cdot32\,768+51\,000=229\,376+51\,000=\mathbf{280\,376}$.
6. Con $98\,304=3\cdot2^{15}$ hay 16 rondas, pues $2^{16}\le98\,304<2^{17}$. La cola de 7 a 15 mide $3\cdot256,3\cdot128,\ldots,3$ candidatos y aporta $100\cdot3(2^9-1)=153\,300$. El total bruto es $7\cdot98\,304+153\,300=688\,128+153\,300=\mathbf{841\,428}$. [Derivación y traza por ronda](derivaciones/05-halving-guia.md) · [Controles](../resultados/segunda-entrega/controles.json).

### Garantía y alcance

El teorema 4.1 de Karnin, Koren y Somekh acota el error de identificar el mejor brazo. Para $K=2^\ell$ brazos, con mejor brazo único, recompensas i.i.d. en cada brazo y $M$ muestras nuevas distribuidas por el algoritmo del artículo, la cota es $3\ell\exp[-M/(8H_2\ell)]$, con $H_2=\max_{i\ge2}i/\Delta_i^2$ y brechas $\Delta_i$ ordenadas. El modo guía puntúa con prefijos reutilizados de un lote finito. El mejor candidato en el lote completo puede quedar eliminado si rindió mal en su primer prefijo. Los controles certifican el conteo y el comportamiento del modo guía. [Karnin, Koren y Somekh, 2013](https://proceedings.mlr.press/v28/karnin13.pdf).

### Medición en CPU

Los dos controles sintéticos usan la semilla 20261205, $n_0=1$, $n=100$ y una bitácora en memoria. El conteo observado en el historial coincide con la fórmula y con el contador bruto. El tiempo cubre el Medidor y la búsqueda.

| Niveles del LLM | Candidatos | Evaluaciones brutas | Consultas únicas | Tiempo de pared |
| --- | ---: | ---: | ---: | ---: |
| 0,0 | 32.768 | 280.376 | 140.288 | 7,50 s |
| 0,0 / 0,3 / 0,7 | 98.304 | 841.428 | 420.864 | 24,89 s |

S5 usó tres repeticiones por tamaño, semilla fija 20261205 y ejecuciones secuenciales en CPU. Se usó la mediana del tiempo de pared, desde la creación del Medidor hasta el retorno de la búsqueda. Incluye preparar el pool dentro de la búsqueda, barajar, puntuar en el simulador, mantener la caché y la bitácora en memoria y producir el historial y la decisión. La creación previa del catálogo, el lote, el simulador y el generador aleatorio, así como la verificación posterior, el ajuste, las figuras y la escritura en disco, quedaron fuera del cronómetro. El simulador mide el proceso en CPU, como un túnel de viento para la búsqueda.

Se conservaron las tres temperaturas y $n_0=1$. Primero se varió $C_0$ entre 384 y 98.304 con $n=100$. Después se varió $n$ entre 4 y 64 con $C_0=384$. El ajuste usa $T_{\mathrm{bruto}}$ porque cada ronda vuelve a procesar su prefijo. Cada corrida también confirmó $T_{\mathrm{único}}$ contra el Medidor. Para 98.304 candidatos se registraron 841.428 evaluaciones brutas, 420.864 consultas únicas y una mediana de 13,325 s.

Al variar el catálogo, ambos ajustes obtienen $R^2>0{,}999$, aunque el mayor tamaño domina el rango de tiempos. El intercepto negativo produce una predicción negativa para el catálogo menor, así que el ajuste afín sirve para describir la escala observada con cautela. Al variar el lote, el ajuste proporcional da $R^2=-0{,}523$ y el afín $0{,}869$. Con catálogo fijo, enumerar y ordenar candidatos cuesta incluso con pocos datos. La caché también cambia el costo por evaluación bruta. La mediana de $n=16$ supera la de $n=32$ y sus rangos se solapan. Con tres réplicas, ese descenso puede responder a variabilidad de la medición. [Mediciones por réplica](../resultados/segunda-entrega/s5_mediciones.csv) · [Medianas y residuos](../resultados/segunda-entrega/s5_medianas.csv).

![Tiempo de eliminación sucesiva al variar el catálogo o el lote. El panel del catálogo usa una escala simétrica logarítmica para mostrar la predicción negativa. Los puntos son medianas y las barras muestran los extremos de las tres réplicas.](figuras/s5_halving.png)

## 6. Coordenadas con recocido simulado

### Tamaño de entrada

Con temperatura del LLM fija, el catálogo tiene $K=\prod_i k_i$ configuraciones y el lote contiene $n$ instancias. Los dos recorridos reciben una configuración inicial, un prefijo $n_0$, el presupuesto $B$ y semillas fijas. Coordenadas usa un máximo de pasadas $P$. Recocido usa un máximo de propuestas $I$, un parámetro inicial $\tau_0>0$ y un factor $0<\alpha<1$. En cada paso cambia una sola ranura. Si el vecino empeora la precisión en $\Delta<0$, lo acepta con probabilidad $\exp(\Delta/\tau)$, y luego actualiza $\tau\leftarrow\alpha\tau$. Aceptar un descenso puede abrir un paso hacia una cima más alta. $\tau$ gobierna esa decisión y la temperatura del LLM se mantiene fija en todo el recorrido. [Diseño S2](../resultados/segunda-entrega/comparacion_s2.json).

### Deducción de T(n)

1. Coordenadas mide la incumbente inicial en $n$ instancias. En cada ranura $i$, hasta $k_i-1$ alternativas requieren un prefijo nuevo y hasta $\min(2,k_i-1)$ finalistas necesitan $n-n_0$ instancias adicionales. Con un arranque y hasta $P$ pasadas, $T_{\mathrm{coord}}(n)\le n+P\sum_i[(k_i-1)n_0+\min(2,k_i-1)(n-n_0)]$. El Medidor aplica también $B$ y reutiliza los aciertos de la incumbente.
2. El recocido mide la configuración inicial sobre el prefijo. Cada propuesta usa ese mismo prefijo y la misma semilla. La precisión de la incumbente ya está disponible. Después de $j\le I$ propuestas se han pedido, como máximo, $(1+j)n_0$ evaluaciones de prefijo.
3. El algoritmo conserva la primera configuración que logra el máximo observado en el prefijo y reserva $n-n_0$ consultas para confirmarla. Si una propuesta nueva invade esa reserva, concluye el recorrido y confirma la mejor visita. Por tanto $T_{\mathrm{rec}}(n)\le\min(B,n+j n_0)\le\min(B,n+I n_0)$. En una corrida completa con bitácora inicialmente vacía, si se midieron $D$ configuraciones distintas, el costo exacto es $Dn_0+n-n_0$. El tiempo de CPU incluye generar propuestas, buscar en caché, puntuar los prefijos y confirmar. Con catálogo fijo, la administración de muestras procesa $O(n+I n_0)$ solicitudes de instancia. [Derivación](derivaciones/06-recocido.md).

### Contraejemplo de coordenadas

El control usa esta tabla PROVISIONAL de utilidades con dos ranuras variables. Cada unidad representa un tercio del lote de 60 instancias.

| | B1 | B2 |
| --- | ---: | ---: |
| A1 | 1 | 0 |
| A2 | 0 | 3 |

Desde $(A_1,B_1)$ los dos vecinos de un cambio valen 0, por lo que coordenadas conserva el valor 1. Enumerar la tabla prueba que $(A_2,B_2)$ es el óptimo global con valor 3. La traza de recocido con semilla 20261205 acepta un descenso a $(A_2,B_1)$, regresa al inicio y vuelve a aceptar el descenso. En la cuarta propuesta cambia la otra ranura y alcanza $(A_2,B_2)$. El control registra 180 consultas únicas para coordenadas y 240 para recocido. [Tabla y trazas](../resultados/segunda-entrega/controles.json).

Bajo las hipótesis del teorema de Hajek, un enfriamiento logarítmico $\tau_t=c/\log(1+t)$ converge en probabilidad al conjunto de óptimos globales si $c$ alcanza la profundidad crítica de la barrera. Aquí se usa enfriamiento geométrico, un horizonte finito y precisiones de un prefijo. La salida es la mejor visita según el prefijo, confirmada después en el lote completo. [Hajek (1988), por verificar](https://doi.org/10.1287/moor.13.2.311).

### Medición emparejada en CPU

S2 comparó 100 parejas en el simulador con $n=100$, γ = 0,15 y $B=3.736$ por método. Cada pareja compartió lote, orden, configuración inicial y semilla. La elección de τ₀ = 0,02, α = 0,90, $I=120$ y $n_0=50$ usó semillas de ajuste distintas de las semillas de evaluación. Se comparó la precisión esperada de la recomendación contra el óptimo esperado enumerado para cada simulador.

| Método | Precisión esperada media | Brecha media frente al óptimo | Consultas únicas medias |
| --- | ---: | ---: | ---: |
| Coordenadas | 20,859 % | 13,037 pp | 3.475,5 |
| Recocido | 20,750 % | 13,147 pp | 3.650,0 |

La diferencia media recocido menos coordenadas fue **−0,110 pp**, con **IC del 95 % [−1,266; 1,022] pp** por bootstrap emparejado. El intervalo incluye cero y el recocido quedó sin ventaja estadísticamente significativa en esta comparación. El recocido consumió más consultas en promedio. Para la semilla 20263000, el recocido completó 80 propuestas y midió 73 configuraciones distintas, de modo que usó $73\cdot50+50=3.700$ consultas. Esto concuerda con la fórmula para $D$ y respeta el tope. [Diseño, réplicas y resumen](../resultados/segunda-entrega/comparacion_s2.json).

En S5 se variaron las propuestas $I$ de 30 a 480 con $n_0=50$ y $n=100$. Todas las corridas completaron $I$. Para el ajuste se usó el costo exacto $T=Dn_0+n-n_0$, contando $D$ en el historial del prefijo. Se comprobaron también las solicitudes brutas $(1+I)n_0+n$. Las medianas fueron de 14,97 a 138,33 ms. El modelo afín obtiene $R^2=0{,}990$ y deja residuos positivos en ambos extremos y negativos en los tamaños centrales de 120 y 240 propuestas. A 480 propuestas hay 197 configuraciones distintas. Cada regreso a una configuración medida evita generar una nueva evaluación sintética, pero aún cuesta proponer, consultar la caché y registrar la decisión. Ese trabajo adicional es coherente con la curvatura de los residuos. [Mediciones por réplica](../resultados/segunda-entrega/s5_mediciones.csv) · [Medianas y residuos](../resultados/segunda-entrega/s5_medianas.csv).

![Tiempo del recocido por número de propuestas. Los puntos son medianas y las barras muestran los extremos de las tres réplicas.](figuras/s5_recocido.png)

## 7. Reparto uniforme con UCB1

### Tamaño de entrada

Se reciben $K$ configuraciones distintas, un lote común de $n$ instancias, una semilla y un presupuesto $B$ de consultas únicas. Imagine $K$ columnas con $n$ casillas por columna. Una consulta ocupa la siguiente casilla libre del candidato correspondiente. Uniforme reparte turnos iguales y UCB1 reasigna cada turno utilizando la evidencia acumulada. [Derivación del reparto](derivaciones/03-muestreo-y-asignacion.md).

### Deducción de T(n)

1. Con bitácora vacía, si se asignan $q$ instancias a cada candidato se exige $Kq\le B$ y $q\le n$. Uniforme elige el mayor entero posible, $q=\min(n,\lfloor B/K\rfloor)$, y usa $T_{\mathrm{unif}}(n)=Kq$ consultas. Agrega los aciertos en $O(K+Kq)$ operaciones con lote ya preparado y costo unitario por instancia.
2. UCB1 asigna un turno inicial a cada brazo. Luego escoge el mayor índice $\widehat a_c+\sqrt{2\ln(u)/q_c}$ entre los que aún tienen instancias nuevas. Aquí $u$ es el número de turnos ya asignados y $q_c$ es la muestra del brazo $c$. Cada turno añade una consulta hasta alcanzar $M=\min(B,Kn)$ y por tanto $T_{\mathrm{UCB1}}(n)=M$ si $B\ge K$. El escaneo de candidatos añade hasta $O(K(M-K))$ operaciones para asignar los turnos restantes. Ambos métodos preparan y barajan el lote en $O(n)$.
3. Si $B<K$, ambas políticas salen sin medir candidatos ni emitir una recomendación. Con $K\le B\le Kn$ y $B$ múltiplo de $K$, ambas gastan exactamente $B$. La recomendación final usa la mayor media observada.

### Garantía y alcance

En uniforme, la menor muestra es a lo sumo $\lfloor B/K\rfloor$ y a lo sumo $n$. Al igualar todas las muestras se alcanza la mayor muestra mínima posible y se minimiza el mayor radio individual de Hoeffding bajo independencia y un nivel de confianza por candidato fijo.

El teorema 1 de Auer, Cesa-Bianchi y Fischer da arrepentimiento acumulado esperado de orden $O(\log M)$ para UCB1 con un conjunto fijo de brazos, recompensas i.i.d. en $[0,1]$ y brechas positivas fijas. S3 recorre un lote finito sin reemplazo y mide la brecha de precisión esperada de la recomendación final frente a un óptimo de referencia, el arrepentimiento simple. El teorema suma las pérdidas de los turnos respecto al mejor brazo disponible. En S3 se evalúa una sola recomendación por corrida y la referencia es el óptimo enumerado de todo el espacio sintético. [Auer, Cesa-Bianchi y Fischer, 2002](https://doi.org/10.1023/A:1013689704352).

### Medición en CPU

S3 reunió 100 parejas por presupuesto con semilla base 20261205. En cada pareja, ambos métodos recibieron los mismos 8 candidatos, el mismo lote de 50 instancias sintéticas en el mismo orden y la misma semilla. Ambas políticas consumieron exactamente B consultas en cada repetición.

Para medir el arrepentimiento simple, se restó la precisión esperada de la recomendación a la del óptimo global enumerado del simulador. Para cada B, Δ es el arrepentimiento de UCB1 menos el de uniforme. El IC percentil del 95 % se obtuvo con 10.000 remuestreos de parejas completas, con semilla 20261205. Las brechas se expresan en puntos porcentuales (pp).

| B | Precisión uniforme (%) | Precisión UCB1 (%) | Arrep. uniforme (pp) | Arrep. UCB1 (pp) | Δ de arrep. e IC 95 % (pp) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 5,121 | 5,121 | 13,087 | 13,087 | 0,000 [0,000 a 0,000] |
| 32 | 5,697 | 5,726 | 12,512 | 12,482 | −0,029 [−0,079 a 0,000] |
| 64 | 6,931 | 6,951 | 11,277 | 11,258 | −0,020 [−0,094 a 0,053] |
| 128 | 8,139 | 8,192 | 10,069 | 10,017 | −0,053 [−0,180 a 0,064] |
| 256 | 8,553 | 8,724 | 9,655 | 9,484 | −0,171 [−0,431 a 0,009] |

![Arrepentimiento simple por presupuesto y diferencia emparejada. Las barras muestran IC bootstrap del 95 %.](figuras/s3_reparto.png)

Los arrepentimientos medios bajaron al aumentar B en ambos métodos. Todos los intervalos de Δ incluyen cero. En B = 16, ambas políticas coincidieron en las 100 parejas. En B = 32, cero es el límite superior. Los datos dejan sin demostrar una ventaja de UCB1 en la recomendación final. [Datos por repetición](../resultados/segunda-entrega/s3_reparto.csv) · [Resumen e intervalos](../resultados/segunda-entrega/s3_resumen.csv).

S5 mantuvo el pool de 8 candidatos y el lote de 50 instancias, y varió $B$ entre 16 y 256 sin calcular arrepentimiento. Las fórmulas exactas de ambas políticas se redujeron a $T=B$ y coincidieron con el Medidor y el historial en cada corrida. Para $B=256$, la mediana fue de 3,30 ms en uniforme y de 13,66 ms en UCB1. Uniforme procesa un lote por candidato y UCB1, después de inicializar los brazos, vuelve a escanear los candidatos por cada turno. Las dos políticas hacen el mismo número de consultas con distintos costos de administración. Con el pool fijo, ese escaneo crece proporcionalmente a los turnos adicionales. En uniforme el intercepto mejora $R^2$ de 0,867 a 0,999, en línea con el costo fijo de preparar el pool y el lote. [Mediciones por réplica](../resultados/segunda-entrega/s5_mediciones.csv) · [Medianas y residuos](../resultados/segunda-entrega/s5_medianas.csv).

![Tiempo de uniforme y UCB1 por presupuesto. Cada panel tiene su propia escala vertical. Los puntos son medianas y las barras muestran los extremos de las tres réplicas.](figuras/s5_reparto.png)

### Ajustes de tiempo de las tres piezas

Se ajustó por mínimos cuadrados sobre las cinco medianas de cada serie. Ambos modelos usan $R^2=1-\sum_i(t_i-\hat t_i)^2/\sum_i(t_i-\bar t)^2$. Un valor negativo indica más error que predecir siempre la media de esas medianas. Los coeficientes $c$ y $b$ están en microsegundos por unidad de $T$. El intercepto $a$ está en milisegundos y puede resultar negativo en un ajuste descriptivo sin restricción.

| Serie | $c$ | $R^2$ proporcional | $a$ | $b$ | $R^2$ afín |
| --- | ---: | ---: | ---: | ---: | ---: |
| Halving, varía $C_0$ | 15,793 | 0,99982 | −55,804 | 15,876 | 0,99990 |
| Halving, varía $n$ | 17,414 | −0,52252 | 22,473 | 7,786 | 0,86945 |
| Recocido | 13,163 | 0,98602 | −5,710 | 13,957 | 0,99044 |
| Uniforme | 13,770 | 0,86674 | 0,520 | 10,816 | 0,99903 |
| UCB1 | 54,478 | 0,99650 | 0,346 | 52,512 | 0,99898 |

Estos ajustes describen los tamaños medidos en el simulador de CPU. Su interpretación depende del trabajo que acompaña a cada unidad de $T$. [Coeficientes y R²](../resultados/segunda-entrega/s5_ajustes.csv).

## 8. Reproducibilidad y configuración archivada

Desde la raíz, el README indica los comandos, dependencias, semillas y carpetas de salida. Los controles de la segunda entrega ejecutan en CPU un evaluador sintético, con registros y tiempos por corrida. El verificador de entrega coteja con el archivado de la primera entrega. El lote visible queda reservado para validación. [Comandos](../README.md#controles-en-cpu) · [Guía](../docs/fuentes/Guia_Segunda_Entrega_ADAG_2026B_Resumen.md).

### Configuración congelada y validación

La entrega de GP01 para la semana 11 usa rol 5, estrategia 0, formato 0, estilo 1, cierre 3 y temperatura 0,0, según la configuración congelada. Es la mejor configuración encontrada en aquella búsqueda bajo presupuesto. Los experimentos sintéticos de esta entrega estudian las políticas de búsqueda y reparto. [Configuración archivada](../entrega.json).

El reinicio aleatorio de coordenadas queda PENDIENTE (run `f3-coordenadas`). Halving real, backtracking real y el pico de VRAM durante la generación siguen PENDIENTE (run `f5-final`). El barrido de tamaños en GPU queda PENDIENTE (run `f6-real-n`) y la evaluación privada del docente, PENDIENTE (run `evaluacion-f5`).

### Correcciones a la primera entrega

La formalización precisa la representación del evaluador y separa el tope de consultas del límite de memoria. La selección y la validación posteriores se pueden cotejar con sus registros de ejecución. La tabla identifica también las observaciones sobre el recorrido histórico cuyo respaldo primario sigue pendiente. [Correcciones y evidencia](../docs/CORRECCION_FEEDBACK.md).

## 9. Conclusiones

La eliminación sucesiva con temperatura reproduce los totales brutos de la guía. El conteo de consultas únicas describe el consumo que limita el Medidor. El contraejemplo prueba el estancamiento de coordenadas y muestra cómo recocido puede atravesar una barrera. En la comparación emparejada, el intervalo incluye cero y la ventaja de recocido queda sin demostrar. En S3, los intervalos de las 100 parejas por presupuesto incluyen cero. La ventaja de UCB1 en la selección final queda sin demostrar. S5 confirmó los conteos exactos por tamaño. El contraste de tiempos mostró que el trabajo por consulta depende de la política, de las visitas a caché y de los costos de preparar y ordenar candidatos. [Resumen S3](../resultados/segunda-entrega/s3_resumen.csv) · [Controles](../resultados/segunda-entrega/controles.json) · [Comparación S2](../resultados/segunda-entrega/comparacion_s2.json) · [Ajustes S5](../resultados/segunda-entrega/s5_ajustes.csv).
