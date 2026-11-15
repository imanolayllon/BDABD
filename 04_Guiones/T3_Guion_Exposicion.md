# Guion de exposición

_Presentación de 11 diapositivas · 18–20 min · tres expositores con diapositivas + demostración técnica en JupyterLab_

> UPN · Base de Datos Avanzadas y Big Data · T3 – Caso LogiFrío


## 1. Cómo usar este guion

- Cada diapositiva tiene cinco partes: **mensaje clave** (la idea que el docente debe recordar), **qué decir** (el texto hablado), **explicado fácil** (cómo contarlo si alguien no entendió), **si preguntan** (respuestas rápidas) y **transición** (frase para pasar al siguiente).
- No hay que memorizar palabra por palabra. Lo importante es dominar el mensaje clave y los números. Practiquen diciéndolo con sus propias palabras.
- No lean la diapositiva: el público ya la está viendo. Expliquen **por qué** importa lo que muestra.
- La sección 4 explica los conceptos técnicos de Spark. Todos deben leerla, porque las preguntas son individuales.


## 2. Roles y tiempos

| Bloque | Diapositivas | Expone | Tiempo |
|---|---|---|---|
| Apertura, contexto y reglas, D1 diagnóstico | 1–3 | Diogo Arango | 3 min 30 s |
| D2 errores del heredado, D3 diseño RDD y resultados | 4–6 | Italo Pfocco | 4 min 15 s |
| D4 validación, D5 arquitectura y particiones | 7–9 | Santiago Quispe | 4 min 30 s |
| Demostración técnica en JupyterLab | 10 | Imanol Ayllon | 5 min |
| Conclusiones y cierre | 11 | Diogo Arango | 1 min |
| Total | 11 |  | ≈ 18–19 min |


## 3. Cifras que todo el equipo debe dominar

| Concepto | Valor | Dónde se ve |
|---|---|---|
| Filas del CSV | 2420 (+ encabezado), 7 columnas | [C11] |
| Duplicados exactos | 20 copias (IDs E00091–E00110) | [C11] |
| Tiempos vacíos / metas ≤ 0 / temperaturas fuera | 12 / 10 (5 en 0 y 5 en −20) / 15 (0,5 y 12,0 °C) | [C12]–[C13] |
| Registros con más de un problema · IDs ambiguos | 0 · 0 | [C11]–[C12] |
| Embudo | 2420 → 2400 únicas → 2363 válidas | [C21], V1 |
| Selección heredada vs corregida | 2383 vs 2363 (diferencia: 5 metas en 0 + 15 temperaturas) | [C20] |
| Resultado heredado | 1 en los cuatro centros | Celda 8 |
| Tardanzas reales por centro | Centro 336 · Norte 424 · Oriente 349 · Sur 423 | [C20], [C30] |
| Puntualidad global corregida | 35.17 % (831 puntuales de 2363) | [C30] |
| Mejor / peor centro | Centro 37.31 % · Norte 34.16 % | [C30] |
| Minutos de demora acumulados | 40034 | [C30] |
| Casos real = meta | 27 (puntuales según R4) | [C38] |
| Efecto de E3 en el % global | 35.17 % → 34.02 % (-1.15 pp) | [C38] |
| Particiones: 1 vs 16 | 2.9 s vs 38.5 s (mediana) | [E01] |
| Versiones | Python 3.11.17 · PySpark 4.2.0 · Java 25.0.2 · local[2] | [C01] |


## 4. Conceptos técnicos explicados (lectura obligatoria para todos)

| Concepto | Explicación técnica | Explicado fácil / en nuestro caso |
|---|---|---|
| RDD | Es una colección de datos repartida en trozos (particiones) que Spark procesa en paralelo. Es inmutable: cada operación crea un RDD nuevo y nunca modifica el anterior. | Por eso decimos que el CSV no se toca: limpiamos creando RDD nuevos en memoria. |
| Transformación y acción | Las transformaciones (map, filter, distinct, reduceByKey) solo describen qué hacer. Las acciones (count, collect, take) son las que ejecutan el trabajo y devuelven un resultado. | Es como escribir una receta (transformaciones) y luego cocinar (acción). |
| Evaluación lazy (perezosa) | Spark no ejecuta las transformaciones al escribirlas; arma un plan (DAG) y lo ejecuta completo cuando llega una acción. Así puede optimizar el recorrido. | Si en la demo ves que una celda con solo map es instantánea, es porque todavía no se ejecutó nada. |
| Partición | Cada trozo del RDD. Cada partición genera una tarea por etapa. Es la unidad de paralelismo. | Con local[2] solo hay 2 hilos: aunque haya 16 particiones, se procesan de 2 en 2. |
| Transformación estrecha vs amplia (shuffle) | Estrecha (map, filter): cada partición se procesa sola. Amplia (distinct, reduceByKey): hay que juntar datos de distintas particiones con la misma clave; eso es el shuffle y es lo más costoso. | Para saber si dos filas son duplicadas, tienen que terminar en la misma partición: por eso distinct necesita shuffle. |
| Driver y executor | El driver ejecuta el programa principal: arma el DAG, lo divide en etapas y tareas y recibe los resultados. Los executors ejecutan las tareas. En PySpark, nuestras funciones lambda corren en procesos Python worker al lado del executor. | En local[2] el driver y un único executor están en la misma JVM de la laptop. |
| reduceByKey vs groupByKey | reduceByKey combina los valores de cada clave dentro de cada partición antes del shuffle (map-side combine), así que viaja poco. groupByKey manda todos los valores por la red y recién después agrupa. | reduceByKey: cada aula cuenta sus votos y manda el total. groupByKey: cada aula manda todas las papeletas. |
| Asociativa y conmutativa | La función de reduceByKey debe dar lo mismo sin importar el orden o el agrupamiento. La suma lo cumple; el porcentaje no. | (50 % + 30 %) / 2 no es el porcentaje total si los grupos tienen distinto tamaño. Por eso sumamos conteos y dividimos al final. |
| cache() | Guarda en memoria un RDD que se va a reutilizar, para no recalcularlo desde el CSV cada vez. | Lo usamos en filas, evaluados y validos. |
| broadcast | Envía una variable de solo lectura una sola vez a cada executor, en vez de mandarla dentro de cada tarea. | La usamos para el conjunto de IDs en cuarentena. |
| assert | Instrucción de Python que detiene la ejecución si la condición es falsa. | Por eso, si una validación fallara, el notebook se detendría y no habría forma de no verlo. |
| SHA-256 | Huella digital de un archivo: si cambia un solo byte, la huella cambia por completo. | Huella al inicio = huella al final → el CSV no se modificó. |


## 5. Guion por diapositiva


### Diapositiva 1 · Portada, equipo y roles

**Expone:** Diogo  ·  **Tiempo:** 30 s

> **Mensaje clave:** Quiénes somos y cómo está organizada la exposición.

**Qué decir:**

Buenos días. Somos Diogo Arango, Italo Pfocco, Santiago Quispe e Imanol Ayllon, y presentamos la T3: el diagnóstico y la corrección del procesamiento de datos del caso LogiFrío con Apache Spark, usando la API de RDD y ejecutando todo en local. Yo voy a explicar el contexto, las reglas y el diagnóstico de calidad. Italo verá los errores del código heredado y nuestra solución con RDD. Santiago, la validación y la arquitectura. Y al final, Imanol hará la demostración técnica en JupyterLab.


### Diapositiva 2 · Contexto y reglas

**Expone:** Diogo  ·  **Tiempo:** 1 min 30 s

> **Mensaje clave:** El código heredado se ejecuta sin errores, pero no cumple las reglas del negocio; las 7 reglas son nuestro criterio de verdad.

**Qué decir:**

LogiFrío es una empresa ficticia que transporta insumos refrigerados. Cada envío tiene una meta de tiempo en minutos y debe viajar entre 2 y 8 grados. Un notebook heredado calcula la puntualidad por centro, pero los reportes se contradicen.

Cuando lo ejecutamos, el resultado es el que ven abajo: un 1 para cada centro. Eso no es un conteo ni un porcentaje; solo dice que hubo al menos una tardanza. Con ese número no se puede comparar a los centros.

Para saber qué está mal, primero fijamos las reglas, porque son el criterio para decidir qué es correcto. Las tres primeras deciden qué registro entra: temperatura entre 2 y 8 grados con los límites incluidos, meta estrictamente mayor que cero y tiempo real no vacío. La R4 define la puntualidad: real menor o igual que la meta. Quiero remarcar esto: llegar justo en la meta es puntual. La R5 trata los duplicados, y la R6 y la R7 son las fórmulas del porcentaje y de la demora.

**Explicado fácil:** Un código puede correr perfecto y aun así calcular otra cosa. Las reglas son como el enunciado de un examen: si la respuesta no responde a lo que se pide, está mal aunque la letra sea bonita.

**Si preguntan:**

- _¿Por qué no cambiaron el CSV?_ → El enunciado lo prohíbe y además es la evidencia original. Toda la limpieza se hace en memoria con RDD.
- _¿Qué significa «real = meta es puntual»?_ → La R4 dice puntual si real ≤ meta. Si la meta es 60 y llegó en 60, es puntual.


### Diapositiva 3 · D1 · Diagnóstico de calidad

**Expone:** Diogo  ·  **Tiempo:** 1 min 30 s

> **Mensaje clave:** Hay 57 registros problemáticos de 2420, sin solapamiento; quedan 2363 válidos.

**Qué decir:**

Para el diagnóstico evaluamos cada registro contra todas las reglas a la vez, no solo contra la primera que falla, y guardamos la lista completa de problemas de cada uno. Así pudimos comprobar si un registro fallaba por varias razones.

Encontramos 20 duplicados exactos, 12 tiempos vacíos, 10 metas no positivas (cinco en cero y cinco en menos veinte) y 15 temperaturas fuera de rango, con 0,5 y 12 grados. Ningún registro tiene dos problemas, así que se pueden sumar sin contarlos dos veces.

Además, los problemas aparecen en bloques de IDs consecutivos y en los cuatro centros. Eso sugiere errores de captura o de integración, no un mal desempeño de un centro. No hubo IDs repetidos con datos distintos, pero dejamos ese control implementado. El embudo final es: 2420 filas, 2400 únicas y 2363 válidas.

**Explicado fácil:** Es como revisar exámenes: no basta con ver el primer error, anotamos todos los errores de cada examen. Así sabemos que ningún registro tenía dos fallas a la vez.

**Si preguntan:**

- _¿Qué es un duplicado exacto?_ → Una fila idéntica en sus 7 columnas. Se conserva una sola copia.
- _¿Y si un ID se repite con datos distintos?_ → No elegimos ninguna versión, porque el caso no define cómo. Todo el ID va a cuarentena y se reporta al dueño del dato. Aquí hubo 0 casos.
- _¿Por qué no rellenaron los tiempos vacíos?_ → Sería inventar datos. La R3 dice que no contribuyen; con 0 saldrían «puntuales» por defecto.

**Transición:** «Estos son los problemas de los datos. Ahora Italo explicará los problemas del código, que resultaron ser más graves.»


### Diapositiva 4 · D2 · Errores lógicos

**Expone:** Italo  ·  **Tiempo:** 1 min 45 s

> **Mensaje clave:** Cuatro errores del código (E1–E4) cambian el resultado; el más grave, el max, explica por qué todos los centros dan 1.

**Qué decir:**

Gracias, Diogo. El bloque heredado tiene cuatro errores que cambian el resultado. **E1:** filtra con meta mayor o igual que cero, así que acepta metas en cero, cuando la regla pide estrictamente mayor. **E2:** la temperatura se filtra con «mayor o igual que 2 OR menor o igual que 8». Con OR, cualquier número cumple al menos una de las dos condiciones: el 12 es mayor que 2 y el 0,5 es menor que 8. Así que el filtro nunca excluye nada y se cuelan las 15 temperaturas fuera de rango. Lo correcto es un AND.

**E3:** la tardanza se calcula con real mayor o igual que la meta, de modo que llegar justo en la meta cuenta como tarde. Eso contradice la R4, y son 27 entregas.

**E4** es el más grave: agrega con max en lugar de sumar. Cada entrega vale 0 o 1. Miren el ejemplo: 0, 1, 1, 0. El max es 1 y la suma es 2. El max solo responde «¿hubo alguna tardanza?». Como cada centro tiene cientos de entregas, siempre hay al menos una tardía, y por eso los cuatro centros dan 1. Con la suma salen las tardanzas reales: 336, 424, 349 y 423.

Además, hay tres problemas de completitud: no calculaba el porcentaje ni la demora (E5), convierte con float sin control y un texto tumbaría el proceso (E6), y quita duplicados sin dejar registro (E7).

**Explicado fácil:** Usar max es como preguntar en un salón «¿alguien llegó tarde?» y anotar «sí». Lo que necesitamos es contar cuántos llegaron tarde.

**Si preguntan:**

- _¿Por qué el OR es siempre verdadero?_ → Para que fuera falso, el número tendría que ser menor que 2 y mayor que 8 a la vez, y eso es imposible.
- _¿Cuántos registros más dejaba pasar el heredado?_ → 20: selecciona 2383 en vez de 2363 (5 metas en 0 y 15 temperaturas fuera).


### Diapositiva 5 · D3 · Flujo RDD y reduceByKey

**Expone:** Italo  ·  **Tiempo:** 1 min 30 s

> **Mensaje clave:** Cada registro válido se convierte en (centro, (1, puntual, demora)); reduceByKey suma esas tuplas y Spark combina dentro de cada partición antes del shuffle.

**Qué decir:**

Nuestro flujo es una cadena de transformaciones RDD. textFile lee el CSV, filter quita el encabezado y map lo parsea. distinct quita los duplicados exactos; es el primer shuffle. map(evaluar) devuelve los valores tipados y la lista de motivos de exclusión, y filter se queda con los que no tienen motivos. Todo esto es lazy: Spark no ejecuta nada hasta que llega el collect.

La clave está en a_par: cada registro válido se convierte en el par centro y una tupla de tres valores: un 1 que cuenta el registro, un 1 si fue puntual y los minutos de demora. reduceByKey suma esas tuplas posición por posición. Al final, cada centro tiene válidos, puntuales y minutos de demora en una sola pasada.

¿Por qué reduceByKey? Porque la suma es asociativa y conmutativa, y entonces Spark puede sumar dentro de cada partición antes del shuffle. En el ejemplo, la partición 1 ya manda «Norte: 2, 1, 12» en vez de dos registros. groupByKey enviaría todos los registros por la red. Y el porcentaje lo calculamos al final con mapValues, porque promediar porcentajes parciales no da el porcentaje total.

**Explicado fácil:** Es como contar votos: cada mesa cuenta los suyos y manda solo el total (reduceByKey), en lugar de enviar todas las papeletas a la central (groupByKey).

**Si preguntan:**

- _¿Por qué no calcular el % dentro de reduceByKey?_ → Porque no es asociativo. Primero se suman los conteos y después se divide.
- _¿Dónde están los shuffles?_ → En distinct y en reduceByKey. En la demo se ven en el linaje [E02].


### Diapositiva 6 · D3 · Resultados

**Expone:** Italo  ·  **Tiempo:** 1 min

> **Mensaje clave:** La puntualidad es baja y homogénea: 35.17 % global, sin diferencias grandes entre centros.

**Qué decir:**

Con la lógica corregida, la puntualidad global es 35.17 %. El mejor centro es Centro, con 37.31 %, y el más bajo es Norte, con 34.16 %. Son unos tres puntos de diferencia, y con 500 a 650 entregas por centro no alcanza para afirmar que un centro opera peor. Los minutos de demora, 40034 en total, dependen del volumen: Sur y Norte acumulan más porque tienen más entregas. Si dividimos entre las entregas tardías, la demora media es parecida en todos: entre 25 y 27 minutos.

**Explicado fácil:** Que Sur tenga más minutos de demora no significa que sea peor: también tiene más envíos. Hay que comparar en proporción.

**Si preguntan:**

- _¿Por qué no dicen que Norte es el peor?_ → La diferencia es pequeña y no hicimos una prueba estadística. Además, el % depende de la mezcla de rutas de cada centro.

**Transición:** «Estos son los números. Ahora Santiago explicará cómo comprobamos que son correctos.»


### Diapositiva 7 · D4 · Validación y sensibilidad

**Expone:** Santiago  ·  **Tiempo:** 1 min 45 s

> **Mensaje clave:** El resultado coincide por tres caminos de cálculo distintos, y lo que más movía el indicador era la lógica, no los datos sucios.

**Qué decir:**

Gracias, Italo. Un resultado sin validar no sirve, así que hicimos seis comprobaciones. Todas usan assert: si algo no cuadra, el notebook se detiene. **V1** comprueba que no se pierde ningún registro: 2420 es igual a 20 duplicados más 37 excluidos más 2363 válidos. **V2** calcula lo mismo con otras operaciones de Spark, aggregateByKey y countByKey. **V3** es la más fuerte: recalcula todo en Python puro, sin Spark, y coincide exactamente. **V4** verifica propiedades que siempre deben cumplirse, como que el porcentaje esté entre 0 y 100. **V5** prueba los bordes de cada regla, por ejemplo que 2,0 y 8,0 grados son válidos y 8,1 no. Y **V6** comprueba que el resultado no cambia con 1, 2, 4 u 8 particiones.

Además, revisamos a mano una muestra de 11 registros, elegidos con semilla fija para que sea reproducible, y todos coincidieron.

A la derecha está la sensibilidad: qué pasaría con el % global si quitáramos cada control. Si no quitamos duplicados, cambia +0.04 puntos; si aceptamos metas no positivas o temperaturas fuera de rango, cambia unas décimas. Pero si contamos el empate como tardanza, que es el error E3, cae a 34.02 %, más de un punto. Y con el max se pierde toda la información. Por eso concluimos que los reportes contradictorios venían de la lógica.

**Explicado fácil:** V3 es como resolver el mismo ejercicio por dos métodos distintos: si ambos dan exactamente lo mismo, es muy difícil que los dos estén mal.

**Si preguntan:**

- _¿Qué es un invariante?_ → Algo que siempre debe ser cierto, por ejemplo puntuales ≤ válidos. Si no se cumple, hay un error.
- _¿Por qué usar una semilla en la muestra?_ → Para que cualquiera que vuelva a ejecutar obtenga la misma muestra y pueda verificarla.


### Diapositiva 8 · D5 · Arquitectura, integridad y privacidad

**Expone:** Santiago  ·  **Tiempo:** 1 min 30 s

> **Mensaje clave:** Trabajamos en local[2]: driver y executor en una sola JVM, con 2 tareas a la vez como máximo; no probamos un clúster.

**Qué decir:**

En Spark, el driver es el proceso que ejecuta nuestro programa: arma el plan, lo divide en etapas, separadas por cada shuffle, y en tareas, una por partición, y al final recibe el resultado del collect. Los executors ejecutan esas tareas. En PySpark, nuestras funciones de Python corren en procesos Python worker al lado del executor.

Nosotros usamos local[2]: el driver y un único executor viven en la misma JVM de la laptop, y el executor tiene dos hilos, así que procesa como máximo dos particiones a la vez. textFile leyó el archivo en 2 particiones. En un clúster habría varios executors en distintos nodos, y el shuffle viajaría por la red. Ese lado del diagrama es conceptual: no lo probamos.

Abajo están las medidas de calidad. Integridad: calculamos la huella SHA-256 del CSV al inicio y al final, y es idéntica. Trazabilidad: cada registro excluido queda con su motivo en un archivo de salida. Privacidad: los datos son simulados, pero igual solo exportamos agregados y la pareja ID–motivo, y Spark solo escucha en 127.0.0.1.

**Explicado fácil:** El driver es el jefe de obra que reparte el trabajo; los executors son los obreros. En local[2] el jefe y un equipo de dos obreros trabajan en la misma casa.

**Si preguntan:**

- _¿Qué cambiaría en un clúster?_ → Más executors y más paralelismo, el shuffle por red y tolerancia a fallos recalculando particiones con el linaje. No lo afirmamos porque no lo probamos.


### Diapositiva 9 · D5 · Experimento de particiones

**Expone:** Santiago  ·  **Tiempo:** 1 min 15 s

> **Mensaje clave:** En este equipo, más particiones no aceleraron: de 2.9 s a 38.5 s.

**Qué decir:**

Diseñamos un experimento controlado: la misma máquina, la misma sesión, los datos ya en memoria y el mismo cálculo. Solo cambiamos el número de particiones: 1, 2, 4, 8 y 16. Hicimos una corrida de calentamiento y tres mediciones, y tomamos la mediana.

El tiempo subió de 2.9 segundos con una partición a 38.5 con dieciséis. ¿Por qué? Con dos hilos, más particiones no dan más paralelismo: solo agregan tareas que planificar y procesos Python que lanzar. Con 2400 filas, el cálculo es mínimo y esa sobrecarga domina. Es una hipótesis coherente con las mediciones, y no la extrapolamos a un clúster.

**Explicado fácil:** Si tienes dos cajeros, partir la fila en 16 filas pequeñas no atiende más rápido; solo agrega trabajo de organizar las filas.

**Si preguntan:**

- _¿Entonces cuántas particiones conviene?_ → Para este volumen, pocas. La guía de Spark sugiere 2 a 3 tareas por núcleo con volúmenes grandes, pero no lo podemos verificar con este experimento.

**Transición:** «Imanol ahora mostrará todo esto funcionando en JupyterLab.»


### Diapositiva 10 · Demostración en JupyterLab (Imanol, 5 min)

> **Mensaje clave:** todo lo que dijimos está en el notebook, ejecutado en local, y las validaciones pasan.

| # | Acción en JupyterLab | Qué decir |
|---|---|---|
| 1 | Mostrar Anaconda Prompt con `(etl_bi)` y la pestaña de JupyterLab en `localhost:8888`. | Esto está corriendo en mi laptop, en el entorno etl_bi de Anaconda. No es Colab: es una ejecución local, como pide el enunciado. |
| 2 | [C01] versiones. | Aquí quedan registradas las versiones: Python 3.11.17, PySpark 4.2.0, Java 25.0.2, y el master es local[2], o sea, el driver y el executor están en esta máquina con dos hilos. |
| 3 | Celda 8, bloque heredado (bajar a la salida). | Este es el bloque original. No lo tocamos; lo dejamos como evidencia. Su salida es un 1 para cada centro. |
| 4 | [C14]. | Aquí copiamos el filtro heredado y medimos qué deja pasar: las 5 metas en cero y las 15 temperaturas fuera de rango. La última línea prueba que la condición de temperatura nunca es falsa: es una tautología. |
| 5 | [C10] (solo señalar `a_numero` y `evaluar`). | Estas son nuestras funciones de reglas. a_numero convierte con control: si viene un texto, lo marca como error en vez de tumbar el job. evaluar devuelve todos los motivos de exclusión; aquí está meta > 0, que corrige E1, y el intervalo 2 ≤ t ≤ 8, que corrige E2. |
| 6 | [C20]. | El mismo bloque heredado con las cuatro correcciones, lado a lado. Ahora salen las tardanzas reales, y la selección pasa de 2383 a 2363 registros. |
| 7 | [C30]. | Esta es la agregación final. a_par arma la tupla (1, puntual, demora), reduceByKey con sumar_tuplas la suma por centro y mapValues calcula el porcentaje. Aquí está la tabla que presentó Italo. |
| 8 | [C31] a [C36] (bajar mostrando cada «OK»). | Estas son las seis validaciones. Todas usan assert; si alguna fallara, el notebook se habría detenido aquí. Todas dicen OK. La V3, en [C34], recalcula todo sin Spark y coincide exactamente. |
| 9 | [E02] linaje. | Esto es el plan de ejecución con toDebugString. Cada salto de indentación es un cambio de etapa; aquí se ve el ShuffledRDD que genera reduceByKey. |
| 10 | [E01] (solo la salida guardada). | Este es el experimento de particiones; no lo ejecuto en vivo porque tarda unos 13 minutos. Aquí están las medianas: de 2.9 a 38.5 segundos. |
| 11 | [C40] hash final. | Y para cerrar, la huella SHA-256 final es igual a la inicial: el CSV original no se modificó. Le devuelvo la palabra a Diogo. |

> **Ruta rápida si el docente pide ejecutar en vivo (≈ 1–2 min):** Kernel → Restart Kernel. Hacer clic en la celda [E01] y usar **Run → Run All Above Selected Cell**. Así se ejecuta todo menos el experimento. Después ejecutar [E02], [C39] y [C40] una por una.
>
> **Si aparece «Python worker failed to connect back»:** es un problema del entorno, no de los datos. Reiniciar el kernel y volver a ejecutar desde la primera celda.


### Diapositiva 11 · Conclusiones y cierre

**Expone:** Diogo  ·  **Tiempo:** 1 min

> **Mensaje clave:** El problema era sobre todo de lógica; lo corregimos con RDD, lo validamos por tres caminos y documentamos los límites.

**Qué decir:**

Para cerrar. En D1 encontramos 57 registros problemáticos, sin solapamiento. En D2 vimos que los reportes contradictorios venían sobre todo de la lógica: el OR, el mayor o igual y el max. En D3, con reduceByKey sobre tuplas, la puntualidad va de 34.16 % a 37.31 %, con 35.17 % global. En D4 lo verificamos por tres caminos y a mano. Y en D5 vimos que en local más particiones aumentan el tiempo, sin extrapolarlo a un clúster.

Recomendamos validar meta, temperatura y tiempo en el origen; formalizar con Operaciones la regla de empate y la política para IDs ambiguos; y automatizar las validaciones. Declaramos que usamos IA como apoyo, y cada número sale de la ejecución real del notebook. Gracias; quedamos atentos a sus preguntas.


## 6. Banco de preguntas individuales

| Responde | Pregunta | Respuesta corta |
|---|---|---|
| Imanol | ¿Por qué importan SparkSession si solo usan RDD? | Es el punto de entrada de Spark. De ahí sacamos `sc = spark.sparkContext` y todo el procesamiento es RDD: textFile, map, filter, distinct, reduceByKey. No usamos DataFrames ni Spark SQL. |
| Italo | ¿Por qué reduceByKey y no groupByKey? | reduceByKey combina dentro de cada partición antes del shuffle, y viaja una tupla por centro y partición. groupByKey movería todos los registros. |
| Italo | ¿Por qué no calculan el % dentro de reduceByKey? | La función debe ser asociativa y conmutativa. La suma lo es y el porcentaje no. Se suman los conteos y se divide al final con mapValues. |
| Imanol | ¿Qué es una transformación lazy? | Spark solo arma el plan (DAG) con map, filter, etc. Se ejecuta cuando hay una acción: count, collect, take o reduce. |
| Imanol | ¿Para qué usan cache()? | Para no recalcular desde el CSV un RDD que se reutiliza, como filas, evaluados y validos. |
| Imanol | ¿Para qué sirve el broadcast? | Envía el conjunto de IDs en cuarentena una sola vez a cada executor, no dentro de cada tarea. |
| Diogo | ¿Qué harían con un ID repetido con datos distintos? | No elegir ninguna versión: cuarentena del ID completo y reporte al dueño del dato. En este archivo hubo 0 casos; el control está en [C11] y [C21]. |
| Diogo | ¿Por qué no rellenaron los tiempos vacíos? | Sería inventar datos. La R3 dice que no contribuyen; con 0 saldrían puntuales por defecto. |
| Italo | ¿Por qué real = meta es puntual? | Por la R4: puntual si real ≤ meta. Son 27 entregas y cambian el % en más de un punto. |
| Santiago | ¿Cómo saben que el resultado es correcto? | Tres caminos dan exactamente lo mismo: reduceByKey, aggregateByKey y Python puro (V3). Además hay invariantes, casos de borde y una muestra manual. |
| Santiago | ¿Por qué más particiones fue más lento? | En local[2] solo corren dos tareas a la vez; más particiones solo agregan tareas, planificación y procesos Python. Con 2400 filas, esa sobrecarga domina. |
| Santiago | ¿Qué cambiaría en un clúster? | Varios executors en nodos, shuffle por red y recuperación de particiones con el linaje. No lo probamos y no afirmamos tiempos. |
| Santiago | ¿Cómo garantizan que no modificaron el CSV? | SHA-256 al inicio [C02] y al final [C40], comparados con assert. Además, los RDD son inmutables. |
| Imanol | ¿Qué pasa si una columna numérica trae texto? | a_numero lo marca como ERROR y el registro se excluye con su motivo; el job no se cae. Probado en V5 (caso T9). |
| Italo | ¿Por qué distinct es una transformación amplia? | Para comparar filas iguales, sus copias tienen que terminar en la misma partición: eso exige un shuffle. |
| Santiago | ¿Qué son el driver y el executor en su ejecución? | El driver arma el DAG, planifica y recibe resultados; el executor ejecuta tareas. En local[2] ambos están en la misma JVM, con 2 hilos. |
| Diogo | ¿Por qué no dicen que Norte es el peor centro? | La diferencia es de unos 3 pp con 500–650 entregas por centro; no alcanza sin un análisis estadístico, y la mezcla de rutas también influye. |
| Todos | ¿Cómo usaron la IA? | Como apoyo para revisar el código y redactar borradores, y lo declaramos en el informe. Cada número sale de la ejecución real y lo verificamos con V1–V6 y la muestra manual. Podemos explicar cada celda. |
