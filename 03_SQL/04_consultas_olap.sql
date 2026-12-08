/* =====================================================================
   04_consultas_olap.sql
   Escenarios de análisis multidimensional (E1 a E6) sobre el DW.
   Requiere 03_vistas_analiticas.sql. Cada escenario responde a una de
   las preguntas P1 a P6 y muestra una operación OLAP distinta.
   ===================================================================== */
USE DW_PreciosCombustibles;
GO

/* ---------------------------------------------------------------------
   E1 (P1). Roll-up y drill-down en el tiempo: mes -> semana
   Corte (slice): solo gasolinas, sin atípicos.
   ROLLUP agrega los subtotales por mes y el total del producto.
   La semana 5 (26 ene - 1 feb) aparece en los dos meses porque cruza
   el cambio de mes; cada parte lleva solo sus propios días.
   --------------------------------------------------------------------- */
SELECT p.CodigoProducto,
       CASE WHEN GROUPING(t.NombreMes) = 1 THEN 'TOTAL' ELSE t.NombreMes END AS Mes,
       CASE WHEN GROUPING(t.SemanaISO) = 1 THEN 'Subtotal'
            ELSE CAST(t.SemanaISO AS VARCHAR(2)) END AS Semana,
       COUNT(*)                             AS Precios,
       CAST(AVG(f.Precio) AS DECIMAL(10,2)) AS PrecioPromedio
FROM dw.FactPrecioDiario f
JOIN dw.DimTiempo t   ON t.TiempoKey   = f.TiempoKey
JOIN dw.DimProducto p ON p.ProductoKey = f.ProductoKey
WHERE f.EsAtipico = 0
  AND p.CodigoProducto IN ('G_PREMIUM', 'G_REGULAR')
GROUP BY p.CodigoProducto, ROLLUP((t.Mes, t.NombreMes), t.SemanaISO)
ORDER BY p.CodigoProducto, GROUPING(t.Mes), t.Mes, GROUPING(t.SemanaISO), t.SemanaISO;
GO

/* ---------------------------------------------------------------------
   E2 (P2). Segmentación: dispersión por producto y perfil del local
   El CV se calcula por día (entre locales del mismo perfil) y luego se
   promedia por mes, para no mezclar la variación entre locales con la
   variación de los precios en el tiempo.
   --------------------------------------------------------------------- */
WITH diario AS (
    SELECT f.ProductoKey, l.PerfilOferta, t.Mes, f.TiempoKey,
           100 * STDEV(f.Precio) / AVG(f.Precio) AS CV,
           COUNT(*) AS Precios
    FROM dw.FactPrecioDiario f
    JOIN dw.DimLocal l  ON l.LocalKey  = f.LocalKey
    JOIN dw.DimTiempo t ON t.TiempoKey = f.TiempoKey
    WHERE f.EsAtipico = 0
    GROUP BY f.ProductoKey, l.PerfilOferta, t.Mes, f.TiempoKey
)
SELECT p.CodigoProducto,
       d.PerfilOferta,
       SUM(d.Precios) AS Precios,
       CAST(AVG(CASE WHEN d.Mes = 1 THEN d.CV END) AS DECIMAL(6,2)) AS CV_Enero,
       CAST(AVG(CASE WHEN d.Mes = 2 THEN d.CV END) AS DECIMAL(6,2)) AS CV_Febrero
FROM diario d
JOIN dw.DimProducto p ON p.ProductoKey = d.ProductoKey
GROUP BY p.ProductoKey, p.CodigoProducto, d.PerfilOferta
ORDER BY p.ProductoKey, d.PerfilOferta;
GO

/* ---------------------------------------------------------------------
   E3 (P3). Pivote: tasa de atípicos por producto en columnas de tiempo
   Compara enero con febrero y días de semana con fin de semana.
   La tasa se recalcula con sus conteos; no se promedian porcentajes.
   --------------------------------------------------------------------- */
SELECT p.CodigoProducto,
       CAST(100.0 * SUM(CASE WHEN t.Mes = 1 THEN v.PreciosAtipicos END)
                  / SUM(CASE WHEN t.Mes = 1 THEN v.PreciosReportados END) AS DECIMAL(6,2)) AS Enero,
       CAST(100.0 * SUM(CASE WHEN t.Mes = 2 THEN v.PreciosAtipicos END)
                  / SUM(CASE WHEN t.Mes = 2 THEN v.PreciosReportados END) AS DECIMAL(6,2)) AS Febrero,
       CAST(100.0 * SUM(CASE WHEN t.EsFinDeSemana = 0 THEN v.PreciosAtipicos END)
                  / SUM(CASE WHEN t.EsFinDeSemana = 0 THEN v.PreciosReportados END) AS DECIMAL(6,2)) AS LunesViernes,
       CAST(100.0 * SUM(CASE WHEN t.EsFinDeSemana = 1 THEN v.PreciosAtipicos END)
                  / SUM(CASE WHEN t.EsFinDeSemana = 1 THEN v.PreciosReportados END) AS DECIMAL(6,2)) AS SabadoDomingo,
       CAST(100.0 * SUM(v.PreciosAtipicos) / SUM(v.PreciosReportados) AS DECIMAL(6,2)) AS Total
FROM dw.vw_IndicadoresPrecioDiario v
JOIN dw.DimTiempo t   ON t.TiempoKey   = v.TiempoKey
JOIN dw.DimProducto p ON p.ProductoKey = v.ProductoKey
GROUP BY p.ProductoKey, p.CodigoProducto
ORDER BY Total DESC;
GO

/* ---------------------------------------------------------------------
   E4 (P4). Drill-down geográfico: macrorregión -> departamento
   Corte (slice): GLP a granel, el producto líquido con menor cobertura.
   --------------------------------------------------------------------- */
SELECT CASE WHEN GROUPING(v.Macrorregion) = 1 THEN 'PERÚ' ELSE v.Macrorregion END AS Macrorregion,
       CASE WHEN GROUPING(v.Departamento) = 1 THEN 'Subtotal' ELSE v.Departamento END AS Departamento,
       SUM(v.DistritosRegistrados) AS Distritos,
       SUM(v.DistritosConOferta)   AS DistritosConOferta,
       SUM(v.Establecimientos)     AS Establecimientos,
       CAST(100.0 * SUM(v.DistritosConOferta) / SUM(v.DistritosRegistrados) AS DECIMAL(6,2)) AS Cobertura
FROM dw.vw_CoberturaDistrital v
JOIN dw.DimProducto p ON p.ProductoKey = v.ProductoKey
WHERE p.CodigoProducto = 'GLP_G'
GROUP BY ROLLUP(v.Macrorregion, v.Departamento)
ORDER BY GROUPING(v.Macrorregion), v.Macrorregion, GROUPING(v.Departamento), Cobertura;
GO

/* ---------------------------------------------------------------------
   E5 (P5). Cubo: capacidad del diésel por grupo de establecimiento y
   tipo de titular, con todos los subtotales (CUBE).
   Se fija un producto para no sumar unidades distintas.
   --------------------------------------------------------------------- */
SELECT CASE WHEN GROUPING(v.GrupoTipo) = 1 THEN 'Todos' ELSE v.GrupoTipo END AS GrupoTipo,
       CASE WHEN GROUPING(v.TipoContribuyente) = 1 THEN 'Todos' ELSE v.TipoContribuyente END AS Titular,
       SUM(v.Establecimientos)       AS Establecimientos,
       SUM(v.CapacidadRegistrada)    AS CapacidadGalones,
       CAST(100 * SUM(v.CapacidadRegistrada) / MAX(total.Capacidad) AS DECIMAL(6,2)) AS Participacion
FROM dw.vw_CapacidadPorTitular v
JOIN dw.DimProducto p ON p.ProductoKey = v.ProductoKey
CROSS JOIN (SELECT SUM(c.CapacidadRegistrada) AS Capacidad
            FROM dw.vw_CapacidadPorTitular c
            JOIN dw.DimProducto pc ON pc.ProductoKey = c.ProductoKey
            WHERE pc.CodigoProducto = 'DIESEL') total
WHERE p.CodigoProducto = 'DIESEL'
GROUP BY CUBE(v.GrupoTipo, v.TipoContribuyente)
ORDER BY GROUPING(v.GrupoTipo), v.GrupoTipo, GROUPING(v.TipoContribuyente), v.TipoContribuyente;
GO

/* ---------------------------------------------------------------------
   E6 (P6). Drill-across: los dos hechos unidos por la dimensión
   compartida Producto. Cobertura de la oferta (I6) frente a dispersión
   (I3) y atípicos (I5). Es una comparación por producto: muestra una
   asociación entre seis casos, no una relación de causa.
   --------------------------------------------------------------------- */
WITH cobertura AS (
    SELECT ProductoKey,
           SUM(Establecimientos) AS Establecimientos,
           CAST(100.0 * SUM(DistritosConOferta) / SUM(DistritosRegistrados) AS DECIMAL(6,2)) AS Cobertura_I6
    FROM dw.vw_CoberturaDistrital
    GROUP BY ProductoKey
), precios AS (
    SELECT ProductoKey,
           SUM(PreciosReportados) AS Precios,
           CAST(AVG(CoefVariacion) AS DECIMAL(6,2)) AS CV_I3,
           CAST(100.0 * SUM(PreciosAtipicos) / SUM(PreciosReportados) AS DECIMAL(6,2)) AS TasaAtipicos_I5
    FROM dw.vw_IndicadoresPrecioDiario
    GROUP BY ProductoKey
)
SELECT p.CodigoProducto,
       c.Establecimientos,
       c.Cobertura_I6,
       pr.Precios,
       pr.CV_I3,
       pr.TasaAtipicos_I5
FROM dw.DimProducto p
JOIN cobertura c ON c.ProductoKey  = p.ProductoKey
JOIN precios pr  ON pr.ProductoKey = p.ProductoKey
ORDER BY c.Cobertura_I6;
GO
