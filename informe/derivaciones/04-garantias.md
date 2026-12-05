# Garantías de aproximación y aprendizaje

## Greedy por ranura en el modelo de cobertura

Cada opción $e$ cubre un conjunto $A_e$ de elementos de un universo $U$. La función $f(S)=|\bigcup_{e\in S} A_e|$ es monótona. Si un conjunto de opciones crece, va quedando menos universo nuevo por cubrir, como al colorear regiones superpuestas de un mapa. En efecto, la ganancia de $e$ es $|A_e\setminus\bigcup_{s\in S}A_s|$, que nunca crece al ampliar $S$. Esta es la propiedad de rendimientos decrecientes, o submodularidad.

Las opciones se dividen en ranuras disjuntas y son factibles los subconjuntos con a lo sumo una opción por ranura. Es un matroide de partición. El vacío cumple la restricción y todo subconjunto de un independiente también la cumple. Si un conjunto independiente tiene más elementos que otro, ocupa alguna ranura libre del menor, por lo que puede prestarle una opción.

1. Sea $S_i=\{g_1,\dots,g_i\}$ el conjunto obtenido al recorrer las ranuras en un orden fijo, eligiendo $g_i$ de máxima ganancia marginal exacta en la ranura $i$ con respecto a $S_{i-1}$. Sea $O=\{o_1,\dots,o_m\}$ una solución óptima, completada si hace falta por monotonía. Por la elección local, $\Delta(o_i\mid S_{i-1})\le f(S_i)-f(S_{i-1})$.
2. Partiendo de $S_m$, se agregan las opciones $o_i$ una a una. En cada paso el conjunto que ya está cubierto contiene $S_{i-1}$. Entonces, por submodularidad, el aumento del paso es a lo sumo $\Delta(o_i\mid S_{i-1})$. Una opción repetida añade cero.
3. Por monotonía y por la suma telescópica del paso anterior, $f(O)\le f(S_m\cup O)\le f(S_m)+\sum_i [f(S_i)-f(S_{i-1})]=2f(S_m)$, pues $f(\varnothing)=0$.

**Resultado.** $f(S_m)\ge f(O)/2$. Se evalúan exactamente $\sum_i k_i$ ganancias marginales, una por opción. Con conjuntos representados como vectores de tamaño $|U|$, evaluar todas las ganancias y mantener la unión toma $O(|U|\sum_i k_i)$ operaciones escalares. Fisher, Nemhauser y Wolsey (1978) dan el resultado general para el greedy de máxima ganancia factible sobre un matroide. La prueba anterior cubre el recorrido por orden fijo en esta partición. El resultado presupone cobertura como unión y ganancias exactas calculadas sobre prefijos crecientes. Coordenadas con reemplazos y filtro sobre prompts completos requiere un análisis propio. Referencia por verificar por el estudiante. [Fisher, Nemhauser y Wolsey, parte II](https://doi.org/10.1007/BFb0121195).

## Cobertura Máxima con restricción de cardinalidad

1. Dados $s$ conjuntos y un máximo de $q$ elecciones, el greedy toma en cada paso el conjunto que más elementos nuevos cubre. En una solución óptima hay a lo sumo $q$ conjuntos que, juntos, cubren al menos $f(O)-f(S_i)$ elementos aún por cubrir. Alguno añade al menos $(f(O)-f(S_i))/q$, y el greedy añade al menos ese valor.
2. El déficit después de un paso queda a lo sumo en $(1-1/q)$ veces el anterior. Después de $q$ pasos queda a lo sumo $(1-1/q)^q f(O)$. Como $1-x\le e^{-x}$, la fracción cubierta es al menos $1-(1-1/q)^q\ge1-1/e$.
3. La versión de decisión pregunta si $q$ conjuntos pueden cubrir al menos un umbral dado. Con umbral $|U|$ es la decisión de Cobertura de Conjuntos con límite $q$, de modo que resolver óptimamente Cobertura Máxima es NP-difícil. Feige (1998) prueba además la dureza de superar $1-1/e$ por una constante positiva salvo que $\mathrm P=\mathrm{NP}$.

**Resultado.** $f(S_q)\ge[1-(1-1/q)^q]f(O)$. Para $1\le q\le s$, escanear todos los conjuntos restantes en cada ronda pide exactamente $qs-q(q-1)/2$ ganancias y cuesta $O(qs|U|)$ en la representación por vectores. Referencias por verificar por el estudiante. [Nemhauser, Wolsey y Fisher, parte I](https://doi.org/10.1007/BF01588971) · [Feige, sección 5](https://doi.org/10.1145/285055.285059).

## Sequential Halving con presupuesto fijo

1. En el modelo estocástico del artículo, cada brazo produce recompensas i.i.d. acotadas en $[0,1]$. Con $K=2^\ell\ge2$ brazos ordenados por media, un mejor brazo único y brechas $\Delta_i=\mu_1-\mu_i$, se define $H_2=\max_{i=2,\dots,K}i/\Delta_i^2$.
2. El algoritmo del artículo reparte un presupuesto $T$ entre $\ell$ rondas. Con $C_r$ supervivientes en la ronda $r$, toma $\lfloor T/(C_r\ell)\rfloor$ observaciones nuevas de cada uno y ordena por las medias de esa ronda. Si el mejor se elimina, suficientes brazos con brecha positiva tuvieron medias observadas superiores. La prueba combina Hoeffding para cada comparación, Markov para el número de comparaciones adversas y una unión sobre las rondas.
3. El proyecto usa medias de prefijos acumulados y un tope de instancias compartidas, y puede terminar antes de que el presupuesto del artículo se distribuya. La probabilidad del teorema pertenece al esquema de muestreo del artículo.

**Resultado.** El teorema 4.1 da $\Pr(\mathrm{error})\le3\ell\exp[-T/(8H_2\ell)]$. Para asegurar que esta cota sea a lo sumo $\delta$, basta $T\ge\lceil8H_2\ell\ln(3\ell/\delta)\rceil$ en el régimen del teorema, del orden de $O(H_2\log K\log(\log K/\delta))$. Referencia por verificar por el estudiante. [Karnin, Koren y Somekh (2013), algoritmo 2 y teorema 4.1](https://proceedings.mlr.press/v28/karnin13.pdf).

## UCB1 y arrepentimiento acumulado

1. Para el modelo estocástico del artículo, cada brazo $i$ produce recompensas i.i.d. en $[0,1]$ con media $\mu_i$. Si $\Delta_i=\mu^\star-\mu_i$, cada turno dedicado a $i$ añade $\Delta_i$ al arrepentimiento acumulado esperado. Con $M_i(T)$ turnos dedicados a $i$ de un total de $T$, queda $\mathbb E[R_T]=\sum_i\Delta_i\mathbb E[M_i(T)]$.
2. El índice de UCB1 añade un radio decreciente a la media. El análisis del artículo acota con Hoeffding las ocasiones en que un brazo inferior sigue superando al mejor tras haber sido suficientemente muestreado. El teorema combina esa cuenta con la identidad del paso 1.
3. La métrica del proyecto es el arrepentimiento simple $a^\star-a_{\hat c}$ al recomendar una configuración. El uso de un lote finito compartido y de ese criterio de salida requiere evaluar por separado el desempeño del procedimiento.

**Resultado.** El teorema 1 acota $\mathbb E[R_T]$ por $8\sum_{\Delta_i>0}\ln(T)/\Delta_i+(1+\pi^2/3)\sum_i\Delta_i$. Para un conjunto fijo de brazos con brechas positivas fijas, la cota es $O(\log T)$. Referencia por verificar por el estudiante. [Auer, Cesa-Bianchi y Fischer (2002), teorema 1](https://people.eecs.berkeley.edu/~russell/classes/cs294/s11/readings/Auer%2Bal%3A2002.pdf).
