# Tamaño de entrada, evaluador y backtracking

## Entrada y costo del evaluador

1. Sean $m$ ranuras, $k$ opciones por ranura y $n$ instancias de búsqueda. Un prompt se arma como un menú con una elección por sección. El principio multiplicativo da $|C|=\prod_{i=1}^{m}k_i$ y, con $k_i=k$, $|C|=k^m$.
2. El catálogo se representa por sus opciones, sin materializar las tuplas. Si $L_{ij}$ es el tamaño de la opción $j$ de la ranura $i$ y $D_\ell$ el tamaño de la instancia $\ell$ con sus reglas, la entrada explícita cuesta $\Theta(\sum_{i,j}(1+L_{ij})+\sum_{\ell=1}^n(1+D_\ell)+\log(B+1))$ unidades de codificación en un formato con delimitadores y presupuesto en binario. Con longitudes acotadas y campos de longitud positiva, se reduce a $O(mk+n+\log(B+1))$. El espacio de tuplas puede crecer exponencialmente aun con un catálogo compacto.
3. Para una configuración $c$ y un lote $J$ evaluado desde cero, sea $A(c,x)$ el tiempo de armar y tokenizar el prompt, $G(c,x)$ el de generación y $V(c,x)$ el de comprobar la respuesta y registrar el resultado. En un modelo secuencial con agregación constante por instancia, $T_{\mathrm{eval}}(c,J)=h+\sum_{x\in J}(A(c,x)+G(c,x)+V(c,x)+a)$, donde $h$ es el costo fijo de preparar el lote y $a$ la agregación por instancia. Si cada sumando se acota por $g$, el tiempo es $O(h+|J|g)$. El procesamiento por lotes en GPU cambia el tiempo de generación efectivo y se mide por separado. El tope de memoria del oráculo y el presupuesto de consultas $B$ usan unidades distintas.

**Resultado.** $Q_{\mathrm{eval}}(c,J)=|J|$ consultas con un lote de pares nuevos y semilla fija. Con caché se cuenta el subconjunto de pares nuevos. $T_{\mathrm{eval}}=O(h+|J|g)$ en el modelo secuencial.

## Árbol de prefijos

1. La raíz representa el prefijo vacío. A profundidad $d$ se han fijado $d$ decisiones, por lo que hay $k^d$ nodos. Es como recorrer un índice con entradas cada vez más específicas.
2. Las hojas son las $k^m$ configuraciones completas. Los internos, incluida la raíz para $m>0$, son $\sum_{d=0}^{m-1}k^d$. Para $k>1$, al restar esa suma de la misma suma multiplicada por $k$ queda $k^m-1$. Por tanto, hay $(k^m-1)/(k-1)$ internos y $(k^{m+1}-1)/(k-1)$ nodos en total. Para $k=1$ hay $m$ internos y una hoja.
3. Backtracking mide la raíz de cada temperatura, los prefijos y las hojas. Sin poda, y con bitácora vacía y presupuesto suficiente, cada nodo distinto usa $n$ consultas. Si se evalúa una incumbente inicial incluida en el árbol, sus consultas se reutilizan al visitar esa hoja. Con opciones heterogéneas, el número de nodos a profundidad $d$ es $\prod_{i=1}^d k_i$, con producto vacío igual a uno.
4. Bajo HMD, el prefijo acota por arriba los aciertos de toda extensión en el mismo lote y con la misma semilla. Si la cota es a lo sumo el valor de la incumbente, ningún descendiente puede mejorarla. Con presupuesto suficiente eso prueba el óptimo del lote. Sin HMD, la enumeración sin poda sigue siendo exacta para ese lote. Un corte por presupuesto devuelve la mejor hoja conocida si se ha medido alguna.
5. Para $k\ge2$, $N=(k^{m+1}-1)/(k-1)<k^m k/(k-1)\le2k^m$. Tres temperaturas multiplican por tres tanto el número de hojas como el de nodos evaluados. Se pasa de $32\,768$ a $98\,304$ hojas. Los costos de $3\,744\,900$ y $11\,234\,700$ consultas, respectivamente, son cálculos teóricos con $n=100$. [Cálculos ejecutados en CPU](../../resultados/f4-teoria/calculos.json).

**Resultado.** Con $t$ temperaturas, $T_{\mathrm{bt}}=tnN$, que es $O(tk^m n)$ para $k\ge2$ y $O(t(m+1)n)$ para $k=1$. El tiempo secuencial de evaluación es $O(tN(h+ng))$. Ordenar los hijos por precisión añade a lo sumo $O(tN(1+\log k))$ comparaciones y visitas bajo un modelo de operaciones unitarias sobre los estados.
