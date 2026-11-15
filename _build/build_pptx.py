"""Presentación T3 (16:9) con python-pptx: versión para exposición."""
import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_MARKER_STYLE
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Cm, Pt

BASE = Path(sys.argv[1]); SCR = Path(__file__).parent; FIG = SCR / "fig"
res = json.loads((SCR / "res.json").read_text(encoding="utf-8"))
IND = res["indicadores"]
tot_v = sum(d["val"] for d in IND.values()); tot_p = sum(d["pun"] for d in IND.values()); tot_d = sum(d["dem"] for d in IND.values())
pct_ok = 100 * tot_p / tot_v
PART = res["particiones"]

YEL = RGBColor(0xFD, 0xB9, 0x13); YEL_L = RGBColor(0xFF, 0xF4, 0xD6)
INK = RGBColor(0x1A, 0x1A, 0x1A); INK2 = RGBColor(0x55, 0x55, 0x55); MUTE = RGBColor(0x8A, 0x8A, 0x86)
LIGHT = RGBColor(0xF4, 0xF4, 0xF2); LINE = RGBColor(0xDD, 0xDC, 0xD8); WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RED = RGBColor(0xB4, 0x2E, 0x20); RED_L = RGBColor(0xFB, 0xE9, 0xE6); GREEN = RGBColor(0x1E, 0x6E, 0x44); GREEN_L = RGBColor(0xE4, 0xF2, 0xEA)

PERS = {"D": "Diogo Arango", "I": "Italo Pfocco", "S": "Santiago Quispe", "M": "Imanol Ayllon"}
SECC = ["Contexto", "D1", "D2", "D3", "D4", "D5", "Demo", "Cierre"]

prs = Presentation(); prs.slide_width = Cm(33.867); prs.slide_height = Cm(19.05)
SW, SH = prs.slide_width, prs.slide_height
BLANK = prs.slide_layouts[6]
N = [0]


def tb(slide, x, y, w, h, text="", size=16, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font="Arial", spacing=None):
    s = slide.shapes.add_textbox(x, y, w, h); tf = s.text_frame; tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Cm(0.1); tf.margin_top = tf.margin_bottom = Cm(0.05)
    lines = text if isinstance(text, list) else [text]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing:
            p.space_after = Pt(spacing)
        segs = line if isinstance(line, list) else [(line, bold)]
        for seg in segs:
            t, b = seg[0], seg[1]
            c = seg[2] if len(seg) > 2 else color
            r = p.add_run(); r.text = t; r.font.size = Pt(size); r.font.bold = b; r.font.color.rgb = c; r.font.name = font
    return s


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE, lw=1):
    s = slide.shapes.add_shape(shape, x, y, w, h)
    s.fill.solid(); s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line; s.line.width = Pt(lw)
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.12
    return s


def label_shape(s, text, size=14, bold=False, color=INK, align=PP_ALIGN.CENTER, font="Arial"):
    tf = s.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Cm(0.2)
    lines = text if isinstance(text, list) else [text]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align
        segs = line if isinstance(line, list) else [(line, bold)]
        for seg in segs:
            r = p.add_run(); r.text = seg[0]; r.font.size = Pt(size); r.font.bold = seg[1]
            r.font.color.rgb = seg[2] if len(seg) > 2 else color; r.font.name = font
    return s


def arrow(slide, x1, y1, x2, y2, color=INK2, w=1.75):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x1, y1, x2, y2)
    c.line.color.rgb = color; c.line.width = Pt(w)
    ln = c.line._get_or_add_ln()
    from pptx.oxml.ns import qn
    from lxml import etree
    tail = etree.SubElement(ln, qn("a:tailEnd")); tail.set("type", "triangle"); tail.set("w", "med"); tail.set("len", "med")
    return c


def slide(title, seccion, quien, notes=""):
    """Diapositiva estándar: sección, título-mensaje, expositor y barra de progreso."""
    N[0] += 1
    s = prs.slides.add_slide(BLANK)
    rect(s, 0, 0, SW, Cm(0.35), YEL)
    tb(s, Cm(1.6), Cm(1.0), Cm(20), Cm(0.8), seccion.upper(), size=12, bold=True, color=INK2)
    tb(s, Cm(1.6), Cm(1.75), Cm(30.5), Cm(2.2), title, size=27, bold=True)
    # expositor
    if quien:
        b = rect(s, Cm(25.3), Cm(0.85), Cm(7.0), Cm(0.85), LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        label_shape(b, [[("Expone: ", False, INK2), (PERS[quien], True)]], size=11)
    # barra de progreso
    act = next((i for i, k in enumerate(SECC) if seccion.startswith(k) or k in seccion.split(" ")[0]), None)
    x0, wseg = Cm(1.6), Cm(2.55)
    for i, k in enumerate(SECC):
        x = x0 + i * (wseg + Cm(0.12))
        rect(s, x, Cm(18.05), wseg, Cm(0.13), YEL if i == act else LINE)
        tb(s, x, Cm(18.25), wseg, Cm(0.6), k, size=8, bold=i == act, color=INK if i == act else MUTE)
    tb(s, Cm(23.5), Cm(18.1), Cm(8.8), Cm(0.6), "UPN · Base de Datos Avanzadas y Big Data · T3", size=8, color=MUTE, align=PP_ALIGN.RIGHT)
    tb(s, Cm(32.0), Cm(18.1), Cm(1.2), Cm(0.6), str(N[0]), size=9, bold=True, color=INK2, align=PP_ALIGN.RIGHT)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def bullets(s, x, y, w, h, items, size=16, gap=9, color=INK):
    box = s.shapes.add_textbox(x, y, w, h); tf = box.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        segs = it if isinstance(it, list) else [(it, False)]
        r = p.add_run(); r.text = "■  "; r.font.color.rgb = YEL; r.font.size = Pt(size - 4); r.font.bold = True
        for seg in segs:
            r = p.add_run(); r.text = seg[0]; r.font.size = Pt(size); r.font.bold = seg[1]
            r.font.color.rgb = seg[2] if len(seg) > 2 else color; r.font.name = "Arial"
    return box


def card(s, x, y, w, h, head, body, size=13, fill=LIGHT, accent=YEL):
    rect(s, x, y, w, h, fill)
    rect(s, x, y, Cm(0.18), h, accent)
    tb(s, x + Cm(0.5), y + Cm(0.3), w - Cm(0.8), Cm(0.9), head, size=size + 2, bold=True)
    tb(s, x + Cm(0.5), y + Cm(1.25), w - Cm(0.8), h - Cm(1.4), body, size=size, color=INK2)


def stat(s, x, y, w, num, label, sub="", color=INK, h=Cm(4.2)):
    rect(s, x, y, w, h, LIGHT)
    rect(s, x, y, w, Cm(0.15), YEL)
    tb(s, x + Cm(0.45), y + Cm(0.35), w - Cm(0.8), Cm(1.9), num, size=40, bold=True, color=color)
    tb(s, x + Cm(0.45), y + Cm(2.25), w - Cm(0.8), Cm(0.9), label, size=14, bold=True)
    if sub:
        tb(s, x + Cm(0.45), y + Cm(3.1), w - Cm(0.8), Cm(1.0), sub, size=11, color=INK2)


def table(s, x, y, w, header, rows, colw, size=13, rowh=Cm(0.95), bold_last=False, mono_cols=()):
    shp = s.shapes.add_table(len(rows) + 1, len(header), x, y, w, rowh * (len(rows) + 1)); t = shp.table
    for j, cw in enumerate(colw):
        t.columns[j].width = Cm(cw)
    for i in range(len(rows) + 1):
        t.rows[i].height = rowh
        for j in range(len(header)):
            c = t.cell(i, j); val = header[j] if i == 0 else rows[i - 1][j]
            c.text = str(val); c.fill.solid()
            last = bold_last and i == len(rows)
            c.fill.fore_color.rgb = INK if i == 0 else (YEL_L if last else (LIGHT if i % 2 == 0 else WHITE))
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.margin_left = c.margin_right = Cm(0.25)
            num = str(val).replace(".", "").replace(" ", "").replace("%", "").replace("−", "").replace("-", "").replace("+", "").replace("pp", "").isdigit()
            for p in c.text_frame.paragraphs:
                p.alignment = PP_ALIGN.RIGHT if (j > 0 and num) else PP_ALIGN.LEFT
                for r in p.runs:
                    r.font.size = Pt(size); r.font.name = "Consolas" if (j in mono_cols and i > 0) else "Arial"
                    r.font.color.rgb = WHITE if i == 0 else INK
                    r.font.bold = i == 0 or last
    return t


def code(s, x, y, w, h, text, size=13, fill=LIGHT, color=INK):
    rect(s, x, y, w, h, fill)
    one = "\n" not in text
    tb(s, x + Cm(0.35), y + Cm(0.25), w - Cm(0.7), h - Cm(0.5), text.split("\n"), size=size, font="Consolas", color=color,
       anchor=MSO_ANCHOR.MIDDLE if one else MSO_ANCHOR.TOP)


def estilo_chart(ch, maxv=None, fmt='0'):
    ch.has_legend = False; ch.has_title = False
    ch.font.size = Pt(11); ch.font.name = "Arial"; ch.font.color.rgb = INK2
    va = ch.value_axis; va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = LINE; va.major_gridlines.format.line.width = Pt(0.75)
    va.format.line.fill.background(); va.tick_labels.font.size = Pt(10); va.tick_labels.font.color.rgb = MUTE
    if maxv:
        va.maximum_scale = maxv; va.minimum_scale = 0
    ca = ch.category_axis; ca.format.line.color.rgb = LINE; ca.tick_labels.font.size = Pt(12); ca.tick_labels.font.color.rgb = INK
    ca.has_major_gridlines = False


# ════════════════════ 1 · Portada + roles ════════════════════
s = prs.slides.add_slide(BLANK); N[0] += 1
rect(s, 0, 0, Cm(11.6), SH, YEL)
tb(s, Cm(1.3), Cm(1.4), Cm(9.6), Cm(1), "UNIVERSIDAD PRIVADA DEL NORTE", size=13, bold=True)
tb(s, Cm(1.3), Cm(2.2), Cm(9.6), Cm(1), "Base de Datos Avanzadas y Big Data", size=12)
tb(s, Cm(1.3), Cm(3.0), Cm(9.6), Cm(1), "Periodo 2026-2", size=12)
tb(s, Cm(1.3), Cm(13.2), Cm(9.8), Cm(4.5), ["Docente:", "Dr. Coronel Castillo, Eric Gustavo", "", "Sección: --   ·   Fecha: --"], size=12)
tb(s, Cm(13.4), Cm(1.8), Cm(19), Cm(1), "T3 · CASO LOGIFRÍO", size=13, bold=True, color=INK2)
tb(s, Cm(13.4), Cm(2.7), Cm(19.3), Cm(5), "Diagnóstico y corrección de un procesamiento de datos con Apache Spark (RDD)", size=32, bold=True)
rect(s, Cm(13.4), Cm(8.1), Cm(3), Cm(0.22), YEL)
tb(s, Cm(13.4), Cm(8.8), Cm(19), Cm(0.8), "EQUIPO Y ROLES", size=11, bold=True, color=INK2)
roles = [("Arango Corrales, Diogo Jean Piero", "Contexto · D1 · cierre"), ("Pfocco Pantia, Italo", "D2 · D3"),
         ("Quispe Alejos, Santiago Cristhian", "D4 · D5"), ("Ayllon Infantes, Imanol Alexander", "Demostración en JupyterLab")]
for i, (n, r) in enumerate(roles):
    y = Cm(9.7) + i * Cm(1.75)
    rect(s, Cm(13.4), y, Cm(19.0), Cm(1.5), YEL_L if i == 3 else LIGHT)
    tb(s, Cm(13.8), y, Cm(11), Cm(1.5), n, size=13, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, Cm(24.6), y, Cm(7.6), Cm(1.5), r, size=12, color=INK2, anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.RIGHT)
tb(s, Cm(13.4), Cm(17.0), Cm(19), Cm(1), "PySpark 4.2.0 · Python 3.11 · Java 25 · Anaconda + JupyterLab · ejecución local[2]", size=10, color=MUTE)
s.notes_slide.notes_text_frame.text = (
    "DIOGO (30 s). Presentar al equipo y la ruta: «Yo explico el contexto, las reglas y el diagnóstico de calidad; Italo, los errores del código "
    "heredado y nuestra solución con RDD; Santiago, la validación y la arquitectura; e Imanol hará la demostración técnica en JupyterLab».")

# ════════════════════ 2 · Contexto + reglas ════════════════════
s = slide("El indicador se ejecuta sin errores… pero no cumple las reglas", "Contexto · situación y reglas", "D",
          "DIOGO (1 min 30 s). LogiFrío (ficticia) transporta insumos refrigerados. Un notebook heredado calcula la puntualidad por centro y devuelve 1 para "
          "todos: no es un conteo ni un porcentaje. Las 7 reglas son el criterio para decidir qué está bien: R1–R3 filtran, R4–R7 definen cómo se mide. "
          "Remarcar R4: real = meta es puntual.")
bullets(s, Cm(1.6), Cm(4.3), Cm(13.6), Cm(6.5), [
    [("Caso: ", True), ("LogiFrío (ficticio) transporta insumos que deben viajar entre 2 y 8 °C, con una meta de tiempo.", False)],
    [("Problema: ", True), ("los reportes de puntualidad por centro se contradicen.", False)],
    [("Objetivo: ", True), ("auditar y corregir con PySpark RDD, validar y sustentar.", False)],
    [("Restricciones: ", True), ("solo RDD, ejecución local, CSV sin modificar.", False)],
], size=14, gap=6)
rect(s, Cm(1.6), Cm(11.3), Cm(13.6), Cm(6.0), LIGHT)
tb(s, Cm(2.1), Cm(11.6), Cm(12.8), Cm(0.8), "Salida del código heredado", size=12, bold=True, color=INK2)
code(s, Cm(2.1), Cm(12.5), Cm(12.6), Cm(1.6), "[('Centro', 1), ('Norte', 1),\n ('Oriente', 1), ('Sur', 1)]", size=14, fill=WHITE)
tb(s, Cm(2.1), Cm(14.4), Cm(12.6), Cm(2.8), [[("Mismo valor en los 4 centros: ", True, RED), ("solo dice que hubo «al menos una tardanza». No permite comparar.", False, INK2)]], size=13)
reglas = [["R1", "Temperatura válida", "2 ≤ t ≤ 8 °C (límites incluidos)"],
          ["R2", "Meta válida", "meta > 0 (estrictamente)"],
          ["R3", "Tiempo real", "vacío → no contribuye"],
          ["R4", "Puntual", "real ≤ meta  (real = meta es puntual)"],
          ["R5", "Duplicados", "exactos: 1 copia · por ID: sin inventar política"],
          ["R6", "% puntualidad", "100 × puntuales ÷ válidos"],
          ["R7", "Demora", "Σ max(0, real − meta)"]]
tb(s, Cm(16.2), Cm(4.2), Cm(16), Cm(0.8), "Las 7 reglas del caso", size=13, bold=True)
table(s, Cm(16.2), Cm(5.1), Cm(16.0), ["#", "Regla", "Condición"], reglas, [1.3, 4.3, 10.4], size=13, rowh=Cm(1.5), mono_cols=(2,))
tb(s, Cm(16.2), Cm(17.2), Cm(16), Cm(0.7), "R1–R3 deciden qué registros entran · R4–R7 definen qué se cuenta y cómo", size=11, color=INK2)

# ════════════════════ 3 · D1 ════════════════════
s = slide("D1 · 57 registros problemáticos de 2420, sin solapamientos", "D1 · Diagnóstico de calidad", "D",
          "DIOGO (1 min 30 s). Evaluamos cada registro contra TODAS las reglas y guardamos la lista completa de problemas. 20 duplicados exactos, 12 tiempos vacíos, "
          "10 metas ≤ 0 (5 en 0 y 5 en −20), 15 temperaturas fuera (0,5 y 12,0 °C). Ninguno tiene dos problemas: se suman sin doble conteo. Bloques de IDs "
          "consecutivos en los 4 centros → error de captura. 0 IDs ambiguos, pero el control existe. 2420 → 2400 → 2363. Celdas [C11]–[C13]. "
          "Transición: «Italo explicará por qué, además de los datos, el código estaba mal».")
for i, (n, l, sub) in enumerate([("20", "duplicados exactos", "E00091–E00110"), ("12", "tiempos vacíos", "E00011–E00022"),
                                 ("10", "metas ≤ 0", "5 en 0 · 5 en −20"), ("15", "temperaturas fuera", "0,5 °C y 12,0 °C")]):
    stat(s, Cm(1.6) + i * Cm(7.75), Cm(4.4), Cm(7.25), n, l, sub)
tb(s, Cm(1.6), Cm(9.25), Cm(20), Cm(0.8), "Del archivo al conjunto válido", size=13, bold=True, color=INK2)
emb = [("2420", "filas leídas", LIGHT, INK), ("− 20", "duplicados", RED_L, RED), ("2400", "únicas", LIGHT, INK),
       ("− 37", "excluidas por R1–R3", RED_L, RED), (str(tot_v), "válidas", INK, YEL)]
for i, (n, l, fc, tc) in enumerate(emb):
    x = Cm(1.6) + i * Cm(6.15)
    b = rect(s, x, Cm(10.1), Cm(5.85), Cm(2.6), fc, shape=MSO_SHAPE.CHEVRON if 0 < i < 4 else MSO_SHAPE.PENTAGON)
    b.adjustments[0] = 0.25
    label_shape(b, [[(n, True, tc)], [(l, False, WHITE if fc == INK else INK2)]], size=15)
bullets(s, Cm(1.6), Cm(13.5), Cm(30.5), Cm(4.3), [
    "Cada registro se evalúa contra todas las reglas: ninguno tiene más de un problema, así que los 37 excluidos se suman sin doble conteo.",
    "Aparecen en bloques de IDs consecutivos en los cuatro centros: apuntan a errores de captura o integración, no a un centro.",
    "0 IDs ambiguos, 0 valores no numéricos y 0 fechas inválidas: los controles quedan implementados por si aparecen.",
], size=14, gap=5)

# ════════════════════ 4 · D2 errores + por qué sale 1 ════════════════════
s = slide("D2 · Cuatro errores lógicos explican el «1» en todos los centros", "D2 · Corrección del código heredado", "I",
          "ITALO (1 min 45 s). E1: >= 0 acepta metas en cero. E2: con OR cualquier número cumple → el filtro no excluye nada. E3: >= cuenta como tarde "
          "llegar justo en la meta (27 casos). E4: max de ceros y unos = «¿hubo alguna tardanza?». Ejemplo 0,1,1,0: max = 1, suma = 2. Con cientos de "
          f"entregas siempre hay una → todos dan 1. Con la suma: {tot_v - tot_p} tardanzas reales. E5–E7: faltaba %, float sin control, distinct silencioso.")
rows = [("E1", "meta >= 0", "meta > 0", "aceptaba metas = 0 (5)"),
        ("E2", "t >= 2 or t <= 8", "2 <= t <= 8", "siempre verdadero (15 se cuelan)"),
        ("E3", "real >= meta → tarde", "real > meta → tarde", "real = meta es puntual (27)"),
        ("E4", "reduceByKey(max)", "reduceByKey(suma)", "max de 0/1 no cuenta")]
tb(s, Cm(3.2), Cm(4.0), Cm(9), Cm(0.7), "Heredado", size=11, bold=True, color=RED)
tb(s, Cm(13.8), Cm(4.0), Cm(9), Cm(0.7), "Corregido", size=11, bold=True, color=GREEN)
tb(s, Cm(23.6), Cm(4.0), Cm(8), Cm(0.7), "Efecto", size=11, bold=True, color=INK2)
for i, (e, a, b, why) in enumerate(rows):
    y = Cm(4.75) + i * Cm(1.75)
    tb(s, Cm(1.6), y, Cm(1.5), Cm(1.5), e, size=19, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    code(s, Cm(3.2), y, Cm(9.4), Cm(1.5), a, size=14, fill=RED_L, color=RED)
    tb(s, Cm(12.6), y, Cm(1.2), Cm(1.5), "→", size=18, bold=True, anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)
    code(s, Cm(13.8), y, Cm(9.4), Cm(1.5), b, size=14, fill=GREEN_L, color=GREEN)
    tb(s, Cm(23.6), y, Cm(8.6), Cm(1.5), why, size=13, color=INK2, anchor=MSO_ANCHOR.MIDDLE)
# ¿por qué sale 1?
rect(s, Cm(1.6), Cm(12.0), Cm(14.6), Cm(5.4), LIGHT)
tb(s, Cm(2.1), Cm(12.25), Cm(13.6), Cm(0.8), "¿Por qué sale 1? (E4)  ·  ejemplo de un centro", size=12, bold=True)
for i, v in enumerate([0, 1, 1, 0]):
    b = rect(s, Cm(2.1) + i * Cm(1.75), Cm(13.3), Cm(1.5), Cm(1.5), YEL_L if v else WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    label_shape(b, str(v), size=18, bold=True)
tb(s, Cm(9.4), Cm(13.1), Cm(6.6), Cm(2.0), [[("max  → ", False, INK2), ("1", True, RED)], [("suma → ", False, INK2), ("2", True, GREEN)]], size=17, font="Consolas")
tb(s, Cm(2.1), Cm(15.2), Cm(13.8), Cm(2.0), "max solo responde «¿hubo alguna tardanza?». Con cientos de entregas por centro siempre hay una: por eso los cuatro dan 1.", size=12, color=INK2)
tb(s, Cm(17.0), Cm(12.0), Cm(15), Cm(0.8), "Resultado en el notebook (celda 8 vs [C20])", size=12, bold=True)
table(s, Cm(17.0), Cm(12.85), Cm(15.2), ["", "Centro", "Norte", "Oriente", "Sur"],
      [["Heredado"] + ["1"] * 4, ["Tardanzas reales"] + [str(IND[c]["val"] - IND[c]["pun"]) for c in IND]], [4.4, 2.7, 2.7, 2.7, 2.7], size=13, rowh=Cm(1.0))
tb(s, Cm(17.0), Cm(16.1), Cm(15.2), Cm(1.4), "Además: E5 sin % ni demora · E6 float() sin control · E7 distinct() sin registro", size=11, color=INK2)

# ════════════════════ 5 · D3 flujo + reduceByKey ════════════════════
s = slide("D3 · reduceByKey suma tuplas y combina antes del shuffle", "D3 · Estrategia RDD", "I",
          "ITALO (1 min 30 s). textFile → filter → map(csv) → distinct (shuffle 1) → map(evaluar) → filter válidos → map(a_par) → reduceByKey (shuffle 2) → "
          "mapValues → collect. Todo es lazy hasta collect. Cada registro → (centro, (1, puntual, demora)). La suma es asociativa y conmutativa: cada "
          "partición suma lo suyo y al shuffle va una tupla por centro (map-side combine). groupByKey movería todo. El % se calcula al final porque no es asociativo.")
s.shapes.add_picture(str(FIG / "fig_flujo_ppt.png"), Cm(1.3), Cm(3.9), width=Cm(21.0))
code(s, Cm(22.8), Cm(4.2), Cm(9.4), Cm(7.0),
     "def a_par(r):\n  p = 1 if r['real'] <= r['meta'] else 0\n  d = max(0.0, r['real'] - r['meta'])\n  return (r['centro'], (1, p, d))\n\n"
     "agregado = (validos.map(a_par)\n  .reduceByKey(sumar_tuplas))\npct = agregado.mapValues(\n  lambda v: 100 * v[1] / v[0])", size=11)
# mini diagrama de combinación
tb(s, Cm(1.6), Cm(11.75), Cm(16), Cm(0.7), "Ejemplo ilustrativo: (centro, (válidos, puntuales, demora))", size=11, bold=True, color=INK2)
for k, (pt, items, comb) in enumerate([("Partición 1", "(N,(1,1,0)) (N,(1,0,12)) (S,(1,1,0))", "N (2,1,12) · S (1,1,0)"),
                                       ("Partición 2", "(N,(1,0,30)) (S,(1,0,8)) (S,(1,1,0))", "N (1,0,30) · S (2,1,8)")]):
    y = Cm(12.6) + k * Cm(2.45)
    rect(s, Cm(1.6), y, Cm(8.0), Cm(2.1), LIGHT)
    tb(s, Cm(1.8), y + Cm(0.1), Cm(7.6), Cm(0.6), pt, size=10, bold=True, color=INK2)
    tb(s, Cm(1.8), y + Cm(0.75), Cm(7.7), Cm(1.2), items, size=10, font="Consolas")
    arrow(s, Cm(9.7), y + Cm(1.05), Cm(10.4), y + Cm(1.05))
    b = rect(s, Cm(10.5), y + Cm(0.25), Cm(5.0), Cm(1.6), YEL_L); label_shape(b, comb, size=10, font="Consolas")
    arrow(s, Cm(15.6), y + Cm(1.05), Cm(16.6), Cm(14.75))
b = rect(s, Cm(16.7), Cm(13.4), Cm(4.2), Cm(2.7), INK)
label_shape(b, [[("shuffle", True, YEL)], [("N (3,1,42)", False, WHITE)], [("S (3,2,8)", False, WHITE)]], size=11, font="Consolas")
bullets(s, Cm(22.0), Cm(11.8), Cm(10.2), Cm(5.8), [
    [("Combinación local: ", True), ("cada partición suma antes del shuffle; viaja 1 tupla por centro.", False, INK2)],
    [("No groupByKey: ", True), ("movería todos los registros por la red.", False, INK2)],
    [("% al final: ", True), ("promediar porcentajes parciales no da el total.", False, INK2)],
], size=12, gap=5)

# ════════════════════ 6 · Resultados ════════════════════
s = slide(f"D3 · Puntualidad baja y homogénea: {pct_ok:.2f} % global", "D3 · Resultados", "I",
          f"ITALO (1 min). Ningún centro llega al 40 %. Centro {IND['Centro']['pct']:.2f} % es el mejor y Norte {IND['Norte']['pct']:.2f} % el más bajo: unos 3 pp, "
          "poco para afirmar que un centro opera peor. Sur y Norte acumulan más minutos porque tienen más entregas; por entrega tardía la demora es similar "
          "(25–27 min). Celda [C30] → salidas/indicadores_por_centro.csv. Transición: «Santiago explicará cómo comprobamos que estos números son correctos».")
rows = [[c, d["val"], d["pun"], f"{d['pct']:.2f} %", f"{d['dem']:.0f}"] for c, d in IND.items()]
rows.append(["Total", tot_v, tot_p, f"{pct_ok:.2f} %", f"{tot_d:.0f}"])
table(s, Cm(1.6), Cm(4.4), Cm(14.6), ["Centro", "Válidos", "Puntuales", "% puntual", "Min. demora"], rows, [2.9, 2.6, 2.9, 3.1, 3.1], size=14, rowh=Cm(1.1), bold_last=True)
tb(s, Cm(1.6), Cm(11.4), Cm(14.6), Cm(5.8), [
    [("Ningún centro llega al 40 %. ", True), ("La brecha entre el mejor y el peor es de unos 3 pp.", False, INK2)],
    [("La demora acumulada depende del volumen: ", True), ("por entrega tardía es similar en todos (25–27 min).", False, INK2)],
    [("Fuente: ", True), ("celda [C30] → salidas/indicadores_por_centro.csv", False, INK2)]], size=13, spacing=8)
for k, (titulo, key, mx, fmt, axfmt) in enumerate([("Puntualidad por centro (%)", "pct", 45, '0.00', '0'), ("Minutos acumulados de demora", "dem", 13000, '#,##0', '#,##0')]):
    cd = CategoryChartData(); cd.categories = list(IND); cd.add_series(titulo, [IND[c][key] for c in IND])
    x = Cm(17.0) + k * Cm(7.9)
    tb(s, x, Cm(4.3), Cm(7.6), Cm(0.8), titulo, size=12, bold=True)
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, x, Cm(5.1), Cm(7.6), Cm(11.8), cd); ch = gf.chart
    estilo_chart(ch, mx)
    pl = ch.plots[0]; pl.gap_width = 70; pl.has_data_labels = True
    dl = pl.data_labels; dl.number_format = fmt; dl.number_format_is_linked = False; dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(11); dl.font.bold = True; dl.font.color.rgb = INK
    ser = pl.series[0]; ser.format.fill.solid(); ser.format.fill.fore_color.rgb = INK
    ch.value_axis.tick_labels.number_format = axfmt; ch.value_axis.tick_labels.number_format_is_linked = False

# ════════════════════ 7 · D4 validación + sensibilidad ════════════════════
s = slide("D4 · Tres caminos coinciden; la lógica pesa más que los datos", "D4 · Validación y sensibilidad", "S",
          f"SANTIAGO (1 min 45 s). Seis comprobaciones con assert: si algo falla, el notebook se detiene. V1 conservación 2420 = 20 + 37 + {tot_v}. "
          "V2 aggregateByKey/countByKey. V3 Python puro sin Spark: coincide exacto (la más fuerte). V4 invariantes, V5 casos de borde, V6 particiones. "
          f"Muestra manual de {len(res['muestra'])} registros (semilla 2026). Sensibilidad: datos sucios mueven décimas; E3 baja más de 1 pp; E4 destruye todo.")
vrows = [["V1", "Conservación", f"2420 = 20 + 37 + {tot_v}"],
         ["V2", "Otro camino en Spark", "aggregateByKey y countByKey"],
         ["V3", "Sin Spark", "Python + csv: mismos valores"],
         ["V4", "Invariantes", "0 ≤ % ≤ 100 · demora ⇔ tardanzas"],
         ["V5", "Casos de borde", "2,0/8,0 válidos · 8,1/1,9 no"],
         ["V6", "Particiones", "igual con 1, 2, 4 y 8"]]
tb(s, Cm(1.6), Cm(4.2), Cm(16), Cm(0.7), "Comprobaciones con assert ([C31]–[C36]) — todas superadas", size=12, bold=True)
table(s, Cm(1.6), Cm(5.0), Cm(16.4), ["ID", "Comprobación", "Criterio"], vrows, [1.3, 5.3, 9.8], size=12, rowh=Cm(1.12))
rect(s, Cm(1.6), Cm(13.2), Cm(16.4), Cm(2.6), LIGHT); rect(s, Cm(1.6), Cm(13.2), Cm(0.18), Cm(2.6), GREEN)
tb(s, Cm(2.1), Cm(13.3), Cm(15.6), Cm(2.4), [[("Muestra manual [C37]: ", True), (f"{len(res['muestra'])} registros (6 al azar con semilla 2026, 2 con real = meta y 1 por cada motivo de exclusión). ", False, INK2), ("Coincidencia 100 %.", True, GREEN)]],
   size=12, anchor=MSO_ANCHOR.MIDDLE)
corto = {"Correcto (todas las reglas)": "Correcto", "Sin quitar duplicados exactos": "Con duplicados", "Aceptando meta <= 0": "Aceptando meta ≤ 0",
         "Aceptando temperatura fuera de rango": "Aceptando temp. fuera", "Puntual con real < meta (error E3)": "Empate = tarde (E3)"}
srows = [[corto.get(x["escenario"], x["escenario"]), f"{x['pct']:.2f} %", ("—" if i == 0 else f"{x['pct'] - pct_ok:+.2f} pp")] for i, x in enumerate(res["sensibilidad"])]
tb(s, Cm(18.8), Cm(4.2), Cm(13.4), Cm(0.7), "Sensibilidad: % global si se omite un control ([C38])", size=12, bold=True)
table(s, Cm(18.8), Cm(5.0), Cm(13.4), ["Escenario", "% global", "Diferencia"], srows, [6.6, 3.2, 3.6], size=12, rowh=Cm(1.12))
for i, (n, t, fc) in enumerate([("décimas", "datos sucios", LIGHT), ("> 1 pp", "regla de empate E3", YEL_L), ("todo", "se pierde con max (E4)", RED_L)]):
    x = Cm(18.8) + i * Cm(4.55)
    b = rect(s, x, Cm(12.2), Cm(4.3), Cm(2.3), fc)
    label_shape(b, [[(n, True, RED if i == 2 else INK)], [(t, False, INK2)]], size=12)
tb(s, Cm(1.6), Cm(16.3), Cm(30.6), Cm(1.4), [[("Clave: ", True), ("V3 calcula todo sin Spark. Si la lógica RDD tuviera un error, sería muy improbable que ambos coincidieran exactamente.", False, INK2)]], size=12)

# ════════════════════ 8 · D5 arquitectura + integridad ════════════════════
s = slide("D5 · Ejecución local[2]: una JVM, dos tareas a la vez", "D5 · Arquitectura, integridad y privacidad", "S",
          "SANTIAGO (1 min 30 s). Driver: arma el DAG, divide en etapas (en cada shuffle) y tareas (una por partición), recibe el collect. Executor: ejecuta "
          "tareas. En local[2] ambos en la misma JVM, 2 hilos → máximo 2 tareas a la vez; las lambdas corren en procesos Python worker. En un clúster: varios "
          "executors en nodos, shuffle por red. No lo probamos. Integridad: SHA-256 inicial = final. Trazabilidad: excluidos con motivo. Privacidad: minimización, 127.0.0.1.")
s.shapes.add_picture(str(FIG / "fig_arquitectura_ppt.png"), Cm(1.3), Cm(3.9), width=Cm(20.5))
defs = [("Driver", "Arma el DAG, planifica tareas y recibe el collect."),
        ("Executor", "Ejecuta las tareas; en local es la misma JVM, con 2 hilos."),
        ("Partición", f"Unidad de paralelismo: 1 tarea por etapa. textFile leyó {res['part_textfile']}."),
        ("Shuffle", "Solo en distinct y reduceByKey; separa etapas.")]
for i, (h, t) in enumerate(defs):
    y = Cm(4.1) + i * Cm(2.15)
    rect(s, Cm(22.4), y, Cm(9.8), Cm(1.95), LIGHT); rect(s, Cm(22.4), y, Cm(0.15), Cm(1.95), YEL)
    tb(s, Cm(22.8), y + Cm(0.1), Cm(9.2), Cm(0.7), h, size=13, bold=True)
    tb(s, Cm(22.8), y + Cm(0.8), Cm(9.2), Cm(1.1), t, size=11, color=INK2)
cols = [("Integridad", "SHA-256 del CSV en [C02] = [C40]. Limpieza en RDD inmutables."),
        ("Trazabilidad", "Cada exclusión con su motivo → registros_excluidos.csv. Versiones, semilla y linaje registrados."),
        ("Privacidad", "Datos simulados. Solo se exportan agregados e ID–motivo. Spark en 127.0.0.1.")]
for i, (h, t) in enumerate(cols):
    x = Cm(1.6) + i * Cm(10.3)
    rect(s, x, Cm(13.2), Cm(9.9), Cm(3.5), YEL_L if i == 0 else LIGHT); rect(s, x, Cm(13.2), Cm(9.9), Cm(0.15), YEL)
    tb(s, x + Cm(0.4), Cm(13.5), Cm(9.2), Cm(0.8), h, size=14, bold=True)
    tb(s, x + Cm(0.4), Cm(14.35), Cm(9.2), Cm(2.3), t, size=12, color=INK2)
tb(s, Cm(1.6), Cm(17.05), Cm(30.6), Cm(0.7), "El lado derecho del diagrama es conceptual: no se probó un clúster multinodo y no se afirma su rendimiento.", size=10, color=RED)

# ════════════════════ 9 · Particiones ════════════════════
s = slide("D5 · Más particiones ≠ más velocidad (en este equipo)", "D5 · Experimento controlado", "S",
          f"SANTIAGO (1 min 15 s). Misma máquina, sesión local[2], datos en caché y mismo cálculo; solo cambia el número de particiones. Calentamiento + 3 mediciones, "
          f"mediana. De {PART[0]['med']:.1f} s (1) a {PART[-1]['med']:.1f} s (16). Con 2 hilos no hay más paralelismo; cada tarea extra cuesta planificación y "
          "procesos Python. Con 2400 filas domina esa sobrecarga. Hipótesis coherente, no se extrapola. Transición: «Imanol lo mostrará en JupyterLab».")
cd = CategoryChartData(); cd.categories = [str(p["n"]) for p in PART]; cd.add_series("Mediana (s)", [p["med"] for p in PART])
tb(s, Cm(1.6), Cm(4.2), Cm(19), Cm(0.8), "Tiempo mediano del flujo completo (s) según el número de particiones", size=12, bold=True)
gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Cm(1.6), Cm(5.0), Cm(19.0), Cm(12.2), cd); ch = gf.chart
estilo_chart(ch, round(PART[-1]["max"] * 1.2))
pl = ch.plots[0]; pl.has_data_labels = True
dl = pl.data_labels; dl.number_format = '0.0" s"'; dl.number_format_is_linked = False; dl.position = XL_LABEL_POSITION.ABOVE
dl.font.size = Pt(11); dl.font.bold = True; dl.font.color.rgb = INK
ser = pl.series[0]; ser.format.line.color.rgb = INK; ser.format.line.width = Pt(2.25); ser.smooth = False
ser.marker.style = XL_MARKER_STYLE.CIRCLE; ser.marker.size = 9
ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = YEL; ser.marker.format.line.color.rgb = INK
ch.category_axis.has_title = True; ch.category_axis.axis_title.text_frame.text = "Particiones"
ch.category_axis.axis_title.text_frame.paragraphs[0].runs[0].font.size = Pt(11)
bullets(s, Cm(21.6), Cm(4.4), Cm(10.6), Cm(9.5), [
    [("Control: ", True), ("misma máquina, sesión y datos en caché; 1 calentamiento + 3 mediciones (mediana).", False, INK2)],
    [("Resultado: ", True), (f"{PART[0]['med']:.1f} s → {PART[-1]['med']:.1f} s al pasar de 1 a 16 particiones.", False, INK2)],
    [("Por qué: ", True), ("con 2 hilos no hay más paralelismo; cada tarea extra cuesta planificación y procesos Python.", False, INK2)],
], size=13, gap=8)
rect(s, Cm(21.6), Cm(14.0), Cm(10.6), Cm(3.0), YEL_L)
tb(s, Cm(22.0), Cm(14.15), Cm(9.9), Cm(2.7), [[("Límite: ", True), ("vale solo para este equipo y ~2400 filas. No se extrapola a un clúster.", False, INK2)]], size=12, anchor=MSO_ANCHOR.MIDDLE)

# ════════════════════ 10 · Demo ════════════════════
s = slide("Demostración en JupyterLab: qué se ejecuta y qué prueba", "Demo · notebook ejecutado en local", "M",
          "IMANOL (5 min). Anaconda Prompt: conda activate etl_bi → cd 02_Notebook → jupyter lab. Recorrer [C01], celda 8, [C14], [C20], [C30], [C31]–[C36], "
          "[E02], [C40]. NO reejecutar [E01] en vivo (~13 min): mostrar su salida guardada. Ver guion para el texto de cada paso.")
pasos = [("1", "[C01]", "Versiones y master local[2]", "Se ejecutó en local, con versiones registradas"),
         ("2", "Celda 8", "Bloque heredado intacto", "Devuelve 1 en los cuatro centros"),
         ("3", "[C14]", "Filtro heredado", "La condición con or es siempre verdadera"),
         ("4", "[C20]", "Heredado corregido", "E1–E4 resueltos, comparado lado a lado"),
         ("5", "[C30]", "Indicadores con reduceByKey", "Válidos, puntuales, % y demora por centro"),
         ("6", "[C31]–[C36]", "V1–V6 con assert", "Todo coincide; nada se pierde"),
         ("7", "[E02] · [C40]", "Linaje y hash final", "Shuffle visible; CSV sin modificar")]
table(s, Cm(1.6), Cm(4.3), Cm(22.4), ["#", "Celda", "Qué se muestra", "Qué demuestra"], [list(p) for p in pasos],
      [1.0, 3.6, 7.6, 10.2], size=13, rowh=Cm(1.55), mono_cols=(1,))
rect(s, Cm(24.8), Cm(4.3), Cm(7.4), Cm(12.4), INK)
tb(s, Cm(25.3), Cm(4.8), Cm(6.6), Cm(1), "Antes de empezar", size=15, bold=True, color=YEL)
tb(s, Cm(25.3), Cm(6.0), Cm(6.6), Cm(10.5), ["conda activate etl_bi", "cd …\\T3\\02_Notebook", "jupyter lab", "",
                                            "El notebook ya está ejecutado.", "", "[E01] tarda ~13 min: se muestra su salida guardada, no se reejecuta en vivo."],
   size=12, color=WHITE, font="Consolas")

# ════════════════════ 11 · Conclusiones + preguntas ════════════════════
s = slide("Conclusiones y recomendaciones", "Cierre", "D",
          "DIOGO (1 min). El problema era sobre todo de lógica; el resultado se verificó por tres caminos; en local más particiones no aceleran. "
          "Recomendaciones: validar en el origen, formalizar la regla de empate y la política de IDs ambiguos, automatizar V1–V6. Declarar el uso de IA. "
          "«Gracias, quedamos atentos a sus preguntas».")
concl = [("D1", "57 registros problemáticos (20 duplicados, 12 tiempos vacíos, 10 metas ≤ 0, 15 temperaturas), sin solapamiento."),
         ("D2", "Los reportes contradictorios venían de la lógica (E2–E4), no de los datos."),
         ("D3", f"Puntualidad de {min(d['pct'] for d in IND.values()):.2f} % a {max(d['pct'] for d in IND.values()):.2f} % ({pct_ok:.2f} % global) y {tot_d:.0f} min de demora."),
         ("D4", "Mismo resultado por tres caminos de cálculo y en la muestra manual."),
         ("D5", "En local[2], más particiones aumentan el tiempo; no se extrapola a clúster.")]
for i, (k, t) in enumerate(concl):
    y = Cm(4.2) + i * Cm(2.0)
    b = rect(s, Cm(1.6), y, Cm(1.6), Cm(1.7), INK); label_shape(b, k, size=13, bold=True, color=YEL)
    tb(s, Cm(3.6), y, Cm(14.8), Cm(1.7), t, size=13, anchor=MSO_ANCHOR.MIDDLE)
rect(s, Cm(19.2), Cm(4.2), Cm(13.0), Cm(9.7), LIGHT); rect(s, Cm(19.2), Cm(4.2), Cm(13.0), Cm(0.15), YEL)
tb(s, Cm(19.7), Cm(4.55), Cm(12), Cm(1), "Recomendaciones", size=15, bold=True)
bullets(s, Cm(19.7), Cm(5.6), Cm(12.1), Cm(8.2), [
    "Validar meta, temperatura y tiempo en el origen.",
    "Formalizar la regla de empate y la política para IDs ambiguos con Operaciones.",
    "Automatizar V1–V6 como pruebas en cada cambio.",
    "Reportar el % junto a válidos y excluidos.",
    "Repetir el experimento de particiones con volumen real.",
], size=13, gap=5, color=INK2)
b = rect(s, Cm(1.6), Cm(14.5), Cm(30.6), Cm(2.5), INK)
label_shape(b, [[("Gracias. ¿Preguntas?", True, YEL)]], size=26)
tb(s, Cm(1.6), Cm(17.15), Cm(30.6), Cm(0.7), "Uso de IA declarado en el informe: Claude (Anthropic) como apoyo; cada resultado proviene de la ejecución real y fue verificado por el equipo.", size=9, color=MUTE)

out = Path(sys.argv[2]) if len(sys.argv) > 2 else BASE / "03_Presentacion" / "T3_Presentacion.pptx"
prs.save(out); print("Guardado", out, N[0], "diapositivas")
