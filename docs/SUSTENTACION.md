# Sustentación del Proyecto Oráculo · ADAG1 · GP01

## Guion de 18 minutos

Los intervalos son tiempos propuestos de exposición. La columna derecha indica qué decir o escribir para que el argumento se entienda sin abrir el notebook.

| Minutos | Acción y frase de apoyo |
| --- | --- |
| 0–2 | **Plantear la decisión.** «Tenemos cinco controles de prompt con ocho posiciones cada uno. Podemos proponer combinaciones enseguida. Lo costoso es generar texto para saber si funcionan». Escribir $8^5=32\,768$. Explicar que una instancia aporta un acierto solo si cumple todas sus restricciones. |
| 2–5 | **Demostrar la reducción.** Dibujar un universo de puntos y conjuntos como láminas transparentes. Construir la tabla de incidencias. Hacer la ida colocando láminas y la vuelta retirando vacías y duplicadas. Delimitar el modelo al concluir. |
| 5–8 | **Contar el árbol.** Dibujar raíz, prefijos y hojas. Deducir el costo sin poda. Preguntar qué tendría que garantizar un prefijo para saltar todos sus descendientes. |
| 8–11 | **Comparar halving y coordenadas.** En la pizarra, duplicar un prefijo de muestra y marcar solo la parte nueva. Después mover una ranura del prompt y separar el costo de filtrar del costo de confirmar. |
| 11–13 | **Repartir el presupuesto.** Asignar turnos iguales y explicar qué observación haría que UCB1 cambiara el siguiente turno. El simulador funciona como un túnel de viento donde podemos comparar decisiones con un óptimo enumerado. |
| 13–16 | **Reconstruir la selección.** Mostrar la configuración, el punto de partida, la parada por presupuesto y los dos denominadores. Explicar en qué momento se congeló la decisión. |
| 16–18 | **Defender el alcance.** Explicar la diferencia entre el resultado agregado de E6 y una reparación individual. Cerrar con la mejor configuración encontrada y las mediciones que siguen pendientes. |

## Reducción desde Cobertura Máxima · una página para la pizarra

**Pregunta de origen.** Dados un universo explícito $U$, conjuntos $S_1,\ldots,S_p$, un límite $q$ y un umbral $u$, ¿puedo cubrir al menos $u$ elementos eligiendo hasta $q$ conjuntos? Exigir $u=|U|$ incluye el problema de cubrir todo el universo con un número limitado de conjuntos.

**Pregunta de destino.** ¿Existe una configuración que acierte en al menos $u$ instancias de un evaluador exacto dado como tabla? Piense en láminas transparentes sobre un mapa. Un punto queda cubierto cuando aparece en alguna lámina elegida, aunque aparezca en varias.

**Construcción.** Crear una instancia por elemento y $q'=\min(q,p)$ ranuras. Cada ranura permite elegir cualquiera de los conjuntos o una opción vacía. Para elemento $x$, escribir un uno en la opción $S_j$ exactamente cuando $x\in S_j$. La opción vacía tiene ceros. El evaluador hace una disyunción de los bits elegidos para cada elemento y suma los elementos cubiertos. Conservar el umbral $u$. Si $q'=0$, basta decidir si la unión vacía alcanza el umbral y emitir un caso constante con esa respuesta.

**Ida.** Dada una cobertura que alcanza $u$, colocar cada conjunto distinto en una ranura y completar con opciones vacías. Cada elemento cubierto encuentra un uno entre las opciones elegidas. La configuración alcanza $u$ aciertos.

**Vuelta.** Dada una configuración con al menos $u$ aciertos, recoger los conjuntos elegidos, quitar vacíos y eliminar duplicados. Cada acierto conserva un conjunto que lo cubre. Quedan como máximo $q'\le q$ conjuntos con la cobertura requerida.

**Costo y conclusión.** La tabla necesita $q'(p+1)|U|$ bits de incidencia. Acotar $q'$ por $p$ mantiene la construcción polinomial incluso si $q$ está en binario. Una elección por ranura sirve de certificado y se comprueba leyendo un bit por ranura y elemento. La decisión abstracta es NP-completa. Un optimizador exacto resolvería esa decisión comparando su mejor puntaje con $u$, luego la optimización abstracta es NP-difícil. La prueba permite que crezcan el catálogo y la tabla del evaluador. Su alcance excluye una afirmación de NP-dureza para Qwen3-1.7B fijo con este catálogo concreto. [Informe, sección de complejidad](../informe/informe.md)

## Deducir los costos a mano

Escribir primero las unidades. $T(n)$ cuenta consultas nuevas para un lote de $n$ instancias. Una consulta corresponde a una configuración, una instancia y una semilla que requieren generación. Los cálculos siguientes parten de una bitácora vacía, semilla fija y presupuesto suficiente salvo el tope explícito del reparto. Sustituimos los parámetros del catálogo real a temperatura fija, $k=8$, $m=5$, $|C|=8^5=32\,768$ y $n=100$. Los totales calculados son predicciones. [Cálculos del proyecto](../resultados/f4-teoria/calculos.json)

### Backtracking

1. La raíz representa el prefijo vacío. Cada ranura abre $k$ opciones. Por tanto, a profundidad $d$ hay $k^d$ prefijos y a profundidad $m$ hay $k^m$ hojas.
2. Sin poda se visitan $N=1+k+\cdots+k^m$ nodos. Multiplicar por $k$ y restar la suma original cancela los términos intermedios. Queda $(k-1)N=k^{m+1}-1$.
3. Evaluar cada nodo sobre el lote cuesta $n$. Así, $T(n)=nN=100(8^6-1)/(8-1)=3\,744\,900$. Contar solo las hojas omitiría las evaluaciones de los prefijos.
4. Con poda se pagan los nodos realmente evaluados. Saltar una rama conserva el óptimo si su cota superior es válida y no supera el puntaje de la mejor configuración ya disponible. [Derivación del árbol](../informe/derivaciones/01-entrada-y-backtracking.md)

### Halving

1. Como en una eliminatoria, comenzar con $C_0=32\,768$ candidatos y $n_0=2$ instancias. En cada ronda posterior conservar la mitad superior redondeada hacia arriba y duplicar la muestra hasta $n$.
2. Escribir los tamaños del prefijo: $2,4,8,16,32,64,100$. Debajo, escribir cuántos candidatos lo reciben: $32\,768,16\,384,8\,192,4\,096,2\,048,1\,024,512$. Aquí se alcanza el lote completo antes de quedar dos candidatos.
3. El conteo bruto multiplica las dos filas columna a columna. Las primeras seis columnas cuestan lo mismo y la última usa el prefijo truncado: $6(32\,768\cdot2)+512\cdot100=444\,416$ evaluaciones de instancia.
4. Para consultas nuevas, restar el prefijo anterior al actual. Los incrementos son $2,2,4,8,16,32,36$. La primera ronda cuesta $65\,536$, las cinco intermedias cuestan $32\,768$ cada una y la última cuesta $512\cdot36$. Así, $T(n)=\sum_r C_r(n_r-n_{r-1})=247\,808$, tomando $n_{-1}=0$. [Costos de halving y coordenadas](../informe/derivaciones/02-halving-y-coordenadas.md)

### Coordenadas

1. Medir la configuración inicial en el lote completo cuesta $n$. Cambiar una sola ranura deja siete alternativas a la incumbente ya medida.
2. Filtrar esas alternativas en el mismo prefijo de 50 instancias cuesta hasta $(8-1)50$. Para confirmar hasta dos finalistas, cada uno necesita a lo sumo las $100-50$ instancias restantes.
3. Sumar filtro y confirmación, multiplicar por cinco ranuras y por $I$ pasadas de un arranque. El costo inicial se paga una vez: $T(n)\le n+I m[(k-1)n_0+\min(2,k-1)(n-n_0)]$.
4. Para una pasada, $100+5[7\cdot50+2(100-50)]=2\,350$ consultas como máximo. La corrida observada llegó a la segunda pasada y consumió 3.700 de 3.736 autorizadas. La siguiente evaluación completa del filtro excedía el saldo. [Historial real](../resultados/f3-coordenadas/coordenadas/resultado.json) · [Calibración y tope](../resultados/f5-final/calibracion.json)

### Reparto uniforme y UCB1

1. Dibujar $K$ columnas, una por candidato del pool, con $n$ casillas por columna. Cada consulta ocupa una casilla. El máximo disponible es $Kn$.
2. En uniforme, dar $q$ turnos a cada brazo exige $Kq\le B$ y $q\le n$. Redondear hacia abajo da $q=\min(n,\lfloor B/K\rfloor)$ y $T(n)=Kq$. Para el catálogo completo, sustituir $K=32\,768$ y $n=100$: $T=32\,768\min(100,\lfloor B/32\,768\rfloor)$.
3. UCB1 inicia con un turno por brazo. Después elige, entre los brazos con casillas libres, el mayor índice $\hat a_c+\sqrt{2\ln(t)/q_c}$: media observada más un margen que favorece a los menos medidos. Cada turno añade exactamente una consulta hasta agotar $B$ o las casillas. Para $B\ge K$, $T(n)=\min(B,Kn)=\min(B,32\,768\cdot100)$ en el catálogo completo.
4. Si $B<K$, ambas implementaciones paran antes de elegir. E5 comparó las políticas sobre un pool compartido del simulador. La sustitución del catálogo completo ilustra el costo teórico. [Derivación del reparto](../informe/derivaciones/03-muestreo-y-asignacion.md) · [Resultados de E5](../resultados/f6-complejidad/e5_resumen.csv)

## Respuestas orales sobre el enunciado y los experimentos

**¿Por qué el enunciado dice $|C|=3\,840$ y $T(3840,2)=91\,444$ si ustedes usan 32.768 y 92.160?**

«Son dos cálculos. Para contar el catálogo del oráculo, multiplico ocho opciones por cada una de las cinco ranuras y obtengo $8^5=32\,768$ a temperatura fija. Para revisar la aritmética del enunciado con sus 3.840 candidatos, ubico 3.840 entre las potencias de dos 2.048 y 4.096. El techo del logaritmo es 12. El producto $3\,840\cdot2\cdot12$ da 92.160. Para calcular consultas nuevas de halving, redondeo hacia arriba los supervivientes de cada ronda, limito el prefijo al lote disponible y cobro solo su extensión. Con el lote de búsqueda de 100 instancias y $n_0=2$, ese cálculo predice 29.040 consultas nuevas para 3.840 candidatos y 247.808 para el catálogo de 32.768». [Decisiones D1 y D5](DECISIONES.md) · [Cálculos](../resultados/f4-teoria/calculos.json) · [Informe, sección 5](../informe/informe.md#5-heurísticas-y-garantías).

**¿Qué dice E1 y por qué tiene sentido sumar un costo fijo?**

«En halving se midieron de 300 a 30.000 consultas nuevas, tal como predice $T(n)$. La pendiente log-log observada fue 0,375. Sobre las mismas medianas, el ajuste proporcional dio $R^2=0{,}788$ y el afín dio $R^2=0{,}99749$, con un intercepto de 0,18082 s y un costo variable de $2{,}80453\times10^{-5}$ s por consulta. Es como un cargo de apertura más un precio por unidad. $T(n)$ cuenta unidades. El reloj también cobra la preparación y la gestión de la búsqueda. Con $T(n)$ proporcional a $n$, la pendiente local del modelo es $bT(n)/(a+bT(n))$. Cuando el costo fijo pesa más, la pendiente baja. Conforme aumenta $n$, la pendiente se acerca a uno». [Ajuste proporcional](../resultados/f6-complejidad/e1_ajuste.csv) · [Ajuste afín](../resultados/f6-complejidad/e1_ajuste_afin.csv).

**¿Qué comprueba E1b sobre los exactos?**

«Con cuatro opciones en cada una de cinco ranuras, fuerza bruta visita $4^5=1\,024$ hojas. El árbol completo también visita la raíz y los prefijos y suma $(4^6-1)/(4-1)=1\,365$ nodos. Multiplico por el tamaño del lote porque cada visita evalúa todas las instancias. Los conteos medidos cumplieron ambas fórmulas en todas las repeticiones y los recorridos empataron en su mejor precisión por lote. A 10.000 instancias se midieron 10.240.000 y 13.650.000 consultas, con medianas de 8,70 y 11,23 s. Los ajustes afines dieron $R^2$ de 0,99881 y 0,99921, respectivamente. Esto respalda el crecimiento lineal en $n$ con catálogo fijo en nuestro simulador. El reloj incluyó la búsqueda, la evaluación vectorizada y una bitácora temporal compacta. Los umbrales aleatorios del lote se prepararon antes de empezar a medir». [Réplicas](../resultados/f6-complejidad/e1b.csv) · [Ajustes](../resultados/f6-complejidad/e1b_ajuste.csv).

**¿Qué dice E5 sobre UCB1?**

«Con 50 réplicas por condición y el mismo presupuesto para cada pareja, en $B=256$ medimos brechas medias de 0,10244 para uniforme y 0,09904 para UCB1 frente al óptimo esperado enumerado. La diferencia emparejada promedio fue $-0{,}00341$ y su intervalo bootstrap del 95 % fue $[-0{,}00872;\,0{,}00017]$. Todos los presupuestos tuvieron intervalos que incluyeron el cero. La media en ese presupuesto favorece a UCB1, con incertidumbre sobre la ventaja. El piloto proyectó unos 51,4 minutos para 200 réplicas y mantuvimos 50 por el límite de 15 minutos». [Resumen](../resultados/f6-complejidad/e5_resumen.csv) · [Piloto](../resultados/f6-complejidad/e5_piloto.csv).

## La configuración que entregamos

En orden **rol, estrategia, formato, estilo, cierre**, el arranque fue **(5, 2, 0, 6, 0)** y obtuvo **10/100**. A temperatura **0,0**, la mejor configuración encontrada fue **(5, 0, 0, 1, 3)**, con **17/100 (17 %)**. Esos aciertos orientaron la búsqueda. Después de congelar la selección se hizo una única validación visible, con **14/87 (16,09 %)**. Como en un examen posterior al entrenamiento, el segundo lote mide la decisión que ya se tomó. El presupuesto interrumpió la exploración y ninguna de las dos precisiones certifica optimalidad global. [Campaña](../resultados/f3-coordenadas/campana.json) · [Historial](../resultados/f3-coordenadas/coordenadas/resultado.json) · [Selección](../resultados/f5-final/seleccion.json) · [Validación](../resultados/f5-final/validacion.json)

## Relación entre trazas y decisiones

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

## Lo que no hicimos y cómo defenderlo

| Tema | Respuesta oral |
| --- | --- |
| Reinicio aleatorio | PENDIENTE (run `f3-coordenadas`). Se programó, pero el presupuesto se agotó durante el primer arranque. La evidencia describe esa trayectoria. |
| Halving real | PENDIENTE (run `f5-final`). Hay predicciones de costo y experimentos sintéticos. Comparar su precisión con coordenadas en GPU requeriría una corrida real. |
| Backtracking real | PENDIENTE (run `f5-final`). La evidencia sintética permite comparar poda y enumeración bajo supuestos controlados. La búsqueda exacta sobre el subespacio real quedó pendiente. |
| VRAM | PENDIENTE (run `f5-final`) para el pico durante generación. Los 3,44 GB registrados corresponden a la carga del modelo. |
| Barrido en GPU | PENDIENTE (run `f6-real-n`). La calibración real midió segundos por consulta. El escalamiento al variar $n$ se estudió en el simulador. |
| Evaluación privada | PENDIENTE (run `evaluacion-f5`). El docente dispone del lote reservado. Los 14/87 pertenecen a la validación visible. |
| Hipótesis de la cota | La validez general de la cota en el árbol real sigue sin demostrarse. **Sí hubo un contraste parcial en real.** E6 encontró cero mejoras de precisión agregada en 15 comparaciones, pero contó 40 reparaciones individuales al sumarlas. Una reparación basta para contradecir la hipótesis de que todo fallo de un prefijo persiste en sus extensiones. Las comparaciones comparten instancias. Esos datos tampoco establecen que una extensión supere al prefijo en precisión agregada. |

[Límites del informe](../informe/informe.md) · [Calibración](../resultados/f5-final/calibracion.json) · [Comparaciones de E6](../resultados/f6-hmd/e6.csv) · [Resumen de E6](../resultados/f6-hmd/medidas.json)

## Quince preguntas probables

1. **¿Qué se maximiza?** La fracción de instancias en las que la respuesta cumple simultáneamente todas las restricciones.
2. **¿Qué cobra el Medidor?** Un triple nuevo de configuración, instancia y semilla que requiere generación. Repetir una consulta confirmada permite recuperar su resultado.
3. **¿Por qué congelar antes de validar?** Para que los aciertos del lote reservado no influyan en la elección.
4. **¿Por qué sirve Cobertura Máxima?** Cada elemento cubierto corresponde exactamente a una instancia satisfecha por alguna opción elegida.
5. **¿Por qué añadir una opción vacía?** Permite representar una solución con menos conjuntos que ranuras.
6. **¿Qué evita una reducción exponencial si el límite está en binario?** Basta crear tantas ranuras como el menor entre el límite y la cantidad de conjuntos disponibles.
7. **¿Qué problema queda demostrado difícil?** Optimizar la familia abstracta con un evaluador exacto explícito. La prueba depende de que la entrada pueda crecer.
8. **¿Por qué backtracking paga más que enumerar hojas sin poda?** También mide la raíz y los prefijos para decidir qué ramas explorar.
9. **¿Cuándo es seguro podar?** Cuando ninguna extensión puede superar la cota del nodo y esa cota ya está alcanzada por la incumbente.
10. **¿Qué observación de E6 afecta esa justificación?** Hubo fallos que pasaron a aciertos. La persistencia individual que justificaría la cota falla en la muestra real.
11. **¿Por qué halving tiene dos costos?** Solicita prefijos completos para puntuar, pero las consultas nuevas solo cubren la extensión de cada prefijo.
12. **¿Por qué coordenadas puede perder una buena configuración?** Cambiar dos ranuras juntas puede mejorar aunque cada cambio aislado empeore. Además, el filtro puede descartar un vecino antes de confirmarlo.
13. **¿Cómo decide UCB1 dónde invertir la siguiente consulta?** Combina la media de aciertos con un margen de exploración mayor para candidatos menos medidos.
14. **¿Cambió la temperatura durante la búsqueda real?** Se fijó en 0,0. Las tres temperaturas amplían solo el catálogo teórico a 98.304 configuraciones.
15. **¿Qué podemos afirmar ante el docente?** Encontramos la configuración entregada bajo el presupuesto registrado, con 17/100 en búsqueda y 14/87 en validación visible. La precisión privada y el óptimo global real siguen sin determinarse.

## Qué debe saber explicar cada integrante sin notas

**Julián Gómez Ortiz**, integrante registrado de GP01, debe poder completar el guion entero. Para ensayar, cierre el informe y use una hoja en blanco:

- Dibuje una instancia de cobertura y reconstruya entrada, certificado, ida, vuelta y alcance de la reducción. Explique por qué repetir un conjunto conserva la unión.
- Deduza los cuatro costos empezando por la unidad que se cobra. Dibuje niveles para backtracking, dos filas para halving, una ranura para coordenadas y columnas de turnos para reparto.
- Escriba la configuración en el orden oficial. Señale dónde se tomó la decisión, cuándo se congeló y qué pregunta responde cada precisión.
- Explique la parada por presupuesto, una reparación de E6 y la diferencia entre una hipótesis por instancia y una cota agregada. Identifique qué evidencia adicional exigiría cada pendiente antes de afirmar un resultado.
