"""Auditoría final automatizada de los entregables T3 + matriz de requisitos."""
import hashlib
import json
import re
import sys
from pathlib import Path

import docx
import pymupdf
from pptx import Presentation

sys.path.insert(0, str(Path(__file__).parent))
from guionlib import Doc  # noqa: E402

BASE = Path(sys.argv[1]); SCR = Path(__file__).parent
res = json.loads((SCR / "res.json").read_text(encoding="utf-8"))
IND = res["indicadores"]
tv = sum(d["val"] for d in IND.values()); tp = sum(d["pun"] for d in IND.values()); td = sum(d["dem"] for d in IND.values())
HASH_ORIGINAL = "1eef9ccc829d3b59c3b4c9a3e618d28cea7bcb485d2920b30298abb1059acb6c"

checks = []  # (área, comprobación, resultado, ok)


def chk(area, desc, ok, detalle=""):
    checks.append((area, desc, detalle, ok))
    print(("OK  " if ok else "FALLA") + f" [{area}] {desc} {detalle}")


# ---------------- Estructura ----------------
esperados = ["01_Informe/T3_Informe_BigData.pdf", "01_Informe/T3_Informe_BigData.docx",
             "02_Notebook/T3_Notebook_Resuelto.ipynb", "02_Notebook/T3_Datos_Logistica_CadenaFrio.csv",
             "02_Notebook/salidas/indicadores_por_centro.csv", "02_Notebook/salidas/registros_excluidos.csv",
             "03_Presentacion/T3_Presentacion.pptx", "03_Presentacion/T3_Presentacion.pdf",
             "04_Guiones/T3_Guion_Exposicion.pdf", "04_Guiones/T3_Guion_Video.pdf", "04_Guiones/T3_Guion_Exposicion.md",
             "00_Material_Docente/T3_Enunciado.pdf", "00_Material_Docente/T3_Notebook_Inicial.ipynb", "LEEME.txt"]
falt = [e for e in esperados if not (BASE / e).exists()]
chk("Estructura", "Todos los archivos esperados existen", not falt, ", ".join(falt) if falt else f"{len(esperados)} archivos")
sueltos = [p.name for p in BASE.iterdir() if p.is_file() and p.name not in ("LEEME.txt",) and not p.name.endswith(".zip")]
chk("Estructura", "No hay archivos sueltos en la raíz", not sueltos, ", ".join(sueltos))

# ---------------- CSV ----------------
h = hashlib.sha256((BASE / "02_Notebook/T3_Datos_Logistica_CadenaFrio.csv").read_bytes()).hexdigest()
chk("Integridad", "SHA-256 del CSV igual al original recibido", h == HASH_ORIGINAL, h[:16] + "…")

# ---------------- Notebook ----------------
nb = json.loads((BASE / "02_Notebook/T3_Notebook_Resuelto.ipynb").read_text(encoding="utf-8"))
code = [c for c in nb["cells"] if c["cell_type"] == "code"]
errs = [c for c in code if any(o["output_type"] == "error" for o in c.get("outputs", []))]
chk("Notebook", "Ninguna celda tiene errores", not errs, f"{len(code)} celdas de código")
ecs = [c.get("execution_count") for c in code]
chk("Notebook", "Todas las celdas se ejecutaron en orden (1..n)", ecs == list(range(1, len(code) + 1)), f"{ecs[0]}…{ecs[-1]}")
src_all = "\n".join("".join(c["source"]) for c in code)
prohib = re.findall(r"createDataFrame|spark\.read|\.toDF\(|spark\.sql\(|import pandas|\.select\(|\.groupBy\(", src_all)
chk("Notebook", "No usa DataFrames, Spark SQL ni pandas", not prohib, ", ".join(sorted(set(prohib))))
for api in ("textFile", "reduceByKey", "mapValues", "distinct", "broadcast", "aggregateByKey", "toDebugString"):
    chk("Notebook", f"Usa la operación RDD `{api}`", api in src_all)
asserts = len(re.findall(r"^\s*assert ", src_all, re.M))
chk("Notebook", "Comprobaciones reproducibles con assert (≥ 3)", asserts >= 3, f"{asserts} assert")
coment = sum(1 for c in code[4:] if "#" in "".join(c["source"]))
chk("Notebook", "Celdas agregadas con comentarios", coment >= len(code) - 5, f"{coment} de {len(code) - 4}")
orig = json.loads((BASE / "00_Material_Docente/T3_Notebook_Inicial.ipynb").read_text(encoding="utf-8"))
chk("Notebook", "Celda heredada (8) conservada sin cambios", "".join(orig["cells"][8]["source"]) == "".join(nb["cells"][8]["source"]))
out_txt = "\n".join("".join(o.get("text", "")) for c in code for o in c.get("outputs", []) if o["output_type"] == "stream")
for v in ("V1 OK", "V2 OK", "V3 OK", "V4 OK", "V5 OK", "V6 OK", "Integridad OK"):
    chk("Validación", f"Salida «{v}» presente", v in out_txt)
tags = set(re.findall(r"# \[([CE]\d\d)\]", src_all))

# ---------------- Informe ----------------
d = docx.Document(BASE / "01_Informe/T3_Informe_BigData.docx")
txt = "\n".join(p.text for p in d.paragraphs) + "\n" + "\n".join(c.text for t in d.tables for r in t.rows for c in r.cells)
for sec in ("INTRODUCCIÓN", "ANÁLISIS DEL PROBLEMA", "DISEÑO DE LA SOLUCIÓN", "IMPLEMENTACIÓN", "VALIDACIÓN Y RESULTADOS",
            "ARQUITECTURA, SEGURIDAD, PRIVACIDAD", "CONCLUSIONES Y RECOMENDACIONES", "REFERENCIAS BIBLIOGRÁFICAS", "DECLARACIÓN DE USO DE INTELIGENCIA"):
    chk("Informe", f"Sección «{sec.title()}»", sec in txt)
citados = set(re.findall(r"\[([CE]\d\d)\]", txt))
chk("Informe", "Todas las celdas citadas existen en el notebook", citados <= tags, ", ".join(sorted(citados - tags)))
for etiqueta, val in (("válidos totales", str(tv)), ("puntuales", str(tp)), ("% global", f"{100 * tp / tv:.2f}"),
                      ("min demora", f"{td:.0f}"), ("selección heredada", str(res["sel_heredado"]))):
    chk("Coherencia", f"El informe contiene el valor real de {etiqueta} ({val})", val in txt)
for c, dd in IND.items():
    chk("Coherencia", f"% de {c} ({dd['pct']:.2f}) en informe", f"{dd['pct']:.2f}" in txt)
for p in res["particiones"]:
    chk("Coherencia", f"Mediana de {p['n']} particiones ({p['med']:.2f} s) en informe", f"{p['med']:.2f}" in txt)
chk("Informe", "Versiones indicadas (Python, PySpark, Java)", all(x in txt for x in (res["versiones"]["python"], res["versiones"]["pyspark"], res["versiones"]["java"])))
chk("Informe", "No afirma haber probado un clúster", "no se probó" in txt.lower() or "no probado" in txt.lower())
n_refs = sum(1 for p in d.paragraphs if p.style.name == "Bibliography")
chk("Informe", "Referencias APA 7 (incluye las dos del enunciado)", n_refs >= 8 and "rdd-programming-guide" in txt and "cluster-overview" in txt, f"{n_refs} referencias")
pdf = pymupdf.open(BASE / "01_Informe/T3_Informe_BigData.pdf")
pdf_txt = "".join(pg.get_text() for pg in pdf)
chk("Informe", "PDF exportado y con el % global actualizado", f"{100 * tp / tv:.2f}" in pdf_txt, f"{len(pdf)} páginas")
chk("Informe", "Índices actualizados en el PDF (sin texto de campo pendiente)", "Actualice el índice" not in pdf_txt)
pend_inf = len(re.findall(r"Sección: --|Fecha: --|orcid\.org/--", txt))

# ---------------- Presentación ----------------
prs = Presentation(BASE / "03_Presentacion/T3_Presentacion.pptx")
chk("Presentación", "Diapositivas", 9 <= len(prs.slides) <= 14, f"{len(prs.slides)} diapositivas")
sin_notas = [i + 1 for i, s in enumerate(prs.slides) if not (s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip())]
chk("Presentación", "Todas las diapositivas tienen notas del orador", not sin_notas, str(sin_notas))
ptxt = "\n".join(sh.text_frame.text for s in prs.slides for sh in s.shapes if sh.has_text_frame)
ptxt += "\n" + "\n".join(c.text for s in prs.slides for sh in s.shapes if sh.has_table for r in sh.table.rows for c in r.cells)
chk("Coherencia", "La presentación usa el % global real", f"{100 * tp / tv:.2f}" in ptxt)
quienes = {n for n in ("Diogo", "Italo", "Santiago", "Imanol") if n in ptxt}
chk("Presentación", "Participan los cuatro integrantes", len(quienes) == 4, ", ".join(sorted(quienes)))
ppdf = pymupdf.open(BASE / "03_Presentacion/T3_Presentacion.pdf")
chk("Presentación", "PDF de la presentación coincide con el PPTX", len(ppdf) == len(prs.slides), f"{len(ppdf)} páginas")

# ---------------- Salidas ----------------
ind_csv = (BASE / "02_Notebook/salidas/indicadores_por_centro.csv").read_text(encoding="utf-8").splitlines()
chk("Salidas", "indicadores_por_centro.csv con 4 centros", len(ind_csv) == 5)
exc_csv = (BASE / "02_Notebook/salidas/registros_excluidos.csv").read_text(encoding="utf-8").splitlines()
chk("Salidas", "registros_excluidos.csv con 37 excluidos + 20 duplicados", len(exc_csv) == 1 + 37 + 20, f"{len(exc_csv) - 1} filas")

# ═══════════════ Documento de auditoría ═══════════════
A = Doc("Auditoría final de la entrega", "Verificación automatizada de los archivos reales + matriz de requisitos del enunciado (uso interno del equipo)")
ok_n = sum(1 for c in checks if c[3])
A.callout([f"**Resultado:** {ok_n} de {len(checks)} comprobaciones automáticas superadas.",
           f"**Pendientes manuales del equipo:** completar sección, fecha y ORCID (aparecen como «--» en {pend_inf} lugares del informe y en la portada de la presentación) y volver a exportar los PDF."],
          fill="E4F2EA" if ok_n == len(checks) else "FBE9E6")

A.h1("1. Matriz de requisitos del enunciado")
M = [
    ("§5 D1", "Documentar inconsistencias de calidad y su efecto", "Informe 2.3 (Tabla 3); notebook [C11]–[C14], [C38]", "Cumple"),
    ("§5 D2", "Identificar errores lógicos, explicar y corregir", "Informe 2.4 (Tabla 4, E1–E7); notebook celda 8 vs [C20]", "Cumple"),
    ("§5 D3", "Por centro: válidos, puntuales, % y demora con RDD + reduceByKey", "Notebook [C30]; informe 5.1; salidas/indicadores_por_centro.csv", "Cumple"),
    ("§5 D4", "≥ 3 comprobaciones reproducibles + muestra manual", "V1–V6 con assert [C31]–[C36]; muestra [C37]; informe 5.3–5.4", "Cumple (6 + muestra)"),
    ("§5 D5", "Driver, executors, particiones, paralelismo local, límites vs clúster; integridad, trazabilidad, privacidad", "Informe cap. VI; [E01], [E02], [C02], [C40]", "Cumple"),
    ("§4 R5", "Duplicados exactos identificados; ambigüedad por ID explicada sin inventar política", "[C11], [C21]; informe 3.3", "Cumple"),
    ("§6", "PySpark RDD como tecnología principal", "Auditoría automática: sin DataFrames/SQL/pandas", "Cumple"),
    ("§6", "Anaconda + JupyterLab local; no afirmar clúster", "[C01] master local[2]; informe 6.3 y 6.7", "Cumple"),
    ("§6", "No modificar el CSV", "SHA-256 [C02] = [C40] = original", "Cumple"),
    ("§6", "Código ejecutable con versiones indicadas", "Notebook ejecutado sin errores; informe Tabla 7", "Cumple"),
    ("§6", "Declarar uso de IA y verificar resultados", "Informe: Declaración de uso de IA; diapositiva 11", "Cumple"),
    ("§7", "Portada: integrantes, curso, sección, docente, fecha", "Carátula del informe", "Pendiente: sección y fecha («--»)"),
    ("§7", "Introducción, análisis, diseño, implementación con celdas, validación, arquitectura, conclusiones, APA 7 + IA", "Informe caps. I–VII, referencias, declaración, anexos A–B", "Cumple"),
    ("§8.1", "Informe académico PDF", "01_Informe/T3_Informe_BigData.pdf", "Cumple"),
    ("§8.2", "Notebook .ipynb ejecutado y con comentarios", "02_Notebook/T3_Notebook_Resuelto.ipynb", "Cumple"),
    ("§8.3", "Presentación breve PDF o PPTX", "03_Presentacion (PPTX + PDF)", "Cumple"),
    ("§8.4", "Archivos auxiliares estrictamente necesarios", "CSV original + 2 CSV de salidas", "Cumple"),
    ("§8", "Demostrar en JupyterLab; cada integrante participa; 15–20 min", "Guion de exposición (11 diapositivas, 4 bloques, ~19 min, demo de Imanol)", "Preparado"),
]
A.table(["Ref.", "Requisito", "Evidencia", "Estado"], [list(m) for m in M], [1.5, 5.6, 6.2, 3.3], size=8.5)

A.h1("2. Comprobaciones automáticas")
A.table(["Área", "Comprobación", "Detalle", "Resultado"],
        [[a, b, c, "✓" if ok else "✗ REVISAR"] for a, b, c, ok in checks], [2.4, 7.6, 4.6, 2.0], size=8.5)

A.h1("3. Antes de entregar")
A.numbered([
    "Reemplazar «--» por la sección, la fecha y los ORCID en `01_Informe/T3_Informe_BigData.docx` y en la diapositiva 1.",
    "En Word: clic derecho en cada índice → Actualizar campo → Actualizar toda la tabla. Luego Archivo → Exportar → PDF.",
    "En PowerPoint: Archivo → Exportar → PDF, para regenerar `T3_Presentacion.pdf`.",
    "Subir solo lo que pide el enunciado: `01_Informe` (PDF), `02_Notebook` completo y `03_Presentacion`. Las carpetas `04_Guiones` y `05_Auditoria` son de uso interno.",
    "Ensayar la exposición con cronómetro (meta: 18–20 min) y practicar la ruta rápida de la demo.",
])
out = BASE / "05_Auditoria" / "T3_Auditoria_Final.docx"; out.parent.mkdir(exist_ok=True)
A.save(out)
print(f"\n{ok_n}/{len(checks)} comprobaciones OK -> {out}")
