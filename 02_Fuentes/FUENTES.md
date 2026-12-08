# Fuentes de datos

Ambas fuentes son publicadas por OSINERGMIN en la Plataforma Nacional de Datos Abiertos del Perú bajo la
licencia **Open Data Commons Attribution (ODC-BY)**, que permite su uso y redistribución citando la fuente.

## 1. Lista de Precios de combustibles, diaria (`precios/`)

- **Entidad:** OSINERGMIN – Gerencia de Sistemas y Tecnologías de la Información
- **Enlace:** https://www.datosabiertos.gob.pe/dataset/lista-de-precios-de-combustibles-diaria-reconstruida-partir-de-los-precios-actualizados
- **Archivos:**
  - `precios_combustibles_anonimizados_20260301_part1.csv` (497,156 filas, separador coma, UTF-8)
  - `Diccionario de datos_Precios_Combustible.xlsx`
  - `Metadatos Lista de precios_Combustible_6_0.docx`
- **Periodo:** precios vigentes del 01/01/2026 al 28/02/2026 (corte 01/03/2026)
- **Descarga:** 18/10/2026
- **Restricción:** el código del local de venta (`ANON_CO_LOCAL_VENTA`) está anonimizado y no trae ubicación.

## 2. Registro de Hidrocarburos Líquidos (`registro/`)

- **Entidad:** OSINERGMIN
- **Enlace:** https://www.datosabiertos.gob.pe/dataset/registro-de-hidrocarburos-l%C3%ADquidos-osinergmin-0
- **Archivos:** se usan 8 de las 29 categorías publicadas (separador punto y coma, UTF-8):

  | Archivo | Establecimientos |
  |---|---|
  | `12EESS con GLP y GNV_1.csv` | 206 |
  | `13EESS con GNV_1.csv` | 34 |
  | `14Estaciones de Servicio con Gasocentro de GLP_1.csv` | 1,350 |
  | `15Gasocentros_1.csv` | 87 |
  | `16Grifos Flotantes_1.csv` | 160 |
  | `17Grifos Rurales con almacenamiento en Cilindros_1.csv` | 612 |
  | `18Grifos y Estaciones de Servicios_1.csv` | 3,429 |
  | `25Locales de Venta de GLP_1.csv` | 5,794 |

- **Actualización de los datos:** 27/06/2024
- **Descarga:** 24/10/2026
- **Restricción:** contiene datos personales (RUC y nombres de personas naturales, representantes y
  direcciones). El ETL los seudonimiza o no los carga.

Para obtener los archivos, basta con abrir cada enlace y descargar los recursos indicados.
