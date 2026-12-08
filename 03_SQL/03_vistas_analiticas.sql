/* =====================================================================
   03_vistas_analiticas.sql
   Vistas de indicadores (I1 a I7) sobre el DW ya cargado.
   Orden: 01_crear_dw.sql -> run_etl.py -> este script.
   ===================================================================== */
USE DW_PreciosCombustibles;
GO

/* ---------------------------------------------------------------------
   BLOQUE 1. Indicadores diarios de precio (I1, I3, I4, I5)
   Grano: un producto en un día.
   I1, I3 e I4 se calculan sin los precios atípicos para que unos pocos
   valores extremos no distorsionen el nivel ni la dispersión.
   I5 sí los cuenta, porque es justamente la proporción de atípicos.
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW dw.vw_IndicadoresPrecioDiario AS
SELECT
    f.TiempoKey,
    f.ProductoKey,
    COUNT(*)                       AS PreciosReportados,
    SUM(CAST(f.EsAtipico AS INT))  AS PreciosAtipicos,
    -- I5: tasa de precios atípicos (%)
    CAST(100.0 * SUM(CAST(f.EsAtipico AS INT)) / COUNT(*) AS DECIMAL(6,2)) AS TasaAtipicos,
    -- I1: precio promedio
    CAST(AVG(CASE WHEN f.EsAtipico = 0 THEN f.Precio END) AS DECIMAL(10,2)) AS PrecioPromedio,
    MIN(CASE WHEN f.EsAtipico = 0 THEN f.Precio END) AS PrecioMinimo,
    MAX(CASE WHEN f.EsAtipico = 0 THEN f.Precio END) AS PrecioMaximo,
    -- I4: brecha máximo - mínimo
    MAX(CASE WHEN f.EsAtipico = 0 THEN f.Precio END)
      - MIN(CASE WHEN f.EsAtipico = 0 THEN f.Precio END) AS BrechaMaxMin,
    -- I3: coeficiente de variación entre locales (%)
    CAST(100 * STDEV(CASE WHEN f.EsAtipico = 0 THEN f.Precio END)
             / AVG(CASE WHEN f.EsAtipico = 0 THEN f.Precio END) AS DECIMAL(6,2)) AS CoefVariacion
FROM dw.FactPrecioDiario f
GROUP BY f.TiempoKey, f.ProductoKey;
GO

/* ---------------------------------------------------------------------
   BLOQUE 2. Variación semanal del precio promedio (I2)
   Grano: un producto en una semana ISO (de lunes a domingo).
   El promedio semanal se calcula sobre los precios del hecho, no
   promediando los promedios diarios, para que cada precio pese igual.
   La semana 1 (del 1 al 4 de enero) y la 9 (del 23 al 28 de febrero)
   están incompletas; DiasConDatos lo deja a la vista.
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW dw.vw_IndicadoresPrecioSemanal AS
WITH semana AS (
    SELECT t.Anio,
           t.SemanaISO,
           f.ProductoKey,
           MIN(t.Fecha)                   AS PrimerDia,
           MAX(t.Fecha)                   AS UltimoDia,
           COUNT(DISTINCT f.TiempoKey)    AS DiasConDatos,
           COUNT(*)                       AS PreciosReportados,
           SUM(CAST(f.EsAtipico AS INT))  AS PreciosAtipicos,
           AVG(CASE WHEN f.EsAtipico = 0 THEN f.Precio END) AS PrecioPromedio
    FROM dw.FactPrecioDiario f
    JOIN dw.DimTiempo t ON t.TiempoKey = f.TiempoKey
    GROUP BY t.Anio, t.SemanaISO, f.ProductoKey
)
SELECT Anio,
       SemanaISO,
       ProductoKey,
       PrimerDia,
       UltimoDia,
       DiasConDatos,
       PreciosReportados,
       PreciosAtipicos,
       CAST(100.0 * PreciosAtipicos / PreciosReportados AS DECIMAL(6,2)) AS TasaAtipicos,
       CAST(PrecioPromedio AS DECIMAL(10,2)) AS PrecioPromedio,
       CAST(LAG(PrecioPromedio) OVER (PARTITION BY ProductoKey ORDER BY Anio, SemanaISO)
            AS DECIMAL(10,2)) AS PromedioSemanaAnterior,
       -- I2: variación semanal (%)
       CAST(100 * (PrecioPromedio - LAG(PrecioPromedio) OVER (PARTITION BY ProductoKey ORDER BY Anio, SemanaISO))
                / LAG(PrecioPromedio) OVER (PARTITION BY ProductoKey ORDER BY Anio, SemanaISO)
            AS DECIMAL(6,2)) AS VariacionSemanal
FROM semana;
GO

/* ---------------------------------------------------------------------
   BLOQUE 3a. Cobertura distrital por producto (I6)
   Grano: un producto en un departamento.
   Denominador: distritos que tienen al menos un establecimiento de las
   8 categorías del registro (1,202), no todos los distritos del país.
   El CROSS JOIN conserva los departamentos donde un producto no tiene
   oferta, con cobertura 0, que son justamente los que interesa ver.
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW dw.vw_CoberturaDistrital AS
WITH distritos AS (
    SELECT Departamento, Macrorregion, COUNT(*) AS DistritosRegistrados
    FROM dw.DimUbicacion
    GROUP BY Departamento, Macrorregion
), oferta AS (
    SELECT u.Departamento,
           f.ProductoKey,
           COUNT(DISTINCT f.UbicacionKey) AS DistritosConOferta,
           COUNT(*)                       AS Establecimientos,
           SUM(f.CapacidadRegistrada)     AS CapacidadRegistrada
    FROM dw.FactOfertaRegistrada f
    JOIN dw.DimUbicacion u ON u.UbicacionKey = f.UbicacionKey
    GROUP BY u.Departamento, f.ProductoKey
)
SELECT d.Departamento,
       d.Macrorregion,
       p.ProductoKey,
       d.DistritosRegistrados,
       ISNULL(o.DistritosConOferta, 0)  AS DistritosConOferta,
       ISNULL(o.Establecimientos, 0)    AS Establecimientos,
       ISNULL(o.CapacidadRegistrada, 0) AS CapacidadRegistrada,
       -- I6: cobertura distrital (%)
       CAST(100.0 * ISNULL(o.DistritosConOferta, 0) / d.DistritosRegistrados AS DECIMAL(6,2)) AS CoberturaDistrital
FROM distritos d
CROSS JOIN dw.DimProducto p
LEFT JOIN oferta o ON o.Departamento = d.Departamento
                  AND o.ProductoKey  = p.ProductoKey;
GO

/* ---------------------------------------------------------------------
   BLOQUE 3b. Participación de la capacidad por tipo de titular (I7)
   Grano: un producto, un tipo de titular y un grupo de establecimiento.
   La capacidad solo se compara dentro del mismo producto, porque cada
   producto tiene su unidad (galones, litros o kg).
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW dw.vw_CapacidadPorTitular AS
SELECT f.ProductoKey,
       e.TipoContribuyente,
       t.GrupoTipo,
       COUNT(*)                   AS Establecimientos,
       SUM(f.CapacidadRegistrada) AS CapacidadRegistrada,
       -- I7: participación en la capacidad del producto (%)
       CAST(100 * SUM(f.CapacidadRegistrada)
                / SUM(SUM(f.CapacidadRegistrada)) OVER (PARTITION BY f.ProductoKey)
            AS DECIMAL(6,2)) AS ParticipacionCapacidad
FROM dw.FactOfertaRegistrada f
JOIN dw.DimEmpresa e             ON e.EmpresaKey = f.EmpresaKey
JOIN dw.DimTipoEstablecimiento t ON t.TipoKey    = f.TipoKey
GROUP BY f.ProductoKey, e.TipoContribuyente, t.GrupoTipo;
GO

/* ---------------------------------------------------------------------
   VERIFICACIÓN: las 4 vistas deben existir
   --------------------------------------------------------------------- */
SELECT s.name AS Esquema, v.name AS Vista
FROM sys.views v
JOIN sys.schemas s ON s.schema_id = v.schema_id
ORDER BY v.name;
GO
