# Eliminación sucesiva según la guía de segunda entrega

## Tamaño de entrada y costo por ronda

1. Cada configuración fija cinco ranuras de ocho opciones y una temperatura. Con $t$ temperaturas, el tamaño del espacio es $C_0=8^5t$. El lote de búsqueda contiene $n$ instancias y el prefijo inicial tiene longitud $n_0$.
2. Como en una eliminatoria, se comparan los $C_r$ candidatos de la ronda $r$ antes de conservar la mitad superior, redondeada hacia arriba. De $C_{r+1}=\lceil C_r/2\rceil$ se obtiene $C_r=\lceil C_0/2^r\rceil$. En cada paso, $\lceil\lceil x\rceil/2\rceil\le b$ para un entero $b$ equivale a $x\le 2b$, lo que permite aplicar el redondeo una sola vez al final.
3. Se ejecutan $R=\lfloor\log_2 C_0\rfloor$ rondas, de $r=0$ a $R-1$. Cada candidato se mide con un prefijo de longitud $n_r=\min(n_0\,2^r,n)$. Al alcanzar $n$, las rondas restantes conservan ese tamaño. La mejor configuración encontrada sale de la última ronda evaluada. Con $C_0=1$, se selecciona la única configuración sin estimar su precisión.
4. Cada ronda solicita $C_rn_r$ evaluaciones de instancia. El costo bruto completo es $T=\sum_{r=0}^{R-1}C_rn_r$. Sea $r^*=\lceil\log_2(n/n_0)\rceil$ y $j=\min(R,r^*)$. Las primeras $j$ rondas aportan $n_0\sum_{r=0}^{j-1}2^r\lceil C_0/2^r\rceil$. Las demás aportan $n\sum_{r=j}^{R-1}\lceil C_0/2^r\rceil$.
5. Si $C_0=c\,2^a$, para $r\le a$ se tiene $C_r=c\,2^{a-r}$. Cuando $j\le a+1$, cada una de las primeras $j$ rondas cuesta $C_0n_0$. Así, $T=jC_0n_0+n\sum_{r=j}^{R-1}C_r$. En los dos controles se cumple $R-1\le a$, por lo que también se puede sumar la cola como una serie geométrica.

## Control con una temperatura

1. Con $t=1$, $C_0=8^5=2^{15}=32\,768$ y $R=15$. Con $n_0=1$ y $n=100$, se cumple $2^6=64<100<2^7=128$, así que $r^*=j=7$.
2. Las rondas $0$ a $6$ cuestan $7\cdot32\,768=229\,376$ evaluaciones brutas.
3. Las rondas $7$ a $14$ tienen $2^8,2^7,\ldots,2^1$ candidatos y usan 100 instancias por candidato. Aportan $100(2^9-2)=51\,000$ evaluaciones brutas.
4. Al sumar los dos tramos se obtiene $T=229\,376+51\,000=280\,376$.

## Control con tres temperaturas

1. Con $t=3$ para $0.0$, $0.3$ y $0.7$, $C_0=3\,2^{15}=98\,304$. Como $2^{16}\le C_0<2^{17}$, se ejecutan $R=16$ rondas. El prefijo inicial y el lote son los mismos, por lo que $r^*=j=7$.
2. Las rondas $0$ a $6$ cuestan $7\cdot98\,304=688\,128$ evaluaciones brutas.
3. Las rondas $7$ a $15$ tienen $3\,2^8,3\,2^7,\ldots,3\,2^0$ candidatos. Aportan $100\cdot3(2^9-1)=153\,300$ evaluaciones brutas.
4. Al sumar los tramos se obtiene $T=688\,128+153\,300=841\,428$. De los tres candidatos de la última ronda sobreviven dos. La búsqueda devuelve el primero según la clasificación de esa ronda.

## Evaluaciones brutas y consultas únicas

La evaluación bruta cobra el prefijo completo en cada ronda. El Medidor reserva cada triple de configuración, instancia y semilla como un tiquete. El presupuesto $B$ limita esos triples únicos. Con orden y semilla fijos y una bitácora vacía, las consultas únicas son $\sum_{r=0}^{R-1}C_r(n_r-n_{r-1})$, con $n_{-1}=0$. Al alcanzar el tope del lote, las rondas posteriores reutilizan las consultas ya confirmadas.

Con temperatura positiva, cambiar la semilla origina otra consulta para la misma configuración e instancia. Los controles sintéticos de CPU usan una sola semilla en el simulador, el orden del lote y el Medidor. Las reservas sintéticas se mantienen en memoria durante cada control. El JSON guarda el tiempo de pared, la mejor configuración encontrada, los dos conteos y la traza de las rondas. [Evidencia de los controles](../../resultados/segunda-entrega/controles.json).
