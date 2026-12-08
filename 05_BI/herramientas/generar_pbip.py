# -*- coding: utf-8 -*-
"""Genera el proyecto Power BI (PBIP) del Caso 7 conectado a DW_PreciosCombustibles.

Uso:  python generar_pbip.py
Crea Dashboard_Caso7.pbip, Dashboard_Caso7.SemanticModel y Dashboard_Caso7.Report en 05_BI.

ATENCIÓN: genera la versión base del dashboard. La versión final de 05_BI tiene ajustes de diseño hechos a mano en
Power BI (títulos, tamaños y posiciones). Ejecutar este script BORRA esos ajustes: hacer antes una copia de 05_BI.
"""
import json
import os
import shutil
import uuid

from mapa_peru import ALTO as MAPA_ALTO, ANCHO as MAPA_ANCHO, TRAZOS

NOMBRE = "Dashboard_Caso7"
DESTINO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NS = uuid.UUID("3a7d9c1e-5b2f-4e8a-9c6d-7f1e2a3b4c5d")


def tag(*k):
    return str(uuid.uuid5(NS, "|".join(k)))


SOLES = r"\S\/\ #,0.00"
ENT = "#,0"
DEC = "#,0.00"
PCT = "0.00%"

# ======================================================================= modelo
# Power Query: cada tabla lee una tabla del DW por navegación (sin SQL nativo)
TIPO_M = {"string": "text", "int64": "Int64.Type", "double": "number", "dateTime": "datetime", "boolean": "logical"}


def m_tabla(esquema, tabla, columnas, opcional=False, tipos=None):
    lista = ", ".join(f'"{c}"' for c in columnas)
    if not opcional:
        return f"""let
    Origen = Sql.Database(Servidor, BaseDatos),
    Datos = Origen{{[Schema="{esquema}", Item="{tabla}"]}}[Data],
    Columnas = Table.SelectColumns(Datos, {{{lista}}})
in
    Columnas"""
    # Tabla que crea ejecutar_pipeline.py: si todavía no existe, se usa una tabla vacía y la actualización no falla
    tipo = ", ".join(f"{c} = {TIPO_M[t]}" for c, t in zip(columnas, tipos))
    return f"""let
    Origen = Sql.Database(Servidor, BaseDatos),
    Datos = try Origen{{[Schema="{esquema}", Item="{tabla}"]}}[Data] otherwise #table(type table [{tipo}], {{}}),
    Columnas = Table.SelectColumns(Datos, {{{lista}}})
in
    Columnas"""


def col(nombre, tipo, fmt=None, oculta=False, orden=None, resumen="none", expr=None):
    return dict(n=nombre, t=tipo, f=fmt, h=oculta, s=orden, sm=resumen, e=expr)


# Nombre corto, orden y color fijo de cada producto: los mismos en todas las páginas
PRODUCTOS = [("G_PREMIUM", "Premium", 1, "#eb6834"), ("G_REGULAR", "Regular", 2, "#1baf7a"),
             ("DIESEL", "Diésel", 3, "#2a78d6"), ("GNV", "GNV", 4, "#008300"),
             ("GLP_G", "GLP granel", 5, "#e87ba4"), ("GLP_E", "GLP envasado", 6, "#eda100")]
COLOR_PRODUCTO = {corto: c for _, corto, _, c in PRODUCTOS}


def switch_producto(indice):
    pares = ", ".join(f'"{p[0]}", {json.dumps(p[indice], ensure_ascii=False)}' for p in PRODUCTOS)
    return f"SWITCH([CodigoProducto], {pares})"


TABLAS = [
    ("Tiempo", "DimTiempo", [
        col("TiempoKey", "int64", oculta=True), col("Fecha", "dateTime", "dd/mm/yyyy"),
        col("Anio", "int64", "0"), col("Mes", "int64", oculta=True), col("NombreMes", "string", orden="Mes"),
        col("AnioMes", "string"), col("SemanaISO", "int64", "0"), col("DiaSemana", "int64", oculta=True),
        col("NombreDia", "string", orden="DiaSemana"), col("EsFinDeSemana", "boolean")]),
    ("Producto", "DimProducto", [
        col("ProductoKey", "int64", oculta=True), col("CodigoProducto", "string"), col("NombreProducto", "string"),
        col("Familia", "string"), col("Presentacion", "string"), col("UnidadPrecio", "string"),
        col("UnidadCapacidad", "string"),
        col("ProductoCorto", "string", orden="OrdenProducto", expr=switch_producto(1)),
        col("OrdenProducto", "int64", "0", oculta=True, expr=switch_producto(2)),
        col("ColorProducto", "string", oculta=True, expr=switch_producto(3))]),
    ("Local", "DimLocal", [
        col("LocalKey", "int64", oculta=True), col("CodigoLocalAnon", "string"), col("PerfilOferta", "string"),
        col("NumProductos", "int64", "0"), col("DiasConReporte", "int64", "0"),
        col("PrimerReporte", "dateTime", "dd/mm/yyyy"), col("UltimoReporte", "dateTime", "dd/mm/yyyy")]),
    ("Ubicacion", "DimUbicacion", [
        col("UbicacionKey", "int64", oculta=True), col("Macrorregion", "string"), col("Departamento", "string"),
        col("Provincia", "string"), col("Distrito", "string")]),
    ("TipoEstablecimiento", "DimTipoEstablecimiento", [
        col("TipoKey", "int64", oculta=True), col("CategoriaRegistro", "string"),
        col("TipoEstablecimiento", "string"), col("GrupoTipo", "string")]),
    # IdEmpresa y RazonSocial no se importan: el dashboard no necesita identificar titulares
    ("Empresa", "DimEmpresa", [
        col("EmpresaKey", "int64", oculta=True), col("TipoContribuyente", "string"), col("RucValido", "boolean")]),
    ("PrecioDiario", "FactPrecioDiario", [
        col("TiempoKey", "int64", oculta=True), col("LocalKey", "int64", oculta=True),
        col("ProductoKey", "int64", oculta=True), col("Precio", "double", SOLES, oculta=True),
        col("EsAtipico", "boolean", oculta=True), col("IdOrigen", "int64", oculta=True)]),
    ("OfertaRegistrada", "FactOfertaRegistrada", [
        col("CodigoOsinergmin", "string", oculta=True), col("ProductoKey", "int64", oculta=True),
        col("TiempoKey", "int64", oculta=True), col("UbicacionKey", "int64", oculta=True),
        col("TipoKey", "int64", oculta=True), col("EmpresaKey", "int64", oculta=True),
        col("CapacidadRegistrada", "double", DEC, oculta=True), col("NumCompartimientos", "int64", oculta=True),
        col("VigenciaIndefinida", "boolean", oculta=True)]),
    # Esquema etl: calidad de datos y operación. De la bitácora solo se importan columnas agregables:
    # ClaveOrigen y ValorOrigen (valores originales de cada fila) no se importan.
    ("Incidencia", "Incidencia", [
        col("Fuente", "string"), col("Regla", "string"), col("Descripcion", "string"), col("Accion", "string")], "etl"),
    ("Ejecucion", "Ejecucion", [
        col("FechaInicio", "dateTime", "dd/mm/yyyy hh:nn"), col("FechaFin", "dateTime", "dd/mm/yyyy hh:nn"),
        col("Estado", "string")], "etl"),
    ("EjecucionPipeline", "EjecucionPipeline", [
        col("Corrida", "dateTime", "dd/mm/yyyy hh:nn:ss"), col("Paso", "int64", "0"),
        col("Nombre", "string", orden="Paso"), col("Ruta", "string"),
        col("Inicio", "dateTime", "hh:nn:ss"), col("Fin", "dateTime", "hh:nn:ss"),
        col("Segundos", "double", "0.0", oculta=True), col("Estado", "string")], "etl", True),
    ("VerificacionPipeline", "VerificacionPipeline", [
        col("Corrida", "dateTime", "dd/mm/yyyy hh:nn:ss"), col("Orden", "int64", "0"),
        col("Comprobacion", "string", orden="Orden"), col("Resultado", "string")], "etl", True),
]

# (desde tabla, columna, hacia tabla, columna, activa)
RELACIONES = [
    ("PrecioDiario", "TiempoKey", "Tiempo", "TiempoKey", True),
    ("PrecioDiario", "LocalKey", "Local", "LocalKey", True),
    ("PrecioDiario", "ProductoKey", "Producto", "ProductoKey", True),
    ("OfertaRegistrada", "ProductoKey", "Producto", "ProductoKey", True),
    ("OfertaRegistrada", "UbicacionKey", "Ubicacion", "UbicacionKey", True),
    ("OfertaRegistrada", "TipoKey", "TipoEstablecimiento", "TipoKey", True),
    ("OfertaRegistrada", "EmpresaKey", "Empresa", "EmpresaKey", True),
    # Inactiva: la oferta es una foto de junio de 2024 y su fecha es la de registro;
    # así un filtro de fechas de precios (2026) no vacía las visuales de oferta.
    ("OfertaRegistrada", "TiempoKey", "Tiempo", "TiempoKey", False),
]

MEDIDAS = []


def med(nombre, expr, fmt=None, carpeta=None, categoria=None):
    MEDIDAS.append((nombre, expr.strip("\n"), fmt, carpeta, categoria))


C = "Precios (I1-I5)"
med("Precios reportados", "COUNTROWS(PrecioDiario)", ENT, C)
med("Precios atípicos", "CALCULATE(COUNTROWS(PrecioDiario), PrecioDiario[EsAtipico] = TRUE())", ENT, C)
med("Locales que reportan", "DISTINCTCOUNT(PrecioDiario[LocalKey])", ENT, C)
# I1, I2 e I4 solo tienen sentido para un producto: cada uno tiene su unidad (galón, m3, balón)
med("Precio promedio", """
IF(
    HASONEVALUE(Producto[ProductoKey]),
    CALCULATE(AVERAGE(PrecioDiario[Precio]), PrecioDiario[EsAtipico] = FALSE()))""", SOLES, C)
med("Precio mínimo", "CALCULATE(MIN(PrecioDiario[Precio]), PrecioDiario[EsAtipico] = FALSE())", SOLES, C)
med("Precio máximo", "CALCULATE(MAX(PrecioDiario[Precio]), PrecioDiario[EsAtipico] = FALSE())", SOLES, C)
# La semana ISO se repite en todos los años de DimTiempo: el año se toma del último precio en contexto
med("Variación semanal", """
VAR ultimo = MAX(PrecioDiario[TiempoKey])
VAR anio = LOOKUPVALUE(Tiempo[Anio], Tiempo[TiempoKey], ultimo)
VAR semana = LOOKUPVALUE(Tiempo[SemanaISO], Tiempo[TiempoKey], ultimo)
VAR actual =
    CALCULATE([Precio promedio], REMOVEFILTERS(Tiempo), Tiempo[Anio] = anio, Tiempo[SemanaISO] = semana)
VAR anterior =
    CALCULATE([Precio promedio], REMOVEFILTERS(Tiempo), Tiempo[Anio] = anio, Tiempo[SemanaISO] = semana - 1)
RETURN
    IF(HASONEVALUE(Tiempo[SemanaISO]) && NOT ISBLANK(actual) && NOT ISBLANK(anterior),
        DIVIDE(actual - anterior, anterior))""",
    PCT, C)
med("Variación última semana", """
VAR ultimo = MAX(PrecioDiario[TiempoKey])
VAR anio = LOOKUPVALUE(Tiempo[Anio], Tiempo[TiempoKey], ultimo)
VAR semana = LOOKUPVALUE(Tiempo[SemanaISO], Tiempo[TiempoKey], ultimo)
RETURN
    CALCULATE([Variación semanal], REMOVEFILTERS(Tiempo), Tiempo[Anio] = anio, Tiempo[SemanaISO] = semana)""",
    PCT, C)
med("Coeficiente de variación", """
AVERAGEX(
    SUMMARIZE(PrecioDiario, PrecioDiario[TiempoKey], PrecioDiario[ProductoKey]),
    CALCULATE(
        DIVIDE(STDEV.S(PrecioDiario[Precio]), AVERAGE(PrecioDiario[Precio])),
        PrecioDiario[EsAtipico] = FALSE()))""", PCT, C)
med("Brecha máx-mín", """
IF(
    HASONEVALUE(Producto[ProductoKey]),
    AVERAGEX(
        SUMMARIZE(PrecioDiario, PrecioDiario[TiempoKey], PrecioDiario[ProductoKey]),
        CALCULATE([Precio máximo] - [Precio mínimo])))""", SOLES, C)
med("Tasa de atípicos", "DIVIDE([Precios atípicos], [Precios reportados])", PCT, C)

C = "Oferta (I6-I7)"
med("Establecimientos", "DISTINCTCOUNT(OfertaRegistrada[CodigoOsinergmin])", ENT, C)
med("Ofertas registradas", "COUNTROWS(OfertaRegistrada)", ENT, C)
med("Distritos con oferta", "DISTINCTCOUNT(OfertaRegistrada[UbicacionKey])", ENT, C)
med("Distritos registrados", "COUNTROWS(Ubicacion)", ENT, C)
# Con varios productos se promedia la cobertura de cada uno (si no, casi todo distrito tiene algún producto)
med("Cobertura distrital", """
AVERAGEX(
    VALUES(Producto[ProductoKey]),
    DIVIDE([Distritos con oferta], [Distritos registrados]))""", PCT, C)
med("Capacidad registrada", """
IF(HASONEVALUE(Producto[ProductoKey]), SUM(OfertaRegistrada[CapacidadRegistrada]))""", DEC, C)
med("Participación en capacidad", """
IF(
    HASONEVALUE(Producto[ProductoKey]),
    DIVIDE(
        SUM(OfertaRegistrada[CapacidadRegistrada]),
        CALCULATE(SUM(OfertaRegistrada[CapacidadRegistrada]), REMOVEFILTERS(Empresa), REMOVEFILTERS(TipoEstablecimiento))))""",
    PCT, C)
med("Unidad de capacidad", """
IF(HASONEVALUE(Producto[ProductoKey]), "en " & VALUES(Producto[UnidadCapacidad]), "elige un producto")""", None, C)

C = "Textos"
med("Periodo de precios", """
VAR desde = CALCULATE(MIN(PrecioDiario[TiempoKey]))
VAR hasta = CALCULATE(MAX(PrecioDiario[TiempoKey]))
RETURN
    "Precios del " & FORMAT(LOOKUPVALUE(Tiempo[Fecha], Tiempo[TiempoKey], desde), "dd/mm/yyyy")
        & " al " & FORMAT(LOOKUPVALUE(Tiempo[Fecha], Tiempo[TiempoKey], hasta), "dd/mm/yyyy")
        & " · " & FORMAT([Precios reportados], "#,0") & " precios de "
        & FORMAT([Locales que reportan], "#,0") & " locales anónimos" """, None, C)
med("Última carga del DW", """
VAR fin = MAX(Ejecucion[FechaFin])
RETURN
    IF(ISBLANK(fin), "Sin cargas registradas",
        "Última carga del DW: " & FORMAT(fin, "dd/mm/yyyy hh:nn"))""", None, C)

C = "Calidad y operación"
med("Incidencias registradas", "COUNTROWS(Incidencia)", ENT, C)
med("Filas excluidas", 'CALCULATE(COUNTROWS(Incidencia), Incidencia[Accion] = "EXCLUIDO")', ENT, C)
med("Filas marcadas", 'CALCULATE(COUNTROWS(Incidencia), Incidencia[Accion] = "MARCADO")', ENT, C)
# La última corrida completa del pipeline es la que incluye el paso 1 (crear el DW)
med("Última corrida completa", """
CALCULATE(MAX(EjecucionPipeline[Corrida]), ALL(EjecucionPipeline), EjecucionPipeline[Paso] = 1)""",
    "dd/mm/yyyy hh:nn", C)
med("Duración de la corrida (s)", """
VAR corrida = [Última corrida completa]
RETURN
    IF(NOT ISBLANK(corrida),
        DATEDIFF(
            CALCULATE(MIN(EjecucionPipeline[Inicio]), ALL(EjecucionPipeline), EjecucionPipeline[Corrida] = corrida),
            CALCULATE(MAX(EjecucionPipeline[Fin]), ALL(EjecucionPipeline), EjecucionPipeline[Corrida] = corrida),
            SECOND))""", ENT, C)
med("Duración del paso (s)", """
VAR corrida = [Última corrida completa]
RETURN CALCULATE(SUM(EjecucionPipeline[Segundos]), EjecucionPipeline[Corrida] = corrida)""", "0.0", C)
med("Comprobaciones", """
VAR corrida = CALCULATE(MAX(VerificacionPipeline[Corrida]), ALL(VerificacionPipeline))
RETURN CALCULATE(COUNTROWS(VerificacionPipeline), VerificacionPipeline[Corrida] = corrida)""", ENT, C)
med("Comprobaciones correctas", """
VAR corrida = CALCULATE(MAX(VerificacionPipeline[Corrida]), ALL(VerificacionPipeline))
RETURN
    CALCULATE(COUNTROWS(VerificacionPipeline), VerificacionPipeline[Corrida] = corrida,
        VerificacionPipeline[Resultado] = "OK") + 0""", ENT, C)
med("Resultado de la comprobación", """
VAR corrida = CALCULATE(MAX(VerificacionPipeline[Corrida]), ALL(VerificacionPipeline))
VAR resultado = CALCULATE(MAX(VerificacionPipeline[Resultado]), VerificacionPipeline[Corrida] = corrida)
RETURN SWITCH(resultado, "OK", "Correcto", "ERROR", "Error")""", None, C)
med("Estado del pipeline", """
VAR total = [Comprobaciones]
VAR correctas = [Comprobaciones correctas]
VAR corrida = CALCULATE(MAX(VerificacionPipeline[Corrida]), ALL(VerificacionPipeline))
RETURN
    IF(ISBLANK(total),
        "Sin corridas verificadas: ejecute EJECUTAR_PIPELINE.bat",
        IF(correctas = total, "Pipeline verificado", "Pipeline con errores")
            & " · " & correctas & " de " & total & " comprobaciones correctas · corrida del "
            & FORMAT(corrida, "dd/mm/yyyy hh:nn"))""", None, C)


# ----------------------------------------------------------------------- tarjetas (texto, contexto y color)
C = "Tarjetas"
SEMANA = """VAR ultimo = MAX(PrecioDiario[TiempoKey])
VAR anio = LOOKUPVALUE(Tiempo[Anio], Tiempo[TiempoKey], ultimo)
VAR semana = LOOKUPVALUE(Tiempo[SemanaISO], Tiempo[TiempoKey], ultimo)"""
SUBE, BAJA, NEUTRO = "#C2410C", "#1A7F4B", "#5F6670"
# Las tarjetas muestran texto: "—" en vez de "(En blanco)" cuando el indicador necesita un solo producto
med("KPI I1", 'IF(HASONEVALUE(Producto[ProductoKey]), "S/ " & FORMAT([Precio promedio], "#,0.00"), "—")', None, C)
med("KPI I2", 'VAR v = [Variación última semana] RETURN IF(ISBLANK(v), "—", FORMAT(v, "+0.00%;-0.00%;0.00%"))', None, C)
med("KPI I3", 'VAR v = [Coeficiente de variación] RETURN IF(ISBLANK(v), "—", FORMAT(v, "0.00%"))', None, C)
med("KPI I4", 'IF(HASONEVALUE(Producto[ProductoKey]), "S/ " & FORMAT([Brecha máx-mín], "#,0.00"), "—")', None, C)
med("KPI I5", 'VAR v = [Tasa de atípicos] RETURN IF(ISBLANK(v), "—", FORMAT(v, "0.00%"))', None, C)
med("KPI capacidad", """
IF(HASONEVALUE(Producto[ProductoKey]),
    FORMAT(SUM(OfertaRegistrada[CapacidadRegistrada]), "#,0") & " " & VALUES(Producto[UnidadCapacidad]), "—")""",
    None, C)
med("Precio última semana", SEMANA + """
RETURN CALCULATE([Precio promedio], REMOVEFILTERS(Tiempo), Tiempo[Anio] = anio, Tiempo[SemanaISO] = semana)""",
    SOLES, C)
for nombre, base in (("Cambio CV (pp)", "[Coeficiente de variación]"), ("Cambio atípicos (pp)", "[Tasa de atípicos]")):
    med(nombre, SEMANA + f"""
VAR actual = CALCULATE({base}, REMOVEFILTERS(Tiempo), Tiempo[Anio] = anio, Tiempo[SemanaISO] = semana)
VAR anterior = CALCULATE({base}, REMOVEFILTERS(Tiempo), Tiempo[Anio] = anio, Tiempo[SemanaISO] = semana - 1)
RETURN IF(NOT ISBLANK(actual) && NOT ISBLANK(anterior), (actual - anterior) * 100)""", "+0.00;-0.00;0.00", C)
med("Contexto I1", """
IF(HASONEVALUE(Producto[ProductoKey]),
    "Última semana: " & "S/ " & FORMAT([Precio última semana], "#,0.00"), "Elige un producto (cada uno tiene su unidad)")""",
    None, C)
med("Contexto I2", SEMANA + """
VAR v = [Variación última semana]
RETURN
    IF(ISBLANK(v), "Elige un producto",
        IF(v > 0, "Subió", IF(v < 0, "Bajó", "Sin cambio")) & " en la semana " & semana & " frente a la " & (semana - 1))""",
    None, C)
for i, base in ((3, "Cambio CV (pp)"), (5, "Cambio atípicos (pp)")):
    med(f"Contexto I{i}", f"""
VAR d = [{base}]
RETURN
    IF(ISBLANK(d), "Promedio del periodo",
        FORMAT(d, "+0.00;-0.00;0.00") & " pp frente a la semana previa")""",
        None, C)
med("Contexto I4", """
IF(HASONEVALUE(Producto[ProductoKey]), "Promedio de la brecha diaria (sin atípicos)",
    "Elige un producto (cada uno tiene su unidad)")""", None, C)
med("Color I2", f'VAR v = [Variación última semana] RETURN IF(v > 0, "{SUBE}", IF(v < 0, "{BAJA}", "{NEUTRO}"))', None, C)
med("Color I3", f'VAR d = [Cambio CV (pp)] RETURN IF(d > 0, "{SUBE}", IF(d < 0, "{BAJA}", "{NEUTRO}"))', None, C)
med("Color I5", f'VAR d = [Cambio atípicos (pp)] RETURN IF(d > 0, "{SUBE}", IF(d < 0, "{BAJA}", "{NEUTRO}"))', None, C)
med("Contexto I6", """
VAR t = FILTER(ADDCOLUMNS(VALUES(Ubicacion[Departamento]), "Cob", [Cobertura distrital]), NOT ISBLANK([Cob]))
VAR alto = MAXX(t, [Cob])
VAR bajo = MINX(t, [Cob])
VAR dep_alto = CONCATENATEX(TOPN(1, FILTER(t, [Cob] = alto), Ubicacion[Departamento], ASC), Ubicacion[Departamento])
VAR dep_bajo = CONCATENATEX(TOPN(1, FILTER(t, [Cob] = bajo), Ubicacion[Departamento], ASC), Ubicacion[Departamento])
RETURN
    IF(COUNTROWS(t) > 1,
        "Mayor: " & UPPER(LEFT(dep_alto, 1)) & LOWER(MID(dep_alto, 2, 60)) & " " & FORMAT(alto, "0%")
            & " · menor: " & UPPER(LEFT(dep_bajo, 1)) & LOWER(MID(dep_bajo, 2, 60)) & " " & FORMAT(bajo, "0%"),
        "Distritos con oferta / distritos registrados")""", None, C)
med("Contexto capacidad", """
IF(HASONEVALUE(Producto[ProductoKey]), "Capacidad total registrada", "Elige un producto (cada uno tiene su unidad)")""",
    None, C)
med("Contexto distritos", '"de " & FORMAT([Distritos registrados], "#,0") & " distritos registrados"', None, C)

# ----------------------------------------------------------------------- análisis visual
C = "Análisis visual"
# Índice: el primer día con precios del periodo elegido = 100. Permite comparar productos de precios muy distintos.
med("Índice de precio", """
VAR primero = CALCULATE(MIN(PrecioDiario[TiempoKey]), ALLSELECTED(Tiempo))
VAR base =
    CALCULATE(AVERAGE(PrecioDiario[Precio]), PrecioDiario[EsAtipico] = FALSE(), REMOVEFILTERS(Tiempo),
        PrecioDiario[TiempoKey] = primero)
VAR actual = CALCULATE(AVERAGE(PrecioDiario[Precio]), PrecioDiario[EsAtipico] = FALSE())
RETURN IF(HASONEVALUE(Producto[ProductoKey]), DIVIDE(actual, base) * 100)""", "0.0", C)
# I3 para los 6 productos aunque el segmentador elija uno; el elegido se resalta con su color
med("CV por producto", """
VAR p = SELECTEDVALUE(ProductoEje[Producto])
RETURN CALCULATE([Coeficiente de variación], REMOVEFILTERS(Producto), Producto[ProductoCorto] = p)""", PCT, C)
colores_dax = ", ".join(f'"{corto}", "{c}"' for _, corto, _, c in PRODUCTOS)
med("Color CV por producto", f"""
VAR p = SELECTEDVALUE(ProductoEje[Producto])
VAR propio = SWITCH(p, {colores_dax}, "#5F6670")
RETURN IF(NOT ISFILTERED(Producto[ProductoCorto]) || p IN VALUES(Producto[ProductoCorto]), propio, "#D5D9DE")""",
    None, C)
med("Producto en contexto", 'SELECTEDVALUE(Producto[ProductoCorto], "Varios productos")', None, C)
med("Departamento elegido", """
"Departamento: " & SELECTEDVALUE(Ubicacion[Departamento], "elija uno en la página Oferta (clic derecho y Obtener detalles)")""",
    None, C)


# ----------------------------------------------------------------------- imágenes SVG (barras y mapa)
# Tablas de calor: el fondo de la celda se oscurece con el valor (formato condicional por valor de campo).
# Cobertura con la misma escala azul del mapa; CV y atípicos con una escala ámbar relativa al mayor producto.
AZULES = ["#eef4fb", "#d6e6f7", "#b4d0f0", "#8db6e6", "#6a9fdc"]
AMBARES = ["#fff4ea", "#fde0c5", "#fbc495", "#f7a463", "#f08437"]
med("Fondo cobertura", f"""
VAR c = [Cobertura distrital]
RETURN
    IF(NOT ISBLANK(c),
        SWITCH(TRUE(), c < 0.2, "{AZULES[0]}", c < 0.4, "{AZULES[1]}", c < 0.6, "{AZULES[2]}", c < 0.8, "{AZULES[3]}",
            "{AZULES[4]}"))""", None, "Formato condicional")
for nombre, base in (("Fondo CV", "[Coeficiente de variación]"), ("Fondo atípicos", "[Tasa de atípicos]")):
    med(nombre, f"""
VAR v = {base}
VAR mx = CALCULATE(MAXX(VALUES(Producto[ProductoCorto]), {base}), REMOVEFILTERS(Producto))
VAR r = DIVIDE(v, mx)
RETURN
    IF(NOT ISBLANK(v),
        SWITCH(TRUE(), r < 0.4, "{AMBARES[0]}", r < 0.55, "{AMBARES[1]}", r < 0.7, "{AMBARES[2]}", r < 0.85, "{AMBARES[3]}",
            "{AMBARES[4]}"))""", None, "Formato condicional")

def tendencia_svg(nombre, base):
    """Minitendencia semanal (sparkline) como imagen SVG: una línea con el último punto marcado."""
    med(nombre, f"""
VAR t =
    FILTER(ADDCOLUMNS(CALCULATETABLE(VALUES(Tiempo[SemanaISO]), ALLSELECTED(Tiempo)), "Val", CALCULATE({base})),
        NOT ISBLANK([Val]))
VAR s0 = MINX(t, Tiempo[SemanaISO])
VAR s1 = MAXX(t, Tiempo[SemanaISO])
VAR v0 = MINX(t, [Val])
VAR v1 = MAXX(t, [Val])
VAR rango = IF(v1 > v0, v1 - v0, 1)
VAR puntos =
    CONCATENATEX(t,
        FORMAT(4 + 110 * DIVIDE(Tiempo[SemanaISO] - s0, s1 - s0), "0.0") & ","
            & FORMAT(34 - 28 * ([Val] - v0) / rango, "0.0"), " ", Tiempo[SemanaISO], ASC)
VAR ultimo = MAXX(FILTER(t, Tiempo[SemanaISO] = s1), [Val])
RETURN
    IF(COUNTROWS(t) >= 2,
        "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 40'>"
            & "<polyline points='" & puntos & "' fill='none' stroke='%231D5C73' stroke-width='2'/>"
            & "<circle cx='114' cy='" & FORMAT(34 - 28 * (ultimo - v0) / rango, "0.0") & "' r='3' fill='%23F2A900'/>"
            & "</svg>")""", None, "Imágenes", "ImageUrl")


tendencia_svg("Tendencia I1", "[Precio promedio]")
tendencia_svg("Tendencia I2", "[Variación semanal]")
tendencia_svg("Tendencia I3", "[Coeficiente de variación]")
tendencia_svg("Tendencia I4", "[Brecha máx-mín]")
tendencia_svg("Tendencia I5", "[Tasa de atípicos]")


# Mapa del Perú: cada departamento se pinta según su cobertura distrital (I6). Es una imagen SVG generada por DAX,
# así que funciona sin internet y sin activar los mapas de Power BI. Los trazos están en mapa_peru.py.
ESCALA = [("menos de 20 %", "%23dbe9f8"), ("20-40 %", "%23a9c9ee"), ("40-60 %", "%236fa4e0"),
          ("60-80 %", "%233a78c9"), ("80 % o más", "%231d4f91")]
filas_mapa = ", ".join(f'{{"{d}", "{t}"}}' for d, t in TRAZOS.items())
leyenda = "".join(f"<rect x='{8 + (i % 3) * 118}' y='{MAPA_ALTO + 6 + (i // 3) * 18}' width='12' height='12' fill='{c}'/>"
                  f"<text x='{24 + (i % 3) * 118}' y='{MAPA_ALTO + 16 + (i // 3) * 18}'>{t.replace('%', '%25')}</text>"
                  for i, (t, c) in enumerate(ESCALA))
med("Mapa de cobertura", f"""
VAR deps = DATATABLE("Dep", STRING, "Trazo", STRING, {{{filas_mapa}}})
VAR formas =
    CONCATENATEX(deps,
        VAR d = [Dep]
        VAR c = CALCULATE([Cobertura distrital], Ubicacion[Departamento] = d)
        VAR relleno =
            SWITCH(TRUE(), ISBLANK(c), "%23e4e7eb", c < 0.2, "{ESCALA[0][1]}", c < 0.4, "{ESCALA[1][1]}",
                c < 0.6, "{ESCALA[2][1]}", c < 0.8, "{ESCALA[3][1]}", "{ESCALA[4][1]}")
        RETURN "<path d='" & [Trazo] & "' fill='" & relleno & "' stroke='%23ffffff' stroke-width='0.8'/>", "")
RETURN
    "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {MAPA_ANCHO} {MAPA_ALTO + 44}'>"
        & formas & "<g font-family='Segoe UI' font-size='10' fill='%235f6670'>{leyenda}</g></svg>\"""",
    None, "Imágenes", "ImageUrl")


def q(nombre):
    return nombre if nombre.replace("_", "").isalnum() and nombre.isascii() else "'" + nombre + "'"


def sangria(texto, tabs):
    return "\n".join(("\t" * tabs + l) if l.strip() else "" for l in texto.split("\n"))


def tabla_tmdl(nombre, origen, cols, esquema="dw", opcional=False):
    o = [f"table {q(nombre)}", f"\tlineageTag: {tag('t', nombre)}", ""]
    for c in cols:
        if c["e"]:                                     # columna calculada (DAX)
            o += [f"\tcolumn {q(c['n'])} = {c['e']}", f"\t\tdataType: {c['t']}"]
            if c["f"]:
                o.append(f"\t\tformatString: {c['f']}")
            if c["h"]:
                o.append("\t\tisHidden")
            o += [f"\t\tlineageTag: {tag('c', nombre, c['n'])}", f"\t\tsummarizeBy: {c['sm']}"]
            if c["s"]:
                o.append(f"\t\tsortByColumn: {q(c['s'])}")
            o += ["", "\t\tannotation SummarizationSetBy = User", ""]
            continue
        o += [f"\tcolumn {q(c['n'])}", f"\t\tdataType: {c['t']}"]
        if c["f"]:
            o.append(f"\t\tformatString: {c['f']}")
        if c["h"]:
            o.append("\t\tisHidden")
        o += [f"\t\tlineageTag: {tag('c', nombre, c['n'])}", f"\t\tsummarizeBy: {c['sm']}",
              f"\t\tsourceColumn: {c['n']}"]
        if c["s"]:
            o.append(f"\t\tsortByColumn: {q(c['s'])}")
        o += ["", "\t\tannotation SummarizationSetBy = User", ""]
    fuente = [c for c in cols if not c["e"]]
    o += [f"\tpartition {q(nombre)} = m", "\t\tmode: import", "\t\tsource =",
          sangria(m_tabla(esquema, origen, [c["n"] for c in fuente], opcional, [c["t"] for c in fuente]), 4), "",
          "\tannotation PBI_ResultType = Table", ""]
    return "\n".join(o)


def medidas_tmdl():
    o = ["table Medidas", f"\tlineageTag: {tag('t', 'Medidas')}", ""]
    for nombre, expr, fmt, carpeta, categoria in MEDIDAS:
        if "\n" in expr:
            o += [f"\tmeasure {q(nombre)} =", sangria(expr, 3)]
        else:
            o.append(f"\tmeasure {q(nombre)} = {expr}")
        if fmt:
            o.append(f"\t\tformatString: {fmt}")
        if carpeta:
            o.append(f"\t\tdisplayFolder: {carpeta}")
        if categoria:
            o.append(f"\t\tdataCategory: {categoria}")
        o += [f"\t\tlineageTag: {tag('m', nombre)}", ""]
    o += ["\tcolumn Columna", "\t\tdataType: string", "\t\tisHidden",
          f"\t\tlineageTag: {tag('c', 'Medidas', 'Columna')}", "\t\tsummarizeBy: none",
          "\t\tsourceColumn: Columna", "", "\t\tannotation SummarizationSetBy = Automatic", "",
          "\tpartition Medidas = m", "\t\tmode: import", "\t\tsource =",
          sangria('let\n    T = #table(type table [Columna = text], {})\nin\n    T', 4), "",
          "\tannotation PBI_ResultType = Table", ""]
    return "\n".join(o)


def producto_eje_tmdl():
    """Tabla auxiliar desconectada con los 6 productos: el gráfico de dispersión I3 los muestra siempre y
    resalta el elegido en el segmentador (en lugar de quedarse con una sola barra)."""
    filas = ", ".join(f'{{{json.dumps(corto, ensure_ascii=False)}, {orden}}}' for _, corto, orden, _ in PRODUCTOS)
    o = ["table ProductoEje", f"\tlineageTag: {tag('t', 'ProductoEje')}", "",
         "\tcolumn Producto", "\t\tdataType: string", f"\t\tlineageTag: {tag('c', 'ProductoEje', 'Producto')}",
         "\t\tsummarizeBy: none", "\t\tisNameInferred", "\t\tsourceColumn: [Producto]", "\t\tsortByColumn: Orden", "",
         "\t\tannotation SummarizationSetBy = Automatic", "",
         "\tcolumn Orden", "\t\tdataType: int64", "\t\tisHidden", "\t\tformatString: 0",
         f"\t\tlineageTag: {tag('c', 'ProductoEje', 'Orden')}", "\t\tsummarizeBy: none", "\t\tisNameInferred",
         "\t\tsourceColumn: [Orden]", "", "\t\tannotation SummarizationSetBy = Automatic", "",
         "\tpartition ProductoEje = calculated", "\t\tmode: import",
         f'\t\tsource = DATATABLE("Producto", STRING, "Orden", INTEGER, {{{filas}}})', ""]
    return "\n".join(o)


def modelo_tmdl():
    nombres = [t[0] for t in TABLAS] + ["ProductoEje", "Medidas"]
    o = ["model Model", "\tculture: es-PE", "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
         "\tdiscourageImplicitMeasures", "\tsourceQueryCulture: es-PE", "\tdataAccessOptions",
         "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
         "annotation __PBI_TimeIntelligenceEnabled = 0", "",
         "annotation PBI_QueryOrder = " + json.dumps(["Servidor", "BaseDatos"] + nombres, ensure_ascii=False), ""]
    o += [f"ref table {q(n)}" for n in nombres]
    o.append("")
    return "\n".join(o)


def expresiones_tmdl():
    o = []
    for nombre, valor in (("Servidor", "localhost"), ("BaseDatos", "DW_PreciosCombustibles")):
        o += [f'expression {nombre} = "{valor}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
              f"\tlineageTag: {tag('e', nombre)}", "", "\tannotation PBI_ResultType = Text", ""]
    return "\n".join(o)


def relaciones_tmdl():
    o = []
    for desde, cdesde, hacia, chacia, activa in RELACIONES:
        o += [f"relationship {tag('r', desde, cdesde, hacia)}"]
        if not activa:
            o.append("\tisActive: false")
        o += [f"\tfromColumn: {q(desde)}.{q(cdesde)}", f"\ttoColumn: {q(hacia)}.{q(chacia)}", ""]
    return "\n".join(o)


# ======================================================================= informe (PBIR)
# Diseño: páginas de 1280 x 720 (16:9) que se ven completas sin desplazar. Banda superior común con título,
# navegador de páginas y fecha de la última carga. Colores fijos por producto en todas las visuales.
SCH = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
TINTA, GRIS, FONDO, BORDE = "#1f2328", "#5f6670", "#F4F5F7", "#dfe2e6"
BANDA, ACENTO = "#1D5C73", "#F2A900"            # mismos colores que la presentación
COLORES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
ANCHO_PAG, ALTO_PAG = 1280, 720


def lit(v):
    if isinstance(v, bool):
        return {"expr": {"Literal": {"Value": "true" if v else "false"}}}
    if isinstance(v, (int, float)):
        return {"expr": {"Literal": {"Value": f"{v}D"}}}
    return {"expr": {"Literal": {"Value": "'" + v + "'"}}}


def color(hexa):
    return {"solid": {"color": lit(hexa)}}


def color_medida(medida):
    """Color tomado de una medida que devuelve un código #RRGGBB (formato condicional por valor de campo)."""
    return {"solid": {"color": {"expr": M(medida)}}}


POR_PUNTO = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}   # se evalúa para cada barra


def M(nombre):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "Medidas"}}, "Property": nombre}}


def Cn(tabla, columna):
    return {"Column": {"Expression": {"SourceRef": {"Entity": tabla}}, "Property": columna}}


def proy(campo, nombre=None):
    k = next(iter(campo))
    ref = campo[k]["Expression"]["SourceRef"]["Entity"] + "." + campo[k]["Property"]
    p = {"field": campo, "queryRef": ref, "nativeQueryRef": campo[k]["Property"]}
    if nombre:
        p["displayName"] = nombre
    return p


def ejes(leyenda=True):
    return {"categoryAxis": [{"properties": {"showAxisTitle": lit(False)}}],
            "valueAxis": [{"properties": {"showAxisTitle": lit(False)}}],
            "legend": [{"properties": {"show": lit(leyenda), "position": lit("Bottom")}}]}


# Etiquetas de datos con el número completo (sin "mil")
ETIQUETAS = [{"properties": {"show": lit(True), "labelDisplayUnits": lit(1), "labelPrecision": lit(0)}}]


def colores_por_valor(campo, colores):
    """Color fijo para cada valor de la serie o categoría."""
    return [{"properties": {"fill": color(hexa)},
             "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": campo,
                                                               "Right": {"Literal": {"Value": f"'{valor}'"}}}}}]}}
            for valor, hexa in colores.items()]


PRODUCTO = Cn("Producto", "ProductoCorto")


def colores_producto():
    return colores_por_valor(PRODUCTO, COLOR_PRODUCTO)


def calor(columnas):
    """Fondo de celda según una medida de color, por columna: {"Medidas.Valor": "Medida de color"}."""
    return [{"properties": {"backColor": color_medida(fondo)},
             "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": ref}}
            for ref, fondo in columnas.items()]


def anchos(columnas):
    """Ancho fijo de columnas (en píxeles), por referencia de campo: así las imágenes no se recortan."""
    return [{"properties": {"value": lit(ancho)}, "selector": {"metadata": ref}} for ref, ancho in columnas.items()]


def tabla_obj(alto_imagen=None, totales=True):
    o = {"columnHeaders": [{"properties": {"wordWrap": lit(True), "fontColor": color(GRIS), "bold": lit(True)}}],
         "values": [{"properties": {"wordWrap": lit(True), "fontColorPrimary": color(TINTA)}}],
         "grid": [{"properties": {"gridHorizontal": lit(True), "gridHorizontalColor": color("#eceef1")}}]}
    if alto_imagen:
        o["grid"][0]["properties"]["imageHeight"] = lit(alto_imagen)
    if not totales:
        o["total"] = [{"properties": {"totals": lit(False)}}]
    return o


SIN_CABECERA = [{"properties": {"show": lit(False)}}]       # oculta los iconos flotantes en visuales pequeñas


class Pagina:
    def __init__(self, nombre, titulo, alto=ALTO_PAG, ancho=ANCHO_PAG, tipo=None, oculta=False, enlace=None,
                 filtros=None):
        self.nombre, self.titulo, self.alto, self.ancho, self.visuales = nombre, titulo, alto, ancho, []
        self.tipo, self.oculta, self.enlace, self.filtros = tipo, oculta, enlace, filtros

    def add(self, nombre, x, y, w, h, tipo, roles=None, titulo=None, objetos=None, orden=None, borde=True,
            fondo=None, ficha=False, extra_vco=None):
        v = {"visualType": tipo}
        if roles:
            v["query"] = {"queryState": {
                rol: {"projections": [proy(*c) if isinstance(c, tuple) else proy(c) for c in campos]}
                for rol, campos in roles.items()}}
            if orden:
                v["query"]["sortDefinition"] = {"sort": [{"field": orden[0], "direction": orden[1]}],
                                                "isDefaultSort": False}
        if objetos:
            v["objects"] = objetos
        vco = {"title": [{"properties": {"show": lit(True), "text": lit(titulo), "fontSize": lit(11),
                                         "bold": lit(True), "fontColor": color(TINTA)}}]} if titulo else \
              {"title": [{"properties": {"show": lit(False)}}]}
        if fondo:
            vco["background"] = [{"properties": {"show": lit(True), "color": color(fondo), "transparency": lit(0)}}]
        elif borde:
            vco["border"] = [{"properties": {"show": lit(True), "color": color(BORDE), "radius": lit(8)}}]
            vco["background"] = [{"properties": {"show": lit(True), "color": color("#FFFFFF"), "transparency": lit(0)}}]
        else:
            vco["background"] = [{"properties": {"show": lit(False)}}]
        if ficha:                                       # información sobre herramientas: página «ficha»
            vco["visualTooltip"] = [{"properties": {"show": lit(True), "type": lit("Canvas"),
                                                    "section": lit("ficha")}}]
        if extra_vco:
            vco.update(extra_vco)
        v["visualContainerObjects"] = vco
        v["drillFilterOtherVisuals"] = True
        self.visuales.append({
            "$schema": SCH + "visualContainer/1.0.0/schema.json", "name": nombre,
            "position": {"x": x, "y": y, "z": len(self.visuales) * 1000, "width": w, "height": h,
                         "tabOrder": len(self.visuales) * 1000},
            "visual": v})

    # ---------------------------------------------------------------- piezas
    def texto(self, nombre, x, y, w, h, texto, tam=11, negrita=False, col=GRIS, fondo=None, borde=False):
        obj = {"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": texto, "textStyle": {
            "fontWeight": "bold" if negrita else "normal", "fontSize": f"{tam}pt", "color": col}}]}]}}]}
        self.add(nombre, x, y, w, h, "textbox", objetos=obj, borde=borde, fondo=fondo,
                 extra_vco={"visualHeader": SIN_CABECERA})

    def nota(self, nombre, x, y, w, h, medida, tam=10, medida_color=None, negrita=False, alinear=None):
        etiqueta = {"fontSize": lit(tam), "color": color_medida(medida_color) if medida_color else color(GRIS),
                    "bold": lit(negrita)}
        obj = {"labels": [{"properties": etiqueta}], "categoryLabels": [{"properties": {"show": lit(False)}}],
               "wordWrap": [{"properties": {"show": lit(True)}}]}
        self.add(nombre, x, y, w, h, "card", {"Values": [M(medida)]}, objetos=obj, borde=False,
                 extra_vco={"visualHeader": SIN_CABECERA, "visualTooltip": [{"properties": {"show": lit(False)}}]})

    def encabezado(self, prefijo, titulo, navegador=True, subtitulo=None, subtitulo_medida=None):
        """Banda superior: título, navegador de páginas y fecha de la última carga del DW."""
        self.texto(f"{prefijo}_banda", 0, 0, ANCHO_PAG, 54, titulo, 18, True, "#FFFFFF", fondo=BANDA)
        if navegador:
            obj = {"fill": [{"properties": {"show": lit(True), "fillColor": color("#2b7591"), "transparency": lit(0)},
                             "selector": {"id": "default"}},
                            {"properties": {"show": lit(True), "fillColor": color(ACENTO), "transparency": lit(0)},
                             "selector": {"id": "selected"}},
                            {"properties": {"show": lit(True), "fillColor": color("#3d8fab"), "transparency": lit(0)},
                             "selector": {"id": "hover"}}],
                   "text": [{"properties": {"fontColor": color("#FFFFFF"), "fontSize": lit(10), "bold": lit(True)},
                             "selector": {"id": "default"}},
                            {"properties": {"fontColor": color(TINTA), "fontSize": lit(10), "bold": lit(True)},
                             "selector": {"id": "selected"}}],
                   "outline": [{"properties": {"show": lit(False)}, "selector": {"id": "default"}}],
                   "shape": [{"properties": {"tileShape": lit("roundedRectangle")}}],
                   "pages": [{"properties": {"showHiddenPages": lit(False), "showTooltipPages": lit(False)}}]}
            self.add(f"{prefijo}_nav", 590, 9, 680, 36, "pageNavigator", objetos=obj, borde=False,
                     extra_vco={"visualHeader": SIN_CABECERA})
        if subtitulo_medida:
            self.nota(f"{prefijo}_sub", 12, 58, 840, 26, subtitulo_medida, 10)
        elif subtitulo:
            self.texto(f"{prefijo}_sub", 12, 56, 840, 28, subtitulo, 9)
        self.nota(f"{prefijo}_carga", 900, 58, 368, 26, "Última carga del DW", 9)

    def marco(self, nombre, x, y, w, h):
        self.texto(nombre, x, y, w, h, " ", 8, borde=True)

    def kpi(self, prefijo, x, y, w, h, medida, etiqueta, contexto=None, color_contexto=None, chispa=None):
        """Tarjeta KPI: valor, etiqueta, línea de contexto (con color según suba o baje) y minitendencia."""
        self.marco(f"{prefijo}_marco", x, y, w, h)
        ancho_valor = int(w * 0.52) if chispa else w - 12
        obj = {"labels": [{"properties": {"fontSize": lit(18), "color": color(TINTA), "labelDisplayUnits": lit(1)}}],
               "categoryLabels": [{"properties": {"show": lit(True), "fontSize": lit(8), "color": color(GRIS)}}],
               "wordWrap": [{"properties": {"show": lit(True)}}]}
        self.add(f"{prefijo}_valor", x + 6, y + 4, ancho_valor, h - (30 if contexto else 8), "card",
                 {"Values": [(M(medida), etiqueta)]}, objetos=obj, borde=False, extra_vco={"visualHeader": SIN_CABECERA})
        if chispa:                                      # minitendencia: imagen SVG de una medida
            obj = tabla_obj(40, totales=False)
            obj["columnHeaders"] = [{"properties": {"fontColor": color("#FFFFFF"), "fontSize": lit(1)}}]
            obj["grid"][0]["properties"].update({"gridHorizontal": lit(False), "outlineColor": color("#FFFFFF")})
            obj["columnWidth"] = anchos({f"Medidas.{chispa}": w - ancho_valor - 20})
            self.add(f"{prefijo}_tend", x + ancho_valor + 4, y + 6, w - ancho_valor - 8, h - 32, "tableEx",
                     {"Values": [(M(chispa), " ")]}, objetos=obj, borde=False,
                     extra_vco={"visualHeader": SIN_CABECERA, "visualTooltip": [{"properties": {"show": lit(False)}}]})
        if contexto:
            self.nota(f"{prefijo}_ctx", x + 8, y + h - 26, w - 16, 22, contexto, 8, medida_color=color_contexto)

    def segmentador(self, nombre, x, w, campo, texto, y=88, seleccion=None):
        obj = {"data": [{"properties": {"mode": lit("Dropdown")}}],
               "header": [{"properties": {"show": lit(True), "text": lit(texto), "fontColor": color(GRIS),
                                          "textSize": lit(9)}}],
               "items": [{"properties": {"textSize": lit(10)}}]}
        if seleccion:                       # valor elegido al abrir el informe (el que dejó guardado el equipo)
            col = campo["Column"]
            obj["general"] = [{"properties": {"filter": {"filter": {
                "Version": 2, "From": [{"Name": "s", "Entity": col["Expression"]["SourceRef"]["Entity"], "Type": 0}],
                "Where": [{"Condition": {"In": {
                    "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "s"}}, "Property": col["Property"]}}],
                    "Values": [[{"Literal": {"Value": f"'{seleccion}'"}}]]}}}]}}}}]
        self.add(nombre, x, y, w, 56, "slicer", {"Values": [campo]}, objetos=obj, orden=(campo, "Ascending"),
                 extra_vco={"visualHeader": SIN_CABECERA})

    def boton(self, nombre, x, y, w, h, texto, accion, icono=None):
        """Botón con acción integrada de Power BI: «ClearAllSlicers» (restablecer filtros) o «Back» (volver)."""
        obj = {"text": [{"properties": {"show": lit(True), "text": lit(texto), "fontColor": color(BANDA),
                                        "fontSize": lit(10), "bold": lit(True)}, "selector": {"id": "default"}}],
               "fill": [{"properties": {"show": lit(True), "fillColor": color("#FFFFFF"), "transparency": lit(0)},
                         "selector": {"id": "default"}},
                        {"properties": {"show": lit(True), "fillColor": color("#E8F1F4"), "transparency": lit(0)},
                         "selector": {"id": "hover"}}],
               "outline": [{"properties": {"show": lit(True), "lineColor": color(BANDA), "weight": lit(1)},
                            "selector": {"id": "default"}}],
               "shape": [{"properties": {"tileShape": lit("roundedRectangle")}}],
               "icon": [{"properties": {"show": lit(icono is not None), "shapeType": lit(icono or "blank"),
                                        "lineColor": color(BANDA), "weight": lit(2)},
                         "selector": {"id": "default"}}]}
        self.add(nombre, x, y, w, h, "actionButton", objetos=obj, borde=False,
                 extra_vco={"visualLink": [{"properties": {"show": lit(True), "type": lit(accion)}}],
                            "visualHeader": SIN_CABECERA})

    def imagen(self, nombre, x, y, w, h, medida, alto_imagen, titulo):
        """Imagen SVG generada por una medida (mapa): tabla de una celda con la cabecera discreta."""
        obj = tabla_obj(alto_imagen, totales=False)
        obj["columnHeaders"] = [{"properties": {"fontColor": color("#FFFFFF"), "fontSize": lit(1)}}]
        obj["grid"][0]["properties"].update({"gridHorizontal": lit(False), "outlineColor": color("#FFFFFF")})
        obj["columnWidth"] = anchos({f"Medidas.{medida}": w - 24})
        self.add(nombre, x, y, w, h, "tableEx", {"Values": [(M(medida), " ")]}, titulo, objetos=obj)

    def json(self):
        o = {"$schema": SCH + "page/1.0.0/schema.json", "name": self.nombre, "displayName": self.titulo,
             "displayOption": "FitToPage", "height": self.alto, "width": self.ancho,
             "objects": {"background": [{"properties": {"color": color(FONDO), "transparency": lit(0)}}],
                         "outspace": [{"properties": {"color": color(FONDO)}}]}}
        if self.tipo:
            o["type"] = self.tipo
        if self.oculta:
            o["visibility"] = "HiddenInViewMode"
        if self.enlace:
            o["pageBinding"] = self.enlace
        if self.filtros:
            o["filterConfig"] = {"filters": self.filtros}
        return o


AVISO = ("Un precio elevado o distinto al promedio no demuestra una práctica irregular: "
         "estas visuales señalan dónde revisar, no conclusiones.")
W2, W3 = 622, 410                                   # ancho de visual en filas de 2 y de 3 columnas
X2, X3 = (12, 646), (12, 434, 856)


def paginas():
    out = []
    semana = Cn("Tiempo", "SemanaISO")

    # ------------------------------------------------------------ 1. Precios (P1-P3)
    p = Pagina("precios", "Precios (P1-P3)")
    p.encabezado("pr", "Precios de combustibles en el Perú", subtitulo_medida="Periodo de precios")
    p.segmentador("pr_seg_prod", 12, 240, PRODUCTO, "Producto", seleccion="Premium")
    p.segmentador("pr_seg_mes", 262, 170, Cn("Tiempo", "NombreMes"), "Mes")
    p.segmentador("pr_seg_perfil", 442, 210, Cn("Local", "PerfilOferta"), "Perfil del local")
    p.texto("pr_aviso", 664, 88, 434, 56, "I1, I2 e I4 se calculan por producto (cada uno tiene su unidad). "
            "Un precio alto no demuestra una irregularidad: señala dónde revisar.", 8)
    p.boton("pr_reset", 1108, 98, 160, 36, "Restablecer filtros", "ClearAllSlicers")
    kpis = [("KPI I1", "I1 · Precio promedio", "Contexto I1", None, "Tendencia I1"),
            ("KPI I2", "I2 ★ · Var. semanal", "Contexto I2", "Color I2", "Tendencia I2"),
            ("KPI I3", "I3 ★ · CV entre locales", "Contexto I3", "Color I3", "Tendencia I3"),
            ("KPI I4", "I4 · Brecha diaria", "Contexto I4", None, "Tendencia I4"),
            ("KPI I5", "I5 ★ · Tasa de atípicos", "Contexto I5", "Color I5", "Tendencia I5")]
    for i, (m, e, ctx, col_ctx, chispa) in enumerate(kpis):
        p.kpi(f"pr_k{i}", 12 + i * 252, 150, 244, 96, m, e, ctx, col_ctx, chispa)
    p.add("pr_indice", X2[0], 254, W2, 222, "lineChart",
          {"Category": [Cn("Tiempo", "Fecha")], "Series": [(PRODUCTO, "Producto")], "Y": [(M("Índice de precio"), "Índice")]},
          "P1 · Las gasolinas suben desde febrero (índice: primer día = 100)",
          objetos={**ejes(), "dataPoint": colores_producto()}, ficha=True)
    p.add("pr_var", X2[1], 254, W2, 222, "clusteredColumnChart",
          {"Category": [(semana, "Semana ISO")], "Series": [(PRODUCTO, "Producto")], "Y": [M("Variación semanal")]},
          "P1 · I2: la variación semanal se dispara en las semanas 7 a 9",
          objetos={**ejes(), "dataPoint": colores_producto()}, orden=(semana, "Ascending"), ficha=True)
    p.add("pr_cv", X3[0], 486, W3, 226, "clusteredBarChart",
          {"Category": [(Cn("ProductoEje", "Producto"), "Producto")], "Y": [(M("CV por producto"), "CV")]},
          "P2 · I3: el GLP a granel es el menos homogéneo",
          objetos={**ejes(False), "dataPoint": [{"properties": {"fill": color_medida("Color CV por producto")}, "selector": POR_PUNTO}],
                   "labels": [{"properties": {"show": lit(True), "labelPrecision": lit(1)}}]},
          orden=(M("CV por producto"), "Descending"))
    p.add("pr_atip", X3[1], 486, W3, 226, "lineChart",
          {"Category": [(semana, "Semana ISO")], "Series": [(PRODUCTO, "Producto")], "Y": [M("Tasa de atípicos")]},
          "P3 · I5: los atípicos se concentran en GNV y GLP a granel",
          objetos={**ejes(), "dataPoint": colores_producto(),
                   "categoryAxis": [{"properties": {"showAxisTitle": lit(False), "axisType": lit("Categorical")}}]},
          orden=(semana, "Ascending"), ficha=True)
    p.add("pr_tabla", X3[2], 486, 412, 226, "tableEx",
          {"Values": [(PRODUCTO, "Producto"), (M("Precios reportados"), "Precios"), (M("KPI I1"), "I1"),
                      (M("Coeficiente de variación"), "I3 · CV"), (M("Tasa de atípicos"), "I5 · Atípicos")]},
          "Resumen por producto",
          objetos={**tabla_obj(totales=False),
                   "values": [{"properties": {"wordWrap": lit(True), "fontColorPrimary": color(TINTA)}}]
                             + calor({"Medidas.Coeficiente de variación": "Fondo CV",
                                      "Medidas.Tasa de atípicos": "Fondo atípicos"})},
          orden=(PRODUCTO, "Ascending"), ficha=True)
    out.append(p)

    # ------------------------------------------------------------ 2. Oferta (P4-P5)
    p = Pagina("oferta", "Oferta registrada (P4-P5)")
    p.encabezado("of", "Oferta registrada de combustibles",
                 subtitulo="Registro de Hidrocarburos de OSINERGMIN (junio 2024) · 8 categorías de venta al público · "
                           "cobertura sobre 1,202 distritos")
    p.segmentador("of_seg_prod", 12, 240, PRODUCTO, "Producto", seleccion="GLP granel")
    p.segmentador("of_seg_macro", 262, 200, Cn("Ubicacion", "Macrorregion"), "Macrorregión")
    p.segmentador("of_seg_tit", 472, 200, Cn("Empresa", "TipoContribuyente"), "Tipo de titular")
    p.texto("of_nota", 684, 88, 414, 56, "Clic derecho en un departamento de la matriz y Obtener detalles. "
            "La capacidad se muestra con un producto elegido (cada uno tiene su unidad).", 8)
    p.boton("of_reset", 1108, 98, 160, 36, "Restablecer filtros", "ClearAllSlicers")
    kpis = [("Establecimientos", "Establecimientos registrados", None),
            ("Ofertas registradas", "Ofertas (establecimiento × producto)", None),
            ("Distritos con oferta", "Distritos con oferta", "Contexto distritos"),
            ("Cobertura distrital", "I6 ★ · Cobertura distrital", "Contexto I6"),
            ("KPI capacidad", "Capacidad registrada", "Contexto capacidad")]
    for i, (m, e, ctx) in enumerate(kpis):
        p.kpi(f"of_k{i}", 12 + i * 252, 150, 244, 96, m, e, ctx)
    p.imagen("of_mapa", 12, 254, 300, 458, "Mapa de cobertura", 330, "P4 · Cobertura (I6) por departamento")
    p.add("of_mat", 322, 254, 470, 458, "pivotTable",
          {"Rows": [(Cn("Ubicacion", "Macrorregion"), "Macrorregión"), (Cn("Ubicacion", "Departamento"), "Departamento")],
           "Values": [(M("Distritos registrados"), "Distritos"), (M("Distritos con oferta"), "Con oferta"),
                      (M("Cobertura distrital"), "Cobertura"), (M("Establecimientos"), "Establec.")]},
          "P4 · La cobertura más alta está en Lima y Callao (+ para bajar)",
          objetos={**tabla_obj(),
                   "values": [{"properties": {"wordWrap": lit(True), "fontColorPrimary": color(TINTA)}}]
                             + calor({"Medidas.Cobertura distrital": "Fondo cobertura"})})
    p.add("of_part", 802, 254, 466, 222, "pivotTable",
          {"Rows": [(PRODUCTO, "Producto")], "Columns": [(Cn("Empresa", "TipoContribuyente"), "Titular")],
           "Values": [(M("Participación en capacidad"), "Participación")]},
          "P5 · I7: predominan las personas jurídicas, salvo en GLP envasado", objetos=tabla_obj())
    p.add("of_grupo", 802, 486, 466, 226, "clusteredBarChart",
          {"Category": [(Cn("TipoEstablecimiento", "GrupoTipo"), "Tipo de establecimiento")],
           "Series": [(Cn("Empresa", "TipoContribuyente"), "Titular")], "Y": [(M("Establecimientos"), "Establecimientos")]},
          "P5 · Establecimientos por tipo y titular",
          objetos={**ejes(), "labels": ETIQUETAS,
                   "dataPoint": colores_por_valor(Cn("Empresa", "TipoContribuyente"),
                                                  {"Persona jurídica": BANDA, "Persona natural": ACENTO})},
          orden=(M("Establecimientos"), "Descending"))
    out.append(p)

    # ------------------------------------------------------------ 3. Integración (P6)
    p = Pagina("integracion", "Precio y oferta (P6)")
    p.encabezado("in", "Precio y oferta",
                 subtitulo="¿Los productos con menos oferta tienen precios menos homogéneos? Cruce de los dos hechos "
                           "por la dimensión compartida Producto (drill-across).")
    p.add("in_disp", X2[0], 92, W2, 430, "scatterChart",
          {"Category": [(PRODUCTO, "Producto")], "Series": [(PRODUCTO, "Producto")],
           "X": [(M("Cobertura distrital"), "I6 Cobertura")], "Y": [(M("Tasa de atípicos"), "I5 Atípicos")]},
          "P6 · Menos cobertura, más atípicos: GNV y GLP a granel",
          objetos={**ejes(False), "categoryLabels": [{"properties": {"show": lit(True), "fontSize": lit(10)}}],
                   "dataPoint": colores_producto(),
                   "bubbles": [{"properties": {"bubbleSize": lit(4)}}]}, ficha=True)
    p.add("in_tabla", X2[1], 92, W2, 430, "tableEx",
          {"Values": [(PRODUCTO, "Producto"), (M("Establecimientos"), "Establec."),
                      (M("Cobertura distrital"), "I6 · Cobertura"), (M("Coeficiente de variación"), "I3 · CV"),
                      (M("Tasa de atípicos"), "I5 · Atípicos")]},
          "Indicadores de los dos hechos por producto",
          objetos={**tabla_obj(totales=False),
                   "values": [{"properties": {"wordWrap": lit(True), "fontColorPrimary": color(TINTA)}}]
                             + calor({"Medidas.Cobertura distrital": "Fondo cobertura",
                                      "Medidas.Coeficiente de variación": "Fondo CV",
                                      "Medidas.Tasa de atípicos": "Fondo atípicos"})},
          orden=(M("Cobertura distrital"), "Ascending"), ficha=True)
    p.texto("in_lectura", 12, 532, 1256, 180,
            "Cómo leerlo. El GNV (cobertura 3.83 %) y el GLP a granel (28.04 %) son los productos con menos "
            "distritos con oferta y también los de mayor tasa de atípicos (3.26 % y 2.73 %); el GLP a granel es, "
            "además, el de mayor dispersión entre locales (CV 11.49 %). Los productos con oferta amplia "
            "(diésel, gasolinas y GLP envasado) tienen tasas de atípicos de 1 % o menos. "
            "Limitaciones: la oferta es de junio de 2024 y los precios de 2026; los locales de precios son "
            "anónimos y no se pueden ubicar en un distrito, por eso el cruce solo es posible por producto. "
            + AVISO, 12, False, TINTA, borde=True)
    out.append(p)

    # ------------------------------------------------------------ 4. Calidad y operación
    p = Pagina("calidad", "Calidad y operación")
    p.encabezado("ca", "Calidad de datos y operación",
                 subtitulo="Reglas de calidad aplicadas por el ETL (etl.Incidencia) y última corrida verificada de "
                           "ejecutar_pipeline.py (etl.EjecucionPipeline y etl.VerificacionPipeline).")
    obj_estado = {"labels": [{"properties": {"fontSize": lit(14), "color": color(TINTA), "bold": lit(True)}}],
                  "categoryLabels": [{"properties": {"show": lit(False)}}],
                  "wordWrap": [{"properties": {"show": lit(True)}}]}
    p.add("ca_estado", 12, 88, 1256, 42, "card", {"Values": [M("Estado del pipeline")]}, objetos=obj_estado,
          extra_vco={"visualHeader": SIN_CABECERA})
    kpis = [("Incidencias registradas", "Incidencias registradas por el ETL"),
            ("Filas excluidas", "Filas excluidas (no entran al DW)"),
            ("Filas marcadas", "Filas marcadas (atípicos, RUC)"),
            ("Duración de la corrida (s)", "Duración de la última corrida (s)"),
            ("Comprobaciones correctas", "Comprobaciones correctas")]
    for i, (m, e) in enumerate(kpis):
        p.kpi(f"ca_k{i}", 12 + i * 252, 136, 244, 70, m, e)
    for nombre, x, accion, titulo, tono in (("ca_excl", 12, "EXCLUIDO", "Filas excluidas por regla", "#2a78d6"),
                                            ("ca_marc", 322, "MARCADO", "Filas marcadas por regla", "#eb6834")):
        p.add(nombre, x, 212, 300, 196, "clusteredBarChart",
              {"Category": [(Cn("Incidencia", "Regla"), "Regla")], "Y": [(M("Incidencias registradas"), "Filas")]},
              titulo, objetos={**ejes(False), "labels": ETIQUETAS, "dataPoint": [{"properties": {"fill": color(tono)}}]},
              orden=(Cn("Incidencia", "Regla"), "Ascending"))
        p.visuales[-1]["filterConfig"] = {"filters": [{
            "name": f"f_{nombre}", "field": Cn("Incidencia", "Accion"), "type": "Categorical",
            "filter": {"Version": 2, "From": [{"Name": "i", "Entity": "Incidencia", "Type": 0}],
                       "Where": [{"Condition": {"In": {
                           "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "i"}}, "Property": "Accion"}}],
                           "Values": [[{"Literal": {"Value": f"'{accion}'"}}]]}}}]},
            "isHiddenInViewMode": True}]}
    p.add("ca_pasos", 12, 416, 610, 296, "clusteredBarChart",
          {"Category": [(Cn("EjecucionPipeline", "Nombre"), "Paso")],
           "Series": [(Cn("EjecucionPipeline", "Ruta"), "Ruta")], "Y": [(M("Duración del paso (s)"), "Segundos")]},
          "Duración de cada paso (rutas 1 y 2 en paralelo)",
          objetos={**ejes(), "labels": ETIQUETAS, "dataPoint": colores_por_valor(
              Cn("EjecucionPipeline", "Ruta"), {"común": "#2a78d6", "RUTA 1": "#eda100", "RUTA 2": "#6250d6"})},
          orden=(Cn("EjecucionPipeline", "Nombre"), "Ascending"))
    p.add("ca_detalle", 632, 212, 636, 196, "tableEx",
          {"Values": [(Cn("Incidencia", "Fuente"), "Fuente"), (Cn("Incidencia", "Regla"), "Regla"),
                      (Cn("Incidencia", "Descripcion"), "Descripción"), (Cn("Incidencia", "Accion"), "Acción"),
                      (M("Incidencias registradas"), "Filas")]},
          "Detalle de las incidencias", objetos=tabla_obj(), orden=(M("Incidencias registradas"), "Descending"))
    p.add("ca_checks", 632, 416, 636, 296, "tableEx",
          {"Values": [(Cn("VerificacionPipeline", "Orden"), "N.º"),
                      (Cn("VerificacionPipeline", "Comprobacion"), "Comprobación"),
                      (M("Resultado de la comprobación"), "Resultado")]},
          "Panel de verificación de la última corrida", objetos=tabla_obj(totales=False),
          orden=(Cn("VerificacionPipeline", "Orden"), "Ascending"))
    out.append(p)

    # ------------------------------------------------------------ 5. Detalle del departamento (obtener detalles)
    filtro = "f_detalle_departamento"
    p = Pagina("detalle", "Detalle del departamento", tipo="Drillthrough", oculta=True,
               enlace={"name": "detalle_departamento", "type": "Drillthrough", "referenceScope": "Default",
                       "parameters": [{"name": "p_departamento", "boundFilter": filtro,
                                       "fieldExpr": Cn("Ubicacion", "Departamento")}]},
               filtros=[{"name": filtro, "field": Cn("Ubicacion", "Departamento"), "type": "Categorical",
                         "howCreated": "Drillthrough"}])
    p.encabezado("de", "Detalle del departamento", subtitulo_medida="Departamento elegido")
    kpis = [("Establecimientos", "Establecimientos registrados", None),
            ("Distritos registrados", "Distritos registrados", None),
            ("Distritos con oferta", "Distritos con oferta", None),
            ("Cobertura distrital", "I6 ★ · Cobertura distrital (promedio por producto)", None)]
    for i, (m, e, ctx) in enumerate(kpis):
        p.kpi(f"de_k{i}", 12 + i * 316, 92, 308, 80, m, e, ctx)
    p.add("de_prod", X2[0], 180, W2, 532, "clusteredBarChart",
          {"Category": [(PRODUCTO, "Producto")], "Y": [(M("Cobertura distrital"), "Cobertura")]},
          "Cobertura distrital por producto en el departamento",
          objetos={**ejes(False), "labels": [{"properties": {"show": lit(True)}}], "dataPoint": colores_producto()},
          orden=(M("Cobertura distrital"), "Descending"))
    p.add("de_dist", X2[1], 180, W2, 532, "tableEx",
          {"Values": [(Cn("Ubicacion", "Provincia"), "Provincia"), (Cn("Ubicacion", "Distrito"), "Distrito"),
                      (M("Establecimientos"), "Establecimientos"), (M("Ofertas registradas"), "Ofertas")]},
          "Distritos con establecimientos registrados", objetos=tabla_obj(),
          orden=(M("Establecimientos"), "Descending"))
    out.append(p)

    # ------------------------------------------------------------ 6. Ficha del producto (información sobre herramientas)
    p = Pagina("ficha", "Ficha del producto", alto=240, ancho=320, tipo="Tooltip", oculta=True,
               enlace={"name": "ficha_producto", "type": "Tooltip", "referenceScope": "Default"})
    obj = {"labels": [{"properties": {"fontSize": lit(14), "color": color("#FFFFFF"), "bold": lit(True)}}],
           "categoryLabels": [{"properties": {"show": lit(False)}}]}
    p.add("fi_titulo", 0, 0, 320, 40, "card", {"Values": [M("Producto en contexto")]}, objetos=obj, fondo=BANDA)
    p.add("fi_datos", 8, 46, 304, 188, "multiRowCard",
          {"Values": [(M("KPI I1"), "I1 · Precio promedio"), (M("KPI I2"), "I2 · Variación última semana"),
                      (M("KPI I3"), "I3 · CV"), (M("KPI I4"), "I4 · Brecha diaria"),
                      (M("KPI I5"), "I5 · Atípicos"), (M("Cobertura distrital"), "I6 · Cobertura")]},
          objetos={"dataLabels": [{"properties": {"fontSize": lit(11), "color": color(TINTA)}}],
                   "categoryLabels": [{"properties": {"fontSize": lit(8), "color": color(GRIS)}}],
                   "card": [{"properties": {"outline": lit("None"), "barShow": lit(False)}}]}, borde=False)
    out.append(p)
    return out


TEMA = {"name": "Caso7", "dataColors": COLORES, "background": "#FFFFFF", "foreground": TINTA,
        "tableAccent": BANDA,
        "textClasses": {"label": {"fontFace": "Segoe UI", "fontSize": 10, "color": TINTA},
                        "title": {"fontFace": "Segoe UI Semibold", "fontSize": 12, "color": TINTA},
                        "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 22, "color": TINTA},
                        "header": {"fontFace": "Segoe UI Semibold", "fontSize": 12, "color": TINTA}}}


def informe():
    pags = paginas()
    f = {"definition.pbir": {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NOMBRE}.SemanticModel"}}},
        "definition/version.json": {"$schema": SCH + "versionMetadata/1.0.0/schema.json", "version": "2.0.0"},
        "definition/report.json": {
            "$schema": SCH + "report/1.0.0/schema.json", "layoutOptimization": "None",
            "themeCollection": {
                "baseTheme": {"name": "CY24SU10", "reportVersionAtImport": "5.59", "type": "SharedResources"},
                "customTheme": {"name": "TemaCaso7.json", "reportVersionAtImport": "5.59", "type": "RegisteredResources"}},
            "resourcePackages": [
                {"name": "SharedResources", "type": "SharedResources",
                 "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}]},
                {"name": "RegisteredResources", "type": "RegisteredResources",
                 "items": [{"name": "TemaCaso7.json", "path": "TemaCaso7.json", "type": "CustomTheme"}]}],
            "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True,
                         "allowChangeFilterTypes": True, "useEnhancedTooltips": True}},
        "definition/pages/pages.json": {"$schema": SCH + "pagesMetadata/1.0.0/schema.json",
                                        "pageOrder": [p.nombre for p in pags], "activePageName": pags[0].nombre}}
    for p in pags:
        f[f"definition/pages/{p.nombre}/page.json"] = p.json()
        for v in p.visuales:
            f[f"definition/pages/{p.nombre}/visuals/{v['name']}/visual.json"] = v
    base = dict(TEMA)
    base["name"] = "CY24SU10"
    f["StaticResources/SharedResources/BaseThemes/CY24SU10.json"] = base
    f["StaticResources/RegisteredResources/TemaCaso7.json"] = TEMA
    return f


# ======================================================================= escritura
def escribir(ruta, contenido):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    if isinstance(contenido, (dict, list)):
        contenido = json.dumps(contenido, ensure_ascii=False, indent=2)
    with open(ruta, "w", encoding="utf-8", newline="\n") as f:
        f.write(contenido)


def main():
    nombres = [m[0] for m in MEDIDAS]
    assert len(nombres) == len(set(nombres)), "medidas repetidas"
    sm = os.path.join(DESTINO, NOMBRE + ".SemanticModel")
    rp = os.path.join(DESTINO, NOMBRE + ".Report")
    for d in (sm, rp):
        if os.path.isdir(d):
            shutil.rmtree(d)
    escribir(os.path.join(DESTINO, NOMBRE + ".pbip"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": NOMBRE + ".Report"}}],
        "settings": {"enableAutoRecovery": True}})
    escribir(os.path.join(sm, "definition.pbism"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.0", "settings": {}})
    d = os.path.join(sm, "definition")
    escribir(os.path.join(d, "database.tmdl"), "database\n\tcompatibilityLevel: 1600\n")
    escribir(os.path.join(d, "model.tmdl"), modelo_tmdl())
    escribir(os.path.join(d, "expressions.tmdl"), expresiones_tmdl())
    escribir(os.path.join(d, "relationships.tmdl"), relaciones_tmdl())
    for nombre, origen, cols, *extra in TABLAS:
        escribir(os.path.join(d, "tables", nombre + ".tmdl"), tabla_tmdl(nombre, origen, cols, *extra))
    escribir(os.path.join(d, "tables", "ProductoEje.tmdl"), producto_eje_tmdl())
    escribir(os.path.join(d, "tables", "Medidas.tmdl"), medidas_tmdl())
    for rel, cont in informe().items():
        escribir(os.path.join(rp, rel), cont)
    print("Proyecto generado en", DESTINO)


if __name__ == "__main__":
    main()
