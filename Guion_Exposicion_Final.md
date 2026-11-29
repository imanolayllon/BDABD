# Guion de exposición – Evaluación final

**Caso 7 · Inteligencia de negocios para el análisis de precios de combustibles**
Base de Datos Avanzadas y Big Data · UPN 2026-2 · PPT: `PPT_Final_Caso7_Precios_Combustibles.pptx` (25 diapositivas)

Duración total estimada: **unos 35 minutos** (más preguntas). La exposición va en **cuatro bloques**, uno por integrante, y cada uno pasa al frente una sola vez. Los tres primeros explican **qué se hizo y qué se encontró**; el último **lo ejecuta en vivo**.

| Orden | Bloque | Expositor | Diapositivas | Tiempo |
|---|---|---|---|---|
| 1 | Contexto: problema, preguntas, fuentes y arquitectura | **Santiago Quispe** | 1 a 5 | 5 min |
| 2 | Construcción del Data Warehouse: modelo, SQL, ETL, reglas, transformaciones y carga | **Italo Pfocco** | 6 a 11 | 6 min |
| 3 | Análisis y resultados: indicadores, OLAP, precios, hallazgos y conclusiones | **Diogo Arango** | 12 a 18 | 7 min |
| 4 | Ejecución: metadatos y seguridad, Spark, demostración en vivo (pieza por pieza y orquestación), Power BI y cierre | **Imanol Ayllon** | 19 a 25 | 17 min |

> El texto entre comillas es lo que se dice. No hace falta decirlo palabra por palabra, pero sí todas las ideas y los números.
> Lo que está en *[corchetes y cursiva]* es una acción, no se lee.
> Al terminar su bloque, cada integrante dice la **frase de pase** y nombra al siguiente.
> Las diapositivas 2 a 11 resumen lo de T2: el profesor ya las vio, así que se presentan con ritmo, sin leer las tablas completas.

---

## BLOQUE 1 · SANTIAGO QUISPE – Diapositivas 1 a 5 (5 min)

**Objetivo del bloque:** que quede claro qué problema resolvemos, con qué datos y cómo está armada la solución.

### Diapositiva 1 · Portada (40 s)
"Buenos días, profesor. Somos el grupo del **Caso 7: inteligencia de negocios para el análisis de precios de combustibles**. El equipo somos Diogo Arango, Imanol Ayllon, Italo Pfocco y quien les habla, Santiago Quispe.

Presentamos la versión final del proyecto: el Data Warehouse y el ETL que vimos en T2, más los indicadores, el análisis OLAP, el dashboard en Power BI y la extensión con Apache Spark.

La exposición tiene cuatro partes: yo presento el contexto y la arquitectura; Italo, cómo construimos el Data Warehouse; Diogo, el análisis y los hallazgos; y al final Imanol ejecuta toda la solución en vivo, desde cero."

### Diapositiva 2 · Problema (1 min)
"OSINERGMIN publica dos fuentes de datos abiertos que hoy no están integradas:
- la **lista de precios diarios** de los combustibles, con **497,156 filas** solo para enero y febrero de 2026;
- el **registro de hidrocarburos**, con **11,672 establecimientos**.

Se publican por separado, en formatos distintos, con vacíos, precios imposibles y nombres de producto que no coinciden entre una y otra. Así es muy difícil comparar productos, zonas y periodos de forma consistente.

*[Señalar el recuadro inferior]* Por eso nuestra pregunta del proyecto es: ¿cómo integrar los precios y el registro en una solución BI que permita comparar e identificar, **con evidencia**, lo que requiere revisión?

Y una consideración que el caso pide tener presente desde el inicio: **un precio alto no demuestra una práctica irregular**. La solución muestra evidencia para priorizar revisiones; no acusa."

### Diapositiva 3 · Objetivo y preguntas analíticas (1 min)
"El objetivo general es diseñar e implementar un Data Warehouse dimensional, cargado por un ETL reproducible, que integre las dos fuentes para apoyar el análisis.

De ahí salen seis preguntas analíticas, y todas se pueden responder con las variables que realmente traen las fuentes:
- **P1 a P3, en amarillo,** se responden con los precios: cómo evoluciona el precio, qué productos tienen más dispersión entre locales y qué proporción de precios es atípica.
- **P4 y P5** se responden con la oferta registrada: dónde está la oferta y quién concentra la capacidad.
- **P6** cruza los dos hechos: si los productos con menos oferta tienen más dispersión o más atípicos.

Estas seis preguntas guían todo lo demás: cada indicador, cada consulta OLAP y cada hallazgo indica a qué pregunta responde."

### Diapositiva 4 · Fuentes de datos y diagnóstico de calidad (1 min)
"Las dos fuentes son oficiales, de la Plataforma Nacional de Datos Abiertos, con licencia ODC-BY.
- **La lista de precios:** un CSV de 497,156 filas con una columna de precio por producto. El local está **anonimizado**: no sabemos dónde está.
- **El registro de hidrocarburos:** 8 CSV, uno por categoría de establecimiento, con ubicación, tipo, titular y tanques. Contiene datos de **personas naturales**.

Antes de transformar, el script `e01_diagnostico.py` midió la calidad. *[Señalar los cuatro números]*
- **0 duplicados** por local y día.
- **Entre 44 % y 96 % de vacíos** por producto. No son errores: significan que el local no vende ese producto.
- **65 precios imposibles**, por ejemplo S/ 2,500 por galón.
- **5,921 RUC de personas naturales**, que hay que proteger.

Estos cuatro hallazgos del diagnóstico definieron las reglas de calidad que Italo va a explicar."

### Diapositiva 5 · Arquitectura final (1 min 20 s)
"Esta es la arquitectura final, siguiendo el esquema que nos indicó, profesor. Tiene **dos rutas que parten del mismo CSV**:
- **Ruta 1, arriba:** el CSV pasa por el **ETL en Python**, se carga en el **Data Warehouse dimensional en SQL Server** y de ahí lo lee el **dashboard en Power BI**. Sobre el DW están también las vistas de indicadores, las consultas OLAP, los metadatos y los roles de seguridad.
- **Ruta 2, abajo:** el mismo CSV entra a **Apache Spark**. Spark **no lee el DW**: carga el CSV original en un DataFrame y con SparkSQL calcula los **indicadores** de precios.

La línea punteada es la validación cruzada: al final, los indicadores que calcula Spark se comparan con los del DW, y salen iguales. Como son dos caminos independientes, si el ETL tuviera un error, no coincidirían.

Todo este flujo lo va a ejecutar Imanol en vivo al final, desde la base vacía."

**Frase de pase:** "Ahora Italo nos explica cómo construimos la ruta 1: el modelo, el ETL y la carga del Data Warehouse."

---

## BLOQUE 2 · ITALO PFOCCO – Diapositivas 6 a 11 (6 min)

**Objetivo del bloque:** mostrar que el DW está bien diseñado y que los datos que entran son confiables y trazables.

### Diapositiva 6 · Modelo dimensional (1 min)
"Usamos el enfoque de Kimball. Se mantiene el modelo aprobado en T2: una **constelación de hechos**, es decir, dos tablas de hechos que comparten dimensiones.
- **FactPrecioDiario:** un precio por local, producto y día.
- **FactOfertaRegistrada:** la capacidad por establecimiento y producto.

Tienen granularidades distintas, por eso son dos hechos. Las unen dos **dimensiones compartidas: Producto y Tiempo**. Esas dimensiones son las que permiten responder P6 y cruzar precios con oferta en el dashboard.

¿Por qué no se unen por el local? Porque el local de precios es anónimo y no lo vamos a reidentificar. *[Señalar el recuadro]* Una precisión sobre las medidas: el precio **no es aditivo**, se promedia; la capacidad sí se suma, pero solo dentro de un mismo producto, porque se mide en unidades distintas."

### Diapositiva 7 · Script SQL (50 s)
"El script `01_crear_dw.sql` crea el Data Warehouse **vacío**:
- la base `DW_PreciosCombustibles` con dos esquemas: `dw` para el modelo y `etl` para el control;
- las 6 dimensiones con claves sustitutas, y la de tiempo con clave año-mes-día;
- los 2 hechos con clave primaria compuesta, claves foráneas y restricciones CHECK, por ejemplo, que el precio sea mayor que cero;
- y dos tablas de control, `etl.Ejecucion` y `etl.Incidencia`, que registran cada carga y cada problema.

Es re-ejecutable: borra y vuelve a crear la base. Termina con **10 tablas, todas con 0 filas**. Las llena Python."

### Diapositiva 8 · ETL en Python (1 min)
"El ETL son **seis scripts en orden**, cada uno con una sola tarea, y todos usan la misma configuración:
1. **e01** diagnostica la calidad de las fuentes.
2. **e02** prueba la conexión con SQL Server, con autenticación de Windows, sin contraseñas en el código.
3. **e03** transforma los precios y aplica las reglas RC-01 a RC-05.
4. **e04** transforma el registro y aplica las reglas RC-06 a RC-11.
5. **e05** carga el DW: primero las dimensiones y después los hechos, para que toda clave foránea exista.
6. **e06** valida la carga comparando la fuente con el DW.

*[Señalar el recuadro inferior]* Se ejecuta con `run_etl.py` desde el Anaconda Prompt, o celda por celda en JupyterLab. Tarda unos dos minutos, e Imanol lo va a ejecutar script por script."

### Diapositiva 9 · Reglas de calidad (1 min 10 s)
"Definimos **11 reglas de calidad**. Cada regla hace una de tres cosas: **excluye** el dato, lo **marca** o lo **protege**. Y cada caso queda registrado en `etl.Incidencia` con la regla, la acción, la clave y el valor original. En total son **11,136 incidencias trazables**.

Las más importantes:
- **RC-03:** 65 precios fuera del rango posible, excluidos.
- **RC-05:** **10,046 precios atípicos**, detectados con el rango intercuartílico por producto y día.
- **RC-08:** 5,601 personas naturales o DNI, protegidas con un seudónimo SHA-256 con sal.
- **RC-09:** 955 registros con un producto que no se puede homologar, excluidos.

*[Señalar el recuadro de la derecha]* Un punto clave: los atípicos **no se borran**, se marcan con `EsAtipico = 1`, porque un precio alto no es una irregularidad. Sirven para priorizar revisiones y son la base del indicador I5."

### Diapositiva 10 · Tres transformaciones del ETL (1 min 10 s)
"Tres transformaciones resuelven el formato de las fuentes:
1. **Despivoteo de precios.** El CSV trae una columna por producto. El modelo necesita una fila por local, producto y día. Con `melt` de pandas cada fila se convierte en seis: pasamos de **497,156 a 2,982,936 filas**, y al quitar las celdas vacías, que son productos que el local no vende, y aplicar las reglas, quedan **1,061,834 precios válidos**.
2. **Lectura de los tanques.** En el registro, una sola celda tiene varios compartimientos, por ejemplo `C1:2500:GASOHOL 90 PLUS`. Una expresión regular separa la capacidad y el producto, y funciona igual en los tres formatos que usa el registro. Los 60 compartimientos con capacidad cero se excluyen.
3. **Homologación de productos.** El registro usa nombres comerciales, como «Gasohol 95 Plus», y la lista de precios usa seis códigos. Los llevamos a esos seis códigos; por ejemplo, 95 a 98 o PREMIUM es la gasolina premium.

*[Señalar la línea inferior]* Esta tercera es la que hace posible la constelación: sin homologar, las dos fuentes no podrían compartir la dimensión Producto."

### Diapositiva 11 · Carga y validación (50 s)
"El resultado de la carga: **1,061,834 precios** en FactPrecioDiario, **24,455 filas de oferta** y **0 hechos sin dimensión**.

`e06` no confía en la carga: vuelve a leer el CSV original y compara producto por producto. *[Señalar la tabla]* Los conteos de la fuente y del DW son idénticos en los seis productos. Además seguimos una fila concreta, la fila 16 del CSV, que tenía 4 precios, y aparece como 4 filas en el DW con los mismos valores. Resultado: **CONFORME**.

La carga vacía y recarga todo, así que es reproducible: siempre da lo mismo."

**Frase de pase:** "Con el Data Warehouse cargado y validado, Diogo nos muestra qué respondemos con estos datos: los indicadores, el análisis y los hallazgos."

---

## BLOQUE 3 · DIOGO ARANGO – Diapositivas 12 a 18 (7 min)

**Objetivo del bloque:** responder las seis preguntas con números y dejar claro qué decisiones se pueden tomar.

### Diapositiva 12 · Indicadores (1 min 20 s)
"Definimos siete indicadores; cuatro son **KPI**, marcados con estrella:
- **I2, la variación semanal**, para detectar cambios de tendencia.
- **I3, el coeficiente de variación**, que mide cuán distintos son los precios entre locales el mismo día.
- **I5, la tasa de atípicos.**
- **I6, la cobertura distrital** de la oferta.

Los otros tres son de apoyo: **I1**, el precio promedio; **I4**, la brecha entre el máximo y el mínimo en soles; e **I7**, la capacidad por tipo de titular.

Cada uno tiene su ficha en el informe: propósito, cálculo, fuente, periodicidad, dimensiones y la decisión que apoya.

Los implementamos dos veces con la misma lógica: como vistas en SQL y como medidas DAX en Power BI, y comprobamos que den lo mismo. Un detalle técnico importante: los porcentajes **no se promedian**. Al agregar se recalculan con sus conteos; por ejemplo, la tasa de atípicos es la suma de atípicos entre la suma de precios."

### Diapositiva 13 · Resultados de los indicadores (1 min)
"Esta tabla resume los siete indicadores por producto. Tres cosas destacan:
- **El GLP a granel es el producto menos homogéneo:** su coeficiente de variación es **11.49 %**, frente a 6.5 % a 8.2 % del resto.
- **El GNV y el GLP a granel** tienen la menor cobertura, 3.8 % y 28 % de los distritos, y la mayor tasa de atípicos, 3.26 % y 2.73 %.
- **En el GLP envasado**, casi la mitad de la capacidad está en manos de personas naturales: las personas jurídicas solo tienen el 53 %.

Y en la variación semanal, la premium es la que más subió en la última semana: **+1.58 %**."

### Diapositiva 14 · Análisis OLAP (1 min 20 s)
"Implementamos seis escenarios en `04_consultas_olap.sql`. Cada uno responde una pregunta con una operación OLAP distinta:
- **E1, para P1,** hace un corte en las gasolinas y navega de mes a semana con ROLLUP. Así vemos que el promedio mensual esconde que la premium subió en las últimas semanas.
- **E2** segmenta la dispersión por perfil del local, y **E3** es un pivote de los atípicos por mes: en el GLP a granel pasaron de 1.83 % en enero a 3.73 % en febrero.
- **E4** baja de macrorregión a departamento en el GLP a granel: 82 % de cobertura en Lima y Callao contra 11 % en el Sur.
- **E5** es un cubo con CUBE, que da todos los subtotales de capacidad por tipo de establecimiento y titular.
- **E6** es un drill-across: une los dos hechos por la dimensión compartida Producto para responder P6.

Verificamos la consistencia: las vistas suman los mismos 1,061,834 precios, 10,046 atípicos y 24,455 ofertas que los hechos."

### Diapositiva 15 · Precios (50 s)
"Este gráfico usa un índice, semana 1 igual a 100, para comparar productos de precios muy distintos:
- **Gasolinas:** estables en enero y desde la semana 7 suben: **+5.1 % la premium y +2.2 % la regular**.
- **GLP a granel:** bajó 2.5 % durante enero.
- **Diésel y GNV:** casi no se movieron."

### Diapositivas 16 y 17 · Hallazgos (2 min)
"Con todo esto llegamos a cinco hallazgos. Cada uno tiene su evidencia, la fuente de donde sale, la decisión que sugiere y su limitación.
1. **La subida de las gasolinas en febrero fue amplia.** Premium +5.1 % y regular +2.2 %, y Spark muestra que el 66 % de los locales terminó con un precio de premium más alto. Recomendamos un seguimiento semanal de I2. Limitación: son dos meses y la causa no está en los datos.
2. **El GLP a granel es el menos homogéneo, y de forma persistente.** Su CV es 11.49 % y el 25 % de sus locales estuvo siempre más de 10 % sobre la mediana. Proponemos priorizarlo en la revisión documental. No sabemos si la diferencia es por zona, porque los locales son anónimos.
3. **El GNV y el GLP a granel tienen poca cobertura**, sobre todo en el Sur y el Oriente. Conviene considerarlo en la planificación. El registro es de 2024.

*[Pasar a la diapositiva 17]*

4. **Los productos con menos oferta tienen más precios atípicos.** GNV y GLP a granel superan el 2.7 %, el resto está en 1 % o menos. Son solo seis productos, así que es una asociación, no una causa.
5. **En el GLP envasado pesan mucho las personas naturales:** 47 % de la capacidad. Eso pide otra estrategia de supervisión, para muchos titulares pequeños. La capacidad no equivale a ventas.

*[Señalar la nota al pie]* Como dice el caso, nada de esto prueba una irregularidad: sirve para priorizar revisiones."

### Diapositiva 18 · Conclusiones y recomendaciones (1 min)
"Concluimos cuatro cosas:
- Integrar por **Producto y Tiempo** permitió unir dos fuentes distintas **sin reidentificar** a los locales.
- El ETL con reglas y validación dio un **DW consistente**, y por eso los KPI son confiables.
- Los KPI muestran **qué cambia** (las gasolinas), **qué es menos homogéneo** (el GLP a granel) y **dónde falta oferta**.
- Spark aportó el análisis por local, pero **no era necesario** con este volumen; Imanol lo explica.

Y recomendamos:
- cargar nuevos meses con el mismo ETL para confirmar las tendencias;
- pedir a la fuente un nivel de ubicación del local;
- usar el dashboard para priorizar, siempre acompañado de revisión documental;
- programar el ETL y el refresco, y asignar los roles a usuarios reales."

**Frase de pase:** "Hasta aquí, qué hicimos y qué encontramos. Ahora Imanol nos muestra cómo funciona: la seguridad, Spark y toda la solución ejecutándose en vivo."

---

## BLOQUE 4 · IMANOL AYLLON – Diapositivas 19 a 25 (17 min)

**Objetivo del bloque:** demostrar que todo lo anterior es real y reproducible: se ejecuta desde cero, pieza por pieza y automatizado, y termina en el dashboard.

### Diapositiva 19 · Metadatos y seguridad (1 min)
"Antes de ejecutar, dos controles de la solución. Los metadatos se guardan en el propio SQL Server:
- la descripción de las 10 tablas y las 79 columnas está registrada como propiedades extendidas;
- una vista, `etl.vw_DiccionarioDatos`, genera el diccionario de datos que está en el anexo del informe;
- y el linaje: cada precio guarda el id de la fila de origen.

En seguridad creamos dos roles con **mínimo privilegio**:
- **El analista** lee el modelo, pero no el RUC, la razón social ni la bitácora del ETL.
- **El operador del ETL** es el único que puede escribir.

Lo probamos con un usuario de demostración: puede leer los precios, y se le deniega leer la razón social y borrar datos. Esa prueba la van a ver en vivo."

### Diapositiva 20 · Spark, ruta 2 (1 min)
"Esta es la ruta 2 de la arquitectura. Spark parte del **CSV original, no del DW**:
1. Cargamos el CSV en un DataFrame.
2. Aplicamos las mismas reglas del ETL con `stack`, `try_cast` y `row_number`, y marcamos los atípicos con el mismo criterio IQR. Las reglas vienen del mismo archivo, `reglas.py`, que usa el ETL.
3. Obtuvimos **exactamente los 1,061,834 precios y los 10,046 atípicos del DW**, producto por producto.
4. Registramos vistas temporales y les hicimos siete consultas en SparkSQL.

Además de los indicadores, Spark permite ver **a cada local en el tiempo**:
- **Premium:** el 66 % de los locales terminó con un precio más alto, así que la subida fue general.
- **GLP a granel:** 420 locales estuvieron más de 10 % sobre la mediana casi todos los días. Su dispersión es persistente, no ocasional."

### Diapositiva 21 · Spark calcula los indicadores (1 min)
"Esta es la salida de la ruta 2: **los indicadores**. Con SparkSQL calculamos I1 a I5 con la misma definición del DW:
- el promedio y la brecha sin atípicos;
- la variación semanal con `LAG` sobre las semanas;
- el coeficiente de variación por día;
- la tasa de atípicos.

Luego el notebook lee los mismos indicadores desde las vistas del DW y los cruza. **Coinciden en los 6 productos.** La única diferencia es de 0.01 en el GNV, por el redondeo diario de las vistas.

Los indicadores de oferta, I6 e I7, se quedan en el DW, porque dependen del registro y de la homologación que hace el ETL."

### Diapositiva 22 · ¿Era necesario Spark? (1 min)
"La guía pide responder esto con honestidad: **no era necesario**.
- Son unos 30 MB y menos de medio millón de filas, que caben en la memoria de una PC.
- SQL Server o pandas lo resuelven en segundos.
- En modo local, Spark incluso agrega costo: levanta una máquina virtual de Java y tarda en arrancar.

Spark sí convendría con la serie histórica completa, años de precios diarios con decenas de millones de filas, o con datos que llegan en flujo continuo. Ahí el mismo código se distribuiría en un clúster.

Su aporte real aquí: confirma los indicadores por una ruta independiente y agrega el análisis por local.

Ahora sí, lo ejecutamos todo en vivo."

### Diapositiva 23 · Demostración en vivo (unos 13 min, con la diapositiva 24 y Power BI)

El profesor pidió ver **toda la ejecución desde cero**. La demostración tiene dos partes:
- **Parte 1, pieza por pieza (unos 7 min):** se ejecuta a mano cada script en su herramienta (SSMS, consola y JupyterLab), en el orden de la arquitectura, para que se vea qué hace cada uno.
- **Parte 2, orquestación (unos 6 min, con el dashboard):** se ejecuta lo mismo otra vez desde cero, pero con un solo comando, `EJECUTAR_PIPELINE.bat`, que encadena los scripts, corre las dos rutas en paralelo, verifica el resultado y registra la corrida.

### Preparación (antes de la clase, no se dice)
- SQL Server encendido.
- **SSMS abierto** y conectado a `localhost`, con estos 4 archivos ya abiertos en pestañas, en este orden: `03_SQL/01_crear_dw.sql`, `03_vistas_analiticas.sql`, `05_seguridad_metadatos.sql` y `04_consultas_olap.sql`.
- **Anaconda Prompt** abierto en la carpeta del proyecto, con el entorno activado:
  ```
  conda activate etl_bi
  cd C:\Users\Imanol\Downloads\BDABD\Proyecto_Caso7_Combustibles
  ```
- **JupyterLab** abierto con `06_Spark/Spark_Caso7.ipynb` (`jupyter lab` desde el mismo Anaconda Prompt, en otra ventana).
- **Power BI Desktop ya abierto** con `05_BI/Dashboard_Caso7.pbip` (así no pide iniciar sesión en clase). Al final solo se pulsa **Actualizar**.
- Ensayar las dos partes el día anterior. `EJECUTAR_PIPELINE.bat` dura unos 3.5 minutos sin pausas y debe terminar con **VERIFICACIÓN · TODO CORRECTO**.
- Cerrar Word, Excel y otros programas pesados: el ETL y Spark usan bastante memoria.
- **Consola maximizada** para la parte 2: el monitor necesita ancho para los dos paneles.

---

### PARTE 1 · Pieza por pieza

"Primero vamos a ejecutar cada pieza por separado, en su herramienta, para que se vea qué hace cada una. Empezamos sin nada cargado."

**Ruta 1: CSV, ETL, DW**

| N.º | Dónde           | Qué ejecutar                                                                                                                   | Qué se ve                                                                                                        | Qué decir                                                                                                                                     |
| --- | --------------- | ------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Anaconda Prompt | `python -m pytest tests`                                                                                                       | `27 passed`                                                                                                      | "Antes de tocar datos, las 27 pruebas de las reglas de calidad."                                                                              |
| 2   | SSMS            | Pestaña `01_crear_dw.sql`, **Ejecutar** (F5)                                                                                   | Mensajes de creación; las tablas en 0 filas                                                                      | "El DW nace vacío: 6 dimensiones, 2 hechos y el esquema de control `etl`."                                                                    |
| 3   | Anaconda Prompt | `cd 04_ETL` y `python e02_probar_conexion.py`                                                                                  | La conexión a `DW_PreciosCombustibles`                                                                           | "Python se conecta con autenticación de Windows; no hay contraseñas en el código."                                                            |
| 4   | Anaconda Prompt | `python e01_diagnostico.py`                                                                                                    | Perfil de los CSV: vacíos, fuera de rango, duplicados                                                            | "Medimos la calidad de las fuentes antes de transformar."                                                                                     |
| 5   | Anaconda Prompt | `python e03_transformar_precios.py`                                                                                            | De 497,156 filas a 2,982,936 al despivotear, y 1,061,834 precios válidos                                         | "Extraemos y transformamos los precios: despivoteo, reglas RC-01 a RC-05 y marca de atípicos con IQR." (es el paso más largo, cerca de 1 min) |
| 6   | Anaconda Prompt | `python e04_transformar_registro.py`                                                                                           | Registro limpio y homologado                                                                                     | "El registro de hidrocarburos: homologamos productos y tanques y seudonimizamos a las personas naturales con SHA-256."                        |
| 7   | Anaconda Prompt | `python e05_cargar_dw.py`                                                                                                      | Filas cargadas por tabla: primero dimensiones, luego hechos                                                      | "Cargamos el DW: primero las dimensiones, después los hechos, y las incidencias en `etl.Incidencia`."                                         |
| 8   | Anaconda Prompt | `python e06_validar_carga.py` y luego `cd ..`                                                                                  | `RESULTADO: CONFORME`                                                                                            | "Conciliamos el DW con la fuente: conteos, claves y totales. Resultado CONFORME."                                                             |
| 9   | SSMS            | Pestaña `03_vistas_analiticas.sql`, F5. Después, en una consulta nueva: `SELECT TOP 10 * FROM dw.vw_IndicadoresPrecioSemanal;` | Las 4 vistas creadas y los indicadores por semana                                                                | "Los indicadores I1 a I7 quedan como vistas en el DW; el dashboard lee de aquí."                                                              |
| 10  | SSMS            | Pestaña `05_seguridad_metadatos.sql`, F5                                                                                       | El diccionario de datos y la prueba con `analista_demo`: lee precios y se le deniega la razón social y el DELETE | "Metadatos dentro de SQL Server y seguridad por roles."                                                                                       |
| 11  | SSMS            | Pestaña `04_consultas_olap.sql`, F5                                                                                            | Resultados de E1 a E6                                                                                            | "Las consultas OLAP: roll-up y drill-down en el tiempo y en la geografía, segmentación, pivote, cubo y drill-across entre los dos hechos."    |

**Ruta 2: CSV, Spark, indicadores**

| N.º | Dónde      | Qué ejecutar                                                        | Qué se ve                                                              | Qué decir                                                                                                  |
| --- | ---------- | ------------------------------------------------------------------- | ---------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| 12  | JupyterLab | `Spark_Caso7.ipynb`, menú **Run**, **Run All Cells** (unos 2.5 min) | Las celdas avanzando una por una                                       | "Ahora la segunda ruta: Spark lee el mismo CSV, no el DW."                                                 |
|     |            | Mientras corre, bajar por el notebook                               | Consulta 1: `1,061,834` precios válidos. Consulta 2: `10,046` atípicos | "Spark aplica las mismas reglas, porque las toma de `reglas.py`, y obtiene los mismos números que el ETL." |
|     |            |                                                                     | Consulta 3: I1 a I5 con SparkSQL                                       | "Los indicadores calculados con DataFrame y SparkSQL."                                                     |
|     |            |                                                                     | Consulta 7, al final: coinciden 6 de 6                                 | "Y comparamos con el DW: las dos rutas dan el mismo resultado en los 6 productos."                         |

"Así funciona cada pieza. Pero hacerlo a mano toma tiempo y depende de no olvidar ningún paso ni equivocarse de orden. Por eso lo automatizamos."

*[Antes de pasar a la parte 2, sin decirlo: en JupyterLab, menú **Kernel**, **Shut Down Kernel**, y cerrar la pestaña del notebook **sin guardar**. Así Spark libera la memoria para la corrida automática, y JupyterLab no choca con el notebook que el orquestador vuelve a escribir.]*

---

### PARTE 2 · Orquestación

"Ahora hacemos exactamente lo mismo, otra vez desde cero, pero con un solo comando. `ejecutar_pipeline.py` no tiene lógica propia: llama a los mismos scripts que acabamos de ver, corre las dos rutas en paralelo, verifica el resultado y deja registrada la corrida."

`EJECUTAR_PIPELINE.bat`, en la carpeta del proyecto:
- Ejecuta todo en orden y entre etapas **espera ENTER**, para poder explicarlas.
- Durante las rutas en paralelo la consola muestra un **monitor en vivo**: dos paneles lado a lado, **RUTA 1** (naranja:
  ETL y DW) y **RUTA 2** (morado: Spark), cada uno con el estado de sus pasos (pendiente, en curso, listo), el avance y sus últimas líneas.
- Al terminar abre solo el **reporte de la corrida** en el navegador.

Además agrega tres controles que a mano no tendríamos:
- **Antes de empezar**, las 27 pruebas automáticas de las reglas. Si una falla, el pipeline no sigue.
- **Durante**, un monitor con las dos rutas corriendo a la vez.
- **Al final**, 12 comprobaciones calculadas sobre el DW, que se guardan en tablas de control junto con la duración de cada paso. La cuarta página del dashboard las lee."

*[Doble clic en `EJECUTAR_PIPELINE.bat`]* "El DW se vuelve a crear vacío, así que todo lo que veamos sale de esta corrida."

**Etapa 1: pasos comunes (ENTER entre cada uno, unos 10 s en total)**

| Paso | Qué se ve | Qué decir |
|---|---|---|
| 0 · Entorno y pruebas | versiones de Python, SQL Server, Java y PySpark; `27 passed` | "Primero, el software y las 27 pruebas de las reglas. Si una falla, el pipeline no sigue." |
| 1 · Crear DW | `01_crear_dw.sql`: 10 tablas con 0 filas | "El DW nace vacío: 6 dimensiones, 2 hechos y el esquema de control." |
| 2 · Diagnóstico | perfil de los CSV: vacíos, fuera de rango, duplicados | "Antes de transformar medimos la calidad de las fuentes." |

**Etapa 2: las dos rutas en paralelo (un ENTER, unos 3 min)**

"Ahora, como en la arquitectura, el mismo CSV entra por dos caminos al mismo tiempo."

| Momento | Qué se ve en el monitor | Qué decir |
|---|---|---|
| Inicio | Dos paneles: RUTA 1 en el paso 3 (ETL) y RUTA 2 en el paso 7 (Spark) | "A la izquierda el ETL que carga el DW; a la derecha Spark, que lee el mismo CSV por su cuenta." |
| Primer minuto | En la ruta 1, e03 y e04 pasan a «listo»; en la ruta 2 avanza la barra de celdas | "Son los mismos scripts que ejecutamos a mano." Señalar en la ruta 2 `Precios válidos: 1,061,834` y `Atípicos marcados por Spark: 10,046`. |
| Spark espera | En la ruta 2: «Indicadores listos · espera a que termine la ruta 1» | "Spark ya hizo todo su trabajo; solo le falta comparar, y para eso necesita el DW terminado." |
| Fin de la ruta 1 | e05 y e06 en «listo» (CONFORME) y los pasos 4, 5 y 6 | "DW cargado y conciliado con la fuente; vistas, roles y OLAP listos." |
| Comparación | La ruta 2 termina | "Spark compara sus indicadores con los del DW." |

**Etapa 3: resultado**

| Qué se ve | Qué decir |
|---|---|
| **Hitos de las dos rutas** | "Aquí está lo importante de cada ruta: CONFORME, y Spark coincide con el DW en 6 de 6 productos." |
| **Resumen de la corrida** | "El ETL y Spark empezaron a la misma hora; todo tomó unos tres minutos y medio." |
| **VERIFICACIÓN · TODO CORRECTO** (12 en OK) | "Cada comprobación se calcula sobre el DW, no es un texto fijo." |
| Se abre el **reporte** en el navegador | *[Mostrar la línea de tiempo]* "Así quedó la corrida: las dos rutas en paralelo y la espera de Spark." |
| Paso 8 | *[ENTER. Volver a la PPT, diapositiva 24]* |

### Diapositiva 24 · Dashboard en Power BI (1 min, antes de pasar a Power BI)
"El último paso de la ruta 1 es el dashboard. Está en Power BI Desktop, tiene cuatro páginas y su fuente es el Data Warehouse: importa las tablas sin transformarlas en Power Query, porque todas las transformaciones están en el ETL.
- **Página 1:** responde P1 a P3, los precios.
- **Página 2:** responde P4 y P5, con un mapa del Perú por cobertura y una matriz para bajar de macrorregión a departamento.
- **Página 3:** cruza los dos hechos para P6.
- **Página 4, Calidad y operación:** muestra la corrida que acabamos de hacer.

Dos decisiones del modelo: la relación entre la oferta y el tiempo está **inactiva**, porque la oferta es una foto de 2024 y al filtrar fechas de 2026 se vaciaría; y **no se importan el RUC ni la razón social**."

*[Pasar a Power BI y pulsar **Actualizar** en la pestaña Inicio]* "El dashboard lee el DW que acabamos de cargar."

En Power BI, ya con los datos nuevos (usar el navegador de la banda superior; en edición, **Ctrl + clic**):
1. **Página 1:** abre con todos los productos; I1, I2 e I4 piden elegir uno. Elegir *Premium* en el segmentador: la tarjeta I2 muestra **+1.58 %** con «Subió en la semana 9 frente a la 8», en rojo, y su minitendencia. En el gráfico de I3, la premium queda **resaltada** entre los 6 productos.
2. **Página 2:** abre con el GLP envasado, que tiene oferta en casi todo el país (cobertura 85 %). Cambiar a *GLP granel* y mostrar el **mapa**: "Lima y Callao en azul oscuro, el sur y el oriente casi blancos". En la matriz, expandir *Sur* con el **+** (drill-down). Luego **clic derecho en un departamento, Obtener detalles, Detalle del departamento**: muestra sus distritos. Volver con el navegador.
3. **Página 3:** **pasar el mouse por un punto** del gráfico: aparece la ficha del producto con I1 a I6. Señalar la tabla con colores: "más oscuro, más dispersión o más atípicos".
4. **Página 4, Calidad y operación:** "Pipeline verificado · 12 de 12", con la hora de **la corrida que acabamos de hacer**.
5. Pulsar **Restablecer filtros** (en edición, Ctrl + clic) para dejar todo como al inicio.

### Si algo falla (no se dice)
- **En la parte 1:** si un script falla, leer el mensaje, corregir y volver a ejecutar solo ese script; los anteriores no se repiten. Si no se resuelve rápido, pasar directo a la parte 2, que hace todo desde cero.
- **En SSMS**, si una pestaña muestra un «error de nivel de transporte» o de conexión, pulsar **F5 otra vez**. Pasa porque `01_crear_dw.sql` cierra las conexiones abiertas a la base al recrearla; la segunda vez se reconecta sola.
- Si JupyterLab avisa que el notebook **cambió en el disco**, elegir **Revert** (cargar el del disco), nunca sobrescribir.
- **En la parte 2:** el script se detiene, muestra el resumen con el paso en ERROR y dice cómo retomar. Corregir y ejecutar en una consola:
  `EJECUTAR_PIPELINE.bat --desde N`.
- Si la laptop va lenta con las dos rutas a la vez: `EJECUTAR_PIPELINE.bat --secuencial`.
- Si el monitor se ve desordenado (consola muy angosta): maximizar la ventana o usar `EJECUTAR_PIPELINE.bat --simple`.
- Si Power BI no conecta: mostrar la diapositiva 24, las capturas del informe (Capítulo X) y el reporte HTML.
- Si falta tiempo:
  - En la parte 1, no ejecutar el notebook de Spark: mostrarlo ya ejecutado (tiene guardados los resultados de la última corrida) y bajar por las consultas 1, 2, 3 y 7.
  - En la parte 2, `EJECUTAR_PIPELINE.bat --hasta 6 --secuencial` deja fuera a Spark, porque ya se vio en la parte 1.

### Diapositiva 25 · Cierre (20 s)
"Con esto mostramos la solución completa: desde los archivos de OSINERGMIN hasta el dashboard y la extensión con Spark, ejecutada desde cero y verificada. Muchas gracias. Quedamos atentos a sus preguntas."

---

## Preguntas probables del profesor (todos deben leerlas)

Además de las del guion de T2:

| Pregunta | Respuesta |
|---|---|
| ¿Por qué esos 4 son KPI y los otros no? | "Porque resumen el estado del mercado y sobre ellos se decide qué revisar. I1, I4 e I7 explican o complementan a los KPI." |
| ¿Por qué no promedian los porcentajes? | "Porque un promedio de porcentajes pesa igual a grupos de distinto tamaño. Recalculamos con los conteos: atípicos entre precios." |
| ¿Por qué el precio promedio excluye los atípicos? | "Para que unos pocos valores extremos no distorsionen el nivel ni la dispersión. Los atípicos se cuentan aparte en I5." |
| ¿Qué es un drill-across? | "Combinar dos hechos a través de una dimensión que comparten; aquí, Producto. Es posible gracias a la constelación." |
| ¿Por qué la relación de la oferta con el tiempo está inactiva? | "La oferta es una foto de junio de 2024. Si estuviera activa, al filtrar fechas de 2026 desaparecería toda la oferta." |
| ¿El dashboard usa Power Query para transformar? | "No. Solo importa las tablas del DW; todas las transformaciones están en el ETL, como pide la guía." |
| ¿Dónde están los metadatos? | "En el propio SQL Server, como propiedades extendidas, y la vista `etl.vw_DiccionarioDatos` los devuelve. El diccionario del informe sale de ahí." |
| ¿Cómo comprobaron que Spark da lo correcto? | "Spark obtuvo los mismos 1,061,834 precios y 10,046 atípicos del DW (Consultas 1 y 2), y sus indicadores I1 a I5 coinciden con los del DW en los 6 productos (Consulta 7)." |
| ¿Por qué Spark lee el CSV y no el DW? | "Porque es una ruta independiente, como en el esquema de la arquitectura. Si leyera el DW, solo repetiría lo mismo; al partir del CSV, sirve también para validar el ETL." |
| ¿Por qué Spark no calcula I6 e I7? | "Salen del Registro de Hidrocarburos y necesitan la homologación de tanques y productos y la jerarquía geográfica, que resuelven el ETL y las dimensiones. Spark se centró en los precios, que es el conjunto grande." |
| ¿Por qué `percentile` para los atípicos y `percentile_approx` para la mediana? | "Para los atípicos usamos el exacto, porque debía dar los mismos 10,046 del ETL. Para la mediana del análisis por local basta el aproximado, que es más eficiente." |
| ¿Cómo saben que las reglas funcionan? | "Con 27 pruebas automáticas (pytest) que arman filas de ejemplo con cada caso: fecha inválida, precio fuera de rango, duplicado, atípico. Se ejecutan en el paso 0 de cada corrida. Una de ellas encontró un error real: si un archivo no tuviera ningún precio válido, el ETL fallaba; lo corregimos." |
| ¿Cómo evitan que el ETL y Spark apliquen reglas distintas? | "Los rangos y el factor IQR están en un solo archivo, `reglas.py`, que importan los dos. Hay una prueba que verifica que Spark no tenga su propia copia." |
| ¿Por qué el paralelo ahorra poco? | "Las dos rutas compiten por el mismo procesador. Medimos la corrida y ajustamos lo que sí ayudaba: guardar en caché los resultados de Spark y dejar la comparación con el DW al final. Pasó de 4.5 a 3.5 minutos." |
| ¿De dónde salen los datos de la página de calidad? | "Del esquema `etl` del DW: las incidencias que registra el ETL y las tablas `EjecucionPipeline` y `VerificacionPipeline`, que llena el script al terminar. De las incidencias no importamos los valores originales de las filas." |
| ¿Cómo hicieron el mapa sin internet? | "Es una imagen SVG que arma una medida DAX: guardamos los contornos de los 25 departamentos (límites del INEI, simplificados) y la medida pinta cada uno según su cobertura. Así no depende de internet ni de activar los mapas de Power BI, y responde a los segmentadores como cualquier visual." |
| ¿Qué es la ficha que aparece al pasar el mouse? | "Una página de información sobre herramientas: Power BI la muestra con el contexto del punto que señala el mouse, en este caso los indicadores I1 a I6 de ese producto." |
| ¿Qué hace `ejecutar_pipeline.py`? | "Ejecuta los mismos scripts del proyecto: el SQL con sqlcmd, el ETL con Python y el notebook de Spark. No tiene lógica de negocio; los encadena, corre las dos rutas en paralelo, verifica el resultado y registra la corrida." |
| ¿Por qué Spark espera a la ruta 1 para comparar? | "Porque necesita el DW terminado. Además, si leía las vistas mientras el paso de seguridad registraba los metadatos, SQL Server producía un interbloqueo; lo vimos en una prueba y lo resolvimos sincronizando las rutas." |
| ¿Cuánto se gana con el paralelo? | "Poco tiempo: unos 20 a 30 segundos, porque las dos rutas compiten por el mismo procesador. La razón principal es que el pipeline refleje la arquitectura: dos caminos independientes desde el mismo CSV." |
| ¿Qué es percentile_approx? | "Una mediana aproximada que Spark calcula de forma distribuida. Con este volumen la diferencia con la exacta es despreciable." |
| ¿Por qué el GLP a granel tiene tanta dispersión? | "Los datos no lo explican porque los locales no tienen ubicación. Puede deberse a costos de transporte o a la zona. Por eso lo proponemos para revisión, no como conclusión." |
| ¿Qué harían con más tiempo? | "Cargar más meses, pedir a la fuente un nivel de ubicación del local y programar el ETL y el refresco del dashboard." |

---

## Lista de verificación el día de la exposición

- [ ] SQL Server encendido
- [ ] Parte 1 ensayada: SSMS con los 4 archivos SQL abiertos, Anaconda Prompt con `etl_bi` activado y JupyterLab con el notebook de Spark
- [ ] `EJECUTAR_PIPELINE.bat` ensayado el día anterior (termina con VERIFICACIÓN · TODO CORRECTO)
- [ ] Power BI abierto con `Dashboard_Caso7.pbip` (tras actualizar, el subtítulo de la página 1 dice «1,061,834 precios de 8,612 locales anónimos»)
- [ ] JupyterLab con `Spark_Caso7.ipynb` abierto, como respaldo
- [ ] Informe final y PPT final (25 diapositivas) en la laptop y en una memoria USB
- [ ] Cada integrante ensayó su bloque y su frase de pase
- [ ] Cada integrante leyó la tabla de preguntas probables
