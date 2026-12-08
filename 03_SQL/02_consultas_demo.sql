USE DW_PreciosCombustibles;

-- 1. Precios cargados con sus dimensiones
SELECT TOP 10 t.Fecha, l.CodigoLocalAnon, p.NombreProducto, f.Precio, f.EsAtipico
FROM dw.FactPrecioDiario f
JOIN dw.DimTiempo t   ON t.TiempoKey = f.TiempoKey
JOIN dw.DimLocal l    ON l.LocalKey = f.LocalKey
JOIN dw.DimProducto p ON p.ProductoKey = f.ProductoKey;

-- 2. Trazabilidad: la fila id = 16 del CSV
SELECT f.IdOrigen, t.Fecha, p.CodigoProducto, f.Precio
FROM dw.FactPrecioDiario f
JOIN dw.DimTiempo t   ON t.TiempoKey = f.TiempoKey
JOIN dw.DimProducto p ON p.ProductoKey = f.ProductoKey
WHERE f.IdOrigen = 16;

-- 3. Incidencias registradas por regla
SELECT Fuente, Regla, Accion, COUNT(*) AS Registros
FROM etl.Incidencia GROUP BY Fuente, Regla, Accion ORDER BY Regla;

-- 4. Ejecuciones del ETL
SELECT * FROM etl.Ejecucion;    

-- 5. La integración: el mismo producto visto desde los dos hechos
SELECT p.NombreProducto,
       (SELECT AVG(Precio) FROM dw.FactPrecioDiario f WHERE f.ProductoKey = p.ProductoKey) AS PrecioPromedio,
       (SELECT COUNT(*) FROM dw.FactOfertaRegistrada o WHERE o.ProductoKey = p.ProductoKey) AS Establecimientos
FROM dw.DimProducto p;