"""Genera los guiones de exposición y de video (presentación de 11 diapositivas) con los resultados reales."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from guionlib import Doc, Tee  # noqa: E402

BASE = Path(sys.argv[1]); SCR = Path(__file__).parent
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else BASE / "04_Guiones"; OUT.mkdir(exist_ok=True, parents=True)
res = json.loads((SCR / "res.json").read_text(encoding="utf-8"))
IND = res["indicadores"]; PART = res["particiones"]; V = res["versiones"]
tv = sum(d["val"] for d in IND.values()); tp = sum(d["pun"] for d in IND.values()); td = sum(d["dem"] for d in IND.values())
pct = 100 * tp / tv
S = {x["escenario"]: x["pct"] for x in res["sensibilidad"]}
s_e3 = S["Puntual con real < meta (error E3)"]; s_dup = S["Sin quitar duplicados exactos"]
s_meta = S["Aceptando meta <= 0"]; s_temp = S["Aceptando temperatura fuera de rango"]
tard = {c: d["val"] - d["pun"] for c, d in IND.items()}
p1, p16 = PART[0]["med"], PART[-1]["med"]
f2 = lambda x: f"{x:.2f}"
NM = len(res["muestra"])

# ═══════════════════════════════════════════════════════════════════════════════
#  GUION DE EXPOSICIÓN
# ═══════════════════════════════════════════════════════════════════════════════
g = Tee("Guion de exposición", "Presentación de 11 diapositivas · 18–20 min · tres expositores con diapositivas + demostración técnica en JupyterLab")

g.h1("1. Cómo usar este guion")
g.bullets([
    "Cada diapositiva tiene cinco partes: **mensaje clave** (la idea que el docente debe recordar), **qué decir** (el texto hablado), **explicado fácil** (cómo contarlo si alguien no entendió), **si preguntan** (respuestas rápidas) y **transición** (frase para pasar al siguiente).",
    "No hay que memorizar palabra por palabra. Lo importante es dominar el mensaje clave y los números. Practiquen diciéndolo con sus propias palabras.",
    "No lean la diapositiva: el público ya la está viendo. Expliquen **por qué** importa lo que muestra.",
    "La sección 4 explica los conceptos técnicos de Spark. Todos deben leerla, porque las preguntas son individuales.",
])

g.h1("2. Roles y tiempos")
g.table(["Bloque", "Diapositivas", "Expone", "Tiempo"],
        [["Apertura, contexto y reglas, D1 diagnóstico", "1–3", "Diogo Arango", "3 min 30 s"],
         ["D2 errores del heredado, D3 diseño RDD y resultados", "4–6", "Italo Pfocco", "4 min 15 s"],
         ["D4 validación, D5 arquitectura y particiones", "7–9", "Santiago Quispe", "4 min 30 s"],
         ["Demostración técnica en JupyterLab", "10", "Imanol Ayllon", "5 min"],
         ["Conclusiones y cierre", "11", "Diogo Arango", "1 min"],
         ["Total", "11", "", "≈ 18–19 min"]],
        [7.0, 2.6, 3.8, 2.8])

g.h1("3. Cifras que todo el equipo debe dominar")
g.table(["Concepto", "Valor", "Dónde se ve"],
        [["Filas del CSV", f"{res['total_filas']} (+ encabezado), 7 columnas", "[C11]"],
         ["Duplicados exactos", "20 copias (IDs E00091–E00110)", "[C11]"],
         ["Tiempos vacíos / metas ≤ 0 / temperaturas fuera", "12 / 10 (5 en 0 y 5 en −20) / 15 (0,5 y 12,0 °C)", "[C12]–[C13]"],
         ["Registros con más de un problema · IDs ambiguos", "0 · 0", "[C11]–[C12]"],
         ["Embudo", f"{res['total_filas']} → 2400 únicas → {tv} válidas", "[C21], V1"],
         ["Selección heredada vs corregida", f"{res['sel_heredado']} vs {res['sel_corregido']} (diferencia: 5 metas en 0 + 15 temperaturas)", "[C20]"],
         ["Resultado heredado", "1 en los cuatro centros", "Celda 8"],
         ["Tardanzas reales por centro", f"Centro {tard['Centro']} · Norte {tard['Norte']} · Oriente {tard['Oriente']} · Sur {tard['Sur']}", "[C20], [C30]"],
         ["Puntualidad global corregida", f"{f2(pct)} % ({tp} puntuales de {tv})", "[C30]"],
         ["Mejor / peor centro", f"Centro {f2(IND['Centro']['pct'])} % · Norte {f2(IND['Norte']['pct'])} %", "[C30]"],
         ["Minutos de demora acumulados", f"{td:.0f}", "[C30]"],
         ["Casos real = meta", "27 (puntuales según R4)", "[C38]"],
         ["Efecto de E3 en el % global", f"{f2(pct)} % → {f2(s_e3)} % ({s_e3 - pct:+.2f} pp)", "[C38]"],
         ["Particiones: 1 vs 16", f"{p1:.1f} s vs {p16:.1f} s (mediana)", "[E01]"],
         ["Versiones", f"Python {V['python']} · PySpark {V['pyspark']} · Java {V['java']} · {V['master']}", "[C01]"]],
        [6.0, 7.8, 2.6])

g.h1("4. Conceptos técnicos explicados (lectura obligatoria para todos)")
conceptos = [
    ("RDD", "Es una colección de datos repartida en trozos (particiones) que Spark procesa en paralelo. Es inmutable: cada operación crea un RDD nuevo y nunca modifica el anterior.", "Por eso decimos que el CSV no se toca: limpiamos creando RDD nuevos en memoria."),
    ("Transformación y acción", "Las transformaciones (map, filter, distinct, reduceByKey) solo describen qué hacer. Las acciones (count, collect, take) son las que ejecutan el trabajo y devuelven un resultado.", "Es como escribir una receta (transformaciones) y luego cocinar (acción)."),
    ("Evaluación lazy (perezosa)", "Spark no ejecuta las transformaciones al escribirlas; arma un plan (DAG) y lo ejecuta completo cuando llega una acción. Así puede optimizar el recorrido.", "Si en la demo ves que una celda con solo map es instantánea, es porque todavía no se ejecutó nada."),
    ("Partición", "Cada trozo del RDD. Cada partición genera una tarea por etapa. Es la unidad de paralelismo.", "Con local[2] solo hay 2 hilos: aunque haya 16 particiones, se procesan de 2 en 2."),
    ("Transformación estrecha vs amplia (shuffle)", "Estrecha (map, filter): cada partición se procesa sola. Amplia (distinct, reduceByKey): hay que juntar datos de distintas particiones con la misma clave; eso es el shuffle y es lo más costoso.", "Para saber si dos filas son duplicadas, tienen que terminar en la misma partición: por eso distinct necesita shuffle."),
    ("Driver y executor", "El driver ejecuta el programa principal: arma el DAG, lo divide en etapas y tareas y recibe los resultados. Los executors ejecutan las tareas. En PySpark, nuestras funciones lambda corren en procesos Python worker al lado del executor.", "En local[2] el driver y un único executor están en la misma JVM de la laptop."),
    ("reduceByKey vs groupByKey", "reduceByKey combina los valores de cada clave dentro de cada partición antes del shuffle (map-side combine), así que viaja poco. groupByKey manda todos los valores por la red y recién después agrupa.", "reduceByKey: cada aula cuenta sus votos y manda el total. groupByKey: cada aula manda todas las papeletas."),
    ("Asociativa y conmutativa", "La función de reduceByKey debe dar lo mismo sin importar el orden o el agrupamiento. La suma lo cumple; el porcentaje no.", "(50 % + 30 %) / 2 no es el porcentaje total si los grupos tienen distinto tamaño. Por eso sumamos conteos y dividimos al final."),
    ("cache()", "Guarda en memoria un RDD que se va a reutilizar, para no recalcularlo desde el CSV cada vez.", "Lo usamos en filas, evaluados y validos."),
    ("broadcast", "Envía una variable de solo lectura una sola vez a cada executor, en vez de mandarla dentro de cada tarea.", "La usamos para el conjunto de IDs en cuarentena."),
    ("assert", "Instrucción de Python que detiene la ejecución si la condición es falsa.", "Por eso, si una validación fallara, el notebook se detendría y no habría forma de no verlo."),
    ("SHA-256", "Huella digital de un archivo: si cambia un solo byte, la huella cambia por completo.", "Huella al inicio = huella al final → el CSV no se modificó."),
]
g.table(["Concepto", "Explicación técnica", "Explicado fácil / en nuestro caso"], [list(c) for c in conceptos], [3.2, 7.4, 5.8], size=9)

g.h1("5. Guion por diapositiva")


def bloque(n, titulo, quien, tiempo, clave, decir, facil=None, preguntas=None, trans=None):
    g.h2(f"Diapositiva {n} · {titulo}")
    g.p(f"**Expone:** {quien}  ·  **Tiempo:** {tiempo}")
    g.callout(f"**Mensaje clave:** {clave}")
    g.p("**Qué decir:**")
    for t in (decir if isinstance(decir, list) else [decir]):
        g.p(t)
    if facil:
        g.p(f"**Explicado fácil:** {facil}")
    if preguntas:
        g.p("**Si preguntan:**")
        g.bullets([f"_{q}_ → {a}" for q, a in preguntas])
    if trans:
        g.p(f"**Transición:** «{trans}»")


bloque(1, "Portada, equipo y roles", "Diogo", "30 s",
       "Quiénes somos y cómo está organizada la exposición.",
       "Buenos días. Somos Diogo Arango, Italo Pfocco, Santiago Quispe e Imanol Ayllon, y presentamos la T3: el diagnóstico y la corrección del procesamiento de datos del caso LogiFrío con Apache Spark, usando la API de RDD y ejecutando todo en local. Yo voy a explicar el contexto, las reglas y el diagnóstico de calidad. Italo verá los errores del código heredado y nuestra solución con RDD. Santiago, la validación y la arquitectura. Y al final, Imanol hará la demostración técnica en JupyterLab.")
bloque(2, "Contexto y reglas", "Diogo", "1 min 30 s",
       "El código heredado se ejecuta sin errores, pero no cumple las reglas del negocio; las 7 reglas son nuestro criterio de verdad.",
       ["LogiFrío es una empresa ficticia que transporta insumos refrigerados. Cada envío tiene una meta de tiempo en minutos y debe viajar entre 2 y 8 grados. Un notebook heredado calcula la puntualidad por centro, pero los reportes se contradicen.",
        "Cuando lo ejecutamos, el resultado es el que ven abajo: un 1 para cada centro. Eso no es un conteo ni un porcentaje; solo dice que hubo al menos una tardanza. Con ese número no se puede comparar a los centros.",
        "Para saber qué está mal, primero fijamos las reglas, porque son el criterio para decidir qué es correcto. Las tres primeras deciden qué registro entra: temperatura entre 2 y 8 grados con los límites incluidos, meta estrictamente mayor que cero y tiempo real no vacío. La R4 define la puntualidad: real menor o igual que la meta. Quiero remarcar esto: llegar justo en la meta es puntual. La R5 trata los duplicados, y la R6 y la R7 son las fórmulas del porcentaje y de la demora."],
       "Un código puede correr perfecto y aun así calcular otra cosa. Las reglas son como el enunciado de un examen: si la respuesta no responde a lo que se pide, está mal aunque la letra sea bonita.",
       [("¿Por qué no cambiaron el CSV?", "El enunciado lo prohíbe y además es la evidencia original. Toda la limpieza se hace en memoria con RDD."),
        ("¿Qué significa «real = meta es puntual»?", "La R4 dice puntual si real ≤ meta. Si la meta es 60 y llegó en 60, es puntual.")])
bloque(3, "D1 · Diagnóstico de calidad", "Diogo", "1 min 30 s",
       f"Hay 57 registros problemáticos de {res['total_filas']}, sin solapamiento; quedan {tv} válidos.",
       ["Para el diagnóstico evaluamos cada registro contra todas las reglas a la vez, no solo contra la primera que falla, y guardamos la lista completa de problemas de cada uno. Así pudimos comprobar si un registro fallaba por varias razones.",
        "Encontramos 20 duplicados exactos, 12 tiempos vacíos, 10 metas no positivas (cinco en cero y cinco en menos veinte) y 15 temperaturas fuera de rango, con 0,5 y 12 grados. Ningún registro tiene dos problemas, así que se pueden sumar sin contarlos dos veces.",
        f"Además, los problemas aparecen en bloques de IDs consecutivos y en los cuatro centros. Eso sugiere errores de captura o de integración, no un mal desempeño de un centro. No hubo IDs repetidos con datos distintos, pero dejamos ese control implementado. El embudo final es: {res['total_filas']} filas, 2400 únicas y {tv} válidas."],
       "Es como revisar exámenes: no basta con ver el primer error, anotamos todos los errores de cada examen. Así sabemos que ningún registro tenía dos fallas a la vez.",
       [("¿Qué es un duplicado exacto?", "Una fila idéntica en sus 7 columnas. Se conserva una sola copia."),
        ("¿Y si un ID se repite con datos distintos?", "No elegimos ninguna versión, porque el caso no define cómo. Todo el ID va a cuarentena y se reporta al dueño del dato. Aquí hubo 0 casos."),
        ("¿Por qué no rellenaron los tiempos vacíos?", "Sería inventar datos. La R3 dice que no contribuyen; con 0 saldrían «puntuales» por defecto.")],
       "Estos son los problemas de los datos. Ahora Italo explicará los problemas del código, que resultaron ser más graves.")
bloque(4, "D2 · Errores lógicos", "Italo", "1 min 45 s",
       "Cuatro errores del código (E1–E4) cambian el resultado; el más grave, el max, explica por qué todos los centros dan 1.",
       ["Gracias, Diogo. El bloque heredado tiene cuatro errores que cambian el resultado. **E1:** filtra con meta mayor o igual que cero, así que acepta metas en cero, cuando la regla pide estrictamente mayor. **E2:** la temperatura se filtra con «mayor o igual que 2 OR menor o igual que 8». Con OR, cualquier número cumple al menos una de las dos condiciones: el 12 es mayor que 2 y el 0,5 es menor que 8. Así que el filtro nunca excluye nada y se cuelan las 15 temperaturas fuera de rango. Lo correcto es un AND.",
        "**E3:** la tardanza se calcula con real mayor o igual que la meta, de modo que llegar justo en la meta cuenta como tarde. Eso contradice la R4, y son 27 entregas.",
        f"**E4** es el más grave: agrega con max en lugar de sumar. Cada entrega vale 0 o 1. Miren el ejemplo: 0, 1, 1, 0. El max es 1 y la suma es 2. El max solo responde «¿hubo alguna tardanza?». Como cada centro tiene cientos de entregas, siempre hay al menos una tardía, y por eso los cuatro centros dan 1. Con la suma salen las tardanzas reales: {tard['Centro']}, {tard['Norte']}, {tard['Oriente']} y {tard['Sur']}.",
        "Además, hay tres problemas de completitud: no calculaba el porcentaje ni la demora (E5), convierte con float sin control y un texto tumbaría el proceso (E6), y quita duplicados sin dejar registro (E7)."],
       "Usar max es como preguntar en un salón «¿alguien llegó tarde?» y anotar «sí». Lo que necesitamos es contar cuántos llegaron tarde.",
       [("¿Por qué el OR es siempre verdadero?", "Para que fuera falso, el número tendría que ser menor que 2 y mayor que 8 a la vez, y eso es imposible."),
        ("¿Cuántos registros más dejaba pasar el heredado?", f"20: selecciona {res['sel_heredado']} en vez de {res['sel_corregido']} (5 metas en 0 y 15 temperaturas fuera).")])
bloque(5, "D3 · Flujo RDD y reduceByKey", "Italo", "1 min 30 s",
       "Cada registro válido se convierte en (centro, (1, puntual, demora)); reduceByKey suma esas tuplas y Spark combina dentro de cada partición antes del shuffle.",
       ["Nuestro flujo es una cadena de transformaciones RDD. textFile lee el CSV, filter quita el encabezado y map lo parsea. distinct quita los duplicados exactos; es el primer shuffle. map(evaluar) devuelve los valores tipados y la lista de motivos de exclusión, y filter se queda con los que no tienen motivos. Todo esto es lazy: Spark no ejecuta nada hasta que llega el collect.",
        "La clave está en a_par: cada registro válido se convierte en el par centro y una tupla de tres valores: un 1 que cuenta el registro, un 1 si fue puntual y los minutos de demora. reduceByKey suma esas tuplas posición por posición. Al final, cada centro tiene válidos, puntuales y minutos de demora en una sola pasada.",
        "¿Por qué reduceByKey? Porque la suma es asociativa y conmutativa, y entonces Spark puede sumar dentro de cada partición antes del shuffle. En el ejemplo, la partición 1 ya manda «Norte: 2, 1, 12» en vez de dos registros. groupByKey enviaría todos los registros por la red. Y el porcentaje lo calculamos al final con mapValues, porque promediar porcentajes parciales no da el porcentaje total."],
       "Es como contar votos: cada mesa cuenta los suyos y manda solo el total (reduceByKey), en lugar de enviar todas las papeletas a la central (groupByKey).",
       [("¿Por qué no calcular el % dentro de reduceByKey?", "Porque no es asociativo. Primero se suman los conteos y después se divide."),
        ("¿Dónde están los shuffles?", "En distinct y en reduceByKey. En la demo se ven en el linaje [E02].")])
bloque(6, "D3 · Resultados", "Italo", "1 min",
       f"La puntualidad es baja y homogénea: {f2(pct)} % global, sin diferencias grandes entre centros.",
       f"Con la lógica corregida, la puntualidad global es {f2(pct)} %. El mejor centro es Centro, con {f2(IND['Centro']['pct'])} %, y el más bajo es Norte, con {f2(IND['Norte']['pct'])} %. Son unos tres puntos de diferencia, y con 500 a 650 entregas por centro no alcanza para afirmar que un centro opera peor. Los minutos de demora, {td:.0f} en total, dependen del volumen: Sur y Norte acumulan más porque tienen más entregas. Si dividimos entre las entregas tardías, la demora media es parecida en todos: entre 25 y 27 minutos.",
       "Que Sur tenga más minutos de demora no significa que sea peor: también tiene más envíos. Hay que comparar en proporción.",
       [("¿Por qué no dicen que Norte es el peor?", "La diferencia es pequeña y no hicimos una prueba estadística. Además, el % depende de la mezcla de rutas de cada centro.")],
       "Estos son los números. Ahora Santiago explicará cómo comprobamos que son correctos.")
bloque(7, "D4 · Validación y sensibilidad", "Santiago", "1 min 45 s",
       "El resultado coincide por tres caminos de cálculo distintos, y lo que más movía el indicador era la lógica, no los datos sucios.",
       [f"Gracias, Italo. Un resultado sin validar no sirve, así que hicimos seis comprobaciones. Todas usan assert: si algo no cuadra, el notebook se detiene. **V1** comprueba que no se pierde ningún registro: {res['total_filas']} es igual a 20 duplicados más 37 excluidos más {tv} válidos. **V2** calcula lo mismo con otras operaciones de Spark, aggregateByKey y countByKey. **V3** es la más fuerte: recalcula todo en Python puro, sin Spark, y coincide exactamente. **V4** verifica propiedades que siempre deben cumplirse, como que el porcentaje esté entre 0 y 100. **V5** prueba los bordes de cada regla, por ejemplo que 2,0 y 8,0 grados son válidos y 8,1 no. Y **V6** comprueba que el resultado no cambia con 1, 2, 4 u 8 particiones.",
        f"Además, revisamos a mano una muestra de {NM} registros, elegidos con semilla fija para que sea reproducible, y todos coincidieron.",
        f"A la derecha está la sensibilidad: qué pasaría con el % global si quitáramos cada control. Si no quitamos duplicados, cambia {s_dup - pct:+.2f} puntos; si aceptamos metas no positivas o temperaturas fuera de rango, cambia unas décimas. Pero si contamos el empate como tardanza, que es el error E3, cae a {f2(s_e3)} %, más de un punto. Y con el max se pierde toda la información. Por eso concluimos que los reportes contradictorios venían de la lógica."],
       "V3 es como resolver el mismo ejercicio por dos métodos distintos: si ambos dan exactamente lo mismo, es muy difícil que los dos estén mal.",
       [("¿Qué es un invariante?", "Algo que siempre debe ser cierto, por ejemplo puntuales ≤ válidos. Si no se cumple, hay un error."),
        ("¿Por qué usar una semilla en la muestra?", "Para que cualquiera que vuelva a ejecutar obtenga la misma muestra y pueda verificarla.")])
bloque(8, "D5 · Arquitectura, integridad y privacidad", "Santiago", "1 min 30 s",
       "Trabajamos en local[2]: driver y executor en una sola JVM, con 2 tareas a la vez como máximo; no probamos un clúster.",
       [f"En Spark, el driver es el proceso que ejecuta nuestro programa: arma el plan, lo divide en etapas, separadas por cada shuffle, y en tareas, una por partición, y al final recibe el resultado del collect. Los executors ejecutan esas tareas. En PySpark, nuestras funciones de Python corren en procesos Python worker al lado del executor.",
        f"Nosotros usamos local[2]: el driver y un único executor viven en la misma JVM de la laptop, y el executor tiene dos hilos, así que procesa como máximo dos particiones a la vez. textFile leyó el archivo en {res['part_textfile']} particiones. En un clúster habría varios executors en distintos nodos, y el shuffle viajaría por la red. Ese lado del diagrama es conceptual: no lo probamos.",
        "Abajo están las medidas de calidad. Integridad: calculamos la huella SHA-256 del CSV al inicio y al final, y es idéntica. Trazabilidad: cada registro excluido queda con su motivo en un archivo de salida. Privacidad: los datos son simulados, pero igual solo exportamos agregados y la pareja ID–motivo, y Spark solo escucha en 127.0.0.1."],
       "El driver es el jefe de obra que reparte el trabajo; los executors son los obreros. En local[2] el jefe y un equipo de dos obreros trabajan en la misma casa.",
       [("¿Qué cambiaría en un clúster?", "Más executors y más paralelismo, el shuffle por red y tolerancia a fallos recalculando particiones con el linaje. No lo afirmamos porque no lo probamos.")])
bloque(9, "D5 · Experimento de particiones", "Santiago", "1 min 15 s",
       f"En este equipo, más particiones no aceleraron: de {p1:.1f} s a {p16:.1f} s.",
       [f"Diseñamos un experimento controlado: la misma máquina, la misma sesión, los datos ya en memoria y el mismo cálculo. Solo cambiamos el número de particiones: 1, 2, 4, 8 y 16. Hicimos una corrida de calentamiento y tres mediciones, y tomamos la mediana.",
        f"El tiempo subió de {p1:.1f} segundos con una partición a {p16:.1f} con dieciséis. ¿Por qué? Con dos hilos, más particiones no dan más paralelismo: solo agregan tareas que planificar y procesos Python que lanzar. Con 2400 filas, el cálculo es mínimo y esa sobrecarga domina. Es una hipótesis coherente con las mediciones, y no la extrapolamos a un clúster."],
       "Si tienes dos cajeros, partir la fila en 16 filas pequeñas no atiende más rápido; solo agrega trabajo de organizar las filas.",
       [("¿Entonces cuántas particiones conviene?", "Para este volumen, pocas. La guía de Spark sugiere 2 a 3 tareas por núcleo con volúmenes grandes, pero no lo podemos verificar con este experimento.")],
       "Imanol ahora mostrará todo esto funcionando en JupyterLab.")

g.h2("Diapositiva 10 · Demostración en JupyterLab (Imanol, 5 min)")
g.callout("**Mensaje clave:** todo lo que dijimos está en el notebook, ejecutado en local, y las validaciones pasan.")
demo = [
    ("Mostrar Anaconda Prompt con `(etl_bi)` y la pestaña de JupyterLab en `localhost:8888`.",
     "Esto está corriendo en mi laptop, en el entorno etl_bi de Anaconda. No es Colab: es una ejecución local, como pide el enunciado."),
    ("[C01] versiones.",
     f"Aquí quedan registradas las versiones: Python {V['python']}, PySpark {V['pyspark']}, Java {V['java']}, y el master es {V['master']}, o sea, el driver y el executor están en esta máquina con dos hilos."),
    ("Celda 8, bloque heredado (bajar a la salida).",
     "Este es el bloque original. No lo tocamos; lo dejamos como evidencia. Su salida es un 1 para cada centro."),
    ("[C14].",
     "Aquí copiamos el filtro heredado y medimos qué deja pasar: las 5 metas en cero y las 15 temperaturas fuera de rango. La última línea prueba que la condición de temperatura nunca es falsa: es una tautología."),
    ("[C10] (solo señalar `a_numero` y `evaluar`).",
     "Estas son nuestras funciones de reglas. a_numero convierte con control: si viene un texto, lo marca como error en vez de tumbar el job. evaluar devuelve todos los motivos de exclusión; aquí está meta > 0, que corrige E1, y el intervalo 2 ≤ t ≤ 8, que corrige E2."),
    ("[C20].",
     f"El mismo bloque heredado con las cuatro correcciones, lado a lado. Ahora salen las tardanzas reales, y la selección pasa de {res['sel_heredado']} a {res['sel_corregido']} registros."),
    ("[C30].",
     "Esta es la agregación final. a_par arma la tupla (1, puntual, demora), reduceByKey con sumar_tuplas la suma por centro y mapValues calcula el porcentaje. Aquí está la tabla que presentó Italo."),
    ("[C31] a [C36] (bajar mostrando cada «OK»).",
     "Estas son las seis validaciones. Todas usan assert; si alguna fallara, el notebook se habría detenido aquí. Todas dicen OK. La V3, en [C34], recalcula todo sin Spark y coincide exactamente."),
    ("[E02] linaje.",
     "Esto es el plan de ejecución con toDebugString. Cada salto de indentación es un cambio de etapa; aquí se ve el ShuffledRDD que genera reduceByKey."),
    ("[E01] (solo la salida guardada).",
     f"Este es el experimento de particiones; no lo ejecuto en vivo porque tarda unos 13 minutos. Aquí están las medianas: de {p1:.1f} a {p16:.1f} segundos."),
    ("[C40] hash final.",
     "Y para cerrar, la huella SHA-256 final es igual a la inicial: el CSV original no se modificó. Le devuelvo la palabra a Diogo."),
]
g.table(["#", "Acción en JupyterLab", "Qué decir"], [[str(i + 1), a, b] for i, (a, b) in enumerate(demo)], [0.8, 5.2, 10.6], size=9)
g.callout(["**Ruta rápida si el docente pide ejecutar en vivo (≈ 1–2 min):** Kernel → Restart Kernel. Hacer clic en la celda [E01] y usar **Run → Run All Above Selected Cell**. Así se ejecuta todo menos el experimento. Después ejecutar [E02], [C39] y [C40] una por una.",
           "**Si aparece «Python worker failed to connect back»:** es un problema del entorno, no de los datos. Reiniciar el kernel y volver a ejecutar desde la primera celda."])

bloque(11, "Conclusiones y cierre", "Diogo", "1 min",
       "El problema era sobre todo de lógica; lo corregimos con RDD, lo validamos por tres caminos y documentamos los límites.",
       [f"Para cerrar. En D1 encontramos 57 registros problemáticos, sin solapamiento. En D2 vimos que los reportes contradictorios venían sobre todo de la lógica: el OR, el mayor o igual y el max. En D3, con reduceByKey sobre tuplas, la puntualidad va de {f2(IND['Norte']['pct'])} % a {f2(IND['Centro']['pct'])} %, con {f2(pct)} % global. En D4 lo verificamos por tres caminos y a mano. Y en D5 vimos que en local más particiones aumentan el tiempo, sin extrapolarlo a un clúster.",
        "Recomendamos validar meta, temperatura y tiempo en el origen; formalizar con Operaciones la regla de empate y la política para IDs ambiguos; y automatizar las validaciones. Declaramos que usamos IA como apoyo, y cada número sale de la ejecución real del notebook. Gracias; quedamos atentos a sus preguntas."])

g.h1("6. Banco de preguntas individuales")
qa = [
    ("Imanol", "¿Por qué importan SparkSession si solo usan RDD?", "Es el punto de entrada de Spark. De ahí sacamos `sc = spark.sparkContext` y todo el procesamiento es RDD: textFile, map, filter, distinct, reduceByKey. No usamos DataFrames ni Spark SQL."),
    ("Italo", "¿Por qué reduceByKey y no groupByKey?", "reduceByKey combina dentro de cada partición antes del shuffle, y viaja una tupla por centro y partición. groupByKey movería todos los registros."),
    ("Italo", "¿Por qué no calculan el % dentro de reduceByKey?", "La función debe ser asociativa y conmutativa. La suma lo es y el porcentaje no. Se suman los conteos y se divide al final con mapValues."),
    ("Imanol", "¿Qué es una transformación lazy?", "Spark solo arma el plan (DAG) con map, filter, etc. Se ejecuta cuando hay una acción: count, collect, take o reduce."),
    ("Imanol", "¿Para qué usan cache()?", "Para no recalcular desde el CSV un RDD que se reutiliza, como filas, evaluados y validos."),
    ("Imanol", "¿Para qué sirve el broadcast?", "Envía el conjunto de IDs en cuarentena una sola vez a cada executor, no dentro de cada tarea."),
    ("Diogo", "¿Qué harían con un ID repetido con datos distintos?", "No elegir ninguna versión: cuarentena del ID completo y reporte al dueño del dato. En este archivo hubo 0 casos; el control está en [C11] y [C21]."),
    ("Diogo", "¿Por qué no rellenaron los tiempos vacíos?", "Sería inventar datos. La R3 dice que no contribuyen; con 0 saldrían puntuales por defecto."),
    ("Italo", "¿Por qué real = meta es puntual?", "Por la R4: puntual si real ≤ meta. Son 27 entregas y cambian el % en más de un punto."),
    ("Santiago", "¿Cómo saben que el resultado es correcto?", "Tres caminos dan exactamente lo mismo: reduceByKey, aggregateByKey y Python puro (V3). Además hay invariantes, casos de borde y una muestra manual."),
    ("Santiago", "¿Por qué más particiones fue más lento?", "En local[2] solo corren dos tareas a la vez; más particiones solo agregan tareas, planificación y procesos Python. Con 2400 filas, esa sobrecarga domina."),
    ("Santiago", "¿Qué cambiaría en un clúster?", "Varios executors en nodos, shuffle por red y recuperación de particiones con el linaje. No lo probamos y no afirmamos tiempos."),
    ("Santiago", "¿Cómo garantizan que no modificaron el CSV?", "SHA-256 al inicio [C02] y al final [C40], comparados con assert. Además, los RDD son inmutables."),
    ("Imanol", "¿Qué pasa si una columna numérica trae texto?", "a_numero lo marca como ERROR y el registro se excluye con su motivo; el job no se cae. Probado en V5 (caso T9)."),
    ("Italo", "¿Por qué distinct es una transformación amplia?", "Para comparar filas iguales, sus copias tienen que terminar en la misma partición: eso exige un shuffle."),
    ("Santiago", "¿Qué son el driver y el executor en su ejecución?", "El driver arma el DAG, planifica y recibe resultados; el executor ejecuta tareas. En local[2] ambos están en la misma JVM, con 2 hilos."),
    ("Diogo", "¿Por qué no dicen que Norte es el peor centro?", "La diferencia es de unos 3 pp con 500–650 entregas por centro; no alcanza sin un análisis estadístico, y la mezcla de rutas también influye."),
    ("Todos", "¿Cómo usaron la IA?", "Como apoyo para revisar el código y redactar borradores, y lo declaramos en el informe. Cada número sale de la ejecución real y lo verificamos con V1–V6 y la muestra manual. Podemos explicar cada celda."),
]
g.table(["Responde", "Pregunta", "Respuesta corta"], [[a, b, c] for a, b, c in qa], [2.2, 5.0, 9.4], size=9)
g.save(OUT / "T3_Guion_Exposicion.docx")

# ═══════════════════════════════════════════════════════════════════════════════
#  GUION DEL VIDEO
# ═══════════════════════════════════════════════════════════════════════════════
v = Doc("Guion del video", "Versión detallada y técnica · 17–19 min · presentación de 11 diapositivas + recorrido del código en JupyterLab")

v.h1("1. Recomendaciones de grabación")
v.bullets([
    "Grabar en **1080p** con OBS Studio o con la grabación de Teams/Zoom. Usar micrófono de auricular, en un lugar sin eco.",
    "Grabar **por escenas** (tabla de la sección 2) y unirlas después: si alguien se equivoca, solo se repite su escena.",
    "En JupyterLab: zoom a 125 %, tema claro, barra lateral cerrada. Señalar con el cursor la línea de la que se habla.",
    "Usar el notebook **ya ejecutado**. En la escena de [E01] se muestra la salida guardada; no hace falta esperar los 13 min.",
    "Mostrar al inicio Anaconda Prompt con `(etl_bi)` y la URL `localhost:8888`: así queda claro que la ejecución es local.",
    "Hablar más lento que en la exposición: en el video la explicación es más completa y el público puede pausar.",
])

v.h1("2. Escaleta")
esc = [("1", "0:00–0:45", "Diogo", "Diapositiva 1", "Presentación del equipo, objetivo y ruta del video"),
       ("2", "0:45–2:30", "Diogo", "Diapositiva 2", "Situación problemática y las siete reglas"),
       ("3", "2:30–3:30", "Diogo", "Diapositiva 3", "Resumen del diagnóstico D1"),
       ("4", "3:30–5:30", "Imanol", "JupyterLab: celdas 4–6, [C01], [C02]", "Entorno local, SparkSession, carga RDD, versiones y hash"),
       ("5", "5:30–7:30", "Imanol", "JupyterLab: [C10]–[C14]", "El diagnóstico D1 en código"),
       ("6", "7:30–9:00", "Italo", "Diapositiva 4", "D2: errores E1–E7 y por qué sale 1"),
       ("7", "9:00–11:00", "Imanol", "JupyterLab: celda 8, [C20], [C21], [C30], [E02]", "Corrección y agregación con reduceByKey"),
       ("8", "11:00–12:15", "Italo", "Diapositivas 5–6", "D3: diseño del flujo e interpretación de resultados"),
       ("9", "12:15–13:15", "Santiago", "Diapositiva 7", "D4: estrategia de validación y sensibilidad"),
       ("10", "13:15–15:00", "Imanol", "JupyterLab: [C31]–[C38]", "Validaciones con assert y muestra manual"),
       ("11", "15:00–16:45", "Santiago", "Diapositivas 8–9 + salida de [E01]", "D5: arquitectura, particiones e integridad"),
       ("12", "16:45–17:30", "Imanol", "JupyterLab: [C39]–[C41]", "Evidencias exportadas y hash final"),
       ("13", "17:30–18:30", "Diogo", "Diapositiva 11", "Conclusiones, recomendaciones, IA y cierre")]
v.table(["#", "Tiempo", "Quién", "Pantalla", "Contenido"], [list(e) for e in esc], [0.8, 2.2, 2.0, 5.6, 6.0], size=9)

v.h1("3. Guion completo por escena")


def escena(n, tiempo, quien, pantalla, parrafos, concepto=None):
    v.h2(f"Escena {n} · {tiempo} · {quien}")
    v.p(f"**En pantalla:** {pantalla}")
    for t in parrafos:
        v.p(t)
    if concepto:
        v.callout(f"**Concepto para explicar en esta escena:** {concepto}")


escena(1, "0:00–0:45", "Diogo", "Diapositiva 1. Cámaras de los cuatro integrantes.", [
    "Hola. Somos el equipo de la T3 del curso Base de Datos Avanzadas y Big Data: Diogo Arango, Italo Pfocco, Santiago Quispe e Imanol Ayllon.",
    "En este video vamos a explicar cómo diagnosticamos y corregimos el procesamiento de datos del caso LogiFrío con Apache Spark, usando la API de RDD. Primero veremos el problema y las reglas; después recorreremos el código en JupyterLab, celda por celda; luego la validación y la arquitectura; y al final, las conclusiones.",
])
escena(2, "0:45–2:30", "Diogo", "Diapositiva 2 (contexto y reglas). Señalar primero la salida del heredado y luego la tabla de reglas.", [
    "LogiFrío es una organización ficticia que transporta insumos refrigerados. Cada envío tiene una meta de tiempo en minutos y debe mantenerse entre 2 y 8 grados. Con esos registros, un notebook heredado calcula la puntualidad por centro: Norte, Sur, Oriente y Centro.",
    "El problema es que los reportes son contradictorios. Cuando ejecutamos el notebook heredado, devuelve un 1 para cada centro. Eso no es un conteo ni un porcentaje; solo significa que en cada centro hubo al menos una entrega tardía. Con ese número no se puede comparar nada.",
    "Antes de tocar el código fijamos las reglas, porque son el criterio para decidir qué está bien o mal. R1: la temperatura válida está entre 2 y 8 grados, límites incluidos. R2: la meta debe ser estrictamente mayor que cero. R3: un registro sin tiempo real no contribuye. R4: una entrega es puntual si el tiempo real es menor o igual que la meta; llegar justo en la meta es puntual. R5: se identifican los duplicados exactos, y si hay IDs repetidos con datos distintos, se explica cómo se resolvería sin inventar una política. R6 y R7 son las fórmulas: porcentaje igual a cien por puntuales entre válidos, y demora igual a la suma de max(0, real menos meta).",
    "Las restricciones fueron usar PySpark RDD, trabajar en Anaconda y JupyterLab en local y no modificar el CSV original.",
])
escena(3, "2:30–3:30", "Diogo", "Diapositiva 3 (D1).", [
    "Para el diagnóstico evaluamos cada registro contra todas las reglas a la vez y guardamos la lista completa de problemas de cada uno, no solo el primero. Así comprobamos si los problemas se superponen.",
    "Encontramos 20 duplicados exactos, entre los IDs E00091 y E00110; 12 registros con el tiempo real vacío; 10 metas no positivas, cinco en cero y cinco en menos veinte; y 15 temperaturas fuera de rango, de 0,5 y 12 grados. Ningún registro tiene más de un problema, así que los 57 se suman sin contarlos dos veces.",
    f"Aparecen en bloques de IDs consecutivos y en los cuatro centros, lo que sugiere errores de captura o integración y no el desempeño de un centro. No encontramos IDs repetidos con datos distintos, ni valores no numéricos, ni fechas inválidas, pero dejamos esos controles implementados. El embudo final es: {res['total_filas']} filas leídas, 2400 únicas y {tv} válidas. Ahora Imanol mostrará cómo se obtuvo esto en el código.",
])
escena(4, "3:30–5:30", "Imanol", "Anaconda Prompt con `conda activate etl_bi` y `jupyter lab` → notebook en `localhost:8888` → celdas 4, 5 y 6 → [C01] → [C02].", [
    "Estamos en Anaconda Prompt, con el entorno etl_bi activo, y JupyterLab corriendo en localhost. Todo se ejecuta en esta computadora.",
    "Las celdas 4 a 6 son del notebook original y no las cambiamos. En la celda 4, PYSPARK_PYTHON apunta al mismo intérprete del kernel, para que los procesos Python worker usen el mismo Python. Se crea la SparkSession con master local[2] y la dirección 127.0.0.1. La SparkSession es solo el punto de entrada: de ahí sacamos sc, el SparkContext, y desde ese momento todo el trabajo es con RDD. La celda 5 es una prueba previa: un parallelize con tres elementos para confirmar que la JVM y Python se comunican antes de tocar los datos.",
    "En la celda 6, sc.textFile crea el RDD de líneas. Se toma el encabezado con first, se filtra, y cada línea se parsea con el módulo csv. Aquí todavía no se ha leído nada: Spark solo armó el plan.",
    f"La celda [C01] registra las versiones, porque el enunciado lo pide: Python {V['python']}, PySpark {V['pyspark']}, Java {V['java']}, master {V['master']} y defaultParallelism {V['par']}. La versión de Java se la pedimos a la propia JVM que levantó Spark, para que no haya duda.",
    "En [C02] calculamos la huella SHA-256 del CSV, leyendo el archivo por bloques. La volvemos a calcular al final: si es igual, queda demostrado que el archivo original no se modificó.",
], "**Evaluación lazy.** Las transformaciones solo describen el trabajo; Spark lo ejecuta cuando llega una acción como count o collect. Por eso la celda 6 es casi instantánea hasta el count final.")
escena(5, "5:30–7:30", "Imanol", "[C10] → [C11] → [C12] (sin abrir [C13] completa) → [C14].", [
    "En [C10] están las funciones de reglas. Son funciones puras, que no dependen de Spark, y por eso las podemos probar por separado. a_numero hace una conversión controlada: quita espacios y devuelve VACIO, ERROR u OK con el valor. Así un texto como «abc» no tumba el job, como pasaría con el float directo de la función heredada, y un tiempo con solo espacios se reconoce como vacío.",
    "evaluar recibe la fila como lista de textos y va acumulando motivos: TIEMPO_FALTANTE si no hay tiempo real; META_NO_POSITIVA si la meta es menor o igual que cero, que es la corrección de E1; y TEMP_FUERA_RANGO si la temperatura no está en el intervalo cerrado de 2 a 8, que es la corrección de E2. Devuelve un diccionario con los valores tipados y la lista de motivos.",
    "En [C11] cada fila se convierte en tupla, porque las listas no son hashables y tanto distinct como reduceByKey necesitan claves hashables. Contamos cuántas veces aparece cada fila con map a (fila, 1) y reduceByKey con suma: las que aparecen más de una vez son duplicados exactos. Después de distinct buscamos IDs repetidos: si un ID sigue repetido después de quitar los exactos, es que tiene versiones distintas. En este archivo son cero.",
    "En [C12] usamos flatMap: un registro con dos problemas generaría dos pares, y así cada motivo se cuenta por separado. El resultado coincide con lo que mostró Diogo y confirma que ningún registro tiene más de un problema. [C13] lista cada registro problemático, que es la evidencia del Anexo A del informe.",
    "En [C14] copiamos el filtro heredado tal cual y medimos qué deja pasar: las cinco metas en cero y las quince temperaturas fuera de rango. La última línea lo demuestra formalmente: ningún registro hace falsa la condición de temperatura heredada. Es una tautología.",
], "**map vs flatMap.** map devuelve exactamente un elemento por registro; flatMap puede devolver cero, uno o varios. Con flatMap, un registro con dos motivos aporta dos pares (motivo, 1).")
escena(6, "7:30–9:00", "Italo", "Diapositiva 4 (D2). Señalar fila por fila E1–E4 y luego el ejemplo 0, 1, 1, 0.", [
    "Con el diagnóstico de Imanol, ahora vemos los errores lógicos. E1: el heredado filtra con meta mayor o igual que cero y deja pasar las metas en cero; la regla exige estrictamente mayor. E2: la temperatura se filtra con «mayor o igual que 2 OR menor o igual que 8». Con OR, cualquier número cumple al menos una condición: 12 es mayor que 2, y 0,5 es menor que 8. Así que el filtro nunca excluye nada. Lo correcto es un AND, o el intervalo cerrado de 2 a 8.",
    "E3: la tardanza se calcula con real mayor o igual que meta, y llegar justo en la meta cuenta como tarde. Eso contradice la R4, y en este archivo son 27 entregas. E4 es el más grave: reduceByKey con max. Los valores son 0 o 1, y el max de ceros y unos es 1 en cuanto hay una sola tardanza.",
    f"En el ejemplo, un centro con entregas 0, 1, 1, 0 da 1 con max y 2 con la suma. Como cada centro tiene cientos de entregas, siempre hay alguna tardía, y por eso los cuatro dan 1. Con la suma salen los conteos reales: {tard['Centro']} en Centro, {tard['Norte']} en Norte, {tard['Oriente']} en Oriente y {tard['Sur']} en Sur.",
    "Además hay tres problemas de completitud y robustez: E5, no calcula porcentaje ni demora; E6, el float sin control puede detener el trabajo; y E7, el distinct quita duplicados sin registrar cuántos ni cuáles, ni detecta IDs repetidos con datos distintos.",
])
escena(7, "9:00–11:00", "Imanol", "Celda 8 → [C20] (ambas salidas visibles) → [C21] → [C30] → [E02].", [
    "Esta es la celda 8, el bloque heredado. No la modificamos; la dejamos como evidencia. Su salida es la lista con un 1 por centro.",
    f"En [C20] está el mismo bloque, línea por línea, con las cuatro correcciones: meta mayor que cero, intervalo cerrado de temperatura, tardanza solo si real es mayor que meta y reduceByKey con add en lugar de max. La salida compara ambas versiones: el heredado selecciona {res['sel_heredado']} registros y el corregido {res['sel_corregido']}.",
    "[C20] es solo para comparar. El conjunto válido de verdad se arma en [C21], aplicando la política de exclusión. Los IDs ambiguos se envían con broadcast. Cada registro queda clasificado con su motivo principal o como VALIDO, y los excluidos no se pierden: se guardan con su motivo. Hacemos cache de los válidos porque los reutilizamos en varias celdas.",
    "[C30] es el corazón del trabajo. a_par convierte cada registro válido en (centro, (1, puntual, demora)): el 1 cuenta el registro, puntual es 1 si real es menor o igual que la meta (R4), y demora es max(0, real menos meta) (R7). sumar_tuplas suma posición por posición, y reduceByKey la aplica por centro. Después, mapValues calcula el porcentaje, protegido contra la división entre cero, y el collect es seguro porque solo trae cuatro filas.",
    "En [E02] mostramos el linaje con toDebugString. Cada cambio de indentación es un límite de etapa, y ahí se ve el ShuffledRDD que genera reduceByKey.",
], "**broadcast.** Una variable de solo lectura que se envía una vez a cada executor. Sin broadcast, el set de IDs viajaría serializado dentro de cada tarea.")
escena(8, "11:00–12:15", "Italo", "Diapositiva 5 (flujo y reduceByKey) → diapositiva 6 (resultados).", [
    "Este es el flujo completo como diagrama. Las cajas blancas son transformaciones estrechas: map y filter trabajan dentro de cada partición, sin mover datos. Las de color salmón son amplias: distinct y reduceByKey requieren un shuffle, es decir, redistribuir datos entre particiones. La azul es la acción collect, que trae el resultado al driver.",
    "¿Por qué reduceByKey y no groupByKey? En el ejemplo con dos particiones, cada una suma localmente sus tuplas por centro, y al shuffle solo llega una tupla por centro y partición. groupByKey enviaría todos los registros. Con 2363 filas no se nota, pero con millones sí. Y el porcentaje se deja para el final porque no es asociativo: el promedio de porcentajes parciales no es el porcentaje total.",
    f"Resultados: la puntualidad global es {f2(pct)} %. Centro tiene {f2(IND['Centro']['pct'])} %, Oriente {f2(IND['Oriente']['pct'])} %, Sur {f2(IND['Sur']['pct'])} % y Norte {f2(IND['Norte']['pct'])} %. Ningún centro llega al 40 %, y la brecha entre el mejor y el peor es de unos tres puntos: con 500 a 650 entregas por centro, no alcanza para afirmar que uno opera peor. Los minutos acumulados, {td:.0f} en total, dependen del volumen; por entrega tardía, la demora media es parecida en todos.",
], "**Map-side combine.** reduceByKey aplica la función dentro de cada partición antes del shuffle. Por eso la función debe ser asociativa y conmutativa: el resultado no puede depender del orden en que se combinan los parciales.")
escena(9, "12:15–13:15", "Santiago", "Diapositiva 7 (validación y sensibilidad).", [
    "Un resultado sin validar no sirve, así que diseñamos seis comprobaciones, y todas usan assert: si alguna falla, el notebook se detiene y no hay forma de que un error pase en silencio.",
    f"La estrategia es comparar por caminos independientes: otra operación de Spark, un cálculo sin Spark, invariantes que siempre deben cumplirse y casos de borde. Además, una muestra manual de {NM} registros: seis válidos al azar con semilla 2026, dos casos frontera donde real es igual a meta y un excluido de cada motivo.",
    f"También medimos la sensibilidad: cuánto cambia el porcentaje global si se omite cada control. Sin quitar duplicados queda en {f2(s_dup)} %, aceptando metas no positivas en {f2(s_meta)} % y aceptando temperaturas fuera de rango en {f2(s_temp)} %; son décimas. Pero si se cuenta el empate como tardanza, cae a {f2(s_e3)} %. La lógica pesa más que los datos sucios.",
])
escena(10, "13:15–15:00", "Imanol", "[C31] → [C32] → [C33] → [C34] → [C35] → [C36] → [C37] → [C38].", [
    "En [C31] está V5: diez casos sintéticos que inventamos para probar los bordes de cada regla. Temperatura 2,0 y 8,0 son válidas; 8,1 y 1,9 no. Meta 0 y menos veinte se excluyen. Real igual a meta es puntual con demora cero. Un tiempo con solo espacios cuenta como vacío. El texto «abc» se marca como no numérico sin romper nada, y el mes 13 es una fecha inválida. Además, la celda demuestra que el filtro heredado aceptaba los casos T3, T4 y T5, que son inválidos.",
    "[C32] es V1, la conservación: filas leídas igual a copias duplicadas más excluidos más válidos. Ningún registro se perdió ni se contó dos veces.",
    "[C33] es V2: el mismo cálculo con aggregateByKey, que separa la función que agrega un registro de la que junta los resultados parciales, y un conteo con countByKey. Ambos coinciden con reduceByKey.",
    "[C34] es V3, la más fuerte: un recálculo con Python puro y el módulo csv, sin Spark. Recorre el archivo, salta duplicados y aplica las reglas. Coincide exactamente por centro. Si nuestra lógica RDD tuviera un error, sería muy raro que dos implementaciones distintas coincidieran.",
    "[C35] es V4, los invariantes: puntuales entre cero y válidos, porcentaje entre 0 y 100, minutos de demora positivos solo si hubo tardanzas y suma global coherente. [C36] es V6: el resultado es idéntico con 1, 2, 4 y 8 particiones.",
    "[C37] saca la muestra manual con takeSample y semilla fija; el informe muestra la verificación a mano de cada fila. Y [C38] calcula la sensibilidad que explicó Santiago.",
], "**Validación independiente.** Una prueba vale más cuando no comparte código con lo que prueba. V3 no usa Spark ni nuestras funciones: si coincide, es muy improbable que ambos estén mal de la misma forma.")
escena(11, "15:00–16:45", "Santiago", "Diapositiva 8 (arquitectura) → JupyterLab: salida de [E01] → diapositiva 9 (gráfico).", [
    "En Spark, el driver es el proceso que ejecuta el programa: crea el SparkContext, arma el DAG de transformaciones, lo divide en etapas en cada shuffle y cada etapa en tareas, una por partición. Los executors ejecutan esas tareas y guardan las particiones en caché. En PySpark, nuestras funciones de Python se ejecutan en procesos Python worker aparte de la JVM.",
    f"Nosotros usamos local[2]: el driver y un único executor están en la misma JVM, en esta máquina, y el executor tiene dos hilos, así que procesa como máximo dos particiones a la vez. textFile leyó el archivo en {res['part_textfile']} particiones. En un clúster habría un gestor como YARN o Kubernetes, varios executors en distintos nodos, y el shuffle iría por la red. Ese lado del diagrama es conceptual: no lo probamos, y no afirmamos nada sobre su rendimiento.",
    "Las medidas de calidad: integridad, con el hash SHA-256 al inicio y al final; trazabilidad, con cada exclusión y su motivo en un archivo de salida y las versiones, la semilla y el linaje registrados; y privacidad, con minimización (solo exportamos agregados y el par ID–motivo) y Spark ligado a 127.0.0.1.",
    f"El experimento [E01] fue controlado: misma máquina, misma sesión, los datos ya en caché para no medir el disco y el mismo cálculo completo. Solo cambiamos el número de particiones: 1, 2, 4, 8 y 16. Por cada una hicimos una corrida de calentamiento y tres mediciones, y reportamos la mediana. El assert confirma que el resultado es el mismo en todas.",
    f"El tiempo subió de {p1:.1f} segundos con una partición a {p16:.1f} con dieciséis. Con dos hilos, más particiones no dan más paralelismo; solo agregan tareas que planificar, bloques de shuffle y procesos Python que lanzar. Con unas 2400 filas el cálculo es mínimo y domina esa sobrecarga. Lo planteamos como una hipótesis coherente con las mediciones, no como una medición de cada componente.",
], "**Por qué usar la mediana.** La primera ejecución y algunos picos pueden salir más lentos por causas externas. La mediana de tres mediciones, después de un calentamiento, es más estable que el promedio.")
escena(12, "16:45–17:30", "Imanol", "[C39] → explorador de archivos con `02_Notebook/salidas` → [C40] → [C41].", [
    "[C39] exporta las evidencias a la carpeta salidas: indicadores_por_centro.csv, con los cuatro centros, y registros_excluidos.csv, con cada ID excluido, su motivo principal y todos sus motivos. También registramos los duplicados, para que quede trazado qué se descartó.",
    "[C40] vuelve a calcular el SHA-256 del CSV y lo compara con el inicial mediante un assert. Son idénticos: el archivo original no se tocó. [C41] cierra la sesión de Spark para liberar la JVM y los procesos Python.",
])
escena(13, "17:30–18:30", "Diogo", "Diapositiva 11 (conclusiones). Cerrar con los cuatro en cámara.", [
    f"Para cerrar: en D1 encontramos 57 registros problemáticos, sin solapamiento. En D2 vimos que los reportes contradictorios venían sobre todo de la lógica: la condición con OR, el mayor o igual en la tardanza y el max. En D3, con reduceByKey sobre tuplas, la puntualidad va de {f2(IND['Norte']['pct'])} % a {f2(IND['Centro']['pct'])} %, con {f2(pct)} % global. En D4 lo verificamos por tres caminos y a mano. Y en D5 vimos que en local más particiones aumentan el tiempo, sin extrapolarlo a un clúster.",
    "Recomendamos validar meta, temperatura y tiempo en el origen; formalizar con Operaciones la regla de empate y la política para IDs ambiguos; automatizar las validaciones V1 a V6; y reportar el porcentaje junto con los válidos y excluidos.",
    "Declaramos que usamos Claude, de Anthropic, como apoyo para revisar el código y redactar borradores. Cada número que mostramos sale de la ejecución real del notebook en nuestra máquina, y lo verificamos. Gracias por su atención.",
])
v.save(OUT / "T3_Guion_Video.docx")
print("Guiones generados en", OUT)
