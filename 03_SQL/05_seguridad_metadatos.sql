/* =====================================================================
   05_seguridad_metadatos.sql
   1) Metadatos: descripción de cada tabla y columna del DW guardada en
      el propio motor (propiedad extendida MS_Description). De aquí sale
      el diccionario de datos.
   2) Seguridad: roles de acceso por función, con mínimo privilegio.
   Orden: después de 01_crear_dw.sql y run_etl.py. Es re-ejecutable.
   ===================================================================== */
USE DW_PreciosCombustibles;
GO

/* ---------------------------------------------------------------------
   1. METADATOS
   Columna NULL = descripción de la tabla.
   --------------------------------------------------------------------- */
DECLARE @meta TABLE (Esquema SYSNAME, Tabla SYSNAME, Columna SYSNAME NULL, Descripcion NVARCHAR(400));
INSERT INTO @meta VALUES
-- DimTiempo
('dw','DimTiempo',NULL,N'Calendario diario 1997-2026. Compartida por los dos hechos.'),
('dw','DimTiempo','TiempoKey',N'Clave en formato AAAAMMDD (clave inteligente de fecha).'),
('dw','DimTiempo','Fecha',N'Fecha calendario.'),
('dw','DimTiempo','Anio',N'Año calendario.'),
('dw','DimTiempo','Semestre',N'Semestre del año (1-2).'),
('dw','DimTiempo','Trimestre',N'Trimestre del año (1-4).'),
('dw','DimTiempo','Mes',N'Número de mes (1-12).'),
('dw','DimTiempo','NombreMes',N'Nombre del mes en español.'),
('dw','DimTiempo','AnioMes',N'Año y mes en formato AAAA-MM.'),
('dw','DimTiempo','SemanaISO',N'Semana ISO 8601 (de lunes a domingo).'),
('dw','DimTiempo','DiaMes',N'Día del mes.'),
('dw','DimTiempo','DiaSemana',N'Día de la semana, lunes = 1.'),
('dw','DimTiempo','NombreDia',N'Nombre del día en español.'),
('dw','DimTiempo','EsFinDeSemana',N'1 si es sábado o domingo.'),
-- DimProducto
('dw','DimProducto',NULL,N'Los 6 combustibles con precio publicado. Compartida por los dos hechos.'),
('dw','DimProducto','ProductoKey',N'Clave sustituta.'),
('dw','DimProducto','CodigoProducto',N'Código de negocio homologado (G_PREMIUM, G_REGULAR, DIESEL, GNV, GLP_G, GLP_E).'),
('dw','DimProducto','NombreProducto',N'Nombre descriptivo del producto.'),
('dw','DimProducto','Familia',N'Familia: Gasolinas, Diésel, Gas natural o GLP.'),
('dw','DimProducto','Presentacion',N'Granel o Envasado.'),
('dw','DimProducto','UnidadPrecio',N'Unidad en que se expresa el precio.'),
('dw','DimProducto','UnidadCapacidad',N'Unidad de la capacidad registrada; impide sumar capacidades de productos distintos.'),
-- DimLocal
('dw','DimLocal',NULL,N'Local de venta de la lista de precios. Anónimo y sin ubicación por decisión de la fuente.'),
('dw','DimLocal','LocalKey',N'Clave sustituta.'),
('dw','DimLocal','CodigoLocalAnon',N'Código anonimizado publicado por OSINERGMIN. No se intenta reidentificarlo.'),
('dw','DimLocal','PerfilOferta',N'Líquidos y gas, Solo líquidos o Solo gas, según los productos que reporta.'),
('dw','DimLocal','NumProductos',N'Cantidad de productos distintos reportados en el periodo.'),
('dw','DimLocal','DiasConReporte',N'Días distintos con al menos un precio válido.'),
('dw','DimLocal','PrimerReporte',N'Primera fecha con precio válido.'),
('dw','DimLocal','UltimoReporte',N'Última fecha con precio válido.'),
-- DimUbicacion
('dw','DimUbicacion',NULL,N'Distritos con al menos un establecimiento registrado de las 8 categorías.'),
('dw','DimUbicacion','UbicacionKey',N'Clave sustituta.'),
('dw','DimUbicacion','Departamento',N'Departamento (incluye PROV. CONST. DEL CALLAO).'),
('dw','DimUbicacion','Provincia',N'Provincia.'),
('dw','DimUbicacion','Distrito',N'Distrito.'),
('dw','DimUbicacion','Macrorregion',N'Agrupación de departamentos: Lima y Callao, Norte, Centro, Sur u Oriente.'),
-- DimTipoEstablecimiento
('dw','DimTipoEstablecimiento',NULL,N'Categoría del registro y tipo de establecimiento.'),
('dw','DimTipoEstablecimiento','TipoKey',N'Clave sustituta.'),
('dw','DimTipoEstablecimiento','CategoriaRegistro',N'Una de las 8 categorías del Registro de Hidrocarburos utilizadas.'),
('dw','DimTipoEstablecimiento','TipoEstablecimiento',N'Tipo declarado en el registro.'),
('dw','DimTipoEstablecimiento','GrupoTipo',N'Agrupación analítica del tipo de establecimiento.'),
-- DimEmpresa
('dw','DimEmpresa',NULL,N'Titular del establecimiento. Las personas naturales están seudonimizadas.'),
('dw','DimEmpresa','EmpresaKey',N'Clave sustituta.'),
('dw','DimEmpresa','IdEmpresa',N'RUC de persona jurídica o seudónimo SHA-256 con sal. DATO RESTRINGIDO.'),
('dw','DimEmpresa','RazonSocial',N'Razón social; «PERSONA NATURAL» si el titular no es empresa. DATO RESTRINGIDO.'),
('dw','DimEmpresa','TipoContribuyente',N'Persona jurídica (RUC 20) o Persona natural.'),
('dw','DimEmpresa','RucValido',N'1 si el RUC tiene 11 dígitos y prefijo válido.'),
-- FactPrecioDiario
('dw','FactPrecioDiario',NULL,N'Hecho: un precio por local, producto y día (enero-febrero 2026).'),
('dw','FactPrecioDiario','TiempoKey',N'FK a DimTiempo (fecha fe_eval del CSV).'),
('dw','FactPrecioDiario','LocalKey',N'FK a DimLocal.'),
('dw','FactPrecioDiario','ProductoKey',N'FK a DimProducto.'),
('dw','FactPrecioDiario','Precio',N'Precio vigente en soles. Medida no aditiva: se promedia, no se suma.'),
('dw','FactPrecioDiario','EsAtipico',N'1 si es atípico por IQR (Tukey) dentro del mismo producto y día (RC-05). Se marca, no se elimina.'),
('dw','FactPrecioDiario','IdOrigen',N'Columna id del CSV de origen, para trazabilidad.'),
-- FactOfertaRegistrada
('dw','FactOfertaRegistrada',NULL,N'Hecho: un registro por establecimiento y producto que ofrece (registro a junio 2024).'),
('dw','FactOfertaRegistrada','CodigoOsinergmin',N'Código del establecimiento en el registro (clave degenerada).'),
('dw','FactOfertaRegistrada','ProductoKey',N'FK a DimProducto (producto homologado).'),
('dw','FactOfertaRegistrada','TiempoKey',N'FK a DimTiempo: fecha de registro o habilitación.'),
('dw','FactOfertaRegistrada','UbicacionKey',N'FK a DimUbicacion.'),
('dw','FactOfertaRegistrada','TipoKey',N'FK a DimTipoEstablecimiento.'),
('dw','FactOfertaRegistrada','EmpresaKey',N'FK a DimEmpresa.'),
('dw','FactOfertaRegistrada','CapacidadRegistrada',N'Capacidad de almacenamiento del producto. Aditiva solo dentro del mismo producto.'),
('dw','FactOfertaRegistrada','NumCompartimientos',N'Compartimientos que almacenan el producto.'),
('dw','FactOfertaRegistrada','VigenciaIndefinida',N'1 si la habilitación no tiene fecha de vencimiento.'),
-- Control del ETL
('etl','Ejecucion',NULL,N'Bitácora de ejecuciones del ETL.'),
('etl','Ejecucion','EjecucionId',N'Identificador de la ejecución.'),
('etl','Ejecucion','FechaInicio',N'Inicio de la ejecución.'),
('etl','Ejecucion','FechaFin',N'Fin de la ejecución.'),
('etl','Ejecucion','Estado',N'CONFORME u OBSERVADO según la validación.'),
('etl','Ejecucion','Observacion',N'Resumen de lo cargado.'),
('etl','Incidencia',NULL,N'Registros excluidos, corregidos o marcados por las reglas de calidad.'),
('etl','Incidencia','IncidenciaId',N'Identificador de la incidencia.'),
('etl','Incidencia','EjecucionId',N'FK a etl.Ejecucion.'),
('etl','Incidencia','Fuente',N'PRECIOS o REGISTRO.'),
('etl','Incidencia','Regla',N'Regla de calidad que la generó (RC-01 a RC-11).'),
('etl','Incidencia','Descripcion',N'Descripción del problema.'),
('etl','Incidencia','Accion',N'EXCLUIDO, CORREGIDO o MARCADO.'),
('etl','Incidencia','ClaveOrigen',N'Identificador del registro en la fuente.'),
('etl','Incidencia','ValorOrigen',N'Valor que incumplió la regla (nunca un documento de identidad).');

DECLARE @e SYSNAME, @t SYSNAME, @c SYSNAME, @d NVARCHAR(400);
DECLARE cur CURSOR LOCAL FAST_FORWARD FOR SELECT Esquema, Tabla, Columna, Descripcion FROM @meta;
OPEN cur;
FETCH NEXT FROM cur INTO @e, @t, @c, @d;
WHILE @@FETCH_STATUS = 0
BEGIN
    IF EXISTS (SELECT 1 FROM sys.extended_properties
               WHERE name = 'MS_Description' AND major_id = OBJECT_ID(@e + '.' + @t)
                 AND minor_id = ISNULL(COLUMNPROPERTY(OBJECT_ID(@e + '.' + @t), @c, 'ColumnId'), 0))
        IF @c IS NULL
            EXEC sys.sp_updateextendedproperty 'MS_Description', @d, 'SCHEMA', @e, 'TABLE', @t;
        ELSE
            EXEC sys.sp_updateextendedproperty 'MS_Description', @d, 'SCHEMA', @e, 'TABLE', @t, 'COLUMN', @c;
    ELSE
        IF @c IS NULL
            EXEC sys.sp_addextendedproperty 'MS_Description', @d, 'SCHEMA', @e, 'TABLE', @t;
        ELSE
            EXEC sys.sp_addextendedproperty 'MS_Description', @d, 'SCHEMA', @e, 'TABLE', @t, 'COLUMN', @c;
    FETCH NEXT FROM cur INTO @e, @t, @c, @d;
END
CLOSE cur;
DEALLOCATE cur;
GO

-- Diccionario de datos: se consulta desde el propio motor
CREATE OR ALTER VIEW etl.vw_DiccionarioDatos AS
SELECT s.name AS Esquema,
       t.name AS Tabla,
       c.column_id AS Orden,
       c.name AS Columna,
       ty.name + CASE WHEN ty.name IN ('varchar', 'nvarchar', 'char')
                      THEN '(' + CAST(CASE WHEN ty.name = 'nvarchar' THEN c.max_length / 2 ELSE c.max_length END AS VARCHAR(5)) + ')'
                      WHEN ty.name = 'decimal' THEN '(' + CAST(c.precision AS VARCHAR(3)) + ',' + CAST(c.scale AS VARCHAR(3)) + ')'
                      ELSE '' END AS TipoDato,
       CASE WHEN c.is_nullable = 1 THEN 'Sí' ELSE 'No' END AS AdmiteNulo,
       CASE WHEN pk.column_id IS NOT NULL THEN 'PK' ELSE '' END
         + CASE WHEN fk.parent_column_id IS NOT NULL THEN CASE WHEN pk.column_id IS NOT NULL THEN ', FK' ELSE 'FK' END ELSE '' END AS Clave,
       CAST(ep.value AS NVARCHAR(400)) AS Descripcion
FROM sys.tables t
JOIN sys.schemas s ON s.schema_id = t.schema_id
JOIN sys.columns c ON c.object_id = t.object_id
JOIN sys.types ty  ON ty.user_type_id = c.user_type_id
LEFT JOIN sys.extended_properties ep
       ON ep.major_id = t.object_id AND ep.minor_id = c.column_id AND ep.name = 'MS_Description'
LEFT JOIN (SELECT ic.object_id, ic.column_id
           FROM sys.indexes i
           JOIN sys.index_columns ic ON ic.object_id = i.object_id AND ic.index_id = i.index_id
           WHERE i.is_primary_key = 1) pk
       ON pk.object_id = t.object_id AND pk.column_id = c.column_id
LEFT JOIN (SELECT DISTINCT parent_object_id, parent_column_id FROM sys.foreign_key_columns) fk
       ON fk.parent_object_id = t.object_id AND fk.parent_column_id = c.column_id;
GO

/* ---------------------------------------------------------------------
   2. SEGURIDAD: roles con mínimo privilegio
   rol_analista_bi : lectura del modelo dw (Power BI, consultas OLAP).
                     Sin acceso a los datos restringidos de DimEmpresa
                     ni a la bitácora del ETL.
   rol_operador_etl: carga del DW (lo usa el proceso ETL).
   Los usuarios reales se agregan con ALTER ROLE ... ADD MEMBER.
   --------------------------------------------------------------------- */
IF DATABASE_PRINCIPAL_ID('rol_analista_bi') IS NULL
    CREATE ROLE rol_analista_bi;
IF DATABASE_PRINCIPAL_ID('rol_operador_etl') IS NULL
    CREATE ROLE rol_operador_etl;
GO

GRANT SELECT ON SCHEMA::dw TO rol_analista_bi;
DENY SELECT ON dw.DimEmpresa (IdEmpresa, RazonSocial) TO rol_analista_bi;
DENY SELECT ON SCHEMA::etl TO rol_analista_bi;

GRANT SELECT, INSERT, UPDATE, DELETE ON SCHEMA::dw  TO rol_operador_etl;
GRANT SELECT, INSERT, UPDATE, DELETE ON SCHEMA::etl TO rol_operador_etl;
GRANT ALTER ON dw.DimProducto            TO rol_operador_etl;   -- DBCC CHECKIDENT al recargar
GRANT ALTER ON dw.DimLocal               TO rol_operador_etl;
GRANT ALTER ON dw.DimUbicacion           TO rol_operador_etl;
GRANT ALTER ON dw.DimTipoEstablecimiento TO rol_operador_etl;
GRANT ALTER ON dw.DimEmpresa             TO rol_operador_etl;
GO

/* ---------------------------------------------------------------------
   3. PRUEBA DE LOS PERMISOS con un usuario de demostración sin login
   --------------------------------------------------------------------- */
IF DATABASE_PRINCIPAL_ID('analista_demo') IS NULL
    CREATE USER analista_demo WITHOUT LOGIN;
ALTER ROLE rol_analista_bi ADD MEMBER analista_demo;
GO

EXECUTE AS USER = 'analista_demo';
SELECT 'Lectura del hecho de precios' AS Prueba, CAST(COUNT(*) AS VARCHAR(20)) AS Resultado
FROM dw.FactPrecioDiario
UNION ALL
SELECT 'Lectura de DimEmpresa sin datos restringidos', CAST(COUNT(TipoContribuyente) AS VARCHAR(20))
FROM dw.DimEmpresa;

BEGIN TRY
    SELECT TOP 1 RazonSocial FROM dw.DimEmpresa;
END TRY
BEGIN CATCH
    SELECT 'Lectura de RazonSocial' AS Prueba, 'DENEGADA (correcto)' AS Resultado;
END CATCH;

BEGIN TRY
    SELECT TOP 1 ValorOrigen FROM etl.Incidencia;
END TRY
BEGIN CATCH
    SELECT 'Lectura de etl.Incidencia' AS Prueba, 'DENEGADA (correcto)' AS Resultado;
END CATCH;

BEGIN TRY
    DELETE FROM dw.DimProducto WHERE 1 = 0;
END TRY
BEGIN CATCH
    SELECT 'Borrado en dw.DimProducto' AS Prueba, 'DENEGADO (correcto)' AS Resultado;
END CATCH;
REVERT;
GO

/* ---------------------------------------------------------------------
   VERIFICACIÓN
   --------------------------------------------------------------------- */
SELECT Esquema, Tabla, COUNT(*) AS Columnas, SUM(CASE WHEN Descripcion IS NULL THEN 1 ELSE 0 END) AS SinDescripcion
FROM etl.vw_DiccionarioDatos
GROUP BY Esquema, Tabla
ORDER BY Esquema, Tabla;
GO
