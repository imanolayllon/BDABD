USE master;
GO

IF DB_ID('DW_PreciosCombustibles') IS NOT NULL
BEGIN
    ALTER DATABASE DW_PreciosCombustibles SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE DW_PreciosCombustibles;
END
GO

CREATE DATABASE DW_PreciosCombustibles;
GO

USE DW_PreciosCombustibles;
GO

CREATE SCHEMA dw;
GO
CREATE SCHEMA etl;
GO

/* ---------------------------------------------------------------------
   DIMENSIONES
   --------------------------------------------------------------------- */

-- Dimensión de tiempo
CREATE TABLE dw.DimTiempo (
    TiempoKey       INT          NOT NULL,
    Fecha           DATE         NOT NULL,
    Anio            SMALLINT     NOT NULL,
    Semestre        TINYINT      NOT NULL,
    Trimestre       TINYINT      NOT NULL,
    Mes             TINYINT      NOT NULL,
    NombreMes       NVARCHAR(12) NOT NULL,
    AnioMes         CHAR(7)      NOT NULL,
    SemanaISO       TINYINT      NOT NULL,
    DiaMes          TINYINT      NOT NULL,
    DiaSemana       TINYINT      NOT NULL, 
    NombreDia       NVARCHAR(12) NOT NULL,
    EsFinDeSemana   BIT          NOT NULL,
    CONSTRAINT PK_DimTiempo PRIMARY KEY (TiempoKey),
    CONSTRAINT UQ_DimTiempo_Fecha UNIQUE (Fecha)
);

-- Dimensión de producto 
CREATE TABLE dw.DimProducto (
    ProductoKey      INT IDENTITY(1,1) NOT NULL,
    CodigoProducto   VARCHAR(10)   NOT NULL,
    NombreProducto   NVARCHAR(60)  NOT NULL,
    Familia          NVARCHAR(30)  NOT NULL, 
    Presentacion     NVARCHAR(30)  NOT NULL,   
    UnidadPrecio     NVARCHAR(20)  NOT NULL,  
    UnidadCapacidad  NVARCHAR(20)  NOT NULL,  
    CONSTRAINT PK_DimProducto PRIMARY KEY (ProductoKey),
    CONSTRAINT UQ_DimProducto_Codigo UNIQUE (CodigoProducto)
);

-- Local de venta de la lista de precios
CREATE TABLE dw.DimLocal (
    LocalKey         INT IDENTITY(1,1) NOT NULL,
    CodigoLocalAnon  VARCHAR(64)   NOT NULL,
    PerfilOferta     NVARCHAR(40)  NOT NULL,  
    NumProductos     TINYINT       NOT NULL,   
    DiasConReporte   SMALLINT      NOT NULL,
    PrimerReporte    DATE          NOT NULL,
    UltimoReporte    DATE          NOT NULL,
    CONSTRAINT PK_DimLocal PRIMARY KEY (LocalKey),
    CONSTRAINT UQ_DimLocal_Codigo UNIQUE (CodigoLocalAnon)
);

-- Ubicación geográfica del establecimiento registrado.
CREATE TABLE dw.DimUbicacion (
    UbicacionKey     INT IDENTITY(1,1) NOT NULL,
    Departamento     NVARCHAR(40)  NOT NULL,
    Provincia        NVARCHAR(60)  NOT NULL,
    Distrito         NVARCHAR(60)  NOT NULL,
    Macrorregion     NVARCHAR(40)  NOT NULL, 
    CONSTRAINT PK_DimUbicacion PRIMARY KEY (UbicacionKey),
    CONSTRAINT UQ_DimUbicacion UNIQUE (Departamento, Provincia, Distrito)
);

-- Tipo de establecimiento
CREATE TABLE dw.DimTipoEstablecimiento (
    TipoKey              INT IDENTITY(1,1) NOT NULL,
    CategoriaRegistro    NVARCHAR(80)  NOT NULL,
    TipoEstablecimiento  NVARCHAR(100) NOT NULL,
    GrupoTipo            NVARCHAR(40)  NOT NULL,
    CONSTRAINT PK_DimTipoEstablecimiento PRIMARY KEY (TipoKey),
    CONSTRAINT UQ_DimTipoEstablecimiento UNIQUE (CategoriaRegistro, TipoEstablecimiento)
);

-- Empresa titular
CREATE TABLE dw.DimEmpresa (
    EmpresaKey         INT IDENTITY(1,1) NOT NULL,
    IdEmpresa          VARCHAR(64)   NOT NULL, 
    RazonSocial        NVARCHAR(200) NOT NULL,
    TipoContribuyente  NVARCHAR(20)  NOT NULL,  
    RucValido          BIT           NOT NULL,
    CONSTRAINT PK_DimEmpresa PRIMARY KEY (EmpresaKey),
    CONSTRAINT UQ_DimEmpresa_Id UNIQUE (IdEmpresa)
);

/* ---------------------------------------------------------------------
   HECHOS
   --------------------------------------------------------------------- */

-- Precio diario reportado
CREATE TABLE dw.FactPrecioDiario (
    TiempoKey     INT           NOT NULL,
    LocalKey      INT           NOT NULL,
    ProductoKey   INT           NOT NULL,
    Precio        DECIMAL(10,2) NOT NULL,
    EsAtipico     BIT           NOT NULL,  
    IdOrigen      INT           NOT NULL,   
    CONSTRAINT PK_FactPrecioDiario PRIMARY KEY (TiempoKey, LocalKey, ProductoKey),
    CONSTRAINT FK_FPD_Tiempo   FOREIGN KEY (TiempoKey)   REFERENCES dw.DimTiempo (TiempoKey),
    CONSTRAINT FK_FPD_Local    FOREIGN KEY (LocalKey)    REFERENCES dw.DimLocal (LocalKey),
    CONSTRAINT FK_FPD_Producto FOREIGN KEY (ProductoKey) REFERENCES dw.DimProducto (ProductoKey),
    CONSTRAINT CK_FPD_Precio   CHECK (Precio > 0)
);

-- Oferta registrada
CREATE TABLE dw.FactOfertaRegistrada (
    CodigoOsinergmin     VARCHAR(20)   NOT NULL,  
    ProductoKey          INT           NOT NULL,
    TiempoKey            INT           NOT NULL, 
    UbicacionKey         INT           NOT NULL,
    TipoKey              INT           NOT NULL,
    EmpresaKey           INT           NOT NULL,
    CapacidadRegistrada  DECIMAL(14,2) NOT NULL,
    NumCompartimientos   SMALLINT      NOT NULL,
    VigenciaIndefinida   BIT           NOT NULL,
    CONSTRAINT PK_FactOfertaRegistrada PRIMARY KEY (CodigoOsinergmin, ProductoKey),
    CONSTRAINT FK_FOR_Producto  FOREIGN KEY (ProductoKey)  REFERENCES dw.DimProducto (ProductoKey),
    CONSTRAINT FK_FOR_Tiempo    FOREIGN KEY (TiempoKey)    REFERENCES dw.DimTiempo (TiempoKey),
    CONSTRAINT FK_FOR_Ubicacion FOREIGN KEY (UbicacionKey) REFERENCES dw.DimUbicacion (UbicacionKey),
    CONSTRAINT FK_FOR_Tipo      FOREIGN KEY (TipoKey)      REFERENCES dw.DimTipoEstablecimiento (TipoKey),
    CONSTRAINT FK_FOR_Empresa   FOREIGN KEY (EmpresaKey)   REFERENCES dw.DimEmpresa (EmpresaKey),
    CONSTRAINT CK_FOR_Capacidad CHECK (CapacidadRegistrada >= 0)
);

CREATE INDEX IX_FPD_Producto_Tiempo ON dw.FactPrecioDiario (ProductoKey, TiempoKey) INCLUDE (Precio);
CREATE INDEX IX_FOR_Ubicacion       ON dw.FactOfertaRegistrada (UbicacionKey);
GO

/* ---------------------------------------------------------------------
   CONTROL DEL ETL
   --------------------------------------------------------------------- */

CREATE TABLE etl.Ejecucion (
    EjecucionId    INT IDENTITY(1,1) NOT NULL,
    FechaInicio    DATETIME2(0)  NOT NULL,
    FechaFin       DATETIME2(0)  NULL,
    Estado         NVARCHAR(20)  NOT NULL,  
    Observacion    NVARCHAR(400) NULL,
    CONSTRAINT PK_Ejecucion PRIMARY KEY (EjecucionId)
);

CREATE TABLE etl.Incidencia (
    IncidenciaId   INT IDENTITY(1,1) NOT NULL,
    EjecucionId    INT           NOT NULL,
    Fuente         NVARCHAR(40)  NOT NULL,   
    Regla          VARCHAR(10)   NOT NULL,  
    Descripcion    NVARCHAR(200) NOT NULL,
    Accion         NVARCHAR(20)  NOT NULL,  
    ClaveOrigen    NVARCHAR(100) NULL,      
    ValorOrigen    NVARCHAR(200) NULL,
    CONSTRAINT PK_Incidencia PRIMARY KEY (IncidenciaId),
    CONSTRAINT FK_Incidencia_Ejecucion FOREIGN KEY (EjecucionId) REFERENCES etl.Ejecucion (EjecucionId)
);
GO

/* ---------------------------------------------------------------------
   VERIFICACIÓN: todas las tablas deben existir y estar vacías
   --------------------------------------------------------------------- */
SELECT s.name AS Esquema, t.name AS Tabla, SUM(p.rows) AS Filas
FROM sys.tables t
JOIN sys.schemas s    ON s.schema_id = t.schema_id
JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1)
GROUP BY s.name, t.name
ORDER BY s.name, t.name;
GO