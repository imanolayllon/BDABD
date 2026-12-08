"""
Experimento del proyecto (capítulo IV del informe): mide las dos soluciones con el mismo dataset.

  EXP-01  BI        Latencia de las consultas del DW (I1-I5 y OLAP E1-E6) en SQL Server con tres
                    configuraciones de índices de la tabla de hechos: B-tree actual, sin índice, columnstore.
  EXP-02  Big Data  Escalabilidad de Spark: volumen 1x, 2x y 4x con todos los núcleos, y
                    1, 2, 4 y 12 núcleos con el volumen 4x.
  EXP-03  Integrado El mismo cálculo (reglas RC-01 a RC-05 + I1-I5 desde el CSV) con pandas, la ruta del
                    ETL, frente a Spark, en los tres volúmenes, y concordancia de los indicadores con el DW.

Requisitos: el DW cargado (EJECUTAR_PIPELINE.bat o run_etl.py) y el entorno etl_bi.
Uso:       python experimento.py                 (todo, unos 40 minutos)
           python experimento.py --exp 1 --reps 5
Salidas:   resultados/mediciones.csv  una fila por medición, con su RUN y su configuración
           resultados/resumen.csv     media, mediana, desviación estándar, CV, mínimo y máximo por escenario
           resultados/concordancia.csv indicadores I1-I5 por motor y su diferencia con el DW
           resultados/entorno.txt     hardware, versiones y commit evaluado
Los gráficos se generan después con graficos.py.
"""
import argparse
import csv
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import psutil
import pyodbc

AQUI = Path(__file__).resolve().parent
BASE = AQUI.parent
sys.path.insert(0, str(BASE / "04_ETL"))
from e03_transformar_precios import transformar  # noqa: E402  (la misma transformación del ETL)

CSV_ORIGINAL = BASE / "02_Fuentes" / "precios" / "precios_combustibles_anonimizados_20260301_part1.csv"
DIR_RES = AQUI / "resultados"
DIR_ESCALA = Path(tempfile.gettempdir()) / "caso7_escala"     # réplicas sintéticas: se regeneran, no se versionan
CONEXION = ("DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost;DATABASE=DW_PreciosCombustibles;"
            "Trusted_Connection=yes;TrustServerCertificate=yes")  # autenticación de Windows
PRODUCTOS = ["DIESEL", "GLP_E", "GLP_G", "GNV", "G_PREMIUM", "G_REGULAR"]
COLUMNAS = ["run", "fecha", "experimento", "escenario", "motor", "configuracion", "volumen", "nucleos",
            "repeticion", "cache", "consulta", "segundos", "filas_entrada", "filas_salida", "filas_por_s",
            "cpu_prom_pct", "ram_pico_mb", "estado", "detalle"]

SQL_INDICADORES = """
WITH periodo AS (
    SELECT p.CodigoProducto, AVG(CASE WHEN f.EsAtipico = 0 THEN f.Precio END) AS I1,
           100.0 * SUM(CAST(f.EsAtipico AS INT)) / COUNT(*) AS I5
    FROM dw.FactPrecioDiario f JOIN dw.DimProducto p ON p.ProductoKey = f.ProductoKey
    GROUP BY p.CodigoProducto
), diario AS (
    SELECT p.CodigoProducto, AVG(CAST(v.CoefVariacion AS FLOAT)) AS I3, AVG(CAST(v.BrechaMaxMin AS FLOAT)) AS I4
    FROM dw.vw_IndicadoresPrecioDiario v JOIN dw.DimProducto p ON p.ProductoKey = v.ProductoKey
    GROUP BY p.CodigoProducto
), ultima AS (
    SELECT p.CodigoProducto, s.VariacionSemanal AS I2
    FROM dw.vw_IndicadoresPrecioSemanal s JOIN dw.DimProducto p ON p.ProductoKey = s.ProductoKey
    WHERE s.SemanaISO = (SELECT MAX(SemanaISO) FROM dw.vw_IndicadoresPrecioSemanal)
)
SELECT pe.CodigoProducto, pe.I1, u.I2, d.I3, d.I4, pe.I5
FROM periodo pe JOIN diario d ON d.CodigoProducto = pe.CodigoProducto
JOIN ultima u ON u.CodigoProducto = pe.CodigoProducto
"""

CONFIG_INDICES = {
    "C1 B-tree actual": [],
    "C2 sin indice": ["DROP INDEX IF EXISTS IX_FPD_Producto_Tiempo ON dw.FactPrecioDiario"],
    "C3 columnstore": ["DROP INDEX IF EXISTS IX_FPD_Producto_Tiempo ON dw.FactPrecioDiario",
                       "CREATE NONCLUSTERED COLUMNSTORE INDEX NCCI_FPD ON dw.FactPrecioDiario "
                       "(TiempoKey, LocalKey, ProductoKey, Precio, EsAtipico)"],
}
RESTAURAR = ["DROP INDEX IF EXISTS NCCI_FPD ON dw.FactPrecioDiario",
             "IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_FPD_Producto_Tiempo') "
             "CREATE INDEX IX_FPD_Producto_Tiempo ON dw.FactPrecioDiario (ProductoKey, TiempoKey) INCLUDE (Precio)"]


class Monitor:
    """Muestrea CPU del equipo y memoria del proceso medido (y sus hijos, p. ej. la JVM de Spark)."""

    def __init__(self, pid=None):
        self.pid, self.cpu, self.ram, self._fin = pid, [], 0.0, threading.Event()

    def __enter__(self):
        psutil.cpu_percent(None)
        self._hilo = threading.Thread(target=self._muestrear, daemon=True)
        self._hilo.start()
        return self

    def _muestrear(self):
        while not self._fin.wait(0.5):
            self.cpu.append(psutil.cpu_percent(None))
            if self.pid:
                try:
                    p = psutil.Process(self.pid)
                    rss = sum(x.memory_info().rss for x in [p] + p.children(recursive=True))
                    self.ram = max(self.ram, rss / 2**20)
                except psutil.Error:
                    pass

    def __exit__(self, *_):
        self._fin.set()
        self._hilo.join()

    @property
    def cpu_prom(self):
        return round(statistics.mean(self.cpu), 1) if self.cpu else None


class Registro:
    def __init__(self):
        DIR_RES.mkdir(exist_ok=True)
        self.ruta = DIR_RES / "mediciones.csv"
        nuevo = not self.ruta.exists()
        self.archivo = open(self.ruta, "a", newline="", encoding="utf-8")
        self.w = csv.DictWriter(self.archivo, COLUMNAS)
        if nuevo:
            self.w.writeheader()
            self.archivo.flush()
        previos = pd.read_csv(self.ruta, usecols=["run"])["run"] if not nuevo else []
        self.n = max((int(r.split("-")[1]) for r in previos), default=0)   # continúa la numeración RUN

    def anotar(self, **fila):
        self.n += 1
        fila = {"run": f"RUN-{self.n:03d}", "fecha": datetime.now().isoformat(timespec="seconds"), **fila}
        if fila.get("filas_entrada") and fila.get("segundos"):
            fila["filas_por_s"] = round(fila["filas_entrada"] / fila["segundos"])
        self.w.writerow({k: fila.get(k, "") for k in COLUMNAS})
        self.archivo.flush()
        print(f"  {fila['run']} {fila['escenario']:<26} {fila.get('configuracion', ''):<22} "
              f"rep {fila.get('repeticion', '')}: {fila['segundos']:.3f} s  {fila.get('estado', '')}")


def consultas_olap():
    texto = (BASE / "03_SQL" / "04_consultas_olap.sql").read_text(encoding="utf-8")
    lotes = [b.strip() for b in re.split(r"^\s*GO\s*$", texto, flags=re.M)]
    lotes = [b for b in lotes if "SELECT" in b.upper() and not b.upper().startswith("USE")]
    return {"I1-I5": SQL_INDICADORES, **{f"E{i}": q for i, q in enumerate(lotes, 1)}}


def exp01(reg, reps):
    print("\nEXP-01  BI: latencia de consultas en SQL Server por configuración de índices")
    consultas = consultas_olap()
    cn = pyodbc.connect(CONEXION, autocommit=True)
    cur = cn.cursor()
    filas_hecho = cur.execute("SELECT COUNT_BIG(*) FROM dw.FactPrecioDiario").fetchone()[0]

    def correr(nombre, sql):
        t = time.perf_counter()
        cur.execute(sql)
        n = len(cur.fetchall())
        while cur.nextset():
            pass
        return time.perf_counter() - t, n

    try:
        for config, ddl in CONFIG_INDICES.items():
            for s in RESTAURAR + ddl:
                cur.execute(s)
            # cache fría: una medición después de vaciar el búfer (requiere sysadmin; si no hay permiso se omite)
            try:
                cur.execute("CHECKPOINT; DBCC DROPCLEANBUFFERS WITH NO_INFOMSGS; DBCC FREEPROCCACHE WITH NO_INFOMSGS;")
                frio = True
            except pyodbc.Error:
                frio = False
            if frio:
                for nombre, sql in consultas.items():
                    s, n = correr(nombre, sql)
                    reg.anotar(experimento="EXP-01", escenario="BI consulta DW", motor="SQL Server", configuracion=config,
                               volumen="1x", repeticion=0, cache="fria", consulta=nombre, segundos=s,
                               filas_entrada=filas_hecho, filas_salida=n, estado="OK")
            for nombre, sql in consultas.items():      # calentamiento: no se registra
                correr(nombre, sql)
            for r in range(1, reps + 1):
                with Monitor() as m:
                    tiempos = {nombre: correr(nombre, sql) for nombre, sql in consultas.items()}
                for nombre, (s, n) in tiempos.items():
                    reg.anotar(experimento="EXP-01", escenario="BI consulta DW", motor="SQL Server",
                               configuracion=config, volumen="1x", repeticion=r, cache="caliente", consulta=nombre,
                               segundos=s, filas_entrada=filas_hecho, filas_salida=n,
                               cpu_prom_pct=m.cpu_prom, estado="OK")
    finally:
        for s in RESTAURAR:
            cur.execute(s)
        print("  Índices restaurados: IX_FPD_Producto_Tiempo presente, sin columnstore.")
        cn.close()


def preparar_escalas():
    """E-03: réplicas sintéticas del CSV. Cada copia k renombra el local (sufijo Rk) y desplaza el id,
    así que conserva fechas, productos y distribución de precios, y multiplica locales y filas por k."""
    DIR_ESCALA.mkdir(exist_ok=True)
    rutas = {"1x": CSV_ORIGINAL}
    original = None
    for k in (2, 4):
        destino = DIR_ESCALA / f"precios_x{k}.csv"
        if not destino.exists():
            original = original if original is not None else pd.read_csv(CSV_ORIGINAL, dtype=str)
            partes = [original]
            for c in range(1, k):
                copia = original.copy()
                copia["ANON_CO_LOCAL_VENTA"] = copia["ANON_CO_LOCAL_VENTA"] + f"R{c}"
                copia["id"] = (copia["id"].astype("int64") + c * 10_000_000).astype(str)
                partes.append(copia)
            pd.concat(partes).to_csv(destino, index=False)
            print(f"  Réplica sintética creada: {destino} ({destino.stat().st_size / 1e6:.0f} MB)")
        rutas[f"{k}x"] = destino
    return rutas


def correr_spark(csv_ruta, master, particiones=8):
    proc = subprocess.Popen([sys.executable, str(AQUI / "spark_trabajo.py"), str(csv_ruta), master, str(particiones)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
    t = time.perf_counter()
    with Monitor(proc.pid) as m:
        salida, error = proc.communicate()
    total = time.perf_counter() - t
    linea = next((x for x in salida.splitlines() if x.startswith("RESULTADO_JSON ")), None)
    if proc.returncode != 0 or linea is None:
        raise RuntimeError(f"Spark falló ({proc.returncode}): {error[-600:]}")
    datos = json.loads(linea[len("RESULTADO_JSON "):])
    return datos, total, m


def exp02(reg, reps, escalas):
    print("\nEXP-02  Big Data: escalabilidad de Spark (volumen y núcleos)")
    nucleos_max = os.cpu_count()
    plan = [(v, "local[*]") for v in ("1x", "2x", "4x")] + [("4x", f"local[{n}]") for n in (1, 2, 4)]
    resultados = {}
    for volumen, master in plan:
        for r in range(1, reps + 1):
            datos, total, m = correr_spark(escalas[volumen], master)
            nucleos = datos["nucleos"] if master != "local[*]" else nucleos_max
            reg.anotar(experimento="EXP-02", escenario="Big Data Spark", motor="Spark", configuracion=master,
                       volumen=volumen, nucleos=nucleos, repeticion=r, cache="proceso nuevo",
                       consulta="RC-01..05 + I1-I5", segundos=datos["proceso_s"],
                       filas_entrada=datos["filas_entrada"], filas_salida=datos["precios_validos"],
                       cpu_prom_pct=m.cpu_prom, ram_pico_mb=round(m.ram),
                       estado="OK", detalle=json.dumps({"sesion_s": round(datos["sesion_s"], 2),
                                                        "limpieza_s": round(datos["limpieza_s"], 2),
                                                        "indicadores_s": round(datos["indicadores_s"], 2),
                                                        "total_con_arranque_s": round(total, 2),
                                                        "atipicos": datos["atipicos"]}))
            resultados[(volumen, master)] = datos
    return resultados


def indicadores_pandas(limpio):
    v = limpio[limpio["EsAtipico"] == 0]
    i1 = v.groupby("CodigoProducto")["Precio"].mean()
    i5 = 100 * limpio.groupby("CodigoProducto")["EsAtipico"].mean()
    diario = v.groupby(["CodigoProducto", "Fecha"])["Precio"].agg(["std", "mean", "max", "min"])
    i3 = 100 * (diario["std"] / diario["mean"]).groupby("CodigoProducto").mean()
    i4 = (diario["max"] - diario["min"]).groupby("CodigoProducto").mean()
    semana = limpio.assign(Semana=limpio["Fecha"].dt.isocalendar().week)
    sem = semana[semana["EsAtipico"] == 0].groupby(["CodigoProducto", "Semana"])["Precio"].mean().unstack()
    ultima = semana["Semana"].max()
    i2 = 100 * (sem[ultima] - sem[ultima - 1]) / sem[ultima - 1]
    return {p: [i1[p], i2[p], i3[p], i4[p], i5[p]] for p in PRODUCTOS}


def exp03(reg, reps, escalas):
    print("\nEXP-03  Integrado: pandas (ruta del ETL) frente a Spark con el mismo cálculo")
    resultados = {}
    yo = psutil.Process()
    for volumen in ("1x", "2x", "4x"):
        for r in range(1, reps + 1):
            t = time.perf_counter()
            with Monitor(yo.pid) as m:
                crudo = pd.read_csv(escalas[volumen], dtype=str)
                t_lectura = time.perf_counter() - t
                limpio, _ = transformar(crudo)
                t_limpieza = time.perf_counter() - t
                ind = indicadores_pandas(limpio)
            total = time.perf_counter() - t
            reg.anotar(experimento="EXP-03", escenario="Integrado pandas", motor="pandas", configuracion="1 núcleo",
                       volumen=volumen, nucleos=1, repeticion=r, cache="proceso en curso",
                       consulta="RC-01..05 + I1-I5", segundos=total, filas_entrada=len(crudo), filas_salida=len(limpio),
                       cpu_prom_pct=m.cpu_prom, ram_pico_mb=round(m.ram), estado="OK",
                       detalle=json.dumps({"lectura_s": round(t_lectura, 2), "limpieza_s": round(t_limpieza - t_lectura, 2),
                                           "indicadores_s": round(total - t_limpieza, 2),
                                           "atipicos": int(limpio["EsAtipico"].sum())}))
            resultados[volumen] = ind
            del crudo, limpio
    return resultados


def concordancia(pandas_1x, spark_1x):
    with pyodbc.connect(CONEXION) as cn:
        dw = {f[0]: [float(x) for x in f[1:]] for f in cn.cursor().execute(SQL_INDICADORES).fetchall()}
    filas = []
    for motor, datos in (("DW (SQL Server)", dw), ("pandas", pandas_1x), ("Spark", spark_1x)):
        if not datos:
            continue
        for p in PRODUCTOS:
            valores = [round(float(x), 4) for x in datos[p]]
            dif = max(abs(a - b) for a, b in zip(valores, dw[p]))
            filas.append([motor, p, *valores, round(dif, 4), "COINCIDE" if dif <= 0.0101 else "REVISAR"])
    with open(DIR_RES / "concordancia.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["motor", "producto", "I1", "I2", "I3", "I4", "I5", "dif_max_vs_DW", "resultado"])
        w.writerows(filas)
    print(f"  Concordancia: {sum(f[-1] == 'COINCIDE' for f in filas)} de {len(filas)} filas coinciden con el DW")


def resumen():
    df = pd.read_csv(DIR_RES / "mediciones.csv")
    df = df[(df["estado"] == "OK") & (df["repeticion"] > 0)]
    claves = ["experimento", "motor", "configuracion", "volumen", "nucleos", "consulta"]
    g = df.groupby(claves, dropna=False)
    tabla = g["segundos"].agg(n="count", media="mean", mediana="median", desv="std", minimo="min",
                              maximo="max").reset_index()
    tabla["cv_pct"] = 100 * tabla["desv"] / tabla["media"]
    tabla["filas_por_s"] = g["filas_por_s"].mean().values
    tabla["cpu_prom_pct"] = g["cpu_prom_pct"].mean().values
    tabla["ram_pico_mb"] = g["ram_pico_mb"].max().values
    tabla.round(4).to_csv(DIR_RES / "resumen.csv", index=False)
    print(f"\nResumen guardado en {DIR_RES / 'resumen.csv'} ({len(tabla)} escenarios)")


def entorno():
    try:
        commit = subprocess.run(["git", "-C", str(BASE), "rev-parse", "--short", "HEAD"],
                                capture_output=True, text=True).stdout.strip() or "sin commit"
    except OSError:
        commit = "git no disponible"
    import pyspark
    with pyodbc.connect(CONEXION) as cn:
        version_sql = cn.cursor().execute("SELECT @@VERSION").fetchone()[0].splitlines()[0]
    lineas = [f"Fecha: {datetime.now().isoformat(timespec='seconds')}",
              f"Commit evaluado: {commit}",
              f"Equipo: {platform.processor()} | {psutil.cpu_count(False)} núcleos físicos, "
              f"{psutil.cpu_count()} lógicos | RAM {psutil.virtual_memory().total / 2**30:.1f} GB",
              f"Sistema: {platform.platform()}",
              f"Python {platform.python_version()} | pandas {pd.__version__} | PySpark {pyspark.__version__}",
              f"Motor: {version_sql}"]
    (DIR_RES / "entorno.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("\n".join(lineas))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", default="1,2,3")
    ap.add_argument("--reps", type=int, default=None, help="repeticiones (por defecto 10 en EXP-01 y 3 en EXP-02/03)")
    a = ap.parse_args()
    exps = {int(x) for x in a.exp.split(",")}
    DIR_RES.mkdir(exist_ok=True)
    entorno()
    reg = Registro()
    escalas = preparar_escalas() if exps & {2, 3} else {}
    spark, pandas_ = {}, {}
    if 1 in exps:
        exp01(reg, a.reps or 10)
    if 2 in exps:
        spark = exp02(reg, a.reps or 3, escalas)
    if 3 in exps:
        pandas_ = exp03(reg, a.reps or 3, escalas)
    if spark and pandas_:      # solo con las dos rutas en la misma corrida
        concordancia(pandas_.get("1x"), spark.get(("1x", "local[*]"), {}).get("indicadores"))
    resumen()


if __name__ == "__main__":
    main()
