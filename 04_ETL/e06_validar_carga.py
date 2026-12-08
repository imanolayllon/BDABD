"""
Paso 4.5 - Validación de la carga: compara el DW con un recálculo independiente desde el CSV original
y revisa la integridad del modelo. Salida: 07_Evidencias/validacion_carga.txt
"""
import pandas as pd

from config import CSV_PRECIOS, DIR_EVIDENCIAS, DIR_STAGING, RANGO_VALIDO, conectar

motor = conectar()
lineas, errores = [], []


def informe(texto=""):
    print(texto)
    lineas.append(str(texto))


def comparar(nombre, esperado, obtenido):
    ok = esperado == obtenido
    if not ok:
        errores.append(nombre)
    informe(f"  {'OK ' if ok else 'ERROR'}  {nombre:<48} fuente: {esperado:>10,}   DW: {obtenido:>10,}")


def sql(consulta):
    return pd.read_sql(consulta, motor)


informe("1. CONCILIACIÓN FUENTE -> DW: PRECIOS (recalculado desde el CSV original)")
crudo = pd.read_csv(CSV_PRECIOS, dtype=str)
columnas = {"g_premium": "G_PREMIUM", "g_regular": "G_REGULAR", "diesel": "DIESEL",
            "gnv": "GNV", "glp_g": "GLP_G", "glp_e": "GLP_E"}
dw_prod = sql("""SELECT p.CodigoProducto, COUNT(*) AS n, AVG(f.Precio) AS promedio
                 FROM dw.FactPrecioDiario f JOIN dw.DimProducto p ON p.ProductoKey = f.ProductoKey
                 GROUP BY p.CodigoProducto""").set_index("CodigoProducto")
total_fuente = 0
for col, cod in columnas.items():
    v = pd.to_numeric(crudo[col], errors="coerce")
    lo, hi = RANGO_VALIDO[cod]
    v = v[(v >= lo) & (v <= hi)]
    total_fuente += len(v)
    comparar(f"filas {cod}", len(v), int(dw_prod.loc[cod, "n"]))
    informe(f"         promedio {cod}: fuente {v.mean():.4f}   DW {float(dw_prod.loc[cod, 'promedio']):.4f}")
comparar("TOTAL FactPrecioDiario", total_fuente, int(dw_prod["n"].sum()))

informe("\n2. CONCILIACIÓN STAGING -> DW: REGISTRO DE HIDROCARBUROS")
oferta = pd.read_csv(DIR_STAGING / "oferta_limpia.csv", dtype={"CodigoOsinergmin": str})
dw_of = sql("SELECT COUNT(*) AS n, COUNT(DISTINCT CodigoOsinergmin) AS est, SUM(CapacidadRegistrada) AS cap "
            "FROM dw.FactOfertaRegistrada").iloc[0]
comparar("filas FactOfertaRegistrada", len(oferta), int(dw_of["n"]))
comparar("establecimientos", oferta["CodigoOsinergmin"].nunique(), int(dw_of["est"]))
comparar("capacidad total (redondeada)", round(oferta["CapacidadRegistrada"].sum()), round(float(dw_of["cap"])))

informe("\n3. INTEGRIDAD REFERENCIAL (filas de hechos sin dimensión: deben ser 0)")
huerfanos = sql("""
SELECT 'FactPrecioDiario -> DimTiempo' AS relacion, COUNT(*) AS n FROM dw.FactPrecioDiario f
       LEFT JOIN dw.DimTiempo d ON d.TiempoKey = f.TiempoKey WHERE d.TiempoKey IS NULL
UNION ALL SELECT 'FactPrecioDiario -> DimLocal', COUNT(*) FROM dw.FactPrecioDiario f
       LEFT JOIN dw.DimLocal d ON d.LocalKey = f.LocalKey WHERE d.LocalKey IS NULL
UNION ALL SELECT 'FactPrecioDiario -> DimProducto', COUNT(*) FROM dw.FactPrecioDiario f
       LEFT JOIN dw.DimProducto d ON d.ProductoKey = f.ProductoKey WHERE d.ProductoKey IS NULL
UNION ALL SELECT 'FactOfertaRegistrada -> DimUbicacion', COUNT(*) FROM dw.FactOfertaRegistrada f
       LEFT JOIN dw.DimUbicacion d ON d.UbicacionKey = f.UbicacionKey WHERE d.UbicacionKey IS NULL
UNION ALL SELECT 'FactOfertaRegistrada -> DimEmpresa', COUNT(*) FROM dw.FactOfertaRegistrada f
       LEFT JOIN dw.DimEmpresa d ON d.EmpresaKey = f.EmpresaKey WHERE d.EmpresaKey IS NULL
UNION ALL SELECT 'FactOfertaRegistrada -> DimTipoEstablecimiento', COUNT(*) FROM dw.FactOfertaRegistrada f
       LEFT JOIN dw.DimTipoEstablecimiento d ON d.TipoKey = f.TipoKey WHERE d.TipoKey IS NULL""")
for _, h in huerfanos.iterrows():
    comparar(h["relacion"], 0, int(h["n"]))

informe("\n4. TRAZABILIDAD: fila id = 16 del CSV de precios")
informe(crudo[crudo["id"] == "16"].to_string(index=False))
informe(sql("""SELECT f.IdOrigen, t.Fecha, l.CodigoLocalAnon, p.CodigoProducto, f.Precio, f.EsAtipico
               FROM dw.FactPrecioDiario f
               JOIN dw.DimTiempo t ON t.TiempoKey = f.TiempoKey
               JOIN dw.DimLocal l ON l.LocalKey = f.LocalKey
               JOIN dw.DimProducto p ON p.ProductoKey = f.ProductoKey
               WHERE f.IdOrigen = 16""").to_string(index=False))

informe("\n5. FILAS POR TABLA E INCIDENCIAS DE LA ÚLTIMA EJECUCIÓN")
informe(sql("""SELECT s.name + '.' + t.name AS Tabla, SUM(p.rows) AS Filas FROM sys.tables t
               JOIN sys.schemas s ON s.schema_id = t.schema_id
               JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1)
               GROUP BY s.name, t.name ORDER BY s.name, t.name""").to_string(index=False))
informe("")
informe(sql("""SELECT Fuente, Regla, Accion, COUNT(*) AS Registros FROM etl.Incidencia
               WHERE EjecucionId = (SELECT MAX(EjecucionId) FROM etl.Ejecucion)
               GROUP BY Fuente, Regla, Accion ORDER BY Regla""").to_string(index=False))

informe("\nRESULTADO: " + ("CONFORME" if not errores else f"NO CONFORME -> {errores}"))
(DIR_EVIDENCIAS / "validacion_carga.txt").write_text("\n".join(lineas), encoding="utf-8")
