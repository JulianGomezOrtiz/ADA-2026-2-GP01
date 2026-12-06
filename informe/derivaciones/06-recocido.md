# Recocido simulado como variante de coordenadas

## Entrada y recorrido

Sea $n$ el número de instancias de búsqueda, $m$ el número de ranuras, $k_i$ el número de opciones de la ranura $i$ y $K=\prod_{i=1}^{m}k_i$ el número de configuraciones a temperatura fija del LLM. El recocido usa un prefijo de $n_0$ instancias, con $1\le n_0\le n$, hasta $I$ iteraciones y un presupuesto $B$ en consultas únicas. El parámetro de enfriamiento inicial es $\tau_0>0$ y su factor cumple $0<\alpha<1$. La semilla del generador fija el orden del lote, las propuestas y los sorteos de aceptación. La semilla del Medidor fija la evaluación de cada par configuración–instancia.

El estado es la tupla de opciones de las cinco ranuras. Se elige al azar una ranura con alternativas y después una opción distinta a la actual para esa ranura. Ambas configuraciones se comparan sobre el mismo prefijo. Si $\Delta$ es la precisión del vecino menos la de la incumbente, el vecino se acepta cuando $\Delta\ge 0$. Si $\Delta<0$, se acepta con probabilidad $\exp(\Delta/\tau)$. Después de cada paso se aplica $\tau\leftarrow\alpha\tau$. Es como explorar un relieve a pie. Aceptar un descenso puede abrir el paso hacia una cima más alta, y con cada paso disminuye la probabilidad de aceptar el mismo descenso.

La búsqueda guarda la primera configuración con el máximo de aciertos observado en el prefijo. Una propuesta que mejora ese máximo también mejora a la incumbente y se acepta. Al terminar, el Medidor evalúa la configuración guardada sobre el lote completo y el algoritmo devuelve esa precisión confirmada.

## Deducción de $T(n)$ en consultas

1. La configuración inicial requiere como máximo $n_0$ consultas. A partir de esa evaluación ya se conoce la precisión de la incumbente en el prefijo.
2. En el paso $t$ se solicita una sola evaluación, la del vecino. El mismo prefijo y la misma semilla siguen vigentes. Si se acepta el vecino, su evaluación pasa a ser la de la incumbente. Si se rechaza, se conserva la evaluación anterior. El paso añade hasta $n_0$ consultas y, si el vecino ya estaba medido, el Medidor recupera sus datos.
3. Si se completan $j\le I$ pasos, se gastan como máximo $n_0+j n_0$ consultas en la búsqueda. La cota planeada antes de ejecutar es $n_0+I n_0$.
4. El lote completo de la mejor visita incluye el prefijo ya evaluado. De los $n$ pares solicitados en la confirmación final, faltan para generar como máximo $n-n_0$. Antes de autorizar cada reserva nueva del prefijo, el Medidor exige saldo para la reserva y conserva un margen de $n-n_0$. Si el vecino necesita más consultas que las disponibles tras descontar el margen, se termina el recorrido y se confirma la mejor visita. En una bitácora nueva, $B<n$ impide iniciar y se devuelven cero consultas y ninguna configuración.
5. Al sumar los dos consumos en una corrida completa queda

   \[
   T(n;j)\le\min\{B,\ n_0+j n_0+(n-n_0)\}=\min\{B,\ n+j n_0\}\le\min\{B,\ n+I n_0\}.
   \]

   En una corrida desde cero se puede obtener el costo exacto si se cuentan las $D$ configuraciones distintas medidas en el prefijo, incluyendo la inicial. Cada vez que aparece una nueva configuración se añaden $n_0$ pares y la confirmación añade $n-n_0$. Así, $T(n)=Dn_0+n-n_0$ y $D\le\min\{K,1+j\}$. Si se reanuda desde la misma bitácora, se reproducen las decisiones con las semillas fijadas y se reutilizan los pares confirmados.

La cota está en consultas. La cota de solicitudes brutas, que incluye pares de caché, es $n+(1+j)n_0$. Con $m$ y $k_i$ fijos, el número de instancias procesadas por la administración de lotes es $O(n+I n_0)$. El tiempo por consulta depende del evaluador y la bitácora. La medición por tamaños corresponde a S5.

## Contraejemplo PROVISIONAL y garantía

La tabla provisional del control fija tres ranuras y varía dos. Sus cuatro utilidades son $u(A_1,B_1)=1$, $u(A_1,B_2)=0$, $u(A_2,B_1)=0$ y $u(A_2,B_2)=3$. El evaluador representa cada unidad como un tercio del lote de 60 instancias. Los dos vecinos de $(A_1,B_1)$ tienen utilidad cero. Coordenadas conserva $(A_1,B_1)$ y termina sin mejora. El valor global es 3 por enumeración de las cuatro celdas. Con la semilla `20261205`, el recocido acepta un descenso y llega a $(A_2,B_2)$ en la cuarta propuesta. [Control y trazas](../../resultados/segunda-entrega/controles.json).

**Hajek (1988), por verificar.** Para un paisaje finito que cumple las hipótesis del teorema, un enfriamiento logarítmico $\tau_t=c/\log(1+t)$ permite convergencia en probabilidad al conjunto de óptimos globales si $c$ alcanza la profundidad crítica de la barrera. Con el enfriamiento geométrico, el presupuesto finito y la estimación sobre un prefijo de esta implementación, alcanzar el óptimo global carece de garantía. Su resultado es la mejor configuración encontrada y confirmada. En el contraejemplo, la tabla prueba que la configuración alcanzada también es globalmente óptima. [Cooling Schedules for Optimal Annealing](https://doi.org/10.1287/moor.13.2.311).

## Comparación emparejada en CPU

Se usó el perfil real del simulador ($k=8$, $m=5$, $n=100$), con $\gamma=0{,}15$ para incluir interacción entre ranuras, temperatura del LLM 0,0 y $B=3.736$ para cada método. Cada pareja compartió simulador, configuración inicial, orden del lote y semilla de consulta. El óptimo esperado de cada pareja se obtuvo por enumeración de todo el espacio y sirvió para medir la brecha absoluta tras ambas búsquedas. [Diseño y réplicas](../../resultados/segunda-entrega/comparacion_s2.json).

Se probaron 16 combinaciones de $\tau_0$, $\alpha$, $I$ y $n_0$ con las ocho semillas de ajuste `20262000` a `20262007`. Se eligió la mayor precisión esperada media y el menor consumo medio en caso de empate. Ganó $\tau_0=0{,}02$, $\alpha=0{,}90$, $I=120$ y $n_0=50$. Coordenadas usó $n_0=50$ y hasta dos pasadas. El piloto estimó 29,1 s para el barrido y la comparación. Las 100 semillas de evaluación fueron `20263000` a `20263099`. El intervalo percentil usa 10.000 remuestreos con semilla `20264000`, tomando con reemplazo diferencias de parejas completas. [Ajuste, piloto y bootstrap](../../resultados/segunda-entrega/comparacion_s2.json).

| Método | Precisión esperada media | Brecha media frente al óptimo | Consultas medias |
|---|---:|---:|---:|
| Coordenadas | 20,859 % | 13,037 pp | 3.475,5 |
| Recocido | 20,750 % | 13,147 pp | 3.650,0 |

El óptimo esperado medio fue 33,896 %. La diferencia media recocido menos coordenadas fue −0,110 pp, con IC del 95 % de [−1,266, 1,022] pp. El intervalo incluye cero y el recocido usó más consultas en promedio. [Resumen](../../resultados/segunda-entrega/comparacion_s2.json).

Con los parámetros elegidos, la cota previa al tope fue $100+120\cdot50=6.100$ consultas. El recocido usó entre 2.800 y 3.700 de las 3.736 disponibles, con 50 consultas nuevas de confirmación en cada pareja. En la semilla `20263000` completó 80 propuestas. La cota de esa corrida antes del tope fue $100+80\cdot 50=4.100$. Midió 73 configuraciones distintas en el prefijo, para $73\cdot50=3.650$ consultas de búsqueda, y confirmó con 50 más, para 3.700. Las repeticiones de vecinos explican la diferencia con la cota por iteraciones. [Costos medidos por réplica](../../resultados/segunda-entrega/comparacion_s2.json).

Para reproducir la comparación, ejecutar `python scripts/exp_recocido.py` en la raíz. Agregar `--reanudar` para continuar a partir de las parejas ya guardadas en el JSON. El control individual se ejecuta con `python scripts/controles.py recocido` y el conjunto completo con `python scripts/controles.py`. Se pueden guardar en otra carpeta mediante `--salida`.
