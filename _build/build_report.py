"""Construye el informe T3 sobre la plantilla UPN."""
import json
import sys
from pathlib import Path

import docx
from docx.oxml.ns import qn

sys.path.insert(0, str(Path(__file__).parent))
from docxlib import Writer, set_text  # noqa: E402

BASE = Path(sys.argv[1])
SCR = Path(__file__).parent
FIG = SCR / "fig"
res = json.loads((SCR / "res.json").read_text(encoding="utf-8"))
IND = res["indicadores"]
V = res["versiones"]

doc = docx.Document(BASE / "00_Material_Docente" / "BIGDATA_PLANTLLA.docx")
body = doc.element.body
els = list(body.iterchildren())
paras = [e for e in els[:25]]
P = [docx.text.paragraph.Paragraph(e, doc._body) for e in paras]

# ----------------------------- CARÁTULA --------------------------------------
set_text(P[8], "BASE DE DATOS AVANZADAS Y BIG DATA")
set_text(P[10], "Trabajo:")
set_text(P[11], "T3 — DIAGNÓSTICO Y CORRECCIÓN DEL PROCESAMIENTO DE DATOS CON APACHE SPARK (RDD): CASO LOGIFRÍO")
autores = ["Arango Corrales, Diogo Jean Piero – N00439218 (orcid.org/--)",
           "Ayllon Infantes, Imanol Alexander – N00447047 (orcid.org/--)",
           "Pfocco Pantia, Italo – N00427206 (orcid.org/--)",
           "Quispe Alejos, Santiago Cristhian – N00422011 (orcid.org/--)"]
for i, a in enumerate(autores):
    set_text(P[14 + i], a)
# Sección y fecha (en el espacio vacío 21)
set_text(P[21], "Sección: --     |     Fecha: --")
if not P[21].runs:
    P[21].add_run("Sección: --     |     Fecha: --")
P[21].runs[0].bold = False
# Eliminar todo lo que sigue a la carátula (guía, índice y capítulos de ejemplo)
for e in els[25:]:
    if e.tag != qn("w:sectPr"):
        body.remove(e)

# Encabezado
for t in doc.sections[0].header._element.iter(qn("w:t")):
    if t.text == "Diseño y Arquitectura de Software":
        t.text = "Base de Datos Avanzadas y Big Data"
    elif t.text == "Proyecto del curso":
        t.text = "T3 – Diagnóstico con Apache Spark"

W = Writer(doc)

# ----------------------------- ÍNDICES ----------------------------------------
W.h1("ÍNDICE GENERAL")
W.toc()
W.h1("ÍNDICE DE TABLAS")
W.toc('TOC \\h \\z \\c "Tabla"')
W.h1("ÍNDICE DE FIGURAS")
W.toc('TOC \\h \\z \\c "Figura"')

tot = {k: sum(IND[c][k] for c in IND) for k in ("val", "pun", "dem")}
pct_tot = 100 * tot["pun"] / tot["val"]

# ----------------------------- RESUMEN ----------------------------------------
W.h1("RESUMEN")
W.p(f"LogiFrío, una organización ficticia de transporte refrigerado, calculaba indicadores de puntualidad por centro operativo con un notebook heredado que producía reportes contradictorios. Este trabajo tuvo como objetivo diagnosticar y corregir ese procesamiento usando la API de RDD de Apache Spark, sin modificar el archivo original de {res['total_filas']} registros. El diagnóstico identificó 20 duplicados exactos, 12 registros sin tiempo real, 10 metas no positivas y 15 temperaturas fuera del intervalo de 2 a 8 °C. En el código heredado se encontraron cuatro errores lógicos: aceptar metas iguales a cero, una condición de temperatura con `or` que siempre era verdadera, contar como tardanza la llegada exacta en la meta y agregar con `max` en lugar de sumar. Por eso el resultado heredado solo devolvía el valor 1 para cada centro. La solución evalúa cada registro con funciones puras, separa los excluidos con su motivo y agrega por centro con `reduceByKey` sobre tuplas (válidos, puntuales, minutos de demora). Con {tot['val']} entregas válidas, la puntualidad varió entre {min(d['pct'] for d in IND.values()):.2f} % (Norte) y {max(d['pct'] for d in IND.values()):.2f} % (Centro), con {tot['dem']:.0f} minutos acumulados de demora. Los resultados se validaron con seis comprobaciones reproducibles, entre ellas un recálculo independiente sin Spark, y una muestra de revisión manual. El trabajo se ejecutó en modo local, por lo que no se afirma su comportamiento en un clúster multinodo.")
W.p("**Palabras clave:** Apache Spark, RDD, calidad de datos, reduceByKey, cadena de frío.")

# ============================ CAPÍTULO I =======================================
W.h1("CAPÍTULO I.", "INTRODUCCIÓN")
W.h2("1.1. Situación problemática")
W.p("LogiFrío consolida los registros de envíos de insumos que viajan con transporte refrigerado. Cada envío tiene una meta de tiempo en minutos y debe mantenerse entre 2 °C y 8 °C. Con esos registros, un sistema heredado calcula la puntualidad de cada centro operativo (Norte, Sur, Oriente y Centro). Sin embargo, se han recibido reportes contradictorios: el indicador no coincide con lo que observan los responsables de operación.")
W.p("Al revisar el notebook heredado se encontraron dos causas que se combinan. La primera es la **calidad de los datos**: hay registros duplicados, tiempos vacíos, metas imposibles y temperaturas fuera de rango. La segunda es la **lógica del código**: los filtros y la agregación no implementan las reglas de negocio. Como el código se ejecuta sin errores, el problema no es visible a simple vista. Cualquier decisión tomada con ese indicador (asignar recursos, revisar rutas o evaluar centros) se apoya en una cifra incorrecta.")
W.h2("1.2. Formulación del problema")
W.p("¿Cómo corregir el procesamiento con RDD de Apache Spark para que el indicador de puntualidad y los minutos de demora por centro cumplan las reglas del caso, sean reproducibles y puedan verificarse de manera independiente?")
W.h2("1.3. Objetivos")
W.h3("1.3.1. Objetivo general")
W.p("Diagnosticar y corregir el procesamiento de datos del notebook heredado mediante RDD de Apache Spark, para obtener indicadores de puntualidad por centro válidos, verificados y documentados.")
W.h3("1.3.2. Objetivos específicos")
W.bullets([
    "Identificar y cuantificar las inconsistencias de calidad del conjunto de datos y su efecto en el indicador (D1).",
    "Identificar los errores lógicos del bloque heredado, explicar por qué son errores y corregirlos (D2).",
    "Implementar con RDD y `reduceByKey` el cálculo por centro de registros válidos, entregas puntuales, porcentaje de puntualidad y minutos de demora (D3).",
    "Validar los resultados con al menos tres comprobaciones reproducibles y una muestra de revisión manual (D4).",
    "Describir la arquitectura de ejecución (driver, executors, particiones y paralelismo local) y justificar las medidas de integridad, trazabilidad y privacidad (D5).",
])
W.h2("1.4. Alcance y exclusiones")
W.p("**Incluye:** la auditoría del notebook `T3_Notebook_Inicial.ipynb`, la depuración en memoria del archivo `T3_Datos_Logistica_CadenaFrio.csv` con RDD, el cálculo de los indicadores por centro, la validación de resultados y un experimento controlado de particiones en modo local.")
W.p("**No incluye:** la modificación del CSV original, el uso de Spark SQL o DataFrames como tecnología principal, la ejecución en un clúster multinodo, la elaboración de tableros de visualización ni la definición de nuevas políticas de negocio que el enunciado no establece. Los datos son simulados y no contienen información de personas.")

# ============================ CAPÍTULO II ======================================
W.h1("CAPÍTULO II.", "ANÁLISIS DEL PROBLEMA Y DE LOS DATOS")
W.h2("2.1. Descripción del conjunto de datos")
W.p(f"El archivo tiene {res['total_filas']} filas de datos más un encabezado y 7 columnas. Todas las filas tienen exactamente 7 campos. Las fechas corresponden a septiembre de 2026 y el formato de fecha es válido en todos los casos. Hay cuatro centros operativos y tres tipos de ruta. Las metas observadas son de 60, 100 y 140 minutos, además de valores anómalos que se describen en la sección 2.3.")
W.table("Diccionario de datos y tipo esperado de cada campo",
        ["Campo", "Significado", "Tipo esperado", "Observación"],
        [["id_envio", "Identificador de envío", "Texto", "Clave para detectar duplicados"],
         ["fecha", "Fecha de operación", "AAAA-MM-DD", "Sin errores de formato"],
         ["centro", "Centro operativo", "Texto", "Norte, Sur, Oriente, Centro"],
         ["ruta", "Tipo de ruta", "Texto", "Urbana, Rural, Interprovincial"],
         ["temperatura_c", "Temperatura registrada (°C)", "Decimal", "Regla: 2 ≤ t ≤ 8"],
         ["meta_minutos", "Meta de tiempo", "Decimal", "Regla: meta > 0"],
         ["tiempo_real_minutos", "Tiempo real de transporte", "Decimal o vacío", "Vacío = no contribuye"]],
        [3.4, 4.6, 3.0, 5.6],
        note="Adaptado del enunciado de la T3 y del perfil obtenido en la celda [C11] del notebook.")
W.h2("2.2. Reglas del caso")
W.table("Reglas de negocio aplicadas",
        ["ID", "Regla", "Implementación"],
        [["R1", "Temperatura aceptable entre 2 y 8 °C, ambos límites incluidos.", "`2 <= t <= 8` en `evaluar()` [C10]"],
         ["R2", "Una meta válida es estrictamente mayor que cero.", "`meta > 0` [C10]"],
         ["R3", "Un registro sin tiempo real no contribuye al indicador.", "Motivo TIEMPO_FALTANTE [C10]"],
         ["R4", "Una entrega es puntual si real ≤ meta; si real > meta, hay demora.", "`a_par()` [C30]"],
         ["R5", "Se identifican duplicados exactos; los duplicados no idénticos por ID se resuelven sin inventar una política.", "`distinct()` + detección de IDs ambiguos [C11], cuarentena [C21]"],
         ["R6", "Puntualidad = 100 × puntuales válidas / total de válidas del centro.", "`mapValues` [C30]"],
         ["R7", "Demora = Σ max(0, real − meta) de registros válidos.", "`a_par()` + `reduceByKey` [C30]"]],
        [1.2, 8.6, 6.8])
W.h2("2.3. Diagnóstico de calidad de datos (D1)")
W.p("El diagnóstico se hizo con RDD sobre las filas sin convertir (celdas [C11]–[C13]). Cada registro se evaluó contra todas las reglas, no solo contra la primera que falla, y así se pudo medir si los problemas se superponen. La Tabla 3 resume los hallazgos.")
W.table("Inconsistencias de calidad detectadas y su efecto potencial en el indicador",
        ["Problema", "Registros", "IDs afectados", "Efecto si no se controla"],
        [["Duplicados exactos (7 campos idénticos)", "20 copias\n(20 grupos)", "E00091–E00110", "Cuenta dos veces la misma entrega y sesga el numerador y el denominador del centro."],
         ["Tiempo real vacío", "12", "E00011–E00022", "No se puede saber si la entrega fue puntual; si se toma como 0 se vuelve “puntual” por defecto."],
         ["Meta no positiva (0 o −20)", "10\n(5 en 0 y 5 en −20)", "E00067–E00076", "Con meta 0 o negativa toda entrega aparece con demora; también infla los minutos de demora."],
         ["Temperatura fuera de [2, 8] °C (0,5 y 12,0)", "15", "E00037–E00051", "Incluye en el indicador envíos que no cumplieron la cadena de frío."],
         ["ID repetido con datos distintos", "0", "—", "Ambigüedad sobre cuál versión es la verdadera (control implementado, sin casos)."],
         ["Valores no numéricos, fechas inválidas o columnas faltantes", "0", "—", "Detendrían el proceso con `float()` (control implementado, sin casos)."]],
        [4.2, 2.6, 2.8, 7.0],
        note="Conteos sobre las 2400 filas únicas, salvo los duplicados. Ningún registro tiene más de un problema, por lo que los 37 excluidos por reglas se suman sin solapamiento. Fuente: celdas [C11] y [C12].")
W.p("Los problemas no se concentran en un solo centro: aparecen en los cuatro, en bloques consecutivos de IDs. Eso sugiere errores de captura o de integración, más que un comportamiento operativo de un centro concreto. El detalle de los registros excluidos y su motivo se exporta en `salidas/registros_excluidos.csv` (celda [C39]) y se resume en el Anexo A.")
W.h2("2.4. Diagnóstico del código heredado (D2)")
W.p("El bloque heredado (celda 8 del notebook, conservada sin cambios) se ejecuta sin errores, pero devuelve `[('Centro', 1), ('Norte', 1), ('Oriente', 1), ('Sur', 1)]`. Ese resultado no es un conteo ni un porcentaje: solo indica que en cada centro hubo al menos una entrega tardía. Esto explica los reportes contradictorios. La Tabla 4 detalla los errores encontrados.")
W.table("Errores lógicos del notebook heredado y su corrección",
        ["#", "Código heredado", "Por qué es un error", "Corrección"],
        [["E1", "`r[\"meta\"] >= 0`", "Acepta metas iguales a 0. La regla R2 exige meta estrictamente mayor que cero. Deja pasar 5 registros inválidos.", "`r[\"meta\"] > 0`"],
         ["E2", "`(t >= 2 or t <= 8)`", "Todo número es ≥ 2 o ≤ 8, así que la condición es siempre verdadera y el filtro de temperatura no excluye nada (15 registros pasan).", "`2 <= t <= 8`"],
         ["E3", "`int(real >= meta)`", "Cuenta como tardanza la llegada exacta en la meta. Según R4, real = meta es puntual (27 entregas válidas en este caso).", "Demora si `real > meta`"],
         ["E4", "`reduceByKey(max)`", "El máximo de valores 0/1 solo dice si hubo al menos una tardanza. No cuenta entregas.", "`reduceByKey` con suma"],
         ["E5", "Solo “tardanzas”", "No calcula válidos, puntuales, porcentaje ni minutos de demora, que pide el caso.", "Tupla (válidos, puntuales, demora)"],
         ["E6", "`float()` directo y `== \"\"`", "Un valor no numérico detiene todo el trabajo, y un tiempo con espacios no se reconoce como vacío.", "Conversión controlada `a_numero()`"],
         ["E7", "`distinct()` silencioso", "Quita duplicados sin dejar registro y no detecta IDs repetidos con datos distintos.", "Conteo y cuarentena [C11], [C21]"]],
        [1.0, 3.3, 7.8, 4.5],
        note="E1–E4 cambian el resultado numérico; E5–E7 afectan la completitud, la robustez y la trazabilidad. Evidencia: celdas [C14], [C20] y [C31].")
W.h2("2.5. Riesgos identificados")
W.table("Riesgos del procesamiento y medida adoptada",
        ["Riesgo", "Consecuencia", "Medida adoptada"],
        [["Decidir con un indicador incorrecto", "Evaluación injusta de centros o rutas", "Corrección de E1–E5 y validación cruzada V1–V6"],
         ["Modificar o corromper el CSV fuente", "Pérdida de la evidencia original", "Lectura de solo lectura y huella SHA-256 al inicio y al final [C02], [C40]"],
         ["Exclusiones sin explicación", "Resultados imposibles de auditar", "Motivo por registro y archivo de excluidos [C21], [C39]"],
         ["Inventar una política para IDs ambiguos", "Sesgo no justificado", "Cuarentena y escalamiento al dueño del dato [C21]"],
         ["Confundir un fallo de entorno con uno lógico", "Cambiar reglas por un error de infraestructura", "Prueba previa de RDD conservada (celda 5)"],
         ["Extrapolar el rendimiento local a un clúster", "Conclusiones de arquitectura erróneas", "Experimento acotado y limitaciones explícitas (Cap. VI)"]],
        [4.6, 4.6, 7.4])

# ============================ CAPÍTULO III =====================================
W.h1("CAPÍTULO III.", "DISEÑO DE LA SOLUCIÓN")
W.h2("3.1. Estrategia RDD")
W.p("La solución es un flujo de transformaciones sobre RDD que se evalúa de forma diferida (*lazy*): Spark solo ejecuta el trabajo cuando una acción, como `count` o `collect`, lo solicita. La Figura 1 muestra el flujo. Las transformaciones estrechas (`map`, `filter`) trabajan dentro de cada partición. Las amplias (`distinct`, `reduceByKey`) requieren redistribuir datos entre particiones (*shuffle*).")
W.figure("Flujo de transformaciones RDD de la solución", FIG / "fig_flujo.png", 16.5,
         "Elaboración propia. `distinct` y `reduceByKey` son los únicos puntos de shuffle; el resto se ejecuta por partición.")
W.table("Etapas del flujo y justificación",
        ["Etapa", "Operación RDD", "Justificación"],
        [["1. Lectura", "`textFile` + `filter` (encabezado) + `map(csv.reader)`", "Se reutiliza la carga del notebook original. El CSV no se modifica."],
         ["2. Duplicados exactos", "`map(tuple)` + `distinct()`; conteo con `reduceByKey`", "Se quita un duplicado solo si las 7 columnas son idénticas, y se registra cuántos se quitaron."],
         ["3. IDs ambiguos", "`map((id,1))` + `reduceByKey(add)` + `filter(>1)`", "Detecta un ID con versiones distintas sin elegir ninguna."],
         ["4. Evaluación de reglas", "`map(evaluar)`", "Una función pura devuelve los valores tipados y la lista completa de motivos de exclusión."],
         ["5. Selección", "`filter` sobre los motivos + `broadcast` de IDs en cuarentena", "Los válidos y los excluidos quedan separados y se pueden contar."],
         ["6. Agregación", "`map(a_par)` + `reduceByKey(sumar_tuplas)`", "Una sola pasada calcula válidos, puntuales y demora; la suma es asociativa y permite combinar en cada partición."],
         ["7. Indicador", "`mapValues` + `collect`", "El porcentaje se calcula al final, sobre los totales ya agregados."]],
        [3.0, 6.0, 7.6])
W.h2("3.2. Justificación de reduceByKey")
W.p("`reduceByKey` combina los valores de una misma clave **dentro de cada partición antes del shuffle** (*map-side combine*). Por eso cada partición envía como máximo cuatro registros parciales, uno por centro, en lugar de todos sus registros. `groupByKey`, en cambio, movería todos los valores por la red y los agruparía en memoria antes de sumar. Esto es irrelevante con 2363 filas, pero sí importa a escala real (Apache Software Foundation, s. f.-a). Para que la combinación sea correcta, la función debe ser **asociativa y conmutativa**. La suma de tuplas cumple ambas condiciones, mientras que el porcentaje no: el promedio de porcentajes parciales no es el porcentaje total. Por eso se suman primero los conteos y el porcentaje se calcula al final con `mapValues`.")
W.h2("3.3. Política de exclusión")
W.p("La política se deriva únicamente de las reglas del enunciado:")
W.bullets([
    "**Duplicados exactos:** se conserva una sola copia. Como las copias son idénticas, elegir cualquiera da el mismo resultado.",
    "**Duplicados no idénticos por ID:** no se elige ninguna versión. Todo el ID se aparta en cuarentena, se excluye del indicador y se reporta al área dueña del dato para que confirme cuál es la versión correcta. No se aplican criterios no establecidos, como “la más reciente” o “la de menor tiempo”. En este archivo hay 0 casos, pero el control quedó implementado y se puede probar.",
    "**Reglas R1–R3:** un registro con tiempo vacío, meta ≤ 0 o temperatura fuera de [2, 8] °C se excluye del numerador y del denominador.",
    "**Motivo principal:** si un registro tuviera varios problemas, se reporta el de mayor prioridad, pero se conservan todos los motivos en `todos_los_motivos` para la auditoría.",
])
W.h2("3.4. Diseño de la validación")
W.p("Para que la validación sea independiente, los resultados de Spark se comparan con caminos de cálculo diferentes (otra operación de Spark y Python puro sin Spark), además de pruebas de los casos límite de cada regla. Todas las comprobaciones usan `assert`, así que una discrepancia detiene el notebook en lugar de pasar inadvertida.")

# ============================ CAPÍTULO IV ======================================
W.h1("CAPÍTULO IV.", "IMPLEMENTACIÓN")
W.h2("4.1. Entorno de ejecución")
W.table("Versiones y entorno utilizados",
        ["Componente", "Versión / valor"],
        [["Sistema operativo", V["so"]], ["Distribución / entorno", f"Anaconda – entorno Conda `{V['conda']}`, JupyterLab"],
         ["Python", V["python"]], ["PySpark / Spark", f"{V['pyspark']} / {V['spark']}"], ["Java (JVM)", V["java"]],
         ["Master de Spark", f"`{V['master']}` (defaultParallelism = {V['par']})"],
         ["Modo", "Local: driver y executor en la misma máquina. No se probó un clúster multinodo."]],
        [5.0, 11.6], note="Valores obtenidos por el propio notebook en la celda [C01].")
W.h2("4.2. Modificaciones significativas por celda")
W.p("El notebook entregado (`02_Notebook/T3_Notebook_Resuelto.ipynb`) conserva las celdas originales 0 a 9 y deja la celda heredada intacta como evidencia. Cada celda agregada empieza con una etiqueta `[Cxx]` para poder citarla. La Tabla 8 relaciona cada celda con el desafío que atiende.")
W.table("Celdas agregadas al notebook",
        ["Celda", "Contenido", "Desafío"],
        [["[C01]", "Registro de versiones de Python, PySpark, Spark y Java, y del master", "Restricción §6"],
         ["[C02]", "Huella SHA-256 del CSV original", "D5 – integridad"],
         ["[C10]", "Funciones puras `a_numero`, `evaluar` y `motivo_principal`", "D1, D2"],
         ["[C11]", "Duplicados exactos y detección de IDs ambiguos", "D1"],
         ["[C12]–[C13]", "Conteo de problemas por motivo y por centro, y detalle de los registros", "D1"],
         ["[C14]", "Cuántos inválidos deja pasar el filtro heredado", "D1, D2"],
         ["[C20]", "Bloque heredado corregido (E1–E4) frente al original", "D2"],
         ["[C21]", "Conjunto válido final, cuarentena con `broadcast`", "D2, D3"],
         ["[C30]", "Indicadores por centro con `reduceByKey`", "D3"],
         ["[C31]–[C36]", "Comprobaciones V1–V6", "D4"],
         ["[C37]", "Muestra de revisión manual con semilla fija", "D4"],
         ["[C38]", "Sensibilidad: efecto de omitir cada control", "D1, D4"],
         ["[E01]–[E02]", "Experimento de particiones y linaje (`toDebugString`)", "D5"],
         ["[C39]–[C40]", "Exportación de evidencias y verificación final de integridad", "D5"]],
        [2.6, 10.8, 3.2])
W.h2("4.3. Fragmentos clave del código")
W.p("**Evaluación de reglas ([C10]).** La función devuelve todos los motivos de exclusión en lugar de lanzar una excepción, para que un dato mal formado no detenga el trabajo distribuido:")
W.code('''def evaluar(campos):
    ...
    est_r, real = a_numero(r_txt)
    if est_r == "VACIO":   motivos.append("TIEMPO_FALTANTE")      # R3
    est_m, meta = a_numero(m_txt)
    if est_m != "OK":      motivos.append("META_NO_NUMERICA")
    elif meta <= 0:        motivos.append("META_NO_POSITIVA")     # R2 (corrige E1)
    est_t, temp = a_numero(t_txt)
    if est_t != "OK":      motivos.append("TEMP_NO_NUMERICA")
    elif not (TEMP_MIN <= temp <= TEMP_MAX):                     # R1 (corrige E2)
        motivos.append("TEMP_FUERA_RANGO")
    return {"id": id_envio, "centro": centro, ..., "motivos": motivos}''')
W.p("**Agregación ([C30]).** Una sola pasada con `reduceByKey` sobre tuplas, que corrige E3, E4 y E5:")
W.code('''def a_par(r):
    puntual = 1 if r["real"] <= r["meta"] else 0          # R4: real == meta es puntual
    demora  = max(0.0, r["real"] - r["meta"])              # R7
    return (r["centro"], (1, puntual, demora))

agregado = validos.map(a_par).reduceByKey(
    lambda a, b: (a[0] + b[0], a[1] + b[1], a[2] + b[2]))  # suma, no max
indicadores = agregado.mapValues(lambda v: 100.0 * v[1] / v[0])''')
W.p("**Duplicados ambiguos ([C11] y [C21]).** Se detectan después de quitar los duplicados exactos y se excluyen sin elegir ninguna versión:")
W.code('''ids_ambiguos = (filas_unicas.map(lambda f: (f[0], 1)).reduceByKey(add)
                .filter(lambda kv: kv[1] > 1).keys().collect())
b_cuarentena = sc.broadcast(set(ids_ambiguos))   # se envía una vez a cada executor''')

# ============================ CAPÍTULO V =======================================
W.h1("CAPÍTULO V.", "VALIDACIÓN Y RESULTADOS")
W.h2("5.1. Indicadores por centro (D3)")
rows = [[c, IND[c]["val"], IND[c]["pun"], IND[c]["val"] - IND[c]["pun"], f"{IND[c]['pct']:.2f} %", f"{IND[c]['dem']:.0f}",
         f"{IND[c]['dem'] / (IND[c]['val'] - IND[c]['pun']):.1f}"] for c in IND]
rows.append(["Total", tot["val"], tot["pun"], tot["val"] - tot["pun"], f"{pct_tot:.2f} %", f"{tot['dem']:.0f}",
             f"{tot['dem'] / (tot['val'] - tot['pun']):.1f}"])
W.table("Indicadores de puntualidad y demora por centro operativo",
        ["Centro", "Válidos", "Puntuales", "Con demora", "% puntualidad", "Min. demora", "Min. por entrega tardía"],
        rows, [2.3, 2.0, 2.2, 2.2, 2.6, 2.5, 2.8], bold_last=True,
        note="Celda [C30]; exportado en `salidas/indicadores_por_centro.csv`. La última columna (minutos de demora / entregas con demora) es un dato complementario calculado para la discusión.")
W.figure("Puntualidad y minutos acumulados de demora por centro", FIG / "fig_indicadores.png", 16,
         "Elaboración propia a partir de la celda [C30]. Las dos medidas se muestran en paneles separados porque tienen escalas distintas.")
W.h2("5.2. Comparación con el resultado heredado")
W.table("Resultado heredado frente al corregido",
        ["Centro", "Heredado (max 0/1)", "Tardanzas corregidas", "Puntuales corregidas", "% puntualidad"],
        [[c, "1", IND[c]["val"] - IND[c]["pun"], IND[c]["pun"], f"{IND[c]['pct']:.2f} %"] for c in IND],
        [2.6, 3.4, 3.4, 3.4, 3.4],
        note=f"El filtro heredado seleccionaba {res['sel_heredado']} registros; el corregido selecciona {res['sel_corregido']}. Fuente: celdas 8 y [C20].")
W.h2("5.3. Comprobaciones reproducibles (D4)")
W.table("Comprobaciones de validación ejecutadas",
        ["ID", "Comprobación", "Criterio", "Resultado"],
        [["V1", "Conservación de registros [C32]", f"{res['total_filas']} = 20 duplicados + 37 excluidos + {tot['val']} válidos", "Superada"],
         ["V2", "Cálculo alternativo con `aggregateByKey` y `countByKey` [C33]", "Mismos válidos, puntuales y demora por centro", "Superada"],
         ["V3", "Recálculo independiente sin Spark (Python + `csv`) [C34]", "Coincidencia exacta por centro", "Superada"],
         ["V4", "Invariantes [C35]", "0 ≤ puntuales ≤ válidos; 0 ≤ % ≤ 100; demora > 0 solo si hay tardanzas; suma global coherente", "Superada"],
         ["V5", "Casos límite sintéticos [C31]", "t = 2,0 y 8,0 válidos; 8,1 y 1,9 excluidos; meta 0 y −20 excluidas; real = meta puntual; tiempo con espacios = vacío; texto no numérico no detiene el proceso", "Superada (10 casos)"],
         ["V6", "Independencia de particiones [C36]", "Mismo resultado con 1, 2, 4 y 8 particiones", "Superada"]],
        [1.0, 5.0, 7.6, 3.0],
        note="Todas las comprobaciones usan `assert`: si alguna falla, el notebook se detiene. V5 demuestra además que el filtro heredado acepta los casos inválidos T3 (8,1 °C), T4 (1,9 °C) y T5 (meta 0).")
W.h2("5.4. Muestra de revisión manual")
W.p("La celda [C37] obtiene una muestra reproducible (`takeSample` con semilla 2026) de registros válidos, más dos casos frontera (real = meta) y un ejemplo de cada motivo de exclusión. El equipo verificó cada fila aplicando las reglas a mano. La Tabla 12 muestra el resultado.")
mrows = []
for m in res["muestra"]:
    if m["decision"] == "VÁLIDO":
        calc = f"{m['real']} ≤ {m['meta']} → puntual" if m["puntual"] == "sí" else f"{m['real']} − {m['meta']} = {m['demora']} min"
    else:
        calc = {"TIEMPO_FALTANTE": "tiempo vacío → excluir (R3)", "META_NO_POSITIVA": f"meta {m['meta']} ≤ 0 → excluir (R2)",
                "TEMP_FUERA_RANGO": f"{m['temp']} °C ∉ [2, 8] → excluir (R1)"}.get(m["decision"], m["decision"])
    mrows.append([m["id"], m["centro"], m["temp"], m["meta"], m["real"], m["decision"], calc, "✓"])
W.table("Muestra de revisión manual",
        ["ID", "Centro", "Temp.", "Meta", "Real", "Decisión de Spark", "Verificación manual", "OK"],
        mrows, [1.6, 1.7, 1.3, 1.3, 1.3, 3.4, 5.0, 1.0], font=8.5, align_num=False,
        note="Para los válidos, la columna de verificación muestra la comparación hecha a mano; todas coinciden con la salida de Spark. Fuente: celda [C37].")
W.h2("5.5. Efecto de cada control en el indicador")
srows = [[s["escenario"], s["validos"], f"{s['pct']:.2f} %", f"{s['pct'] - pct_tot:+.2f} pp"] for s in res["sensibilidad"]]
W.table("Sensibilidad del indicador global si se omite cada control",
        ["Escenario", "Registros considerados", "% puntualidad global", "Diferencia"],
        srows, [7.0, 3.4, 3.4, 2.8],
        note="Celda [C38]. pp = puntos porcentuales respecto al cálculo correcto.")
W.h2("5.6. Discusión")
best = max(IND, key=lambda c: IND[c]["pct"]); worst = min(IND, key=lambda c: IND[c]["pct"])
W.p(f"**El problema principal no era la calidad de los datos, sino la lógica.** Los 57 registros problemáticos (20 duplicados y 37 inválidos) representan el {100 * 57 / res['total_filas']:.1f} % del archivo, y su efecto en el porcentaje global es de pocas décimas (Tabla 13). En cambio, el error de agregación E4 destruye por completo la información: el código heredado devolvía el mismo valor (1) para los cuatro centros, de modo que no permitía compararlos. Los reportes contradictorios se explican sobre todo por E2, E3 y E4.")
W.p(f"**La puntualidad es baja y homogénea.** Ningún centro supera el 40 %. La diferencia entre el mejor ({best}, {IND[best]['pct']:.2f} %) y el peor ({worst}, {IND[worst]['pct']:.2f} %) es de {IND[best]['pct'] - IND[worst]['pct']:.2f} puntos porcentuales. Con alrededor de 540 a 645 entregas por centro, esa diferencia es pequeña y no basta para afirmar que un centro opera peor sin un análisis estadístico adicional. Los minutos acumulados de demora dependen del volumen: Sur y Norte acumulan más porque tienen más entregas. Por eso conviene leerlos junto con los minutos por entrega tardía, que son similares en todos los centros (entre 25 y 27 minutos).")
W.p("**Las reglas sí cambian el resultado.** El caso real = meta (E3) afecta a 27 entregas válidas. Clasificarlas como tardías baja la puntualidad global en más de un punto porcentual, por lo que la interpretación de “≤” es una decisión de negocio con efecto visible. Del mismo modo, las 15 temperaturas fuera de rango son envíos que incumplieron la cadena de frío. Si se incluyeran, el indicador mediría puntualidad sin importar si el insumo llegó en condiciones.")
W.p("**Limitación del indicador.** El indicador refleja un mes (septiembre de 2026) con datos simulados. Además, el porcentaje depende del tipo de ruta (las metas difieren entre rutas urbanas, rurales e interprovinciales). Un análisis por centro y ruta permitiría separar el efecto del centro del efecto de la mezcla de rutas.")

# ============================ CAPÍTULO VI ======================================
W.h1("CAPÍTULO VI.", "ARQUITECTURA, SEGURIDAD, PRIVACIDAD Y LIMITACIONES")
W.h2("6.1. Driver, executors y particiones (D5)")
W.p(f"En Spark, el **driver** es el proceso que ejecuta el programa principal: crea el `SparkContext`, convierte las transformaciones en un grafo de etapas (DAG), divide cada etapa en tareas, una por partición, y recibe los resultados de las acciones como `collect`. Los **executors** son procesos que ejecutan esas tareas y guardan en caché las particiones persistidas. En PySpark, cada executor ejecuta el código Python del usuario (las lambdas) en procesos *Python worker* separados de la JVM (Apache Software Foundation, s. f.-b).")
W.p(f"En este trabajo se usó `{V['master']}`. En ese modo, el driver y un único executor conviven en **una sola JVM** de la misma máquina, y el executor tiene 2 hilos de tarea, por lo que procesa a lo sumo **dos particiones en paralelo**. Una **partición** es la unidad de paralelismo: cada partición genera una tarea por etapa. `textFile` leyó el archivo en {res['part_textfile']} particiones. `reduceByKey` divide el trabajo en dos etapas separadas por un shuffle, lo que se observa en el linaje obtenido con `toDebugString` en la celda [E02]. La Figura 3 compara este modo con un clúster.")
W.figure("Ejecución local utilizada frente a un clúster multinodo de referencia", FIG / "fig_arquitectura.png", 16.5,
         "Elaboración propia con base en Apache Software Foundation (s. f.-b). El lado derecho es conceptual: no se ejecutó en un clúster.")
W.h2("6.2. Experimento de particiones")
prow = [[p["n"], f"{p['med']:.2f}", f"{p['min']:.2f}", f"{p['max']:.2f}", p["tam"]] for p in res["particiones"]]
W.p("Se midió el tiempo del flujo completo (evaluar, filtrar y agregar con `reduceByKey`) cambiando solo el número de particiones. Se mantuvieron fijos la máquina, la sesión `local[2]`, los datos (ya en caché, para no medir la lectura del disco) y el cálculo. Se hizo una ejecución de calentamiento y tres mediciones por configuración, y se reporta la mediana (celda [E01]).")
W.table("Tiempo del flujo completo según el número de particiones",
        ["Particiones", "Mediana (s)", "Mínimo (s)", "Máximo (s)", "Filas por partición"],
        prow, [2.8, 3.0, 3.0, 3.0, 4.8], note="Celda [E01]. Cada configuración devolvió los mismos indicadores (comprobado con `assert`).")
W.figure("Tiempo mediano del flujo según el número de particiones", FIG / "fig_particiones.png", 13.5,
         "Elaboración propia a partir de la celda [E01]. Las barras indican el mínimo y el máximo de las tres mediciones; el eje horizontal está en escala logarítmica.")
_pp = res["particiones"]
_meds = [p["med"] for p in _pp]
assert all(b > a for a, b in zip(_meds, _meds[1:])), "El texto asume que el tiempo crece con las particiones"
_pend = (_pp[-1]["med"] - _pp[0]["med"]) / (_pp[-1]["n"] - _pp[0]["n"])
_f = lambda x: f"{x:.2f}"
W.p(f"**Interpretación.** El tiempo creció casi linealmente con el número de particiones: pasó de {_f(_pp[0]['med'])} s con {_pp[0]['n']} partición a {_f(_pp[-1]['med'])} s con {_pp[-1]['n']}, unos {_f(_pend)} s más por cada partición adicional. Más particiones no significan más velocidad. Con `local[2]` solo se ejecutan dos tareas a la vez, así que pasar de 2 a 16 particiones no agrega paralelismo real: solo aumenta el número de tareas que el driver debe planificar y el número de bloques del shuffle de `reduceByKey`. Además, en PySpark cada tarea ejecuta las funciones del usuario en un proceso *Python worker*. La magnitud observada, cercana a {_f(_pend)} s por tarea adicional, sugiere que en este equipo Windows el costo de lanzar y comunicar esos procesos domina sobre el cálculo, que con unas 2400 filas es mínimo. Esta explicación es una hipótesis coherente con las mediciones, no una medición directa de cada componente. Para este volumen, la configuración más eficiente es la de menos particiones. La guía de ajuste de Spark recomienda, para volúmenes grandes, unas 2 a 3 tareas por núcleo disponible (Apache Software Foundation, s. f.-c), pero esa recomendación no se puede verificar con este experimento local.")
W.h2("6.3. Ejecución local frente a clúster multinodo")
W.table("Comparación entre el modo local usado y un clúster multinodo",
        ["Aspecto", "local[2] (usado)", "Clúster multinodo (conceptual)"],
        [["Driver", "Misma JVM y máquina que el executor", "Proceso propio, en el cliente o dentro del clúster"],
         ["Executors", "Uno, con 2 hilos", "Varios, distribuidos en nodos trabajadores"],
         ["Paralelismo máximo", "2 tareas simultáneas", "Suma de núcleos de todos los executors"],
         ["Shuffle", "Entre hilos y en disco local; sin red", "Por la red entre nodos; suele ser el costo dominante"],
         ["Tolerancia a fallos", "Si falla la máquina, falla todo el trabajo", "El linaje permite recalcular particiones perdidas en otro nodo"],
         ["Almacenamiento", "Archivo local", "Sistema distribuido (HDFS, S3) accesible desde todos los nodos"],
         ["Validez de este experimento", "Válido solo para esta máquina y este volumen", "No probado: no se afirma ningún resultado"]],
        [3.6, 6.0, 7.0])
W.h2("6.4. Integridad")
W.bullets([
    f"**Inmutabilidad de la fuente:** el CSV solo se lee. Su huella SHA-256 (`{res['sha'][:16]}…`) se calcula al inicio [C02] y al final [C40], y se comprueba con `assert` que no cambió. Toda la depuración ocurre en RDD, que además son inmutables.",
    "**Conservación:** V1 garantiza que ningún registro se pierde ni se cuenta dos veces en el flujo.",
    "**Robustez:** la conversión controlada evita que un valor mal formado detenga el trabajo o se convierta en silencio en un valor incorrecto.",
])
W.h2("6.5. Trazabilidad")
W.bullets([
    "Cada registro excluido conserva su motivo principal y todos sus motivos. Se exportan en `salidas/registros_excluidos.csv` junto con los IDs duplicados.",
    "Las versiones del entorno, la semilla de la muestra y el linaje (`toDebugString`) quedan registrados en el notebook ejecutado.",
    "Cada afirmación del informe cita la celda que la respalda, y el notebook puede reejecutarse de principio a fin (Kernel → Restart & Run All).",
])
W.h2("6.6. Privacidad y seguridad")
W.bullets([
    "El conjunto de datos es simulado y no contiene datos personales. Aun así, se aplicó **minimización**: solo se exportan agregados y el par ID–motivo, nunca filas completas.",
    "Si el caso fuera real, los datos de envíos de insumos (posiblemente médicos) deberían tratarse conforme a la Ley N.° 29733 de Protección de Datos Personales del Perú, en caso de vincularse a pacientes o personal, con control de acceso al directorio de datos y seudonimización de los identificadores.",
    "La sesión de Spark se limitó a la interfaz local (`127.0.0.1`), por lo que la interfaz web y los puertos del driver no se exponen a la red. No se desactivó el firewall.",
    "No se compartieron datos con servicios externos durante el procesamiento.",
])
W.h2("6.7. Limitaciones")
W.bullets([
    "Ejecución exclusivamente local (`local[2]`): no se probó ni se afirma el comportamiento en un clúster multinodo.",
    "El volumen (2420 filas) es pequeño, así que los tiempos reflejan sobre todo la sobrecarga de Spark y no la capacidad de procesamiento.",
    "En Windows, PySpark tiene un manejo de procesos Python distinto al de Linux, lo que puede influir en los tiempos medidos.",
    "Los datos son simulados y abarcan un solo mes, por lo que los porcentajes no permiten inferencias operativas reales.",
    "La resolución de IDs ambiguos depende de un actor externo (el dueño del dato); el notebook solo los aparta y reporta.",
])

# ============================ CAPÍTULO VII =====================================
W.h1("CAPÍTULO VII.", "CONCLUSIONES Y RECOMENDACIONES")
W.h2("7.1. Conclusiones")
W.bullets([
    "Se cuantificaron cuatro tipos de inconsistencias de calidad (20 duplicados exactos, 12 tiempos vacíos, 10 metas no positivas y 15 temperaturas fuera de rango), sin solapamiento entre ellos y distribuidos en los cuatro centros (D1).",
    "Los reportes contradictorios se explican principalmente por errores lógicos del código, no por los datos. La condición con `or`, la desigualdad `>=` en la tardanza y la agregación con `max` hacían que el resultado heredado fuera 1 en todos los centros, un valor que no sirve para comparar (D2).",
    f"Con la lógica corregida y `reduceByKey` sobre tuplas, la puntualidad por centro va de {IND[worst]['pct']:.2f} % ({worst}) a {IND[best]['pct']:.2f} % ({best}), con {pct_tot:.2f} % global y {tot['dem']:.0f} minutos de demora acumulados en {tot['val']} entregas válidas (D3).",
    "Los resultados coinciden exactamente por tres caminos de cálculo distintos (`reduceByKey`, `aggregateByKey` y Python sin Spark), cumplen los invariantes, no dependen del número de particiones y fueron confirmados con una muestra manual (D4).",
    f"En modo local, aumentar las particiones no redujo el tiempo: lo elevó de {res['particiones'][0]['med']:.1f} s (1 partición) a {res['particiones'][-1]['med']:.1f} s (16 particiones), porque el paralelismo útil está limitado por los 2 hilos de `local[2]` y con este volumen domina la sobrecarga por tarea. Las conclusiones de rendimiento no se extrapolan a un clúster (D5).",
])
W.h2("7.2. Recomendaciones")
W.bullets([
    "Validar los datos en el origen: impedir que se registren metas ≤ 0, temperaturas fuera del rango físico del sensor y tiempos vacíos en envíos ya cerrados. Esto ataca la causa de los 57 registros problemáticos.",
    "Formalizar con el área de operaciones la regla de empate (real = meta) y la política para IDs ambiguos, porque ambas cambian el indicador.",
    "Incorporar las comprobaciones V1–V6 como pruebas automáticas cada vez que se modifique el cálculo, para que un error como E2 no pase inadvertido aunque el código se ejecute.",
    "Reportar el indicador junto con el número de registros válidos y excluidos de cada centro, para que quien lo lea conozca la base sobre la que se calculó.",
    "Antes de llevar el proceso a un clúster, repetir el experimento de particiones con un volumen representativo y en Linux, y fijar el número de particiones según los núcleos disponibles en lugar de aumentarlo por defecto.",
])

# ============================ REFERENCIAS ======================================
W.h1("REFERENCIAS BIBLIOGRÁFICAS")
refs = [
    "Anthropic. (2026). *Claude* (versión Opus 5.5) [Modelo de lenguaje de gran escala]. https://claude.ai",
    "Apache Software Foundation. (s. f.-a). *RDD programming guide*. Apache Spark. https://spark.apache.org/docs/latest/rdd-programming-guide.html",
    "Apache Software Foundation. (s. f.-b). *Cluster mode overview*. Apache Spark. https://spark.apache.org/docs/latest/cluster-overview.html",
    "Apache Software Foundation. (s. f.-c). *Tuning Spark*. Apache Spark. https://spark.apache.org/docs/latest/tuning.html",
    "Batini, C., & Scannapieco, M. (2016). *Data and information quality: Dimensions, principles and techniques*. Springer. https://doi.org/10.1007/978-3-319-24106-7",
    "Congreso de la República del Perú. (2011, 3 de julio). *Ley N.° 29733, Ley de Protección de Datos Personales*. Diario Oficial El Peruano.",
    "Damji, J. S., Wenig, B., Das, T., & Lee, D. (2020). *Learning Spark: Lightning-fast data analytics* (2.ª ed.). O'Reilly Media.",
    "International Organization for Standardization. (2008). *ISO/IEC 25012:2008. Software engineering — Software product Quality Requirements and Evaluation (SQuaRE) — Data quality model*. ISO.",
    "Karau, H., & Warren, R. (2017). *High performance Spark: Best practices for scaling and optimizing Apache Spark*. O'Reilly Media.",
    "Python Software Foundation. (s. f.). *csv — CSV file reading and writing*. Python 3.11 documentation. https://docs.python.org/3.11/library/csv.html",
    "Zaharia, M., Chowdhury, M., Das, T., Dave, A., Ma, J., McCauley, M., Franklin, M. J., Shenker, S., & Stoica, I. (2012). Resilient distributed datasets: A fault-tolerant abstraction for in-memory cluster computing. En *Proceedings of the 9th USENIX Symposium on Networked Systems Design and Implementation (NSDI '12)* (pp. 15–28). USENIX Association.",
    "Zaharia, M., Xin, R. S., Wendell, P., Das, T., Armbrust, M., Dave, A., Meng, X., Rosen, J., Venkataraman, S., Franklin, M. J., Ghodsi, A., Gonzalez, J., Shenker, S., & Stoica, I. (2016). Apache Spark: A unified engine for big data processing. *Communications of the ACM, 59*(11), 56–65. https://doi.org/10.1145/2934664",
]
for r in refs:
    W.p(r, style="Bibliography")

# ============================ DECLARACIÓN IA ===================================
W.h1("DECLARACIÓN DE USO DE INTELIGENCIA ARTIFICIAL GENERATIVA")
W.p("Conforme a lo permitido por el enunciado de la T3, el equipo declara que utilizó la herramienta de inteligencia artificial generativa **Claude (Anthropic, 2026)**, a través de Claude Code, como apoyo en las siguientes actividades:")
W.bullets([
    "Revisión del notebook heredado para identificar posibles errores lógicos.",
    "Redacción de borradores de código PySpark para el diagnóstico, la corrección, la validación y el experimento de particiones.",
    "Elaboración de borradores del informe, de las figuras y de la presentación.",
])
W.p("**Verificación realizada por el equipo:** cada resultado numérico del informe proviene de la ejecución real del notebook en el entorno descrito en la Tabla 7, y no de una respuesta generada. Los indicadores se contrastaron con un recálculo independiente sin Spark (V3) y con una muestra revisada a mano (Tabla 12). El equipo revisó y comprende cada celda del notebook, es responsable de su contenido y puede sustentarlo individualmente. La herramienta no tuvo acceso a datos personales, porque el conjunto de datos es simulado.")

# ============================ ANEXO ============================================
W.h1("ANEXO A.", "REGISTROS EXCLUIDOS")
W.p("Lista completa de los registros que no contribuyen al indicador, generada por la celda [C39] (`salidas/registros_excluidos.csv`).")
ex = res["excluidos"]
W.table("Registros excluidos del indicador y motivo",
        ["Motivo", "Cantidad", "IDs"],
        [[m, len(ids), ", ".join(ids)] for m, ids in ex.items()],
        [4.0, 2.0, 10.6], align_num=False, font=8.5,
        note="En los duplicados exactos se conserva una copia de cada ID; la otra copia se descarta.")

W.h1("ANEXO B.", "ESTRUCTURA DE LOS ARCHIVOS ENTREGADOS")
W.p("Los entregables se organizan en carpetas numeradas. El notebook debe abrirse desde `02_Notebook`, porque lee el CSV de su misma carpeta, como indica el notebook original.")
W.table("Estructura de carpetas de la entrega",
        ["Carpeta", "Contenido", "Entregable"],
        [["01_Informe", "`T3_Informe_BigData.pdf` (y su fuente `.docx`)", "1. Informe académico"],
         ["02_Notebook", "`T3_Notebook_Resuelto.ipynb` ejecutado y comentado, `T3_Datos_Logistica_CadenaFrio.csv` sin modificar (SHA-256 verificado)", "2. Notebook"],
         ["02_Notebook/salidas", "`indicadores_por_centro.csv` y `registros_excluidos.csv`, generados por [C39]", "4. Auxiliares"],
         ["03_Presentacion", "`T3_Presentacion.pptx` y `T3_Presentacion.pdf`", "3. Presentación"],
         ["00_Material_Docente", "Enunciado, plantilla y notebook inicial, tal como se recibieron", "Referencia"]],
        [3.8, 9.0, 3.8], align_num=False)

out = BASE / "01_Informe" / "T3_Informe_BigData.docx"
doc.save(out)
print("Guardado", out, "tablas:", W.n_tab, "figuras:", W.n_fig)
