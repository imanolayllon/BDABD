"""
Reglas de calidad compartidas: una sola fuente para las dos rutas de la arquitectura.

La usan el diagnóstico (e01), el ETL en pandas (e03, e06) y la extensión con Spark (Spark_Caso7.ipynb).
Si una regla cambia aquí, cambia en todas partes y las dos rutas no pueden desalinearse.
No tiene dependencias ni efectos al importarse.
"""

# RC-03: fuera de este rango el precio es físicamente imposible (error de digitación)
RANGO_VALIDO = {
    "G_PREMIUM": (5, 40), "G_REGULAR": (5, 40), "DIESEL": (5, 40),
    "GNV": (0.5, 5), "GLP_G": (2, 15), "GLP_E": (20, 120),
}

# RC-05: atípico de Tukey dentro del mismo producto y día: fuera de [Q1 - k·IQR, Q3 + k·IQR]
FACTOR_IQR = 1.5

# Columnas de producto del CSV de precios -> código de negocio
COLUMNAS_PRODUCTO = {"g_premium": "G_PREMIUM", "g_regular": "G_REGULAR", "diesel": "DIESEL",
                     "gnv": "GNV", "glp_g": "GLP_G", "glp_e": "GLP_E"}
