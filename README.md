# Caso 7 – Inteligencia de negocios para el análisis de precios de combustibles

Proyecto integral · Base de Datos Avanzadas y Big Data · UPN 2026-2 · Evaluación final

Solución de BI de extremo a extremo sobre dos fuentes de OSINERGMIN: la Lista de Precios de combustibles y el
Registro de Hidrocarburos.
- **Data Warehouse:** en SQL Server; se crea vacío con un script SQL.
- **ETL:** en Python (Anaconda), que carga el DW.
- **Indicadores y análisis:** vistas de indicadores y consultas OLAP en SQL.
- **Dashboard:** en Power BI Desktop, con 4 páginas 16:9 (una de calidad de datos y operación), una página de detalle por departamento y una ficha emergente por producto.
- **Extensión analítica:** con Apache Spark (PySpark).

La arquitectura tiene dos rutas que parten del mismo CSV:

- **Ruta 1:** CSV, ETL en Python, DW en SQL Server y dashboard en Power BI.
- **Ruta 2:** CSV y Spark (DataFrame y SparkSQL), que calcula los indicadores I1-I5 y los compara con los del DW.

## Estructura

| Carpeta | Contenido |
|---|---|
| `01_Informe/` | Informe final (.docx y .pdf), presentación final (.pptx); en `T2/`, los documentos del avance |
| `02_Fuentes/` | Datos de origen y `FUENTES.md` (enlaces, licencia, fecha de descarga) |
| `03_SQL/` | `01_crear_dw.sql` (DW vacío) · `02_consultas_demo.sql` · `03_vistas_analiticas.sql` (indicadores I1-I7) · `04_consultas_olap.sql` (escenarios E1-E6) · `05_seguridad_metadatos.sql` (diccionario de datos y roles) |
| `04_ETL/` | `config.py`, `reglas.py` (reglas de calidad compartidas con Spark), scripts `e01`…`e06`, `run_etl.py` y el notebook `ETL_Caso7.ipynb` |
| `05_BI/` | `Dashboard_Caso7.pbix` (el dashboard en un solo archivo), `Dashboard_Caso7.pbip` (proyecto de Power BI, con los ajustes finales hechos a mano por el equipo) y `herramientas/`: `generar_pbip.py`, que generó la versión base, y `mapa_peru.py`, con los contornos de los departamentos para el mapa. **No ejecutar `generar_pbip.py` sobre la versión final: la reemplaza y se pierden los ajustes manuales.** |
| `06_Spark/` | `Spark_Caso7.ipynb`: DataFrames, vistas temporales, indicadores I1-I5 con SparkSQL, comparación con el DW y análisis por local (ya ejecutado) |
| `07_Evidencias/` | Resultados de cada paso (diagnóstico, validación, logs, OLAP, Spark, seguridad), `reporte_pipeline.html`, figuras y capturas; el detalle de cada archivo está en `07_Evidencias/LEEME.md` |
| `ejecutar_pipeline.py` · `EJECUTAR_PIPELINE.bat` · `pipeline/` | Ejecutan todo el pipeline a la vista (monitor en consola y reporte HTML), desde el DW vacío hasta el dashboard |
| `08_Experimento/` | Experimento del informe (EXP-01 a EXP-03): `experimento.py`, `spark_trabajo.py`, `graficos.py` y `resultados/` (mediciones, resumen, concordancia, entorno y figuras) |
| `tests/` | 27 pruebas automáticas (pytest) de las reglas de calidad y transformaciones |
| `environment.yml` | Definición del entorno `etl_bi` |

## Requisitos

- SQL Server (Developer) en `localhost` con autenticación de Windows
- ODBC Driver 18 for SQL Server y la herramienta `sqlcmd` (para `ejecutar_pipeline.py`)
- Anaconda con el entorno `etl_bi` (Python 3.11). Se crea con `conda env create -f environment.yml`:
  - ETL: `pandas`, `sqlalchemy`, `pyodbc`, `jupyterlab`.
  - Spark: `pyspark` 4.2, con Java 17 o superior instalado.
  - Pipeline y pruebas: `rich` (monitor en consola), `nbclient` y `pytest`.
- Power BI Desktop (versión de noviembre 2026 o posterior, que abre proyectos `.pbip`)

## Ejecución completa con un solo comando

Doble clic en `EJECUTAR_PIPELINE.bat`. Activa el entorno `etl_bi` y ejecuta todo desde cero, mostrando la salida de cada
paso; entre etapas espera ENTER, para poder explicarlas. Dura unos 3.5 minutos sin contar las pausas.

| Paso | Ruta | Qué hace |
|---|---|---|
| 0 | común | Verifica Python, SQL Server, Java y PySpark, y ejecuta las 27 pruebas automáticas (`tests/`) |
| 1 | común | `03_SQL/01_crear_dw.sql`: borra y crea el DW vacío |
| 2 | común | `04_ETL/e01_diagnostico.py`: diagnóstico de calidad de los CSV |
| 3 | ruta 1 | `04_ETL/run_etl.py`: transforma, carga y valida (debe decir `RESULTADO: CONFORME`) |
| 4 | ruta 1 | `03_SQL/03_vistas_analiticas.sql`: vistas de los indicadores I1-I7 |
| 5 | ruta 1 | `03_SQL/05_seguridad_metadatos.sql`: metadatos y roles (guarda la evidencia) |
| 6 | ruta 1 | `03_SQL/04_consultas_olap.sql`: escenarios E1-E6 (guarda la evidencia) |
| 7 | ruta 2 | `06_Spark/Spark_Caso7.ipynb`: Spark calcula I1-I5 desde el CSV y los compara con el DW |
| 8 | común | Abre `05_BI/Dashboard_Caso7.pbip` (si Power BI ya está abierto, solo indica pulsar **Actualizar**) |

**Las dos rutas corren en paralelo**, como en la arquitectura. La consola muestra un **monitor en vivo** con un panel por
ruta: el estado de cada paso (pendiente, en curso, listo), el avance de Spark por celdas y las últimas líneas de salida de cada ruta.
- Spark (paso 7) arranca al mismo tiempo que el ETL y adelanta todo su trabajo desde el CSV.
- Solo la comparación con el DW, que es la última consulta del notebook, espera a que la ruta 1 termine. Si leyera el
  DW mientras el paso 5 registra los metadatos, SQL Server podría cancelar una de las dos sesiones por un interbloqueo.
- Si la salida se redirige a un archivo, o con `--simple`, el monitor se reemplaza por texto con los prefijos
  `RUTA 1 │` y `RUTA 2 │`.

Al terminar se muestran:
- **Resumen de la corrida:** cada paso con su ruta, hora de inicio, duración y estado.
- **Panel de verificación:** cada comprobación se calcula sobre el DW o sobre la salida real de los pasos.
  - Las 27 pruebas automáticas superadas.
  - Las 10 tablas, 1,061,834 precios y 24,455 ofertas.
  - Las 4 vistas, las 79 descripciones y los 2 roles.
  - La validación CONFORME, las pruebas de permisos y los 6 escenarios OLAP.
  - Los atípicos de Spark igual a los del DW, y los indicadores de Spark igual a los del DW en los 6 productos.
- **Reporte de la corrida:** `07_Evidencias/reporte_pipeline.html` se abre solo en el navegador. Muestra la línea de
  tiempo de los pasos (se ve que las dos rutas corren a la vez), las comprobaciones, la comparación Spark vs DW y las
  incidencias de calidad.
- **Registro de la corrida:**
  - toda la salida queda en `07_Evidencias/pipeline_log.txt`;
  - los pasos y las comprobaciones quedan en las tablas `etl.EjecucionPipeline` y `etl.VerificacionPipeline` del DW,
    que lee la página «Calidad y operación» del dashboard.

Opciones, desde una consola en la carpeta del proyecto:

```bat
EJECUTAR_PIPELINE.bat --desde 5      retoma desde el paso 5 si algo falló (el script indica el número)
EJECUTAR_PIPELINE.bat --hasta 6      se detiene después del paso 6
EJECUTAR_PIPELINE.bat --secuencial   ejecuta Spark después de la ruta 1, no en paralelo
EJECUTAR_PIPELINE.bat --simple       salida de texto, sin el monitor
python ejecutar_pipeline.py          (con etl_bi activo) todo seguido, sin pausas
python -m pytest -q                  solo las pruebas automáticas
```

El script solo encadena los archivos del proyecto (SQL con `sqlcmd`, el ETL con Python y el notebook con Jupyter);
cada paso puede ejecutarse también a mano, como se explica a continuación.

## Orden de ejecución paso a paso

1. **Crear el DW.** En SQL Server Management Studio, abrir y ejecutar `03_SQL/01_crear_dw.sql` (F5). Crea 10 tablas
   vacías en los esquemas `dw` y `etl`.
2. **Cargar con el ETL.** En Anaconda Prompt:

   ```bat
   conda activate etl_bi
   cd 04_ETL
   python e01_diagnostico.py      (opcional: diagnóstico de calidad)
   python e02_probar_conexion.py  (opcional: prueba de conexión)
   python run_etl.py              (transforma, carga y valida; unos 2 minutos)
   ```

   - También se puede abrir `ETL_Caso7.ipynb` con `jupyter lab` y ejecutar todas las celdas.
   - El resultado debe terminar con `RESULTADO: CONFORME` (ver `07_Evidencias/validacion_carga.txt`).
3. **Indicadores.** Ejecutar `03_SQL/03_vistas_analiticas.sql`. Crea las 4 vistas de los indicadores I1-I7.
4. **Metadatos y seguridad.** Ejecutar `03_SQL/05_seguridad_metadatos.sql`.
   - Registra la descripción de cada tabla y columna, y crea `etl.vw_DiccionarioDatos`.
   - Crea los roles `rol_analista_bi` y `rol_operador_etl`, y prueba los permisos.
5. **Análisis OLAP.** Ejecutar `03_SQL/04_consultas_olap.sql` (escenarios E1-E6).
6. **Dashboard.** Abrir `05_BI/Dashboard_Caso7.pbip` con Power BI Desktop y pulsar **Actualizar** (pestaña Inicio).
   - La primera vez pide credenciales: elegir **Windows** y **Usar mis credenciales actuales**.
   - Si avisa que la conexión no está cifrada, aceptar la conexión sin cifrar (servidor local).
   - El servidor y la base son parámetros (**Editar parámetros**, en Transformar datos).
   - También está `05_BI/Dashboard_Caso7.pbix`: el mismo dashboard en un solo archivo, con los datos de la última carga. Se abre con doble clic y se actualiza igual.
   - Páginas: Precios (P1-P3), Oferta registrada (P4-P5), Precio y oferta (P6) y Calidad y operación. Esta última se
     llena después de ejecutar `ejecutar_pipeline.py` al menos una vez.
   - Dos páginas ocultas: **Detalle del departamento** (clic derecho en un departamento de la matriz y elegir
     Obtener detalles) y **Ficha del producto** (aparece al pasar el mouse por un producto).
   - El mapa de la página de oferta es una imagen SVG generada por una medida DAX: no necesita internet ni activar los
     mapas de Power BI.
   - En modo edición, los botones (navegador y «Restablecer filtros») se usan con **Ctrl + clic**.
7. **Extensión con Spark.** Abrir `06_Spark/Spark_Caso7.ipynb` con `jupyter lab` (entorno `etl_bi`) y ejecutar todas
   las celdas. Lee el CSV de precios (no el DW), calcula con SparkSQL los indicadores I1-I5, los compara con los del
   DW (deben coincidir en los 6 productos) y guarda `07_Evidencias/spark_resultados.txt`. La comparación necesita el
   DW cargado (pasos 1 a 3).

El ETL vacía y recarga todas las tablas en cada ejecución, por lo que puede repetirse las veces que se necesite.
Si solo se vuelve a ejecutar `run_etl.py`, las vistas, los metadatos y los roles se conservan. Si se ejecuta
`01_crear_dw.sql`, que borra y recrea la base, hay que repetir los pasos 3 y 4.

## Experimento de rendimiento y escalabilidad

`08_Experimento/` mide las dos soluciones con el mismo dataset (capítulo IV del informe). Requiere el DW cargado.

```
cd 08_Experimento
python experimento.py              # EXP-01, EXP-02 y EXP-03 (unos 40 minutos)
python experimento.py --exp 2      # solo la escalabilidad de Spark
```

- **EXP-01 (BI):** latencia de las consultas I1-I5 y E1-E6 en SQL Server con tres configuraciones de índices de
  `FactPrecioDiario` (B-tree actual, sin índice y columnstore). El script aplica y revierte cada configuración y al
  final deja el índice original.
- **EXP-02 (Big Data):** Spark con volumen 1x, 2x y 4x y con 1, 2, 4 y 12 núcleos. Las réplicas 2x y 4x se generan en
  la carpeta temporal (no se versionan).
- **EXP-03 (comparativo):** el mismo cálculo con pandas y con Spark, y concordancia de los indicadores con el DW.

Cada medición queda en `resultados/mediciones.csv` con su RUN. Los gráficos se generan con un Python que tenga
matplotlib (por ejemplo, el base de Anaconda): `python graficos.py`.

## Datos personales y seguridad

- **Seudonimización.** El Registro de Hidrocarburos incluye RUC y nombres de personas naturales. El ETL los
  reemplaza por un seudónimo SHA-256 y no carga los campos REPRESENTANTE ni DIRECCION OPERATIVA.
- **`04_ETL/sal.txt` no debe entregarse ni publicarse.** Es la clave de la seudonimización. Si no existe, el ETL
  genera una nueva automáticamente.
- **Acceso de los analistas.** `rol_analista_bi` lee el modelo, pero no `IdEmpresa`, `RazonSocial` ni la bitácora
  del ETL. El dashboard tampoco importa esas columnas; de la bitácora solo toma la regla, la descripción y la acción
  de cada incidencia, no los valores originales de las filas.
- **Credenciales.** La conexión usa autenticación de Windows; ningún archivo contiene usuarios ni contraseñas.
- **Locales anónimos.** Los locales de la lista de precios se publican anonimizados y no se intenta reidentificarlos.
