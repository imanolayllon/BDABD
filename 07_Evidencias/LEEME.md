# Evidencias del proyecto

Todos los archivos de texto y el reporte HTML se regeneran al ejecutar `EJECUTAR_PIPELINE.bat` (o los scripts del
README). Las capturas son imágenes fijas que se usan en el informe y en la presentación.

## Resultados de la ejecución

| Archivo | Lo genera | Contenido |
|---|---|---|
| `diagnostico_calidad.txt` | `04_ETL/e01_diagnostico.py` | Perfil de calidad de los CSV antes de transformarlos |
| `etl_log.txt` | `04_ETL/run_etl.py` | Salida completa de e03 a e06 |
| `validacion_carga.txt` | `04_ETL/e06_validar_carga.py` | Conciliación fuente vs DW, integridad y trazabilidad: **CONFORME** |
| `seguridad_metadatos_resultados.txt` | `03_SQL/05_seguridad_metadatos.sql` | Descripciones registradas y pruebas de permisos de los roles |
| `olap_resultados.txt` | `03_SQL/04_consultas_olap.sql` | Resultados de los escenarios E1 a E6 |
| `spark_resultados.txt` | `06_Spark/Spark_Caso7.ipynb` | Consultas SparkSQL 1 a 7, incluida la comparación de I1-I5 con el DW |
| `pipeline_log.txt` | `ejecutar_pipeline.py` | Salida completa de la última corrida del pipeline |
| `reporte_pipeline.html` | `ejecutar_pipeline.py` | Reporte de la corrida: línea de tiempo, verificación, Spark vs DW e incidencias |

## Figuras y capturas

| Carpeta | Contenido |
|---|---|
| `figuras_final/` | Arquitectura de dos rutas, índice semanal, Spark (dirección del cambio) y cobertura vs atípicos |
| `capturas_pipeline/` | Monitor con las dos rutas en paralelo, resumen y verificación final, reporte con la línea de tiempo |
| `capturas_dashboard/` | Las 4 páginas del dashboard y la página de detalle del departamento (diseño final) |
| `capturas_dashboard/version_anterior/` | Exportación PDF del dashboard antes del rediseño (solo referencia) |
| `capturas_T2/` | Capturas usadas en el avance T2 (diagnóstico, DW vacío, ETL y consultas) |
