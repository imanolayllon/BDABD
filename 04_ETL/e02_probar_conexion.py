"""Paso 4.1 - Prueba la conexión con el Data Warehouse y muestra las filas de cada tabla."""
import pandas as pd
from sqlalchemy import text

from config import conectar, BASE_DATOS, SERVIDOR

motor = conectar()
with motor.connect() as cn:
    version = cn.execute(text("SELECT @@VERSION")).scalar()
    tablas = pd.read_sql(text("""
        SELECT s.name AS Esquema, t.name AS Tabla, SUM(p.rows) AS Filas
        FROM sys.tables t
        JOIN sys.schemas s    ON s.schema_id = t.schema_id
        JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1)
        GROUP BY s.name, t.name
        ORDER BY s.name, t.name"""), cn)

print(f"Conectado a {SERVIDOR} / {BASE_DATOS}")
print(version.splitlines()[0])
print()
print(tablas.to_string(index=False))
