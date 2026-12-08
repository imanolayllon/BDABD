"""
Paso 4.4 - Carga del Data Warehouse creado vacío por 01_crear_dw.sql
Orden por las claves foráneas: vaciar (hechos -> dimensiones), cargar dimensiones, cargar hechos, registrar incidencias.
"""
from datetime import datetime

import pandas as pd
from sqlalchemy import text

from config import DIR_STAGING, PRODUCTOS, conectar

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
         "Septiembre", "Octubre", "Noviembre", "Diciembre"]
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

inicio = datetime.now()
motor = conectar()

precios = pd.read_csv(DIR_STAGING / "precios_limpio.csv", parse_dates=["Fecha"], dtype={"CodigoLocalAnon": str})
oferta = pd.read_csv(DIR_STAGING / "oferta_limpia.csv", parse_dates=["FechaEmision"],
                     dtype={"CodigoOsinergmin": str, "IdEmpresa": str})
incidencias = pd.concat([pd.read_csv(DIR_STAGING / "incidencias_precios.csv", dtype=str),
                         pd.read_csv(DIR_STAGING / "incidencias_registro.csv", dtype=str)])


def cargar(tabla, df):
    df.to_sql(tabla, motor, schema="dw", if_exists="append", index=False, chunksize=50_000)
    print(f"  dw.{tabla:<24} {len(df):>10,} filas")


def claves(tabla, clave, columnas):
    """Lee la clave sustituta (IDENTITY) generada por SQL Server junto con la clave de negocio."""
    return pd.read_sql(f"SELECT {clave}, {', '.join(columnas)} FROM dw.{tabla}", motor)


# Vaciar todo hace que la carga se pueda repetir con el mismo resultado
with motor.begin() as cn:
    for tabla in ["FactPrecioDiario", "FactOfertaRegistrada", "DimLocal", "DimUbicacion",
                  "DimTipoEstablecimiento", "DimEmpresa", "DimProducto", "DimTiempo"]:
        cn.execute(text(f"DELETE FROM dw.{tabla}"))
    # Reinicia los IDENTITY en 1, solo si la tabla ya tuvo filas
    for tabla in ["DimLocal", "DimUbicacion", "DimTipoEstablecimiento", "DimEmpresa", "DimProducto"]:
        cn.execute(text(f"IF EXISTS (SELECT 1 FROM sys.identity_columns WHERE object_id = OBJECT_ID('dw.{tabla}') "
                        f"AND last_value IS NOT NULL) DBCC CHECKIDENT ('dw.{tabla}', RESEED, 0)"))
    ejecucion_id = cn.execute(text(
        "INSERT INTO etl.Ejecucion (FechaInicio, Estado) OUTPUT INSERTED.EjecucionId VALUES (:i, 'EN CURSO')"),
        {"i": inicio}).scalar()
print(f"Ejecución n.º {ejecucion_id}: tablas vaciadas\n\nCargando dimensiones...")

try:
    # DimTiempo: calendario continuo que cubre las fechas de ambas fuentes
    desde = min(precios["Fecha"].min(), oferta["FechaEmision"].min()).replace(month=1, day=1)
    hasta = max(precios["Fecha"].max(), oferta["FechaEmision"].max()).replace(month=12, day=31)
    f = pd.Series(pd.date_range(desde, hasta, freq="D"))
    cargar("DimTiempo", pd.DataFrame({
        "TiempoKey": f.dt.strftime("%Y%m%d").astype(int), "Fecha": f.dt.date, "Anio": f.dt.year,
        "Semestre": (f.dt.month > 6).astype(int) + 1, "Trimestre": f.dt.quarter, "Mes": f.dt.month,
        "NombreMes": f.dt.month.map(lambda m: MESES[m - 1]), "AnioMes": f.dt.strftime("%Y-%m"),
        "SemanaISO": f.dt.isocalendar().week.astype(int).values, "DiaMes": f.dt.day,
        "DiaSemana": f.dt.dayofweek + 1, "NombreDia": f.dt.dayofweek.map(lambda d: DIAS[d]),
        "EsFinDeSemana": (f.dt.dayofweek >= 5).astype(int),
    }))

    cargar("DimProducto", pd.DataFrame(
        [(cod, *datos) for cod, datos in PRODUCTOS.items()],
        columns=["CodigoProducto", "NombreProducto", "Familia", "Presentacion", "UnidadPrecio", "UnidadCapacidad"]))

    # DimLocal: perfil de cada local calculado a partir de sus propios reportes de precio
    perfil = precios.groupby("CodigoLocalAnon").agg(
        NumProductos=("CodigoProducto", "nunique"), DiasConReporte=("Fecha", "nunique"),
        PrimerReporte=("Fecha", "min"), UltimoReporte=("Fecha", "max")).reset_index()
    vende = pd.crosstab(precios["CodigoLocalAnon"], precios["CodigoProducto"]) > 0
    liquidos = vende.reindex(columns=["G_PREMIUM", "G_REGULAR", "DIESEL"], fill_value=False).any(axis=1)
    gases = vende.reindex(columns=["GNV", "GLP_G", "GLP_E"], fill_value=False).any(axis=1)
    tipo = pd.Series("Solo gas", index=vende.index)
    tipo[liquidos] = "Solo líquidos"
    tipo[liquidos & gases] = "Líquidos y gas"
    perfil["PerfilOferta"] = perfil["CodigoLocalAnon"].map(tipo)
    perfil["PrimerReporte"] = perfil["PrimerReporte"].dt.date
    perfil["UltimoReporte"] = perfil["UltimoReporte"].dt.date
    cargar("DimLocal", perfil[["CodigoLocalAnon", "PerfilOferta", "NumProductos", "DiasConReporte",
                                "PrimerReporte", "UltimoReporte"]])

    col_ubic = ["Departamento", "Provincia", "Distrito"]
    cargar("DimUbicacion", oferta[col_ubic + ["Macrorregion"]].drop_duplicates(col_ubic))
    col_tipo = ["CategoriaRegistro", "TipoEstablecimiento"]
    cargar("DimTipoEstablecimiento", oferta[col_tipo + ["GrupoTipo"]].drop_duplicates(col_tipo))
    cargar("DimEmpresa", oferta[["IdEmpresa", "RazonSocial", "TipoContribuyente", "RucValido"]]
           .drop_duplicates("IdEmpresa"))

    # Hechos: cada código de negocio se reemplaza por su clave sustituta
    print("\nCargando hechos...")
    k_producto = claves("DimProducto", "ProductoKey", ["CodigoProducto"])
    k_local = claves("DimLocal", "LocalKey", ["CodigoLocalAnon"])

    fact_precio = (precios.merge(k_producto, on="CodigoProducto", how="inner")
                          .merge(k_local, on="CodigoLocalAnon", how="inner"))
    fact_precio["TiempoKey"] = fact_precio["Fecha"].dt.strftime("%Y%m%d").astype(int)
    if len(fact_precio) != len(precios):
        raise ValueError("Hay precios sin clave de dimensión: se perdería información")
    cargar("FactPrecioDiario", fact_precio[["TiempoKey", "LocalKey", "ProductoKey", "Precio", "EsAtipico", "IdOrigen"]])

    fact_oferta = (oferta.merge(k_producto, on="CodigoProducto")
                         .merge(claves("DimUbicacion", "UbicacionKey", col_ubic), on=col_ubic)
                         .merge(claves("DimTipoEstablecimiento", "TipoKey", col_tipo), on=col_tipo)
                         .merge(claves("DimEmpresa", "EmpresaKey", ["IdEmpresa"]), on="IdEmpresa"))
    fact_oferta["TiempoKey"] = fact_oferta["FechaEmision"].dt.strftime("%Y%m%d").astype(int)
    if len(fact_oferta) != len(oferta):
        raise ValueError("Hay ofertas sin clave de dimensión: se perdería información")
    cargar("FactOfertaRegistrada", fact_oferta[["CodigoOsinergmin", "ProductoKey", "TiempoKey", "UbicacionKey",
                                                "TipoKey", "EmpresaKey", "CapacidadRegistrada",
                                                "NumCompartimientos", "VigenciaIndefinida"]])

    incidencias.insert(0, "EjecucionId", ejecucion_id)
    incidencias["ValorOrigen"] = incidencias["ValorOrigen"].str[:200]
    incidencias.to_sql("Incidencia", motor, schema="etl", if_exists="append", index=False, chunksize=50_000)
    print(f"  etl.Incidencia               {len(incidencias):>10,} filas")

    with motor.begin() as cn:
        cn.execute(text("UPDATE etl.Ejecucion SET FechaFin = SYSDATETIME(), Estado = 'CONFORME', Observacion = :o "
                        "WHERE EjecucionId = :id"),
                   {"o": f"{len(fact_precio)} precios, {len(fact_oferta)} ofertas", "id": ejecucion_id})
    print(f"\nCarga terminada en {(datetime.now() - inicio).seconds} segundos")

except Exception as error:
    # Si algo falla, la ejecución queda registrada como ERROR con el motivo
    with motor.begin() as cn:
        cn.execute(text("UPDATE etl.Ejecucion SET FechaFin = SYSDATETIME(), Estado = 'ERROR', Observacion = :o "
                        "WHERE EjecucionId = :id"), {"o": str(error)[:400], "id": ejecucion_id})
    raise
