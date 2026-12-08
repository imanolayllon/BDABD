"""
Paso 4.2 - Transformación de la Lista de Precios
Salida: staging/precios_limpio.csv (local x producto x día) y staging/incidencias_precios.csv
La lógica está en transformar(), que también ejecutan las pruebas automáticas (tests/test_reglas.py).
"""
import pandas as pd

from reglas import COLUMNAS_PRODUCTO, FACTOR_IQR, RANGO_VALIDO


def transformar(crudo):
    """Aplica RC-01 a RC-05 y el despivoteo. Devuelve (precios limpios, tabla de incidencias)."""
    crudo = crudo.copy()
    incidencias = []

    # RC-01: fecha fe_eval válida
    crudo["Fecha"] = pd.to_datetime(crudo["fe_eval"], format="%Y%m%d", errors="coerce")
    for _, f in crudo[crudo["Fecha"].isna()].iterrows():
        incidencias.append(("RC-01", "Fecha fe_eval inválida", "EXCLUIDO", f["id"], f["fe_eval"]))
    crudo = crudo.dropna(subset=["Fecha"])

    # TRANSFORMACIÓN 1 (despivoteo): de una columna por producto a una fila por producto
    largo = crudo.melt(id_vars=["id", "Fecha", "ANON_CO_LOCAL_VENTA"],
                       value_vars=list(COLUMNAS_PRODUCTO),
                       var_name="columna", value_name="PrecioTexto")
    largo["CodigoProducto"] = largo["columna"].map(COLUMNAS_PRODUCTO)
    print(f"Filas después del despivoteo (6 por fila original): {len(largo):,}")

    # RC-02: un vacío significa que el local no vende el producto; se descarta sin ser error
    largo["Precio"] = pd.to_numeric(largo["PrecioTexto"], errors="coerce")
    no_numericos = largo[largo["PrecioTexto"].notna() & largo["Precio"].isna()]
    for _, f in no_numericos.iterrows():
        incidencias.append(("RC-02", f"Precio no numérico ({f['CodigoProducto']})", "EXCLUIDO", f["id"], f["PrecioTexto"]))
    largo = largo.dropna(subset=["Precio"])
    print(f"Filas con precio informado: {len(largo):,}")

    # RC-03: rango de dominio por producto
    minimo = largo["CodigoProducto"].map(lambda p: RANGO_VALIDO[p][0]).astype(float)
    maximo = largo["CodigoProducto"].map(lambda p: RANGO_VALIDO[p][1]).astype(float)
    fuera = (largo["Precio"] < minimo) | (largo["Precio"] > maximo)
    for _, f in largo[fuera].iterrows():
        incidencias.append(("RC-03", f"Precio fuera de rango para {f['CodigoProducto']}", "EXCLUIDO", f["id"], f["PrecioTexto"]))
    largo = largo[~fuera]

    # RC-04: un solo precio por local, producto y día
    duplicado = largo.duplicated(subset=["Fecha", "ANON_CO_LOCAL_VENTA", "CodigoProducto"], keep="first")
    for _, f in largo[duplicado].iterrows():
        incidencias.append(("RC-04", "Precio duplicado para local, producto y día", "EXCLUIDO", f["id"], f["PrecioTexto"]))
    largo = largo[~duplicado].copy()

    # RC-05: atípicos por IQR (Tukey) dentro del mismo producto y día. Se marcan, no se eliminan.
    grupo = largo.groupby(["CodigoProducto", "Fecha"])["Precio"]
    q1 = grupo.transform(lambda s: s.quantile(0.25))
    q3 = grupo.transform(lambda s: s.quantile(0.75))
    iqr = q3 - q1
    largo["EsAtipico"] = ((largo["Precio"] < q1 - FACTOR_IQR * iqr) | (largo["Precio"] > q3 + FACTOR_IQR * iqr)).astype(int)
    for _, f in largo[largo["EsAtipico"] == 1].iterrows():
        incidencias.append(("RC-05", f"Precio atípico (IQR) para {f['CodigoProducto']}", "MARCADO", f["id"], f["PrecioTexto"]))

    limpio = largo.rename(columns={"ANON_CO_LOCAL_VENTA": "CodigoLocalAnon", "id": "IdOrigen"})
    limpio = limpio[["Fecha", "CodigoLocalAnon", "CodigoProducto", "Precio", "EsAtipico", "IdOrigen"]]

    tabla_inc = pd.DataFrame(incidencias, columns=["Regla", "Descripcion", "Accion", "ClaveOrigen", "ValorOrigen"])
    tabla_inc.insert(0, "Fuente", "PRECIOS")
    return limpio, tabla_inc


def main():
    from config import CSV_PRECIOS, DIR_STAGING

    crudo = pd.read_csv(CSV_PRECIOS, dtype=str)
    print(f"Filas leídas del CSV: {len(crudo):,}")
    limpio, tabla_inc = transformar(crudo)
    limpio.to_csv(DIR_STAGING / "precios_limpio.csv", index=False, encoding="utf-8")
    tabla_inc.to_csv(DIR_STAGING / "incidencias_precios.csv", index=False, encoding="utf-8")

    print(f"\nFilas válidas para FactPrecioDiario: {len(limpio):,}")
    print(f"  de ellas marcadas como atípicas:   {limpio['EsAtipico'].sum():,}")
    print(f"Locales distintos:                   {limpio['CodigoLocalAnon'].nunique():,}")
    print("\nIncidencias por regla:")
    print(tabla_inc.groupby(["Regla", "Accion"]).size().to_string())
    print(f"\nArchivos generados en {DIR_STAGING}")
    return crudo, limpio, tabla_inc


if __name__ == "__main__":
    # Con %run (notebook ETL_Caso7.ipynb) estas variables quedan disponibles para mostrar el antes y el después
    crudo, limpio, incidencias = main()
