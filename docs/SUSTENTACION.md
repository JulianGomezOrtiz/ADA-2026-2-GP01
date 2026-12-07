# Sustentación del Proyecto Oráculo · ADAG1 · GP01

## Guion para la etapa grupal

1. Defina el objetivo de precisión y el presupuesto $B$. Cada generación requiere un triple de configuración, instancia y semilla. El Medidor registra el triple como un tiquete antes de llamar al evaluador y recupera sus aciertos si se repite.
2. Dibuje la reducción de Cobertura Máxima y explique qué prueba el backtracking completo.
3. Declare el emparejamiento. Escriba en la pizarra el tamaño del catálogo y reconstruya los dos controles de eliminación sucesiva.
4. Dibuje la tabla del contraejemplo PROVISIONAL. Recorra el primer descenso que acepta el recocido. Después interprete el intervalo de la comparación emparejada.
5. Dibuje las columnas de turnos para uniforme y UCB1. Explique el presupuesto, el arrepentimiento simple y los intervalos emparejados de S3.
6. Ejecute los controles que solicite el docente y entregue el JSON generado con semilla, resultado, tiempos y trazas. [Comandos](../README.md#controles-en-cpu) · [Cambios para la etapa individual](CAMBIOS_RAPIDOS.md).

## Reducción desde Cobertura Máxima

**¿Cuál es la entrada de origen?** Un universo explícito $U$, conjuntos $S_1,\ldots,S_p$, un límite de $q$ conjuntos y un umbral $u$. La pregunta es si la unión de hasta $q$ conjuntos cubre al menos $u$ elementos.

**¿Cómo se construye una instancia de Oráculo?** Crear una instancia por elemento de $U$ y $q'=\min(q,p)$ ranuras. Cada ranura tiene una opción por conjunto y una opción vacía. El evaluador exacto recibe una tabla de bits. Cada opción tiene un uno para cada elemento de su conjunto. Una instancia cuenta como acierto si alguna de las opciones elegidas tiene uno, como al superponer láminas que cubren puntos de un mapa. Se conserva el umbral $u$. Si $q'=0$, basta comparar el umbral con la unión vacía y emitir una instancia constante con esa respuesta.

**¿Por qué vale en ambos sentidos?** Una cobertura de hasta $q$ conjuntos se convierte en una configuración poniendo un conjunto en cada ranura y rellenando con opciones vacías. Los aciertos corresponden exactamente a los elementos cubiertos. Si una configuración alcanza $u$ aciertos, se quitan las opciones vacías y los duplicados. Quedan a lo sumo $q'\le q$ conjuntos y la unión cubre los mismos elementos.

**¿Por qué es polinomial y qué demuestra?** La tabla tiene $q'(p+1)|U|$ bits. Acotar $q'$ por el número explícito de conjuntos mantiene el tamaño polinomial incluso si $q$ se escribe en binario. El certificado elige una opción por ranura. Verificarlo requiere hacer la disyunción de los bits elegidos para cada instancia y comprobar el umbral. La decisión es NP-completa para esa familia de evaluadores exactos explícitos. Un optimizador que devuelve el máximo de aciertos resolvería la decisión comparando ese valor con $u$. [Demostración en el informe](../informe/informe.md#3-np-dureza-del-modelo-exacto-generalizado).

**¿Cuándo se prueba un óptimo con backtracking?** Con $k$ opciones en cada una de $m$ ranuras, a profundidad $d$ hay $k^d$ nodos. Sumar la serie da $(k^{m+1}-1)/(k-1)$ nodos para $k>1$. Sin poda se evalúan $n$ instancias por nodo. Con poda, se puede saltar un subárbol si una cota superior válida para sus hojas queda a lo sumo en el puntaje incumbente. Si se agota el presupuesto antes de certificar todas las ramas, la incumbente es la mejor hoja encontrada. [Derivación](../informe/derivaciones/01-entrada-y-backtracking.md).

## Preguntas de la segunda entrega

### Emparejamiento y unidades

**¿Qué variante recibe cada algoritmo y por qué?** Eliminación sucesiva recibe temperatura del LLM porque la guía permite contar directamente el efecto de ampliar el catálogo. Coordenadas recibe recocido simulado porque ambos exploran vecinos de una ranura y el recocido puede aceptar un descenso. Reparto uniforme recibe UCB1 porque la comparación observa qué cambia cuando los turnos se reasignan según aciertos e incertidumbre. El equipo tiene un integrante y backtracking sirve de referencia exacta.

**¿Qué diferencia hay entre las dos temperaturas?** La temperatura del LLM forma parte de la configuración y modifica la generación de texto. $\tau$ es un parámetro de la regla de aceptación del recocido y se reduce mediante $\alpha$. Cambiar $\tau$ modifica el recorrido. Cambiar la temperatura del LLM crea otro candidato.

### Controles de eliminación sucesiva

**¿De dónde sale el total de 280.376?**

1. Cinco ranuras de ocho opciones y una sola temperatura producen $C_0=8^5=2^{15}=32\,768$. El modo guía ejecuta $R=\lfloor\log_2 C_0\rfloor=15$ rondas, numeradas de 0 a 14 para el cálculo.
2. En cada ronda quedan $C_r=2^{15-r}$ candidatos. Partimos de $n_0=1$ y se evalúan $n_r=\min(2^r,100)$ instancias por candidato. Como $64<100<128$, las rondas 0 a 6 usan la potencia de dos y las siguientes mantienen 100.
3. Durante las primeras siete rondas, $C_r n_r=2^{15-r}2^r=32\,768$. Se acumulan $7\cdot32\,768=229\,376$ evaluaciones brutas.
4. En las rondas 7 a 14 quedan $256+128+\cdots+2=2^9-2=510$ candidatos acumulados. Cada uno recibe 100 instancias. Son $51\,000$ evaluaciones brutas adicionales.
5. La suma es $229\,376+51\,000=\mathbf{280\,376}$. [Traza](../resultados/segunda-entrega/controles.json).

**¿De dónde sale el total de 841.428?**

1. Cada combinación de las cinco ranuras ahora admite las temperaturas 0,0, 0,3 y 0,7. Así $C_0=3\cdot2^{15}=98\,304$. Como $2^{16}\le98\,304<2^{17}$, hay 16 rondas, de 0 a 15.
2. En las rondas 0 a 6, $C_r n_r=3\cdot2^{15-r}\cdot 2^r=98\,304$. Acumulamos $7\cdot98\,304=688\,128$ evaluaciones brutas.
3. En las rondas 7 a 15 se evalúan $3(256+128+\cdots+1)=3(2^9-1)=1\,533$ candidatos acumulados. Cada uno recibe 100 instancias, para $153\,300$ evaluaciones brutas más.
4. La suma es $688\,128+153\,300=\mathbf{841\,428}$. En la última ronda se miden tres candidatos y sobreviven dos tras redondear la mitad hacia arriba. La clasificación de esa ronda decide cuál se devuelve. [Traza](../resultados/segunda-entrega/controles.json).

**¿Cuántas consultas únicas carga el Medidor y por qué?** Los dos controles ejecutaron 140.288 y 420.864 consultas únicas, respectivamente. Al sobrevivir una configuración ya tiene medido el prefijo anterior con la misma semilla. Su ronda añade solo $n_r-n_{r-1}$ instancias nuevas, con $n_{-1}=0$. Una vez lleno el lote siguen las rondas y el conteo bruto, pero ningún superviviente necesita instancias nuevas. Cambiar solo el desempate cambia qué configuraciones avanzan. Con el mismo número de candidatas por ronda, los totales de un control completo se conservan. [Derivación](../informe/derivaciones/05-halving-guia.md) · [Controles](../resultados/segunda-entrega/controles.json).

### Coordenadas y recocido

**¿Por qué coordenadas se queda en 1?** En la tabla PROVISIONAL, $(A_1,B_1)$ vale 1, $(A_1,B_2)$ y $(A_2,B_1)$ valen 0 y $(A_2,B_2)$ vale 3. Desde $(A_1,B_1)$, un cambio aislado solo lleva a un cero. Coordenadas conserva la incumbente y se detiene. El 3 es óptimo global por enumeración de toda la tabla. Con la semilla del control, recocido acepta el descenso a $(A_2,B_1)$, vuelve al inicio, repite el descenso y en la cuarta propuesta cambia a $B_2$. La traza permite seguir cada sorteo. [Contraejemplo y trazas](../resultados/segunda-entrega/controles.json).

**¿Cómo se acota el gasto del recocido?** La inicial cuesta hasta $n_0$ consultas nuevas. Cada propuesta usa el mismo prefijo y agrega hasta $n_0$. La confirmación requiere como máximo las $n-n_0$ instancias que faltan. Se aparta ese saldo antes de medir cada propuesta. En total, $T(n)\le\min(B,n+In_0)$. Con bitácora vacía y $D$ configuraciones distintas evaluadas en el prefijo, el gasto exacto es $Dn_0+n-n_0$. El descenso aceptado explica el éxito en la tabla. Llegar al óptimo global en un paisaje general con este horizonte geométrico finito carece de garantía. [Derivación del recocido](../informe/informe.md#6-coordenadas-con-recocido-simulado).

**¿Qué mostró la comparación emparejada?** En las 100 parejas, la diferencia media de precisión esperada recocido menos coordenadas fue **−0,110 pp**, con **IC del 95 % [−1,266; 1,022] pp**. El intervalo incluye cero. El recocido quedó sin ventaja estadísticamente significativa en esta comparación. El resultado tampoco demuestra equivalencia. Recocido usó en promedio 3.650,0 consultas y coordenadas 3.475,5. En cada pareja se mantuvieron iguales lote, orden, configuración inicial, semilla y $B$. El bootstrap remuestreó diferencias de parejas completas. [Comparación](../resultados/segunda-entrega/comparacion_s2.json).

### Uniforme y UCB1

**¿Cómo deduce el costo de cada método?** Dibuje $K$ columnas de $n$ casillas por brazo. En uniforme, si cada uno recibe $q$ turnos, $Kq\le B$ y $q\le n$. Luego $q=\min(n,\lfloor B/K\rfloor)$ y el costo total es $Kq$. UCB1 comienza con uno por brazo. Después llena una casilla por turno hasta alcanzar $\min(B,Kn)$. Si $B<K$, ambas políticas terminan sin medir todo el pool ni recomendar un brazo.

**¿Cómo escoge UCB1 un turno y qué prueba su garantía?** El índice suma la media de cada brazo y $\sqrt{2\ln(u)/q_c}$, con $u$ turnos asignados y $q_c$ turnos del brazo. El segundo término hace que candidatos poco medidos reciban oportunidades de exploración. Para recompensas i.i.d. acotadas por brazo y brechas fijas, el teorema acota el arrepentimiento acumulado esperado respecto al mejor brazo del pool. Suma pérdidas durante todos los turnos. S3 recorre un lote finito sin reemplazo y mide el arrepentimiento simple al final, la brecha entre el óptimo global enumerado en el simulador y la precisión esperada de la configuración recomendada. [Teorema de UCB1](https://doi.org/10.1023/A:1013689704352) · [Comandos del barrido y de regeneración del resumen y la figura](../README.md#experimentos-en-cpu).

**¿Qué muestra el barrido de UCB1?** Comparamos 100 parejas por B, con el mismo pool, lote y semilla dentro de cada pareja. El bootstrap vuelve a sortear parejas completas. En B = 256, el arrepentimiento medio fue 9,655 pp para uniforme y 9,484 pp para UCB1. La diferencia emparejada fue −0,171 pp con IC del 95 % [−0,431 a 0,009] pp. Una diferencia negativa favorece a UCB1 en la estimación puntual. Todos los intervalos incluyen cero. En B = 32, cero es un extremo. El barrido deja sin demostrar una ventaja de UCB1 en la selección final. [Resumen](../resultados/segunda-entrega/s3_resumen.csv) · [Figura](../informe/figuras/s3_reparto.png).

**¿Qué midió S5 y qué puede defender?** Cinco tamaños por serie, tres repeticiones de semilla fija y mediana del tiempo de pared. Se cronometra desde la creación del Medidor hasta el retorno de la búsqueda sintética en CPU. El tiempo incluye caché, bitácora en memoria y decisiones. Preparar los datos y guardar los CSV queda fuera. Los 75 conteos coincidieron con la teoría. Halving ajusta al costo bruto y verifica por separado los triples únicos. Recocido ajusta a $Dn_0+n-n_0$. Ambas políticas de reparto gastan $B$. [Mediciones](../resultados/segunda-entrega/s5_mediciones.csv).

**¿Cómo explica los ajustes?** Al variar el catálogo, las dos rectas de halving dan $R^2>0{,}999$. Al variar el lote, el proporcional da −0,523 porque el costo fijo de preparar el catálogo y la variación entre réplicas pesan sobre el pequeño rango de tiempos. El afín mejora a 0,869. El recocido muestra residuos curvos. Repetir configuraciones ahorra consultas y mantiene el trabajo de generar y revisar una propuesta. En reparto, el intercepto mejora el ajuste de uniforme y UCB1 tarda más al escanear el pool para elegir un brazo en cada turno adicional. Son mediciones del simulador con tamaños acotados. [Medianas y residuos](../resultados/segunda-entrega/s5_medianas.csv) · [Ajustes](../resultados/segunda-entrega/s5_ajustes.csv).

### Trazas y entregas

**¿Qué muestran los logs de poda y recocido?** En poda, lee el prefijo, su cota $U$ y la mejor precisión disponible. Si $U$ no supera esa precisión, se puede saltar la rama porque añadir ranuras conserva los fallos en el simulador. El resumen encadena los prefijos de una hoja óptima para el lote recorrido. En recocido, sigue el vecino propuesto, la diferencia `delta`, la temperatura del paso y el sorteo. Un descenso puede aceptarse con probabilidad $e^{\mathrm{delta}/\tau}$. La mejor visita y las consultas acumuladas permiten seguir el recorrido y el costo de explorar. [Poda](../resultados/segunda-entrega/logs/backtracking.jsonl) · [Recocido](../resultados/segunda-entrega/logs/recocido.jsonl).

**¿Por qué `entregas/` usa el simulador y `entrega.json` proviene del oráculo real?** El simulador funciona como un túnel de viento: permite reproducir en CPU las decisiones de todas las piezas con semilla fija. La configuración del JSON raíz se eligió con registros de búsqueda de Qwen3-1.7B y luego se evaluó en el lote visible reservado. Cada procedencia responde a una pregunta, cómo actúa un algoritmo en condiciones controladas y qué configuración se entregó para el modelo del curso. [Piezas sintéticas](../resultados/segunda-entrega/entregas/) · [Selección real](../resultados/f5-final/seleccion.json) · [Validación archivada](../resultados/f5-final/validacion.json).

El reinicio aleatorio de coordenadas queda PENDIENTE (run `f3-coordenadas`). Halving real, backtracking real y el pico de VRAM durante la generación siguen PENDIENTE (run `f5-final`). El barrido de tamaños en GPU queda PENDIENTE (run `f6-real-n`) y la evaluación privada del docente, PENDIENTE (run `evaluacion-f5`).
