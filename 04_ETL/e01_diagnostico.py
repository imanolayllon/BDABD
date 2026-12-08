"""Paso 2 - Diagnóstico de calidad de las fuentes (no las modifica). Salida: 07_Evidencias/diagnostico_calidad.txt"""
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
CSV_PRECIOS = BASE / "02_Fuentes" / "precios" / "precios_combustibles_anonimizados_20260301_part1.csv"
DIR_REGISTRO = BASE / "02_Fuentes" / "registro"
SALIDA = BASE / "07_Evidencias" / "diagnostico_calidad.txt"

PRODUCTOS = ["g_premium", "g_regular", "diesel", "gnv", "glp_g", "glp_e"]

from reglas import COLUMNAS_PRODUCTO, FACTOR_IQR
from reglas import RANGO_VALIDO as RANGO_POR_CODIGO

# Mismos rangos del ETL, con las claves en minúscula como las columnas del CSV
RANGO_VALIDO = {columna: RANGO_POR_CODIGO[codigo] for columna, codigo in COLUMNAS_PRODUCTO.items()}

lineas = []


def informe(texto=""):
    print(texto)
    lineas.append(str(texto))


informe("=" * 70)
informe("FUENTE 1: LISTA DE PRECIOS DE COMBUSTIBLES (OSINERGMIN)")
informe("=" * 70)

precios = pd.read_csv(CSV_PRECIOS, dtype=str)            # todo como texto: la lectura no altera ningún valor
informe(f"Filas: {len(precios):,}   Columnas: {len(precios.columns)}")
informe(f"Columnas: {list(precios.columns)}")

fechas = pd.to_datetime(precios["fe_eval"], format="%Y%m%d", errors="coerce")
informe(f"Periodo (fe_eval): {fechas.min():%d/%m/%Y} al {fechas.max():%d/%m/%Y}  ({fechas.dt.date.nunique()} días)")
informe(f"Fechas con formato inválido: {fechas.isna().sum()}")
informe(f"Locales distintos (ANON_CO_LOCAL_VENTA): {precios['ANON_CO_LOCAL_VENTA'].nunique():,}")
informe(f"Filas sin código de local: {precios['ANON_CO_LOCAL_VENTA'].isna().sum()}")

dup_total = precios.drop(columns="id").duplicated().sum()
dup_clave = precios.duplicated(subset=["fe_eval", "ANON_CO_LOCAL_VENTA"]).sum()
informe(f"Filas duplicadas exactas (sin contar id): {dup_total}")
informe(f"Duplicados de clave (mismo local y mismo día): {dup_clave}")

informe("\nCompletitud y rangos por producto:")
informe(f"{'producto':<10}{'con precio':>12}{'vacíos':>10}{'% vacío':>9}{'no numér.':>10}"
        f"{'mínimo':>9}{'mediana':>9}{'máximo':>9}{'fuera rango':>12}{'atípicos IQR':>13}")
for p in PRODUCTOS:
    texto = precios[p]
    valor = pd.to_numeric(texto, errors="coerce")
    no_numerico = (texto.notna() & valor.isna()).sum()
    lo, hi = RANGO_VALIDO[p]
    fuera = ((valor < lo) | (valor > hi)).sum()
    q1, q3 = valor.quantile([0.25, 0.75])
    iqr = q3 - q1
    atipicos = ((valor < q1 - FACTOR_IQR * iqr) | (valor > q3 + FACTOR_IQR * iqr)).sum()
    informe(f"{p:<10}{valor.notna().sum():>12,}{valor.isna().sum():>10,}{valor.isna().mean():>9.1%}"
            f"{no_numerico:>10}{valor.min():>9.2f}{valor.median():>9.2f}{valor.max():>9.2f}{fuera:>12}{atipicos:>13,}")

sin_ningun_precio = precios[PRODUCTOS].isna().all(axis=1).sum()
informe(f"\nFilas sin ningún precio: {sin_ningun_precio}")

informe("\n" + "=" * 70)
informe("FUENTE 2: REGISTRO DE HIDROCARBUROS (OSINERGMIN, act. 27/06/2024)")
informe("=" * 70)

total = 0
for archivo in sorted(DIR_REGISTRO.glob("*.csv")):
    reg = pd.read_csv(archivo, sep=";", dtype=str, encoding="utf-8")
    total += len(reg)
    informe(f"\n--- {archivo.name}")
    informe(f"Filas: {len(reg):,}   Columnas: {len(reg.columns)}")

    informe(f"CODIGO OSINERGMIN duplicados: {reg['CODIGO OSINERGMIN'].duplicated().sum()}"
            f"   vacíos: {reg['CODIGO OSINERGMIN'].isna().sum()}")

    ruc = reg["RUC"].str.strip()
    ruc_invalido = (ruc.notna() & ~ruc.str.fullmatch(r"\d{11}", na=False)).sum()
    persona_natural = ruc.str.startswith("10", na=False).sum()
    informe(f"RUC vacíos: {ruc.isna().sum()}   RUC sin 11 dígitos: {ruc_invalido}"
            f"   RUC de persona natural (empieza en 10): {persona_natural}")

    vacios = {c: int(reg[c].isna().sum()) for c in ["DEPARTAMENTO", "PROVINCIA", "DISTRITO", "TIPO DE ESTABLECIMIENTO"]}
    informe(f"Vacíos en ubicación/tipo: {vacios}")

    emision = pd.to_datetime(reg["FEC. EMISION"], dayfirst=True, errors="coerce")
    informe(f"FEC. EMISION: {emision.min():%d/%m/%Y} al {emision.max():%d/%m/%Y}   inválidas: {emision.isna().sum()}")
    informe(f"TÉRMINO DE VIGENCIA (valores más comunes): {reg['TÉRMINO DE VIGENCIA'].value_counts().head(3).to_dict()}")

    tanques = [c for c in reg.columns if c.startswith(("TANQUE", "ALMACENAMIENTO"))]
    if tanques:
        ejemplo = reg[tanques[0]].dropna().head(2).tolist()
        informe(f"Columnas de tanque: {len(tanques)}   ejemplo de formato: {ejemplo}")

informe(f"\nTotal de establecimientos en las 8 categorías: {total:,}")

SALIDA.write_text("\n".join(lineas), encoding="utf-8")
print(f"\nDiagnóstico guardado en: {SALIDA}")
