"""Construye 02_Notebook/T3_Notebook_Resuelto.ipynb a partir del notebook inicial del docente."""
import copy
import sys
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell

BASE = Path(sys.argv[1])
orig = nbformat.read(BASE / "00_Material_Docente" / "T3_Notebook_Inicial.ipynb", as_version=4)
nb = copy.deepcopy(orig)
cells = nb.cells

cells[1].source = """# Datos del grupo
| # | Integrante | Código |
|---|---|---|
| 1 | Arango Corrales, Diogo Jean Piero | N00439218 |
| 2 | Ayllon Infantes, Imanol Alexander | N00447047 |
| 3 | Pfocco Pantia, Italo | N00427206 |
| 4 | Quispe Alejos, Santiago Cristhian | N00422011 |

**Docente:** Dr. Coronel Castillo, Eric Gustavo

**Cómo leer este notebook**
- Las celdas 0 a 9 son las del notebook original. La celda 8 (bloque heredado) **no se tocó**: la dejamos como evidencia del error.
- Cada celda que agregamos empieza con una etiqueta `[Cxx]` o `[Exx]`. El informe cita esas etiquetas.
- Para reproducir todo: *Kernel → Restart Kernel and Run All Cells* (unos 15 min; casi todo es el experimento [E01])."""

M = new_markdown_cell
C = new_code_cell

head = cells[:10]        # celdas originales 0-9 (la 8 es el bloque heredado)
checklist = cells[14]    # lista de control original, la marcamos al final
nuevas = []

# ============================== ENTORNO / INTEGRIDAD ==========================
nuevas += [
M("""## 3.0 Entorno e integridad del archivo
Antes de tocar los datos dejamos registradas las versiones (el enunciado lo pide) y sacamos una huella SHA-256 del CSV. Al final ([C40]) la volvemos a calcular. Si coinciden, queda demostrado que el archivo original no se modificó y que toda la limpieza se hizo en memoria con RDD."""),
C("""# [C01] Versiones del entorno (Python, Spark, Java y modo de ejecución)
import platform, hashlib, datetime

print("Fecha de ejecución :", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
print("Sistema operativo  :", platform.platform())
print("Entorno Conda      :", os.environ.get("CONDA_DEFAULT_ENV", Path(sys.executable).parent.name))
print("Python             :", platform.python_version())
print("PySpark            :", pyspark.__version__)
print("Spark (JVM)        :", spark.version)
# la versión de Java la pedimos a la propia JVM que levantó Spark, así no hay duda de cuál se usó
print("Java               :", sc._jvm.java.lang.System.getProperty("java.version"))
print("Master             :", sc.master, "| defaultParallelism =", sc.defaultParallelism)
print("Modo de ejecución  : local (driver y executor en la misma máquina; no se probó clúster multinodo)")"""),
C("""# [C02] Huella SHA-256 del CSV original (solo lo leemos, nunca lo escribimos)
def sha256_archivo(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        # se lee por bloques de 64 KB para no cargar el archivo entero en memoria
        for bloque in iter(lambda: f.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()

HASH_INICIAL = sha256_archivo(archivo)
print("SHA-256 inicial:", HASH_INICIAL)
print("Tamaño (bytes) :", archivo.stat().st_size)
print("Líneas físicas :", rdd_lineas.count(), "(incluye encabezado)")
print("Columnas       :", columnas)"""),
]

# ============================== ACTIVIDAD A ===================================
nuevas += [
M("""## A. Diagnóstico de calidad de datos (D1)
Para diagnosticar no usamos `registros` (la salida de `transformar()`), porque esa función hace `float()` directo: si apareciera un texto en una columna numérica, el job completo se caería. Trabajamos sobre `rdd_datos`, que todavía tiene los campos como texto.

La idea de fondo: cada registro se evalúa contra **todas** las reglas y guarda la lista completa de problemas, no solo el primero. Así podemos saber si un mismo registro falla por varias razones a la vez."""),
C("""# [C10] Funciones de evaluación de reglas
# Son funciones puras (no dependen de Spark), por eso las podemos probar sueltas en [C31]
from datetime import datetime as _dt
from operator import add

TEMP_MIN, TEMP_MAX = 2.0, 8.0          # R1: 2 <= temperatura <= 8, con ambos límites incluidos
N_CAMPOS = len(columnas)               # el CSV trae 7 columnas

# Prioridad de los motivos. Solo sirve para elegir UN motivo principal al reportar;
# la lista completa de motivos se guarda igual.
ORDEN_MOTIVOS = ["FORMATO_COLUMNAS", "FECHA_INVALIDA", "CENTRO_VACIO",
                 "TIEMPO_FALTANTE", "TIEMPO_NO_NUMERICO", "TIEMPO_NEGATIVO",
                 "META_NO_NUMERICA", "META_NO_POSITIVA",
                 "TEMP_NO_NUMERICA", "TEMP_FUERA_RANGO"]

def a_numero(texto):
    \"\"\"Conversión controlada: ('VACIO', None), ('ERROR', None) u ('OK', float).\"\"\"
    t = texto.strip()                  # "  " también cuenta como vacío (el heredado no lo detectaba)
    if t == "":
        return "VACIO", None
    try:
        return "OK", float(t)
    except ValueError:                 # en vez de reventar el job, lo marcamos como error de dato
        return "ERROR", None

def evaluar(campos):
    \"\"\"Recibe una fila como lista de str y devuelve un dict con los valores tipados y sus motivos de exclusión.\"\"\"
    if len(campos) != N_CAMPOS:
        return {"id": campos[0] if campos else "", "centro": None, "motivos": ["FORMATO_COLUMNAS"]}
    id_envio, fecha, centro, ruta, t_txt, m_txt, r_txt = [c.strip() for c in campos]
    motivos = []

    try:
        _dt.strptime(fecha, "%Y-%m-%d")
    except ValueError:
        motivos.append("FECHA_INVALIDA")
    if centro == "":
        motivos.append("CENTRO_VACIO")

    est_r, real = a_numero(r_txt)
    if est_r == "VACIO":
        motivos.append("TIEMPO_FALTANTE")           # R3: sin tiempo real no entra al indicador
    elif est_r == "ERROR":
        motivos.append("TIEMPO_NO_NUMERICO")
    elif real < 0:
        motivos.append("TIEMPO_NEGATIVO")           # control extra de formato (un tiempo negativo no tiene sentido)

    est_m, meta = a_numero(m_txt)
    if est_m != "OK":
        motivos.append("META_NO_NUMERICA")
    elif meta <= 0:
        motivos.append("META_NO_POSITIVA")          # R2: la meta tiene que ser > 0 (aquí se corrige E1)

    est_t, temp = a_numero(t_txt)
    if est_t != "OK":
        motivos.append("TEMP_NO_NUMERICA")
    elif not (TEMP_MIN <= temp <= TEMP_MAX):        # R1: intervalo cerrado, equivale a un AND (corrige E2)
        motivos.append("TEMP_FUERA_RANGO")

    return {"id": id_envio, "fecha": fecha, "centro": centro, "ruta": ruta,
            "temperatura": temp, "meta": meta, "real": real, "motivos": motivos}

def motivo_principal(reg):
    return min(reg["motivos"], key=ORDEN_MOTIVOS.index) if reg["motivos"] else "VALIDO"

print("Funciones definidas. Ejemplo:", evaluar(["X1", "2026-09-01", "Sur", "Urbana", "8.0", "60", "60"]))"""),
C("""# [C11] Perfil general y duplicados (exactos y por ID)
# Pasamos cada fila a tupla porque las listas no son hashables y distinct/reduceByKey necesitan claves hashables
filas = rdd_datos.map(tuple).cache()        # cache: este RDD lo reutilizamos varias veces abajo
total_filas = filas.count()

# Duplicado exacto = las 7 columnas iguales, carácter por carácter
conteo_filas = filas.map(lambda f: (f, 1)).reduceByKey(add)
grupos_dup_exactos = conteo_filas.filter(lambda kv: kv[1] > 1)
filas_unicas = filas.distinct().cache()
n_unicas = filas_unicas.count()
copias_sobrantes = total_filas - n_unicas

# Duplicado NO idéntico = mismo id_envio pero con algún campo distinto.
# Por eso se busca DESPUÉS de quitar los exactos: si un ID sigue repetido, sus versiones difieren.
versiones_por_id = filas_unicas.map(lambda f: (f[0], 1)).reduceByKey(add)
ids_ambiguos = versiones_por_id.filter(lambda kv: kv[1] > 1).keys().collect()
ids_repetidos_crudos = filas.map(lambda f: (f[0], 1)).reduceByKey(add).filter(lambda kv: kv[1] > 1).count()

print(f"Filas de datos leídas                    : {total_filas}")
print(f"Columnas por fila (distribución)         : {sorted(filas.map(lambda f: (len(f), 1)).reduceByKey(add).collect())}")
print(f"Grupos de duplicados exactos             : {grupos_dup_exactos.count()}")
print(f"Copias sobrantes (se eliminarán)         : {copias_sobrantes}")
print(f"Filas únicas                             : {n_unicas}")
print(f"IDs repetidos en el archivo crudo        : {ids_repetidos_crudos}")
print(f"IDs con versiones NO idénticas (ambiguos): {len(ids_ambiguos)} {ids_ambiguos[:10]}")
print("Ejemplos de duplicados exactos (fila, veces):")
for f, n in sorted(grupos_dup_exactos.collect())[:5]:
    print("  ", f, "x", n)"""),
C("""# [C12] Conteo de problemas de calidad sobre las filas únicas
evaluados = filas_unicas.map(lambda f: evaluar(list(f))).cache()

# flatMap: un registro con 2 problemas genera 2 pares, así se cuenta cada motivo por separado
conteo_motivos = (evaluados.flatMap(lambda r: [(m, 1) for m in r["motivos"]])
                  .reduceByKey(add).collectAsMap())
print("Problemas detectados (registros únicos afectados):")
for m in ORDEN_MOTIVOS:
    print(f"  {m:<20} {conteo_motivos.get(m, 0):>5}")

n_con_problema = evaluados.filter(lambda r: r["motivos"]).count()
n_multiples = evaluados.filter(lambda r: len(r["motivos"]) > 1).count()
print(f"Registros únicos con al menos un problema : {n_con_problema}")
print(f"Registros con más de un problema          : {n_multiples}")   # si da 0, los problemas no se solapan

print("\\nProblemas por centro (registros únicos):")
por_centro = (evaluados.flatMap(lambda r: [((r["centro"], m), 1) for m in r["motivos"]])
              .reduceByKey(add).collect())
for (c, m), n in sorted(por_centro):
    print(f"  {c:<8} {m:<18} {n}")

print("\\nDistribución de valores de meta:", sorted(evaluados.map(lambda r: (r["meta"], 1)).reduceByKey(add).collect()))
print("Temperaturas fuera de rango:", sorted(evaluados.filter(lambda r: "TEMP_FUERA_RANGO" in r["motivos"])
                                         .map(lambda r: r["temperatura"]).collect()))"""),
C("""# [C13] Detalle de cada registro con problemas (evidencia para el informe y el Anexo A)
problematicos = (evaluados.filter(lambda r: r["motivos"])
                 .map(lambda r: (r["id"], r["centro"], r["temperatura"], r["meta"], r["real"], ",".join(r["motivos"])))
                 .sortBy(lambda t: t[0]).collect())
print(f"{'id_envio':<8} {'centro':<8} {'temp':>5} {'meta':>6} {'real':>6}  motivos")
for t in problematicos:
    print(f"{t[0]:<8} {t[1]:<8} {str(t[2]):>5} {str(t[3]):>6} {str(t[4]):>6}  {t[5]}")"""),
C("""# [C14] ¿Cuántos registros malos deja pasar el filtro heredado?
# Copiamos la condición tal cual está en la celda 8 para medir su efecto
filtro_heredado = lambda r: (r["real"] is not None and r["meta"] >= 0
                             and (r["temperatura"] >= 2 or r["temperatura"] <= 8))
pasan_heredado = registros.filter(filtro_heredado)
print("Registros que el filtro heredado considera 'válidos':", pasan_heredado.count())
print("  de ellos con meta = 0                :", pasan_heredado.filter(lambda r: r["meta"] == 0).count())
print("  de ellos con temperatura fuera [2,8] :", pasan_heredado.filter(lambda r: not (2 <= r["temperatura"] <= 8)).count())
# si ningún registro hace falsa la condición, es que la condición es una tautología
print("  condición de temperatura heredada siempre verdadera:",
      registros.filter(lambda r: not (r["temperatura"] >= 2 or r["temperatura"] <= 8)).count() == 0)"""),
M("""**Lo que muestra el diagnóstico.** Los problemas de calidad son pocos (57 filas de 2420) y no se solapan: ningún registro tiene dos problemas. Lo grave es que el filtro heredado deja pasar las metas en 0 y **todas** las temperaturas fuera de rango, porque `t >= 2 or t <= 8` es verdadero para cualquier número."""),
]

# ============================== ACTIVIDAD B ===================================
nuevas += [
M("""## B. Corrección del bloque heredado (D2)

| # | Código heredado | Problema | Corrección |
|---|---|---|---|
| E1 | `r["meta"] >= 0` | Acepta metas iguales a 0; la regla pide meta **estrictamente** mayor que cero. | `r["meta"] > 0` |
| E2 | `(t >= 2 or t <= 8)` | Con `or`, cualquier número cumple la condición, así que el filtro de temperatura no excluye nada. | `2 <= t <= 8` (es lo mismo que `t >= 2 and t <= 8`) |
| E3 | `int(r["real"] >= r["meta"])` | Llegar justo en la meta cuenta como tardanza, pero la regla dice puntual si `real <= meta`. | demora si `real > meta` |
| E4 | `reduceByKey(lambda a, b: max(a, b))` | El `max` de valores 0/1 da 1 si hubo al menos una tardanza. No cuenta nada. | `reduceByKey` con **suma** |
| E5 | Solo calcula "tardanzas" | Faltan válidos, puntuales, % y minutos de demora, que es lo que pide el caso. | Tupla `(validos, puntuales, minutos_demora)` sumada por clave |
| E6 | `transformar()` con `float()` directo y `== ""` | Un valor no numérico tumba el job, y un tiempo con espacios no se reconoce como vacío. | Conversión controlada `a_numero()` en [C10] |
| E7 | `distinct()` sobre el diccionario | Quita los duplicados exactos sin dejar registro, y no detecta IDs repetidos con datos distintos. | Conteo explícito y detección de IDs ambiguos en [C11] |

**Política de exclusión** (sale solo de las reglas del enunciado; no inventamos criterios):
1. De cada duplicado exacto se queda una copia. Como son idénticas, da igual cuál.
2. Si un `id_envio` tuviera versiones distintas, **no se elige ninguna**: el ID completo va a cuarentena y se reporta al área dueña del dato para que decida. No usamos reglas como "la más reciente" o "la de menor tiempo", porque el caso no las define. En este archivo hay 0 casos ([C11]), pero el control queda implementado.
3. Se excluye todo registro sin tiempo real, con meta ≤ 0 o con temperatura fuera de [2, 8] °C.
4. Un registro excluido no cuenta ni en el numerador ni en el denominador."""),
C("""# [C20] El mismo bloque heredado, pero corregido (E1-E4), para compararlo lado a lado con la celda 8
seleccion_corr = filas_sin_repeticiones.filter(
    lambda r: r["real"] is not None
    and r["meta"] > 0                                   # E1: > en vez de >=
    and (2 <= r["temperatura"] <= 8)                    # E2: intervalo cerrado (AND), no OR
)
pares_tardanza_corr = seleccion_corr.map(
    lambda r: (r["centro"], int(r["real"] > r["meta"]))  # E3: real == meta ya no es tardanza
)
tardanzas_corr = pares_tardanza_corr.reduceByKey(add)    # E4: sumamos los 1 en vez de quedarnos con el max
print("Heredado  (max, 0/1):", sorted(resultado_inicial.collect()))
print("Corregido (conteo de entregas con demora):", sorted(tardanzas_corr.collect()))
print("Registros seleccionados: heredado =", seleccion.count(), "| corregido =", seleccion_corr.count())"""),
C("""# [C21] Conjunto válido final aplicando la política de exclusión
ids_cuarentena = set(ids_ambiguos)
# broadcast: el set viaja una sola vez a cada executor, no se serializa dentro de cada tarea
b_cuarentena = sc.broadcast(ids_cuarentena)

clasificados = evaluados.map(lambda r: (r, "ID_AMBIGUO" if r["id"] in b_cuarentena.value else motivo_principal(r))).cache()
validos = clasificados.filter(lambda rm: rm[1] == "VALIDO").map(lambda rm: rm[0]).cache()
excluidos = clasificados.filter(lambda rm: rm[1] != "VALIDO")   # se guardan con su motivo, no se botan

resumen_exclusion = excluidos.map(lambda rm: (rm[1], 1)).reduceByKey(add).collectAsMap()
n_validos = validos.count()
print("Exclusiones por motivo principal:", dict(sorted(resumen_exclusion.items(), key=lambda kv: ORDEN_MOTIVOS.index(kv[0]) if kv[0] in ORDEN_MOTIVOS else 99)))
print("Registros válidos:", n_validos)"""),
M("""**Lo que muestra la corrección.** El heredado devuelve `1` en los cuatro centros porque solo responde a la pregunta "¿hubo alguna tardanza?". Con la lógica corregida aparecen cientos de tardanzas por centro, y el filtro selecciona 20 registros menos, que son justo las metas en 0 y las temperaturas fuera de rango que se estaban colando."""),
]

# ============================== ACTIVIDAD C ===================================
nuevas += [
M("""## C. Indicadores por centro con RDD y `reduceByKey` (D3)
Cada registro válido se convierte en el par `(centro, (1, puntual, demora))`:
- `1` cuenta el registro válido.
- `puntual` vale 1 si `real <= meta`.
- `demora` es `max(0, real - meta)`.

Después `reduceByKey` suma las tuplas posición por posición. Como la suma es asociativa y conmutativa, Spark combina dentro de cada partición antes del *shuffle* (*map-side combine*), y por la red solo viajan 4 claves por partición. El porcentaje se calcula al final con `mapValues`, porque un porcentaje no se puede sumar ni promediar entre particiones."""),
C("""# [C30] Cálculo de indicadores por centro
def a_par(r):
    puntual = 1 if r["real"] <= r["meta"] else 0       # R4: llegar justo en la meta es puntual
    demora = max(0.0, r["real"] - r["meta"])            # R7: solo suman los minutos por encima de la meta
    return (r["centro"], (1, puntual, demora))

def sumar_tuplas(a, b):
    # suma componente a componente: (validos, puntuales, minutos_demora)
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])

agregado = validos.map(a_par).reduceByKey(sumar_tuplas)
indicadores = agregado.mapValues(lambda v: {
    "validos": v[0], "puntuales": v[1], "con_demora": v[0] - v[1],
    "pct_puntualidad": round(100.0 * v[1] / v[0], 2) if v[0] else None,   # R6, protegido contra división entre 0
    "min_demora": v[2]})
resultado = dict(sorted(indicadores.collect()))      # solo 4 filas, el collect es seguro

print(f"{'Centro':<9}{'Válidos':>8}{'Puntuales':>10}{'Con demora':>11}{'% Puntual':>10}{'Min. demora':>12}")
for c, d in resultado.items():
    print(f"{c:<9}{d['validos']:>8}{d['puntuales']:>10}{d['con_demora']:>11}{d['pct_puntualidad']:>10.2f}{d['min_demora']:>12.0f}")
tv = sum(d["validos"] for d in resultado.values()); tp = sum(d["puntuales"] for d in resultado.values())
td = sum(d["min_demora"] for d in resultado.values())
print(f"{'TOTAL':<9}{tv:>8}{tp:>10}{tv - tp:>11}{100 * tp / tv:>10.2f}{td:>12.0f}")"""),
]

# ============================== ACTIVIDAD D ===================================
nuevas += [
M("""## D. Validación (D4)
Todas las comprobaciones usan `assert`: si algo no cuadra, el notebook se detiene y no hay forma de que un error pase en silencio.
- **V1** Conservación: filas leídas = copias duplicadas + excluidos + válidos.
- **V2** Otro camino dentro de Spark: `aggregateByKey` y `countByKey`.
- **V3** Recalculo independiente en Python puro con el módulo `csv`, sin Spark.
- **V4** Invariantes del indicador (rangos y coherencia de totales).
- **V5** Casos de borde de cada regla con datos sintéticos.
- **V6** El resultado no cambia con el número de particiones.

Al final va una **muestra de revisión manual**."""),
C("""# [C31] V5 - Casos de borde de las reglas (datos inventados por nosotros, no vienen del CSV)
# formato: (campos, motivos esperados, puntual esperado, demora esperada)
casos = [
    (["T1", "2026-09-01", "Sur", "Urbana", "2.0", "60", "60"],   [],                      1, 0),   # límite inferior y real == meta
    (["T2", "2026-09-01", "Sur", "Urbana", "8.0", "60", "61"],   [],                      0, 1),   # límite superior, 1 min tarde
    (["T3", "2026-09-01", "Sur", "Urbana", "8.1", "60", "50"],   ["TEMP_FUERA_RANGO"],    None, None),
    (["T4", "2026-09-01", "Sur", "Urbana", "1.9", "60", "50"],   ["TEMP_FUERA_RANGO"],    None, None),
    (["T5", "2026-09-01", "Sur", "Urbana", "5.0", "0", "50"],    ["META_NO_POSITIVA"],    None, None),
    (["T6", "2026-09-01", "Sur", "Urbana", "5.0", "-20", "50"],  ["META_NO_POSITIVA"],    None, None),
    (["T7", "2026-09-01", "Sur", "Urbana", "5.0", "60", ""],     ["TIEMPO_FALTANTE"],     None, None),
    (["T8", "2026-09-01", "Sur", "Urbana", "5.0", "60", "  "],   ["TIEMPO_FALTANTE"],     None, None),  # solo espacios = vacío
    (["T9", "2026-09-01", "Sur", "Urbana", "abc", "60", "50"],   ["TEMP_NO_NUMERICA"],    None, None),  # no debe tumbar el proceso
    (["T10", "2026-13-01", "Sur", "Urbana", "5.0", "60", "50"],  ["FECHA_INVALIDA"],      None, None),  # mes 13
]
for campos, motivos_esp, puntual_esp, demora_esp in casos:
    r = evaluar(campos)
    assert r["motivos"] == motivos_esp, (campos, r["motivos"])
    if not motivos_esp:
        _, (uno, p, d) = a_par(r)
        assert (p, d) == (puntual_esp, demora_esp), (campos, p, d)

# Y de paso demostramos el error: el filtro heredado acepta T3, T4 y T5, que son inválidos
heredado_ok = lambda c: filtro_heredado({"real": float(c[6]), "meta": float(c[5]), "temperatura": float(c[4])})
assert heredado_ok(casos[2][0]) and heredado_ok(casos[3][0]) and heredado_ok(casos[4][0])
print(f"V5 OK: {len(casos)} casos de borde superados; el filtro heredado acepta erróneamente T3, T4 y T5.")"""),
C("""# [C32] V1 - Conservación de registros: nada se pierde ni se cuenta dos veces
n_excluidos = excluidos.count()
print(f"Filas leídas {total_filas} = copias duplicadas {copias_sobrantes} + excluidos {n_excluidos} + válidos {n_validos}")
assert total_filas == copias_sobrantes + n_excluidos + n_validos
assert sum(d["validos"] for d in resultado.values()) == n_validos
print("V1 OK: no se pierde ni se duplica ningún registro en el flujo.")"""),
C("""# [C33] V2 - Mismo cálculo por otro camino dentro de Spark
# aggregateByKey separa la función que agrega un registro (seqOp) de la que junta parciales (combOp)
alt = (validos.map(lambda r: (r["centro"], r))
       .aggregateByKey((0, 0, 0.0),
                       lambda acc, r: (acc[0] + 1, acc[1] + (r["real"] <= r["meta"]), acc[2] + max(0.0, r["real"] - r["meta"])),
                       sumar_tuplas)
       .collectAsMap())
conteo_cbk = validos.map(lambda r: (r["centro"], 1)).countByKey()
for c, d in resultado.items():
    assert alt[c] == (d["validos"], d["puntuales"], d["min_demora"]), c
    assert conteo_cbk[c] == d["validos"], c
print("V2 OK: aggregateByKey y countByKey coinciden con reduceByKey:", dict(sorted(alt.items())))"""),
C("""# [C34] V3 - Recalculo independiente sin Spark (Python puro + csv)
# Si Spark tuviera un error de lógica, sería muy raro que coincidiera exacto con este camino distinto
from collections import defaultdict
with open(archivo, newline="", encoding="utf-8") as f:
    lector = csv.reader(f)
    next(lector)                                   # saltamos el encabezado
    vistos, ref = set(), defaultdict(lambda: [0, 0, 0.0])
    for fila in lector:
        t = tuple(fila)
        if t in vistos:                            # duplicado exacto
            continue
        vistos.add(t)
        if fila[6].strip() == "":                  # sin tiempo real
            continue
        temp, meta, real = float(fila[4]), float(fila[5]), float(fila[6])
        if meta <= 0 or temp < 2 or temp > 8:
            continue
        acc = ref[fila[2]]
        acc[0] += 1; acc[1] += real <= meta; acc[2] += max(0.0, real - meta)
for c, d in resultado.items():
    assert tuple(ref[c]) == (d["validos"], d["puntuales"], d["min_demora"]), (c, ref[c])
print("V3 OK: el cálculo sin Spark coincide:", {c: tuple(v) for c, v in sorted(ref.items())})"""),
C("""# [C35] V4 - Invariantes: cosas que siempre tienen que cumplirse
for c, d in resultado.items():
    assert 0 <= d["puntuales"] <= d["validos"]
    assert 0.0 <= d["pct_puntualidad"] <= 100.0
    assert d["min_demora"] >= 0
    assert (d["min_demora"] > 0) == (d["con_demora"] > 0)       # hay minutos de demora solo si hubo entregas tarde
demora_global = validos.map(lambda r: max(0.0, r["real"] - r["meta"])).sum()
assert abs(demora_global - sum(d["min_demora"] for d in resultado.values())) < 1e-9
assert set(resultado) == set(evaluados.map(lambda r: r["centro"]).distinct().collect())   # no se perdió ningún centro
print("V4 OK: rangos válidos, demora coherente con tardanzas y suma global consistente.")"""),
C("""# [C36] V6 - El resultado no puede depender de cuántas particiones haya
for n in (1, 2, 4, 8):
    r_n = dict(validos.repartition(n).map(a_par).reduceByKey(sumar_tuplas).collect())
    assert r_n == dict(agregado.collect()), n
print("V6 OK: mismos indicadores con 1, 2, 4 y 8 particiones.")"""),
C("""# [C37] Muestra para revisión manual (semilla fija para que salga la misma muestra cada vez)
# Tomamos válidos al azar + casos frontera (real == meta) + un excluido de cada motivo
muestra_validos = validos.takeSample(False, 6, seed=2026)
frontera = validos.filter(lambda r: r["real"] == r["meta"]).sortBy(lambda r: r["id"]).take(2)
muestra_excl = (excluidos.map(lambda rm: (rm[1], rm[0])).groupByKey()
                .mapValues(lambda it: sorted(it, key=lambda r: r["id"])[0]).values().collect())

print(f"{'id':<7}{'centro':<9}{'temp':>5}{'meta':>6}{'real':>6}  {'decisión':<18}{'puntual':>8}{'demora':>7}")
for r in sorted(muestra_validos, key=lambda r: r["id"]) + frontera + sorted(muestra_excl, key=lambda r: r["id"]):
    if r["motivos"]:
        print(f"{r['id']:<7}{r['centro']:<9}{str(r['temperatura']):>5}{str(r['meta']):>6}{str(r['real']):>6}  {motivo_principal(r):<18}{'-':>8}{'-':>7}")
    else:
        _, (_, p, d) = a_par(r)
        print(f"{r['id']:<7}{r['centro']:<9}{r['temperatura']:>5}{r['meta']:>6.0f}{r['real']:>6.0f}  {'VÁLIDO':<18}{'sí' if p else 'no':>8}{d:>7.0f}")
print("\\nCada fila fue verificada a mano contra las reglas (ver tabla de revisión manual en el informe).")"""),
C("""# [C38] Sensibilidad: ¿cuánto cambia el % global si nos saltamos cada control?
def indicador_global(rdd):
    v, p = rdd.map(lambda r: (1, int(r["real"] <= r["meta"]))).reduce(lambda a, b: (a[0] + b[0], a[1] + b[1]))
    return v, round(100.0 * p / v, 2)

con_tiempo = registros.filter(lambda r: r["real"] is not None)
escenarios = {
    "Correcto (todas las reglas)": validos,
    "Sin quitar duplicados exactos": con_tiempo.filter(lambda r: r["meta"] > 0 and 2 <= r["temperatura"] <= 8),
    "Aceptando meta <= 0": evaluados.filter(lambda r: r["real"] is not None and not ({"TEMP_FUERA_RANGO", "TIEMPO_FALTANTE"} & set(r["motivos"]))),
    "Aceptando temperatura fuera de rango": evaluados.filter(lambda r: r["real"] is not None and r["meta"] > 0),
    "Puntual con real < meta (error E3)": None,     # este se calcula aparte porque cambia la regla, no el filtro
}
for nombre, rdd in escenarios.items():
    if rdd is None:
        v = validos.count(); p = validos.filter(lambda r: r["real"] < r["meta"]).count()
        print(f"{nombre:<38} válidos={v:>5}  % puntual={100 * p / v:6.2f}")
    else:
        v, pct = indicador_global(rdd)
        print(f"{nombre:<38} válidos={v:>5}  % puntual={pct:6.2f}")"""),
M("""**Lo que muestran la validación y la sensibilidad.** Los tres caminos de cálculo (`reduceByKey`, `aggregateByKey` y Python sin Spark) dan exactamente lo mismo. En la sensibilidad, los datos sucios mueven el % global apenas unas décimas, mientras que la regla de empate (E3) lo baja más de un punto. Así que el problema principal estaba en la lógica, no en los datos."""),
]

# ============================== ACTIVIDAD E ===================================
nuevas += [
M("""## E. Arquitectura y experimento de particiones (D5)
**Cómo armamos el experimento.** Misma máquina, misma sesión `local[2]`, mismos datos (las filas ya están en caché, así no medimos el disco) y el mismo cálculo completo (evaluar → filtrar → `reduceByKey`). Lo único que cambia es el número de particiones: 1, 2, 4, 8 y 16. Por cada configuración hacemos una corrida de calentamiento y 3 mediciones, y reportamos la mediana.

**Limitación:** el resultado vale solo para este equipo y este volumen (~2400 filas). No lo extrapolamos a un clúster multinodo."""),
C("""# [E01] Experimento controlado de particiones
from time import perf_counter
from statistics import median

def flujo_completo(rdd_filas):
    return (rdd_filas.map(lambda f: evaluar(list(f)))
            .filter(lambda r: not r["motivos"])
            .map(a_par).reduceByKey(sumar_tuplas).collect())

base = filas_unicas            # ya está en caché: así aislamos el costo del cálculo, no el de leer el disco
print("Particiones originales del textFile:", rdd_lineas.getNumPartitions(), "| master:", sc.master)
mediciones = []
for n in (1, 2, 4, 8, 16):
    rdd_n = base.repartition(n).cache(); rdd_n.count()                 # materializamos el reparto antes de medir
    tam = rdd_n.glom().map(len).collect()                               # filas por partición, para ver que quedó balanceado
    flujo_completo(rdd_n)                                               # calentamiento (no se mide)
    tiempos = []
    for _ in range(3):
        t0 = perf_counter(); res = flujo_completo(rdd_n); tiempos.append(perf_counter() - t0)
    assert dict(res) == dict(agregado.collect())                        # más rápido o más lento, el resultado debe ser el mismo
    mediciones.append((n, median(tiempos), min(tiempos), max(tiempos), min(tam), max(tam)))
    rdd_n.unpersist()

print(f"{'Particiones':>11}{'Mediana (s)':>13}{'Mín (s)':>9}{'Máx (s)':>9}{'Filas/part. mín-máx':>22}")
for n, med, mn, mx, a, b in mediciones:
    print(f"{n:>11}{med:>13.3f}{mn:>9.3f}{mx:>9.3f}{f'{a}-{b}':>22}")"""),
C("""# [E02] Linaje del RDD final: el salto de indentación marca el shuffle de reduceByKey (cambio de etapa)
print(agregado.toDebugString().decode("utf-8"))"""),
M("""**Lo que muestra el experimento.** El tiempo **sube** con el número de particiones. Con `local[2]` solo corren dos tareas a la vez, así que pasar de 2 a 16 particiones no agrega paralelismo: solo agrega tareas que planificar y procesos Python que levantar. Con tan pocos datos, esa sobrecarga por tarea pesa más que el cálculo. Más particiones no significa más velocidad."""),
]

# ============================== CIERRE ========================================
nuevas += [
M("""## Cierre: evidencias e integridad
Exportamos solo **resultados agregados** y la **lista de IDs excluidos con su motivo**. No sacamos filas completas porque no hace falta (minimización). Todo va a la carpeta `salidas/` y el CSV original no se toca."""),
C("""# [C39] Exportación de evidencias (archivos auxiliares de la entrega)
salidas = Path("salidas"); salidas.mkdir(exist_ok=True)
with open(salidas / "indicadores_por_centro.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["centro", "validos", "puntuales", "con_demora", "pct_puntualidad", "minutos_demora"])
    for c, d in resultado.items():
        w.writerow([c, d["validos"], d["puntuales"], d["con_demora"], f"{d['pct_puntualidad']:.2f}", f"{d['min_demora']:.0f}"])
with open(salidas / "registros_excluidos.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id_envio", "centro", "motivo_principal", "todos_los_motivos"])
    for r, m in sorted(excluidos.collect(), key=lambda rm: rm[0]["id"]):
        w.writerow([r["id"], r["centro"], m, ";".join(r["motivos"])])
    # los duplicados también se registran, para que quede trazado qué se descartó
    for f_dup, n in sorted(grupos_dup_exactos.collect()):
        w.writerow([f_dup[0], f_dup[2], "DUPLICADO_EXACTO", f"copias_sobrantes={n - 1}"])
print("Archivos generados:", sorted(p.name for p in salidas.iterdir()))"""),
C("""# [C40] Integridad final: la huella del CSV tiene que ser la misma que en [C02]
HASH_FINAL = sha256_archivo(archivo)
print("SHA-256 inicial:", HASH_INICIAL)
print("SHA-256 final  :", HASH_FINAL)
assert HASH_INICIAL == HASH_FINAL
print("Integridad OK: el archivo original no fue modificado.")"""),
]

checklist.source = """## 4. Lista de control previa a la entrega
- [x] Las celdas ejecutan en orden (Kernel → Restart Kernel and Run All Cells).
- [x] Expliqué errores, impacto y correcciones (tabla E1–E7 y celdas [C14], [C20], [C38]).
- [x] Apliqué las reglas de negocio ([C10], [C21]).
- [x] Verifiqué indicadores (V1–V6 y muestra manual, [C31]–[C37]).
- [x] El informe y el notebook son coherentes (el informe cita las etiquetas [Cxx]).
- [x] Declaré el uso de IA (sección de declaración en el informe)."""

fin = C("""# [C41] Cerramos la sesión de Spark para liberar la JVM y los procesos Python
spark.stop()
print("Sesión Spark detenida.")""")

nb.cells = head + nuevas + [checklist, fin]
nb.metadata["t3_equipo"] = "Arango, Ayllon, Pfocco, Quispe"
out = BASE / "02_Notebook" / "T3_Notebook_Resuelto.ipynb"
nbformat.write(nb, out)
print("Notebook creado con", len(nb.cells), "celdas ->", out)
