"""Configuración común del ETL: rutas, conexión y reglas del negocio."""
from pathlib import Path
import secrets
import unicodedata

from sqlalchemy import create_engine

BASE = Path(__file__).resolve().parent.parent
DIR_PRECIOS = BASE / "02_Fuentes" / "precios"
DIR_REGISTRO = BASE / "02_Fuentes" / "registro"
DIR_STAGING = BASE / "04_ETL" / "staging"
DIR_EVIDENCIAS = BASE / "07_Evidencias"
DIR_STAGING.mkdir(exist_ok=True)

CSV_PRECIOS = DIR_PRECIOS / "precios_combustibles_anonimizados_20260301_part1.csv"

# Autenticación de Windows: no hay usuarios ni contraseñas en el código
SERVIDOR = "localhost"
BASE_DATOS = "DW_PreciosCombustibles"
DRIVER = "ODBC Driver 18 for SQL Server"


def conectar():
    url = (f"mssql+pyodbc://@{SERVIDOR}/{BASE_DATOS}"
           f"?driver={DRIVER.replace(' ', '+')}&trusted_connection=yes&TrustServerCertificate=yes")
    return create_engine(url, fast_executemany=True)


# código: (nombre, familia, presentación, unidad de precio, unidad de capacidad)
PRODUCTOS = {
    "G_PREMIUM": ("Gasolina o gasohol premium", "Gasolinas", "Granel", "S/ por galón", "galones"),
    "G_REGULAR": ("Gasolina o gasohol regular", "Gasolinas", "Granel", "S/ por galón", "galones"),
    "DIESEL":    ("Diésel B5 S-50", "Diésel", "Granel", "S/ por galón", "galones"),
    "GNV":       ("Gas natural vehicular", "Gas natural", "Granel", "S/ por m3", "litros"),
    "GLP_G":     ("GLP a granel", "GLP", "Granel", "S/ por galón", "galones"),
    "GLP_E":     ("GLP envasado (balón 10 kg)", "GLP", "Envasado", "S/ por balón", "kg"),
}

# RC-03 y RC-05: las reglas se definen una sola vez en reglas.py (también las usa Spark)
from reglas import COLUMNAS_PRODUCTO, FACTOR_IQR, RANGO_VALIDO  # noqa: E402,F401

# Las 8 categorías del registro que venden al público: archivo -> (categoría, grupo de tipo)
ARCHIVOS_REGISTRO = {
    "12EESS con GLP y GNV_1.csv": ("EESS con GLP y GNV", "Estación mixta (CL/GLP/GNV)"),
    "13EESS con GNV_1.csv": ("EESS con GNV", "Estación con GNV"),
    "14Estaciones de Servicio con Gasocentro de GLP_1.csv": ("Estaciones de Servicio con Gasocentro de GLP", "Estación con GLP"),
    "15Gasocentros_1.csv": ("Gasocentros", "Gasocentro"),
    "16Grifos Flotantes_1.csv": ("Grifos Flotantes", "Grifo flotante"),
    "17Grifos Rurales con almacenamiento en Cilindros_1.csv": ("Grifos Rurales con almacenamiento en Cilindros", "Grifo rural"),
    "18Grifos y Estaciones de Servicios_1.csv": ("Grifos y Estaciones de Servicios", "Grifo / estación de servicio"),
    "25Locales de Venta de GLP_1.csv": ("Locales de Venta de GLP", "Local de venta de GLP"),
}

MACRORREGION = {
    "LIMA": "Lima y Callao", "CALLAO": "Lima y Callao", "PROV. CONST. DEL CALLAO": "Lima y Callao",
    "TUMBES": "Norte", "PIURA": "Norte", "LAMBAYEQUE": "Norte", "LA LIBERTAD": "Norte",
    "CAJAMARCA": "Norte", "ANCASH": "Norte", "AMAZONAS": "Norte",
    "HUANUCO": "Centro", "PASCO": "Centro", "JUNIN": "Centro", "HUANCAVELICA": "Centro",
    "ICA": "Centro", "AYACUCHO": "Centro",
    "AREQUIPA": "Sur", "MOQUEGUA": "Sur", "TACNA": "Sur", "PUNO": "Sur", "CUSCO": "Sur", "APURIMAC": "Sur",
    "LORETO": "Oriente", "UCAYALI": "Oriente", "SAN MARTIN": "Oriente", "MADRE DE DIOS": "Oriente",
}

# La sal impide revertir los seudónimos probando RUC. sal.txt NO se entrega ni se publica.
_ARCHIVO_SAL = BASE / "04_ETL" / "sal.txt"
if not _ARCHIVO_SAL.exists():
    _ARCHIVO_SAL.write_text(secrets.token_hex(16), encoding="utf-8")
SAL = _ARCHIVO_SAL.read_text(encoding="utf-8").strip()


def limpiar(texto):
    """Mayúsculas y espacios uniformes, conservando tildes y Ñ."""
    if texto is None or texto != texto:
        return ""
    return " ".join(str(texto).upper().split())


def normalizar(texto):
    """Mayúsculas, sin tildes y con espacios uniformes (para comparar textos)."""
    if texto is None or texto != texto:
        return ""
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode("ascii")
    return " ".join(texto.upper().split())
