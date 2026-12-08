"""
Una ejecución de Spark para el experimento (EXP-02 y EXP-03).

Lee un CSV de precios, aplica las reglas RC-01 a RC-05 (las mismas del notebook 06_Spark)
y calcula los indicadores I1 a I5 por producto. Imprime una línea JSON con los tiempos.
Se lanza como proceso aparte para que cada medición empiece con una sesión de Spark nueva.

Uso: python spark_trabajo.py <csv> <master> <particiones_shuffle>
     por ejemplo: python spark_trabajo.py precios.csv "local[4]" 8
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "04_ETL"))
from reglas import FACTOR_IQR, RANGO_VALIDO  # noqa: E402

from pyspark.sql import SparkSession, Window, functions as F  # noqa: E402

csv, master, particiones = sys.argv[1], sys.argv[2], sys.argv[3]
almacen = Path(tempfile.gettempdir()) / "spark_warehouse_caso7"
almacen.mkdir(exist_ok=True)

t0 = time.perf_counter()
spark = (SparkSession.builder.master(master).appName("Caso7_Experimento")
         .config("spark.sql.shuffle.partitions", particiones)
         .config("spark.driver.memory", "6g")
         .config("spark.sql.warehouse.dir", almacen.as_uri())
         .config("spark.ui.showConsoleProgress", "false")
         .getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
t_sesion = time.perf_counter() - t0

# Fase 1: ingesta y limpieza (igual que la celda 7 del notebook)
t1 = time.perf_counter()
crudo = spark.read.csv(csv, header=True, inferSchema=False)
productos = ["g_premium", "g_regular", "diesel", "gnv", "glp_g", "glp_e"]
pares = ", ".join(f"'{p.upper()}', {p}" for p in productos)
largo = crudo.select(
    F.col("id").cast("long").alias("IdOrigen"),
    F.expr("CAST(try_to_timestamp(fe_eval, 'yyyyMMdd') AS DATE)").alias("Fecha"),
    F.col("ANON_CO_LOCAL_VENTA").alias("CodigoLocalAnon"),
    F.expr(f"stack(6, {pares}) AS (CodigoProducto, PrecioTexto)"),
).withColumn("Precio", F.expr("try_cast(PrecioTexto AS DOUBLE)"))
informado = largo.filter(F.col("Fecha").isNotNull() & F.col("Precio").isNotNull())
en_rango = None
for producto, (minimo, maximo) in RANGO_VALIDO.items():
    regla = (F.col("CodigoProducto") == producto) & F.col("Precio").between(minimo, maximo)
    en_rango = regla if en_rango is None else en_rango | regla
ventana = Window.partitionBy("Fecha", "CodigoLocalAnon", "CodigoProducto").orderBy("IdOrigen")
precios = (informado.filter(en_rango)
           .withColumn("n", F.row_number().over(ventana)).filter("n = 1")
           .drop("n", "PrecioTexto").cache())
n_precios = precios.count()
n_entrada = crudo.count()
t_limpieza = time.perf_counter() - t1

# Fase 2: atípicos RC-05 e indicadores I1 a I5 (celdas 13 y 15 del notebook)
t2 = time.perf_counter()
precios.createOrReplaceTempView("precios")
spark.sql(f"""
    CREATE OR REPLACE TEMP VIEW precios_marcados AS
    WITH limites AS (
        SELECT CodigoProducto, Fecha, percentile(Precio, 0.25) AS Q1, percentile(Precio, 0.75) AS Q3
        FROM precios GROUP BY CodigoProducto, Fecha)
    SELECT p.*, weekofyear(p.Fecha) AS SemanaISO,
           CASE WHEN p.Precio < l.Q1 - {FACTOR_IQR} * (l.Q3 - l.Q1)
                  OR p.Precio > l.Q3 + {FACTOR_IQR} * (l.Q3 - l.Q1) THEN 1 ELSE 0 END AS EsAtipico
    FROM precios p JOIN limites l ON l.CodigoProducto = p.CodigoProducto AND l.Fecha = p.Fecha
""")
spark.sql("""
    CREATE OR REPLACE TEMP VIEW indicadores_diarios AS
    SELECT CodigoProducto, Fecha,
           MAX(CASE WHEN EsAtipico = 0 THEN Precio END) - MIN(CASE WHEN EsAtipico = 0 THEN Precio END) AS BrechaMaxMin,
           stddev_samp(CASE WHEN EsAtipico = 0 THEN Precio END) / AVG(CASE WHEN EsAtipico = 0 THEN Precio END) AS CoefVariacion
    FROM precios_marcados GROUP BY CodigoProducto, Fecha
""")
spark.sql("""
    CREATE OR REPLACE TEMP VIEW indicadores_semanales AS
    WITH semana AS (
        SELECT CodigoProducto, SemanaISO, AVG(CASE WHEN EsAtipico = 0 THEN Precio END) AS PrecioPromedio
        FROM precios_marcados GROUP BY CodigoProducto, SemanaISO)
    SELECT *, 100 * (PrecioPromedio - LAG(PrecioPromedio) OVER (PARTITION BY CodigoProducto ORDER BY SemanaISO))
              / LAG(PrecioPromedio) OVER (PARTITION BY CodigoProducto ORDER BY SemanaISO) AS VariacionSemanal
    FROM semana
""")
filas = spark.sql("""
    WITH periodo AS (
        SELECT CodigoProducto, AVG(CASE WHEN EsAtipico = 0 THEN Precio END) AS I1,
               100 * SUM(EsAtipico) / COUNT(*) AS I5, SUM(EsAtipico) AS Atipicos
        FROM precios_marcados GROUP BY CodigoProducto),
    diario AS (
        SELECT CodigoProducto, 100 * AVG(CoefVariacion) AS I3, AVG(BrechaMaxMin) AS I4
        FROM indicadores_diarios GROUP BY CodigoProducto),
    ultima AS (
        SELECT CodigoProducto, VariacionSemanal AS I2 FROM indicadores_semanales
        WHERE SemanaISO = (SELECT MAX(SemanaISO) FROM indicadores_semanales))
    SELECT p.CodigoProducto, p.I1, u.I2, d.I3, d.I4, p.I5, p.Atipicos
    FROM periodo p JOIN diario d USING (CodigoProducto) JOIN ultima u USING (CodigoProducto)
""").collect()
t_indicadores = time.perf_counter() - t2
nucleos = spark.sparkContext.defaultParallelism
spark.stop()

print("RESULTADO_JSON " + json.dumps({
    "sesion_s": t_sesion, "limpieza_s": t_limpieza, "indicadores_s": t_indicadores,
    "proceso_s": t_limpieza + t_indicadores, "filas_entrada": n_entrada, "precios_validos": n_precios,
    "atipicos": int(sum(f["Atipicos"] for f in filas)), "nucleos": nucleos,
    "indicadores": {f["CodigoProducto"]: [f["I1"], f["I2"], f["I3"], f["I4"], f["I5"]] for f in filas},
}))
