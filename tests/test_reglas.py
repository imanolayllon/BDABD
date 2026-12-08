"""
Pruebas automáticas de las reglas de calidad y transformaciones del ETL.
Uso (entorno etl_bi, en la carpeta del proyecto):  python -m pytest -q
Cada prueba arma unas pocas filas a mano con el caso a revisar; no lee los CSV reales ni el DW.
"""
import json
from pathlib import Path

import pandas as pd
import pytest

import reglas
from e03_transformar_precios import transformar
from e04_transformar_registro import homologar, leer_compartimientos, seudonimo

BASE = Path(__file__).resolve().parent.parent
PRODUCTOS = list(reglas.COLUMNAS_PRODUCTO)


def fila(id_, fecha, local, **precios):
    """Una fila del CSV de precios: todo como texto, vacío si el local no vende el producto."""
    base = {"id": str(id_), "fe_eval": fecha, "ANON_CO_LOCAL_VENTA": local}
    base.update({p: precios.get(p) for p in PRODUCTOS})
    return base


def correr(*filas):
    limpio, incidencias = transformar(pd.DataFrame(list(filas)))
    return limpio, incidencias


# ------------------------------------------------------------------ una sola fuente de reglas
def test_config_usa_las_mismas_reglas():
    import config
    assert config.RANGO_VALIDO is reglas.RANGO_VALIDO
    assert config.FACTOR_IQR == reglas.FACTOR_IQR


def test_spark_importa_las_reglas_compartidas():
    """El notebook de Spark no debe definir su propia copia de los rangos."""
    cuaderno = json.loads((BASE / "06_Spark" / "Spark_Caso7.ipynb").read_text(encoding="utf-8"))
    codigo = "\n".join("".join(c["source"]) for c in cuaderno["cells"] if c["cell_type"] == "code")
    assert "from reglas import" in codigo
    assert "RANGO_VALIDO = {" not in codigo


def test_celdas_de_spark_compilan():
    """Detecta un error de sintaxis en el notebook antes de arrancar Spark (que tarda en iniciar)."""
    import ast
    cuaderno = json.loads((BASE / "06_Spark" / "Spark_Caso7.ipynb").read_text(encoding="utf-8"))
    for i, celda in enumerate(cuaderno["cells"]):
        if celda["cell_type"] == "code":
            ast.parse("".join(celda["source"]), filename=f"celda {i + 1}")


def test_comparacion_con_el_dw_es_la_ultima_consulta():
    """La única celda que lee el DW va al final, para que Spark adelante todo lo demás en paralelo con el ETL."""
    cuaderno = json.loads((BASE / "06_Spark" / "Spark_Caso7.ipynb").read_text(encoding="utf-8"))
    codigo = ["".join(c["source"]) for c in cuaderno["cells"] if c["cell_type"] == "code"]
    posicion = next(i for i, s in enumerate(codigo) if "CONEXION_DW" in s)
    assert not any("spark.sql(" in s for s in codigo[posicion + 1:])


# ------------------------------------------------------------------ e03: precios
def test_despivoteo_una_fila_por_producto_informado():
    limpio, _ = correr(fila(1, "20260105", "L1", g_premium="15.5", diesel="14.2"))
    assert sorted(limpio["CodigoProducto"]) == ["DIESEL", "G_PREMIUM"]


def test_rc01_fecha_invalida_se_excluye():
    limpio, inc = correr(fila(1, "2026-13-45", "L1", g_premium="15"), fila(2, "20260105", "L1", g_premium="15"))
    assert list(limpio["IdOrigen"]) == ["2"]
    assert (inc["Regla"] == "RC-01").sum() == 1


def test_rc02_vacio_no_es_incidencia_pero_texto_si():
    limpio, inc = correr(fila(1, "20260105", "L1", g_premium="abc", gnv=None))
    assert limpio.empty
    assert list(inc["Regla"]) == ["RC-02"]          # el vacío de GNV no genera incidencia


@pytest.mark.parametrize("producto,precio,valido", [
    ("g_premium", "200", False), ("g_premium", "4.99", False), ("g_premium", "15.30", True),
    ("gnv", "1.80", True), ("gnv", "18", False), ("glp_e", "48", True), ("glp_e", "4.8", False),
])
def test_rc03_rango_por_producto(producto, precio, valido):
    limpio, inc = correr(fila(1, "20260105", "L1", **{producto: precio}))
    assert len(limpio) == (1 if valido else 0)
    assert ((inc["Regla"] == "RC-03").sum() == 0) == valido


def test_rc04_duplicado_conserva_el_primero():
    limpio, inc = correr(fila(7, "20260105", "L1", diesel="14.0"), fila(9, "20260105", "L1", diesel="14.5"))
    assert list(limpio["IdOrigen"]) == ["7"]
    assert (inc["Regla"] == "RC-04").sum() == 1


def test_rc05_atipico_se_marca_y_no_se_elimina():
    precios = ["15.0", "15.1", "15.2", "15.3", "15.1", "30.0"]
    limpio, inc = correr(*[fila(i, "20260105", f"L{i}", g_regular=p) for i, p in enumerate(precios)])
    assert len(limpio) == 6                                   # se conservan todos
    marcados = limpio.loc[limpio["EsAtipico"] == 1, "Precio"].tolist()
    assert marcados == [30.0]
    assert (inc["Regla"] == "RC-05").sum() == 1


def test_rc05_se_calcula_por_producto_y_dia():
    """Un precio alto en un día en que todos están altos no es atípico."""
    limpio, _ = correr(*[fila(i, "20260106", f"L{i}", g_regular=p) for i, p in enumerate(["30", "30.1", "29.9", "30.2"])],
                       *[fila(10 + i, "20260105", f"L{i}", g_regular=p) for i, p in enumerate(["15", "15.1", "14.9", "15.2"])])
    assert limpio["EsAtipico"].sum() == 0


# ------------------------------------------------------------------ e04: registro
def test_lectura_de_compartimientos():
    assert leer_compartimientos("C1:2500:GASOHOL 90 PLUS C2:1000:DIESEL B5") == [
        (2500.0, "GASOHOL 90 PLUS"), (1000.0, "DIESEL B5")]
    assert leer_compartimientos(None) == []


@pytest.mark.parametrize("nombre,codigo", [
    ("GASOHOL 95 PLUS", "G_PREMIUM"), ("Gasohol Premium", "G_PREMIUM"), ("GASOHOL 90 PLUS", "G_REGULAR"),
    ("DIESEL B5 S-50", "DIESEL"), ("Diésel B5", "DIESEL"), ("GAS LICUADO DE PETROLEO", "GLP_G"),
    ("GLP", "GLP_G"), ("KEROSENE", None),
])
def test_homologacion_de_productos(nombre, codigo):
    assert homologar(nombre) == codigo


def test_seudonimo_determinista_e_irreversible():
    a, b = seudonimo("10456789012"), seudonimo("10456789012")
    assert a == b and a.startswith("PN_")
    assert "10456789012" not in a
    assert seudonimo("10456789013") != a
