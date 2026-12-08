"""
Ejecuta TODO el pipeline del Caso 7 desde cero, a la vista, con las dos rutas de la arquitectura en paralelo.

    Ruta 1: CSV, ETL (Python), DW (SQL Server), vistas, seguridad y OLAP; el dashboard (Power BI) lee el DW.
    Ruta 2: CSV, Spark (DataFrame y SparkSQL), indicadores I1-I5 y comparación con el DW.

Uso (Anaconda Prompt, entorno etl_bi, en la carpeta del proyecto):
    python ejecutar_pipeline.py              todo seguido, sin detenerse
    python ejecutar_pipeline.py --pausa      espera ENTER entre etapas (para la exposición)
    python ejecutar_pipeline.py --desde 5    retoma desde el paso 5 si algo se interrumpió
    python ejecutar_pipeline.py --secuencial ejecuta Spark después de la ruta 1, no en paralelo
    python ejecutar_pipeline.py --simple     salida de texto simple, sin el monitor
O con doble clic en EJECUTAR_PIPELINE.bat (activa el entorno y usa --pausa).

Pasos:
    0  Verificar el entorno y ejecutar las pruebas automáticas (tests/)
    1  Crear el DW vacío                      03_SQL/01_crear_dw.sql
    2  Diagnóstico de calidad de las fuentes  04_ETL/e01_diagnostico.py
    (los pasos 3 a 7 corren en paralelo)
    3  RUTA 1 · ETL: transformar, cargar y validar   04_ETL/run_etl.py
    4  RUTA 1 · Vistas de indicadores I1-I7          03_SQL/03_vistas_analiticas.sql
    5  RUTA 1 · Metadatos y seguridad                03_SQL/05_seguridad_metadatos.sql
    6  RUTA 1 · Análisis OLAP E1-E6                  03_SQL/04_consultas_olap.sql
    7  RUTA 2 · Spark: indicadores desde el CSV      06_Spark/Spark_Caso7.ipynb
       (Spark calcula en paralelo con la ruta 1 y espera a que termine solo para la comparación final)
    8  Abrir el dashboard                     05_BI/Dashboard_Caso7.pbip

Al terminar:
    - muestra el resumen de la corrida y un panel de verificación calculado sobre el DW;
    - genera 07_Evidencias/reporte_pipeline.html (línea de tiempo de las dos rutas, verificación, Spark vs DW);
    - guarda toda la salida en 07_Evidencias/pipeline_log.txt;
    - registra los pasos y las comprobaciones en el DW: etl.EjecucionPipeline y etl.VerificacionPipeline.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import warnings
from datetime import datetime
from pathlib import Path

from pipeline import reporte
from pipeline.consola import Consola

BASE = Path(__file__).resolve().parent
SQL = BASE / "03_SQL"
ETL = BASE / "04_ETL"
EVIDENCIAS = BASE / "07_Evidencias"
NOTEBOOK_SPARK = BASE / "06_Spark" / "Spark_Caso7.ipynb"
DASHBOARD = BASE / "05_BI" / "Dashboard_Caso7.pbip"
LOG = EVIDENCIAS / "pipeline_log.txt"
REPORTE = EVIDENCIAS / "reporte_pipeline.html"
SERVIDOR = "localhost"
BASE_DATOS = "DW_PreciosCombustibles"
CONEXION = (f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={SERVIDOR};DATABASE={BASE_DATOS};"
            "Trusted_Connection=yes;TrustServerCertificate=yes")
ENTORNO_HIJO = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
warnings.filterwarnings("ignore", message="Proactor event loop")   # aviso interno de Jupyter en Windows
# Avisos de Spark/pandas que no son errores y solo ensucian la salida en vivo
RUIDO = ("no se encontr", "WARN", "setLogLevel", "FutureWarning", "require_minimum_pandas_version")

NOMBRES = {0: ("Entorno y pruebas automáticas", "común"), 1: ("Crear el DW vacío", "común"),
           2: ("Diagnóstico de calidad", "común"), 3: ("ETL: transformar, cargar y validar", "RUTA 1"),
           4: ("Vistas de indicadores I1-I7", "RUTA 1"), 5: ("Metadatos y seguridad", "RUTA 1"),
           6: ("Análisis OLAP E1-E6", "RUTA 1"), 7: ("Spark: indicadores desde el CSV", "RUTA 2"),
           8: ("Abrir el dashboard", "común")}
con = None                                          # Consola; se crea en main()
registro = []                                       # dicts: paso, nombre, ruta, inicio, fin, estado, espera


# --------------------------------------------------------------------------------------------
# Ejecución de comandos
# --------------------------------------------------------------------------------------------
def ejecutar(ruta, comando, cwd=BASE, guardar_en=None):
    """Ejecuta un comando mostrando su salida en vivo; opcionalmente la guarda como evidencia."""
    con.linea("$ " + " ".join(str(c) for c in comando), ruta, "tenue")
    proceso = subprocess.Popen([str(c) for c in comando], cwd=cwd, env=ENTORNO_HIJO, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    lineas = []
    for linea in proceso.stdout:
        con.linea(linea.rstrip("\n"), ruta)
        lineas.append(linea)
    proceso.wait()
    if guardar_en is not None:
        Path(guardar_en).write_text("".join(lineas), encoding="utf-8")
        con.linea(f"  Evidencia guardada en {Path(guardar_en).relative_to(BASE)}", ruta, "tenue")
    if proceso.returncode != 0:
        raise RuntimeError(f"el comando terminó con código {proceso.returncode}")
    return "".join(lineas)


def sqlcmd(ruta, script, guardar_en=None, separador=None):
    comando = ["sqlcmd", "-S", SERVIDOR, "-E", "-C", "-b", "-f", "65001", "-W"]
    if separador:
        comando += ["-s", separador]
    return ejecutar(ruta, comando + ["-i", script], guardar_en=guardar_en)


def correr_paso(n, funcion, ruta=None):
    nombre, ruta_nombre = NOMBRES[n]
    con.paso(n, "ejecutando")
    inicio = time.time()
    try:
        funcion(ruta)
        estado = "OK"
    except Exception:
        estado = "ERROR"
        raise
    finally:
        p = con.estado.pasos[n]
        registro.append({"paso": n, "nombre": nombre, "ruta": ruta_nombre, "inicio": inicio, "fin": time.time(),
                         "estado": estado, "espera": p["espera"]})
        con.paso(n, "ok" if estado == "OK" else "error")
    con.linea(f"  [OK] Paso {n} terminado en {time.time() - inicio:.0f} s", ruta, "ok")
    con.linea("", ruta)


# --------------------------------------------------------------------------------------------
# Pasos
# --------------------------------------------------------------------------------------------
def paso_0(r):
    con.titulo(0, "Verificar el entorno y probar las reglas", [
        "Python del entorno etl_bi, SQL Server, Java y PySpark",
        "Pruebas automáticas (pytest) de las reglas de calidad RC-01 a RC-10 y de las transformaciones"], r)
    con.linea(f"  Python   {sys.version.split()[0]}  ({sys.executable})", r)
    if shutil.which("sqlcmd") is None:
        raise RuntimeError("no se encontró sqlcmd (herramientas de línea de comandos de SQL Server)")
    ejecutar(r, ["sqlcmd", "-S", SERVIDOR, "-E", "-C", "-b", "-W", "-h", "-1", "-Q",
                 "SET NOCOUNT ON; SELECT 'SQL Server ' + CAST(SERVERPROPERTY('ProductVersion') AS VARCHAR(20))"
                 " + ' - ' + CAST(SERVERPROPERTY('Edition') AS VARCHAR(60))"])
    java = shutil.which("java")
    con.linea(f"  Java     {'encontrado: ' + java if java else 'NO encontrado (Spark lo necesita)'}", r)
    import pyspark
    con.linea(f"  PySpark  {pyspark.__version__}", r)
    salida = ejecutar(r, [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"])
    if " passed" not in salida or "failed" in salida:
        raise RuntimeError("las pruebas automáticas no pasaron")


def paso_1(r):
    con.titulo(1, "Crear el Data Warehouse vacío", [
        "Borra la base DW_PreciosCombustibles si existe y la crea desde cero",
        "Esquema dw: 6 dimensiones y 2 hechos (constelación) · esquema etl: bitácora e incidencias"], r)
    sqlcmd(r, SQL / "01_crear_dw.sql")
    con.linea("  El DW existe y todas sus tablas están vacías (0 filas).", r)


def paso_2(r):
    con.titulo(2, "Diagnóstico de calidad de las fuentes (CSV)", [
        "Perfila los CSV de precios y del registro antes de transformarlos",
        "Resultado en 07_Evidencias/diagnostico_calidad.txt"], r)
    ejecutar(r, [sys.executable, "e01_diagnostico.py"], cwd=ETL)


def paso_3(r):
    con.titulo(3, "ETL: del CSV al staging y al Data Warehouse", [
        "e03 precios: despivoteo, reglas RC-01 a RC-05 (atípicos por IQR)",
        "e04 registro: homologación de productos y tanques, seudonimización SHA-256",
        "e05 carga: dimensiones y luego hechos · e06 validación: conciliación fuente vs DW"], r)
    salida = ejecutar(r, [sys.executable, "run_etl.py"], cwd=ETL)
    if "RESULTADO: CONFORME" not in salida:
        raise RuntimeError("la validación de la carga no resultó CONFORME")


def paso_4(r):
    con.titulo(4, "Vistas de indicadores I1-I7", [
        "vw_IndicadoresPrecioDiario (I1, I3, I4, I5) · vw_IndicadoresPrecioSemanal (I2, con LAG)",
        "vw_CoberturaDistrital (I6) · vw_CapacidadPorTitular (I7)"], r)
    sqlcmd(r, SQL / "03_vistas_analiticas.sql")


def paso_5(r):
    con.titulo(5, "Metadatos y seguridad", [
        "Descripción de cada tabla y columna (MS_Description) y vista etl.vw_DiccionarioDatos",
        "Roles rol_analista_bi (sin RUC ni razón social) y rol_operador_etl, con pruebas EXECUTE AS"], r)
    sqlcmd(r, SQL / "05_seguridad_metadatos.sql", guardar_en=EVIDENCIAS / "seguridad_metadatos_resultados.txt")


def paso_6(r):
    con.titulo(6, "Análisis OLAP E1-E6", ["ROLLUP, CUBE, pivote y drill-across entre los dos hechos"], r)
    sqlcmd(r, SQL / "04_consultas_olap.sql", guardar_en=EVIDENCIAS / "olap_resultados.txt", separador="|")


def paso_7(r, dw_listo=None, ruta1_fallo=None):
    con.titulo(7, "Spark: indicadores con DataFrame y SparkSQL", [
        "Lee el CSV ORIGINAL (no el DW) y aplica las mismas reglas de calidad (04_ETL/reglas.py)",
        "Calcula I1-I5 con SparkSQL; al final los compara con el DW (deben coincidir)",
        "Análisis complementarios: frecuencia de cambios, subida de febrero, persistencia"], r)
    import nbformat
    from nbclient import NotebookClient

    cuaderno = nbformat.read(NOTEBOOK_SPARK, as_version=4)
    total = len(cuaderno.cells)
    codigo = [i for i, c in enumerate(cuaderno.cells) if c.cell_type == "code"]
    cliente = NotebookClient(cuaderno, timeout=1800, kernel_name="python3",
                             resources={"metadata": {"path": str(NOTEBOOK_SPARK.parent)}})
    # Los errores de las celdas llegan por el propio notebook; el stderr del kernel solo trae los avisos de la JVM
    # y el "no se encontró el proceso" que Windows imprime cuando Spark se cierra.
    with cliente.setup_kernel(stderr=subprocess.DEVNULL):
        for k, indice in enumerate(codigo):
            celda = cuaderno.cells[indice]
            if "CONEXION_DW" in celda.source and dw_listo is not None:
                if not dw_listo.is_set():
                    con.linea("  Indicadores de Spark listos. Esperando a que la ruta 1 termine "
                              "(DW, vistas, seguridad, OLAP)...", r, "tenue")
                    con.espera(7, inicio=time.time())
                    dw_listo.wait()
                    con.espera(7, fin=time.time())
                if ruta1_fallo is not None and ruta1_fallo.is_set():
                    raise RuntimeError("la ruta 1 falló; no hay DW contra el cual comparar")
                con.linea("  La ruta 1 terminó: se comparan los indicadores de Spark con los del DW.", r, "tenue")
            primera = celda.source.strip().splitlines()[0] if celda.source.strip() else ""
            con.celdas(k, len(codigo), primera[:70])
            con.linea(f"--- celda {indice + 1}/{total}: {primera[:60]}", r, "tenue")
            cliente.execute_cell(celda, indice)
            for salida in celda.get("outputs", []):
                if salida.output_type == "stream":
                    texto = "".join(l for l in salida.text.splitlines(keepends=True)
                                    if not any(ruido in l for ruido in RUIDO))
                    if texto.strip():
                        con.linea(texto.rstrip("\n"), r)
                elif salida.output_type in ("execute_result", "display_data"):
                    con.linea(salida.get("data", {}).get("text/plain", ""), r)
                elif salida.output_type == "error":
                    con.linea(f"ERROR: {salida.ename}: {salida.evalue}", r, "error")
            con.celdas(k + 1, len(codigo))
    nbformat.write(cuaderno, NOTEBOOK_SPARK)
    con.linea(f"  Notebook ejecutado y guardado con sus salidas: {NOTEBOOK_SPARK.relative_to(BASE)}", r, "tenue")


def paso_8(r):
    con.titulo(8, "Dashboard en Power BI", [
        "Dashboard_Caso7.pbip lee directamente las tablas del DW recién cargado",
        "En Power BI pulse Actualizar (pestaña Inicio); si pide credenciales, elija Windows y sus credenciales actuales"], r)
    procesos = subprocess.run(["tasklist", "/FI", "IMAGENAME eq PBIDesktop.exe"], capture_output=True,
                              text=True, errors="replace").stdout if os.name == "nt" else ""
    if "PBIDesktop.exe" in procesos:
        con.linea("  Power BI Desktop ya está abierto: vaya a su ventana y pulse Actualizar (pestaña Inicio).", r)
    elif hasattr(os, "startfile"):
        os.startfile(DASHBOARD)
        con.linea("  Power BI Desktop se está abriendo... cuando cargue, pulse Actualizar (pestaña Inicio).", r)
    else:
        con.linea(f"  Abra manualmente {DASHBOARD} y pulse Actualizar.", r)


PASOS = {0: paso_0, 1: paso_1, 2: paso_2, 3: paso_3, 4: paso_4, 5: paso_5, 6: paso_6, 7: paso_7, 8: paso_8}


# --------------------------------------------------------------------------------------------
# Rutas en paralelo (pasos 3 a 7)
# --------------------------------------------------------------------------------------------
def rutas_en_paralelo(pasos_ruta1):
    dw_listo, ruta1_fallo = threading.Event(), threading.Event()
    errores = {}

    def hilo_ruta1():
        n = None
        try:
            for n in pasos_ruta1:
                correr_paso(n, PASOS[n], "RUTA 1")
        except Exception as error:
            errores[n] = error
            ruta1_fallo.set()
        finally:
            # Spark compara solo cuando la ruta 1 terminó: si leyera el DW mientras el paso 5 cambia los
            # metadatos, SQL Server puede elegir una de las dos sesiones como víctima de un interbloqueo.
            dw_listo.set()

    def hilo_ruta2():
        try:
            correr_paso(7, lambda r: paso_7(r, dw_listo, ruta1_fallo), "RUTA 2")
        except Exception as error:
            errores[7] = error

    if not con.monitor:
        con.linea("")
        con.linea("  Las dos rutas parten del mismo CSV y se ejecutan AL MISMO TIEMPO:", estilo="titulo")
        con.linea("  RUTA 1 │ ETL, DW, vistas, seguridad y OLAP")
        con.linea("  RUTA 2 │ Spark: DataFrame, SparkSQL e indicadores (compara con el DW al final)")
        con.linea("")
    con.iniciar_monitor()
    hilos = [threading.Thread(target=hilo_ruta1), threading.Thread(target=hilo_ruta2)]
    try:
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
    finally:
        con.detener_monitor()
    if errores:
        primero = min(errores)
        raise RuntimeError(f"paso {primero}: {errores[primero]}") from errores[primero]


# --------------------------------------------------------------------------------------------
# Verificación, registro en el DW y reporte
# --------------------------------------------------------------------------------------------
def conectar():
    import pyodbc
    return pyodbc.connect(CONEXION, timeout=10, autocommit=True)


def verificar(texto_total):
    """Cada comprobación se calcula sobre el DW o sobre la salida real de los pasos."""
    checks = []
    m = re.search(r"(\d+) passed", texto_total)
    checks.append((m is not None and "failed" not in texto_total,
                   f"Pruebas automáticas de las reglas: {m.group(1)} superadas" if m else "Pruebas automáticas"))
    atipicos = None
    try:
        with conectar() as cn:
            tablas, precios, ofertas, atipicos, vistas, descripciones, roles = cn.cursor().execute("""
                SELECT (SELECT COUNT(*) FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id
                         WHERE s.name IN ('dw','etl') AND t.name NOT IN ('EjecucionPipeline','VerificacionPipeline')),
                       (SELECT COUNT(*) FROM dw.FactPrecioDiario),
                       (SELECT COUNT(*) FROM dw.FactOfertaRegistrada),
                       (SELECT SUM(CAST(EsAtipico AS INT)) FROM dw.FactPrecioDiario),
                       (SELECT COUNT(*) FROM sys.views v JOIN sys.schemas s ON s.schema_id = v.schema_id
                         WHERE s.name = 'dw'),
                       (SELECT COUNT(*) FROM sys.extended_properties WHERE name = 'MS_Description' AND class = 1),
                       (SELECT COUNT(*) FROM sys.database_principals
                         WHERE name IN ('rol_analista_bi','rol_operador_etl'))""").fetchone()
        checks += [
            (tablas == 10, "DW creado con sus 10 tablas"),
            (precios == 1061834, f"FactPrecioDiario: {precios:,} precios"),
            (ofertas == 24455, f"FactOfertaRegistrada: {ofertas:,} ofertas"),
            (vistas == 4, f"{vistas} vistas de indicadores I1-I7"),
            (descripciones >= 79, f"{descripciones} descripciones de metadatos (MS_Description)"),
            (roles == 2, "Roles rol_analista_bi y rol_operador_etl creados"),
        ]
    except Exception as error:
        checks.append((False, f"No se pudo consultar el DW: {error}"))
    checks.append(("RESULTADO: CONFORME" in texto_total, "Validación de la carga: CONFORME"))
    checks.append((texto_total.count("(correcto)") >= 3,
                   "Seguridad: el analista no lee RazonSocial ni la bitácora, ni puede borrar"))
    olap = EVIDENCIAS / "olap_resultados.txt"
    conjuntos = len(re.findall(r"rows affected|filas afectadas", olap.read_text(encoding="utf-8"))) if olap.exists() else 0
    checks.append((any(p["paso"] == 6 and p["estado"] == "OK" for p in registro) and conjuntos >= 6,
                   f"OLAP: escenarios E1-E6 ejecutados ({conjuntos} resultados)"))
    m = re.search(r"Atípicos marcados por Spark: ([\d,]+)", texto_total)
    spark_atip = m.group(1) if m else "?"
    checks.append((m is not None and atipicos is not None and int(spark_atip.replace(",", "")) == atipicos,
                   f"Atípicos: Spark {spark_atip} = DW {atipicos:,}" if atipicos else "Atípicos Spark vs DW"))
    m = re.search(r"coinciden en los 5 indicadores: (\d+) de (\d+)", texto_total)
    checks.append((m is not None and m.group(1) == m.group(2) == "6",
                   f"Indicadores I1-I5: Spark = DW en {m.group(1)} de {m.group(2)} productos" if m
                   else "Indicadores I1-I5: Spark vs DW (no se ejecutó)"))
    return checks


def registrar_en_dw(corrida, checks):
    """Guarda los pasos y las comprobaciones de la corrida. Las tablas se crean si no existen."""
    with conectar() as cn:
        cur = cn.cursor()
        cur.execute("""
            IF OBJECT_ID('etl.EjecucionPipeline') IS NULL
            BEGIN
                CREATE TABLE etl.EjecucionPipeline (
                    EjecucionPipelineId INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
                    Corrida   DATETIME2(0)  NOT NULL,
                    Paso      TINYINT       NOT NULL,
                    Nombre    NVARCHAR(80)  NOT NULL,
                    Ruta      NVARCHAR(20)  NOT NULL,
                    Inicio    DATETIME2(0)  NOT NULL,
                    Fin       DATETIME2(0)  NOT NULL,
                    Segundos  DECIMAL(8,1)  NOT NULL,
                    Estado    NVARCHAR(20)  NOT NULL);
                EXEC sp_addextendedproperty N'MS_Description',
                     N'Bitácora de ejecutar_pipeline.py: una fila por paso de cada corrida, con su ruta y duración.',
                     N'SCHEMA', N'etl', N'TABLE', N'EjecucionPipeline';
            END
            IF OBJECT_ID('etl.VerificacionPipeline') IS NULL
            BEGIN
                CREATE TABLE etl.VerificacionPipeline (
                    VerificacionPipelineId INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
                    Corrida       DATETIME2(0)   NOT NULL,
                    Orden         TINYINT        NOT NULL,
                    Comprobacion  NVARCHAR(200)  NOT NULL,
                    Resultado     NVARCHAR(10)   NOT NULL);
                EXEC sp_addextendedproperty N'MS_Description',
                     N'Panel de verificación de ejecutar_pipeline.py: una fila por comprobación de cada corrida.',
                     N'SCHEMA', N'etl', N'TABLE', N'VerificacionPipeline';
            END""")
        for p in sorted(registro, key=lambda p: p["inicio"]):
            cur.execute("INSERT INTO etl.EjecucionPipeline (Corrida, Paso, Nombre, Ruta, Inicio, Fin, Segundos, Estado)"
                        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)", corrida, p["paso"], p["nombre"], p["ruta"],
                        datetime.fromtimestamp(p["inicio"]).replace(microsecond=0),
                        datetime.fromtimestamp(p["fin"]).replace(microsecond=0),
                        round(p["fin"] - p["inicio"], 1), p["estado"])
        for orden, (ok, texto) in enumerate(checks, start=1):
            cur.execute("INSERT INTO etl.VerificacionPipeline (Corrida, Orden, Comprobacion, Resultado) "
                        "VALUES (?, ?, ?, ?)", corrida, orden, texto[:200], "OK" if ok else "ERROR")


def datos_reporte():
    """Comparación Spark vs DW (del archivo de evidencia), incidencias y volúmenes (del DW)."""
    comparacion = incidencias = None
    volumen = {}
    archivo = EVIDENCIAS / "spark_resultados.txt"
    if archivo.exists():
        texto = archivo.read_text(encoding="utf-8")
        m = re.search(r"Consulta 7 - Indicadores Spark vs DW\n(.+?)(?:\n\n|\Z)", texto, re.S)
        if m:
            lineas = [l for l in m.group(1).splitlines() if not set(l) <= set("-+ ")]
            filas = [[c.strip() for c in l.split("|")] for l in lineas]
            comparacion = (filas[0], filas[1:])
    try:
        with conectar() as cn:
            cur = cn.cursor()
            incidencias = [tuple(f) for f in cur.execute(
                "SELECT Fuente, Regla, Accion, FORMAT(COUNT(*), 'N0') FROM etl.Incidencia "
                "GROUP BY Fuente, Regla, Accion ORDER BY Fuente, Regla").fetchall()]
            precios, ofertas, atip = cur.execute(
                "SELECT (SELECT COUNT(*) FROM dw.FactPrecioDiario), (SELECT COUNT(*) FROM dw.FactOfertaRegistrada),"
                " (SELECT SUM(CAST(EsAtipico AS INT)) FROM dw.FactPrecioDiario)").fetchone()
            volumen = {"precios cargados en el DW": f"{precios:,}", "ofertas registradas": f"{ofertas:,}",
                       "precios atípicos marcados": f"{atip:,}"}
    except Exception:
        pass
    return comparacion, incidencias, volumen


def resumen(corrida, inicio_total, abrir, error=None):
    texto_log = LOG.read_text(encoding="utf-8") if LOG.exists() else ""
    total = time.time() - inicio_total
    completa = any(p["paso"] == 1 and p["estado"] == "OK" for p in registro)
    checks = verificar(texto_log) if completa else []
    if con.monitor:
        _resumen_rich(total, checks, completa)
    else:
        _resumen_texto(total, checks, completa)
    try:
        registrar_en_dw(corrida, checks)
        con.linea("  Pasos y comprobaciones registrados en el DW: etl.EjecucionPipeline y etl.VerificacionPipeline",
                  estilo="tenue")
    except Exception as e:
        con.linea(f"  No se pudo registrar la corrida en el DW: {e}", estilo="tenue")
    if completa:
        comparacion, incidencias, volumen = datos_reporte()
        reporte.generar(REPORTE, corrida, registro, inicio_total, checks, comparacion, incidencias, volumen)
        con.linea(f"  Reporte de la corrida: {REPORTE.relative_to(BASE)}", estilo="tenue")
        if abrir and hasattr(os, "startfile"):
            os.startfile(REPORTE)
    con.linea(f"  Salida completa guardada en {LOG.relative_to(BASE)}", estilo="tenue")
    if error:
        con.linea("")
        con.linea(f"*** {error}", estilo="error")


def _resumen_texto(total, checks, completa):
    con.linea("")
    con.linea("=" * 86, estilo="titulo")
    con.linea(" RESUMEN DE LA CORRIDA".center(86), estilo="titulo")
    con.linea("=" * 86, estilo="titulo")
    con.linea(f"  {'Paso':<5}{'Ruta':<10}{'Nombre':<42}{'Inicio':>9}{'Seg.':>8}  Estado")
    for p in sorted(registro, key=lambda p: p["inicio"]):
        con.linea(f"  {p['paso']:<5}{p['ruta']:<10}{p['nombre'][:40]:<42}"
                  f"{datetime.fromtimestamp(p['inicio']):%H:%M:%S}{p['fin'] - p['inicio']:>8.0f}  {p['estado']}",
                  estilo="ok" if p["estado"] == "OK" else "error")
    con.linea(f"  Tiempo total: {total:.0f} s ({total / 60:.1f} min)")
    if completa:
        con.linea("")
        con.linea(" VERIFICACIÓN".center(86), estilo="titulo")
        con.linea("-" * 86)
        for ok, texto in checks:
            con.linea(f"  {'OK   ' if ok else 'ERROR'}  {texto}", estilo="ok" if ok else "error")
    else:
        con.linea("  (Corrida parcial: el panel de verificación se muestra cuando se ejecuta desde el paso 1.)",
                  estilo="tenue")


def _resumen_rich(total, checks, completa):
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text
    colores = {"común": "steel_blue1", "RUTA 1": "orange1", "RUTA 2": "medium_purple1"}
    tabla = Table(title="Resumen de la corrida", title_style="bold", header_style="grey70", border_style="grey35")
    for col, just in (("Paso", "right"), ("Ruta", "left"), ("Nombre", "left"), ("Inicio", "left"),
                      ("Duración", "right"), ("Estado", "left")):
        tabla.add_column(col, justify=just)
    for p in sorted(registro, key=lambda p: p["inicio"]):
        tabla.add_row(str(p["paso"]), Text(p["ruta"], style=colores.get(p["ruta"], "")), p["nombre"],
                      f"{datetime.fromtimestamp(p['inicio']):%H:%M:%S}", f"{p['fin'] - p['inicio']:.0f} s",
                      Text("OK", style="bold green") if p["estado"] == "OK" else Text("ERROR", style="bold red"))
        con.log.write(f"  Paso {p['paso']} {p['ruta']} {p['nombre']}: {p['fin'] - p['inicio']:.0f} s {p['estado']}\n")
    tabla.caption = f"Tiempo total: {total:.0f} s ({total / 60:.1f} min)"
    con.console.print()
    con.console.print(tabla)
    con.log.write(f"Tiempo total: {total:.0f} s ({total / 60:.1f} min)\n")
    if completa:
        todo_ok = all(ok for ok, _ in checks)
        cuerpo = Text()
        for ok, texto in checks:
            cuerpo.append(f" {'OK   ' if ok else 'ERROR'}  ", style="bold green" if ok else "bold red")
            cuerpo.append(texto + "\n", style="" if ok else "red")
            con.log.write(f"  {'OK   ' if ok else 'ERROR'}  {texto}\n")
        titulo = ("[bold green]VERIFICACIÓN · TODO CORRECTO[/]" if todo_ok
                  else "[bold red]VERIFICACIÓN · HAY ERRORES[/]")
        cuerpo.rstrip()
        con.console.print(Panel(cuerpo, title=titulo, title_align="left",
                                border_style="green" if todo_ok else "red", padding=(0, 1), expand=False))
    else:
        con.linea("  (Corrida parcial: el panel de verificación se muestra cuando se ejecuta desde el paso 1.)",
                  estilo="tenue")


# --------------------------------------------------------------------------------------------
def main():
    global con
    parser = argparse.ArgumentParser(description="Pipeline completo del Caso 7")
    parser.add_argument("--pausa", action="store_true", help="espera ENTER entre etapas")
    parser.add_argument("--desde", type=int, default=0, help="primer paso a ejecutar (0-8)")
    parser.add_argument("--hasta", type=int, default=8, help="último paso a ejecutar (0-8)")
    parser.add_argument("--secuencial", action="store_true", help="no ejecutar las dos rutas en paralelo")
    parser.add_argument("--simple", action="store_true", help="salida de texto simple, sin el monitor")
    parser.add_argument("--no-abrir", action="store_true", help="no abrir el reporte HTML al terminar")
    args = parser.parse_args()

    try:
        import rich  # noqa: F401
        hay_rich = True
    except ImportError:
        hay_rich = False
    modo_monitor = hay_rich and sys.stdout.isatty() and not args.simple
    log = open(LOG, "w", encoding="utf-8")
    con = Consola(log, NOMBRES, modo_monitor)
    corrida = datetime.now().replace(microsecond=0)
    inicio_total = time.time()

    if con.monitor:
        from rich.panel import Panel
        from rich.text import Text
        cab = Text.assemble(("CASO 7 · PRECIOS DE COMBUSTIBLES · PIPELINE COMPLETO\n", "bold white"),
                            (f"{corrida:%d/%m/%Y %H:%M:%S}\n\n", "grey50"),
                            ("Ruta 1: CSV, ETL (Python), DW (SQL Server) y dashboard (Power BI)\n", "orange1"),
                            ("Ruta 2: CSV, Spark (DataFrame y SparkSQL) e indicadores", "medium_purple1"))
        con.console.print(Panel(cab, border_style="steel_blue1", padding=(1, 2)))
        log.write(f"CASO 7 - PIPELINE COMPLETO · {corrida:%d/%m/%Y %H:%M:%S}\n")
    else:
        con.linea("=" * 86, estilo="titulo")
        con.linea(" CASO 7 - PRECIOS DE COMBUSTIBLES · PIPELINE COMPLETO".center(86), estilo="titulo")
        con.linea(f" {corrida:%d/%m/%Y %H:%M:%S}".center(86), estilo="tenue")
        con.linea("=" * 86, estilo="titulo")
        con.linea("  Ruta 1: CSV, ETL (Python), DW (SQL Server) y dashboard (Power BI)")
        con.linea("  Ruta 2: CSV, Spark (DataFrame y SparkSQL) e indicadores")
        con.linea("")

    pasos = list(range(args.desde, args.hasta + 1))
    paralelo = not args.secuencial and 3 in pasos and 7 in pasos
    etapas = []                                     # entre etapas se hace la pausa
    for n in pasos:
        if paralelo and 3 <= n <= 7:
            if not etapas or etapas[-1] != "paralelo":
                etapas.append("paralelo")
        else:
            etapas.append(n)

    try:
        for i, etapa in enumerate(etapas):
            if args.pausa and i > 0:
                siguiente = "las dos rutas en paralelo (pasos 3 a 7)" if etapa == "paralelo" else f"el paso {etapa}"
                con.pausa(f"ENTER para continuar con {siguiente}...")
            if etapa == "paralelo":
                rutas_en_paralelo([n for n in pasos if 3 <= n <= 6])
            else:
                correr_paso(etapa, PASOS[etapa])
    except (Exception, KeyboardInterrupt) as error:
        hechos = {p["paso"] for p in registro if p["estado"] == "OK"}
        fallido = min(set(pasos) - hechos) if set(pasos) - hechos else "?"
        resumen(corrida, inicio_total, False,
                f"El pipeline se detuvo: {error or 'interrumpido'}\n*** Corrija el problema y retome con:  "
                f"EJECUTAR_PIPELINE.bat --desde {fallido}")
        log.close()
        sys.exit(1)

    resumen(corrida, inicio_total, abrir=con.monitor and not args.no_abrir)
    con.linea("  Pipeline completo.", estilo="ok")
    log.close()


if __name__ == "__main__":
    main()
