"""
Paso 4.3 - Transformación del Registro de Hidrocarburos (8 categorías)
Salida: staging/oferta_limpia.csv (establecimiento x producto) y staging/incidencias_registro.csv
Las funciones de transformación también las ejecutan las pruebas automáticas (tests/test_reglas.py).
"""
import hashlib
import re

import pandas as pd

from config import ARCHIVOS_REGISTRO, DIR_REGISTRO, DIR_STAGING, MACRORREGION, SAL, limpiar, normalizar

# Un compartimiento es "capacidad:producto"; puede venir precedido por "C1:" o por "n:"
PATRON_COMPARTIMIENTO = re.compile(r"(\d+(?:\.\d+)?):([^:,]+?)(?=\s+C\d+:|,|$)")


def leer_compartimientos(texto):
    """TRANSFORMACIÓN 2: 'C1:2500:GASOHOL 90 PLUS C2:1000:DIESEL B5' -> [(2500.0, 'GASOHOL 90 PLUS'), (1000.0, 'DIESEL B5')]"""
    if not isinstance(texto, str) or texto.strip().lower() == "nan":
        return []
    return [(float(cap), prod.strip()) for cap, prod in PATRON_COMPARTIMIENTO.findall(texto.strip())]


def homologar(nombre):
    """TRANSFORMACIÓN 3: nombre comercial del registro -> uno de los 6 códigos de la lista de precios."""
    n = normalizar(nombre)
    if "GAS LICUADO" in n or re.search(r"\bGLP\b", n):
        return "GLP_G"
    if "DIESEL" in n or n.startswith("DB"):
        return "DIESEL"
    if "GASOHOL" in n or "GASOLINA" in n:
        if "PREMIUM" in n or re.search(r"\b(95|96|97|98)\b", n):
            return "G_PREMIUM"
        if "REGULAR" in n or re.search(r"\b(84|90)\b", n):
            return "G_REGULAR"
    return None


def seudonimo(ruc):
    """RC-08: SHA-256 con sal. El mismo documento siempre da el mismo seudónimo, pero no se puede revertir."""
    return "PN_" + hashlib.sha256((SAL + ruc).encode("utf-8")).hexdigest()[:40]


def numero(texto):
    valor = pd.to_numeric(texto, errors="coerce")
    return 0.0 if pd.isna(valor) else float(valor)


def main():
    filas, incidencias = [], []
    codigos_vistos = set()

    for archivo, (categoria, grupo) in ARCHIVOS_REGISTRO.items():
        reg = pd.read_csv(DIR_REGISTRO / archivo, sep=";", dtype=str, encoding="utf-8")
        col_tanques = [c for c in reg.columns if c.startswith(("TANQUE", "ALMACENAMIENTO"))]
        col_gnv = next((c for c in reg.columns if c.startswith("CAP.TOTAL GNV")), None)
        col_glp_cil = next((c for c in reg.columns if c.startswith("GLP EN CILINDROS") or c.startswith("CAP.AUTORIZADA GLP")), None)
        print(f"{archivo:<58} {len(reg):>6,} establecimientos")

        for _, r in reg.iterrows():
            codigo = limpiar(r["CODIGO OSINERGMIN"])

            # RC-06: código único en todo el registro
            if codigo in codigos_vistos:
                incidencias.append(("RC-06", "CODIGO OSINERGMIN duplicado", "EXCLUIDO", codigo, archivo))
                continue
            codigos_vistos.add(codigo)

            # RC-11: fecha de emisión válida
            emision = pd.to_datetime(r["FEC. EMISION"], format="%d/%m/%Y", errors="coerce")
            if pd.isna(emision):
                incidencias.append(("RC-11", "Fecha de emisión inválida", "EXCLUIDO", codigo, r["FEC. EMISION"]))
                continue

            # RC-07: RUC de 11 dígitos. Se guarda solo la longitud porque muchos inválidos son DNI.
            ruc = limpiar(r["RUC"])
            ruc_valido = bool(re.fullmatch(r"\d{11}", ruc))
            if not ruc_valido:
                incidencias.append(("RC-07", "RUC sin 11 dígitos", "MARCADO", codigo, f"{len(ruc)} dígitos"))
            # RC-08: solo el RUC 20 es de empresa; RUC 10/15/17 o DNI = persona natural -> seudónimo
            if not ruc.startswith("20"):
                id_empresa, razon, tipo_contrib = seudonimo(ruc), "PERSONA NATURAL", "Persona natural"
            else:
                id_empresa, razon, tipo_contrib = ruc, limpiar(r["RAZON SOCIAL"]), "Persona jurídica"

            oferta = {}                                         # {producto: [capacidad total, n.º de compartimientos]}
            for col in col_tanques:
                for capacidad, nombre in leer_compartimientos(r[col]):
                    producto = homologar(nombre)
                    if producto is None:                        # RC-09
                        incidencias.append(("RC-09", "Producto no homologable", "EXCLUIDO", codigo, nombre))
                        continue
                    if capacidad <= 0:                          # RC-10
                        incidencias.append(("RC-10", "Capacidad del compartimiento igual a cero", "EXCLUIDO", codigo, nombre))
                        continue
                    oferta.setdefault(producto, [0.0, 0])
                    oferta[producto][0] += capacidad
                    oferta[producto][1] += 1

            # GNV y GLP envasado no vienen en los tanques sino en columnas de capacidad propias
            if col_gnv and numero(r[col_gnv]) > 0:
                oferta["GNV"] = [numero(r[col_gnv]), 0]
            if col_glp_cil and numero(r[col_glp_cil]) > 0:
                oferta["GLP_E"] = [numero(r[col_glp_cil]), 0]

            departamento = limpiar(r["DEPARTAMENTO"])
            for producto, (capacidad, compartimientos) in oferta.items():
                filas.append({
                    "CodigoOsinergmin": codigo, "CodigoProducto": producto, "FechaEmision": emision.date(),
                    "Departamento": departamento, "Provincia": limpiar(r["PROVINCIA"]), "Distrito": limpiar(r["DISTRITO"]),
                    "Macrorregion": MACRORREGION.get(normalizar(departamento), "Sin clasificar"),
                    "CategoriaRegistro": categoria, "TipoEstablecimiento": limpiar(r["TIPO DE ESTABLECIMIENTO"]), "GrupoTipo": grupo,
                    "IdEmpresa": id_empresa, "RazonSocial": razon, "TipoContribuyente": tipo_contrib, "RucValido": int(ruc_valido),
                    "CapacidadRegistrada": round(capacidad, 2), "NumCompartimientos": compartimientos,
                    "VigenciaIndefinida": int(limpiar(r["TÉRMINO DE VIGENCIA"]) == "INDEFINIDO"),
                })

    oferta = pd.DataFrame(filas)
    oferta.to_csv(DIR_STAGING / "oferta_limpia.csv", index=False, encoding="utf-8")

    tabla_inc = pd.DataFrame(incidencias, columns=["Regla", "Descripcion", "Accion", "ClaveOrigen", "ValorOrigen"])
    tabla_inc.insert(0, "Fuente", "REGISTRO")
    tabla_inc.to_csv(DIR_STAGING / "incidencias_registro.csv", index=False, encoding="utf-8")

    print(f"\nEstablecimientos con al menos un producto: {oferta['CodigoOsinergmin'].nunique():,}")
    print(f"Filas para FactOfertaRegistrada:           {len(oferta):,}")
    print("\nFilas por producto:")
    print(oferta["CodigoProducto"].value_counts().to_string())
    print(f"\nEmpresas distintas: {oferta['IdEmpresa'].nunique():,}   (personas naturales seudonimizadas: "
          f"{oferta.loc[oferta['TipoContribuyente'] == 'Persona natural', 'IdEmpresa'].nunique():,})")
    print("\nIncidencias por regla:")
    print(tabla_inc.groupby(["Regla", "Accion"]).size().to_string())
    print(f"\nArchivos generados en {DIR_STAGING}")


if __name__ == "__main__":
    main()
