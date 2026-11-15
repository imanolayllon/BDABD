"""Helpers para escribir sobre la plantilla UPN con python-docx."""
import copy
import re

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BULLET_NUM_ID = "6"


def set_text(p, text):
    """Reemplaza el texto de un párrafo conservando el formato del primer run."""
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r._element.getparent().remove(r._element)


_TOKEN = re.compile(r"(\*\*.+?\*\*|\*[^*]+?\*|`[^`]+?`)")


def add_runs(p, text, size=None):
    """Markup mínimo: **negrita**, *cursiva*, `código`."""
    for part in _TOKEN.split(text):
        if not part:
            continue
        if part.startswith("**"):
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("`"):
            r = p.add_run(part[1:-1]); r.font.name = "Consolas"
            r._element.rPr.rFonts.set(qn("w:hAnsi"), "Consolas")
            r.font.size = Pt(size - 1 if size else 10.5)
        elif part.startswith("*"):
            r = p.add_run(part[1:-1]); r.italic = True
        else:
            r = p.add_run(part)
        if size and not part.startswith("`"):
            r.font.size = Pt(size)
    return p


class Writer:
    def __init__(self, doc):
        self.doc = doc
        self.n_tab = 0
        self.n_fig = 0

    # ---------- texto ----------
    def p(self, text, style="Normal", align=None, keep_next=False):
        par = self.doc.add_paragraph(style=style)
        add_runs(par, text)
        if align == "center":
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if keep_next:
            par.paragraph_format.keep_with_next = True
        return par

    def h1(self, label, title=None):
        par = self.doc.add_paragraph(style="Heading 1")
        if title:
            par.add_run(label + " ")
            par.add_run().add_break()
            par.add_run(title)
        else:
            par.add_run(label)
        return par

    def h2(self, text):
        return self.doc.add_paragraph(text, style="Heading 2")

    def h3(self, text):
        return self.doc.add_paragraph(text, style="Heading 3")

    def bullets(self, items):
        for it in items:
            par = self.doc.add_paragraph(style="List Paragraph")
            pPr = par._p.get_or_add_pPr()
            numPr = OxmlElement("w:numPr")
            ilvl = OxmlElement("w:ilvl"); ilvl.set(qn("w:val"), "0")
            nid = OxmlElement("w:numId"); nid.set(qn("w:val"), BULLET_NUM_ID)
            numPr.append(ilvl); numPr.append(nid); pPr.append(numPr)
            par.paragraph_format.space_before = Pt(2)
            par.paragraph_format.space_after = Pt(2)
            add_runs(par, it)

    def code(self, text):
        lines = text.strip("\n").split("\n")
        for i, line in enumerate(lines):
            par = self.doc.add_paragraph(style="Normal")
            pf = par.paragraph_format
            pf.space_before = Pt(6 if i == 0 else 0)
            pf.space_after = Pt(6 if i == len(lines) - 1 else 0)
            pf.line_spacing = 1.0
            pf.left_indent = Cm(0.3)
            par.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if i < len(lines) - 1:
                pf.keep_with_next = True
            shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "F3F3F3")
            par._p.get_or_add_pPr().append(shd)
            r = par.add_run(line if line else " ")
            r.font.name = "Consolas"; r._element.rPr.rFonts.set(qn("w:hAnsi"), "Consolas")
            r.font.size = Pt(8.5)
            r.font.color.rgb = RGBColor(0x1F, 0x1F, 0x1F)

    # ---------- campos ----------
    @staticmethod
    def _field(par, instr, placeholder=""):
        def fc(t):
            r = OxmlElement("w:r"); f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), t); r.append(f); return r
        par._p.append(fc("begin"))
        r = OxmlElement("w:r"); it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {instr} "; r.append(it)
        par._p.append(r)
        par._p.append(fc("separate"))
        r = OxmlElement("w:r"); t = OxmlElement("w:t"); t.text = placeholder; r.append(t); par._p.append(r)
        par._p.append(fc("end"))

    def toc(self, instr='TOC \\o "1-3" \\h \\z \\u'):
        par = self.doc.add_paragraph(style="Normal")
        self._field(par, instr, "Actualice el índice (clic derecho → Actualizar campo).")
        return par

    def _caption(self, kind, title, style):
        par = self.doc.add_paragraph(style=style)
        par.paragraph_format.keep_with_next = True
        par.paragraph_format.space_before = Pt(12)
        par.paragraph_format.space_after = Pt(6)
        par.paragraph_format.line_spacing = 1.15
        r = par.add_run(kind + " "); r.bold = True
        # número con campo SEQ (para índice de tablas / figuras)
        def fc(t):
            rr = OxmlElement("w:r"); f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), t); rr.append(f); return rr
        n = self.n_tab if kind == "Tabla" else self.n_fig
        par._p.append(fc("begin"))
        rr = OxmlElement("w:r"); it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" SEQ {kind} \\* ARABIC "; rr.append(it); par._p.append(rr)
        par._p.append(fc("separate"))
        rr = OxmlElement("w:r"); rpr = OxmlElement("w:rPr"); b = OxmlElement("w:b"); rpr.append(b); rr.append(rpr)
        t = OxmlElement("w:t"); t.text = str(n); rr.append(t); par._p.append(rr)
        par._p.append(fc("end"))
        r2 = par.add_run(); r2.add_break()
        r3 = par.add_run(title); r3.italic = True
        return par

    def note(self, text, style="TablaPie"):
        par = self.doc.add_paragraph(style=style)
        par.paragraph_format.space_before = Pt(4)
        par.paragraph_format.space_after = Pt(12)
        par.paragraph_format.line_spacing = 1.0
        r = par.add_run("Nota. "); r.italic = True; r.font.size = Pt(9)
        for part in _TOKEN.split(text):
            if not part:
                continue
            if part.startswith("**"):
                rr = par.add_run(part[2:-2]); rr.bold = True
            elif part.startswith("`"):
                rr = par.add_run(part[1:-1]); rr.font.name = "Consolas"
            elif part.startswith("*"):
                rr = par.add_run(part[1:-1]); rr.italic = True
            else:
                rr = par.add_run(part)
            rr.font.size = Pt(9)
        return par

    # ---------- tablas ----------
    def table(self, title, header, rows, widths_cm, note=None, font=9, align_num=True, bold_last=False):
        self.n_tab += 1
        self._caption("Tabla", title, "TablaTitulo")
        t = self.doc.add_table(rows=1, cols=len(header))
        tblPr = t._tbl.tblPr
        st = OxmlElement("w:tblStyle"); st.set(qn("w:val"), "Tablaconcuadrcula"); tblPr.insert(0, st)
        jc = OxmlElement("w:jc"); jc.set(qn("w:val"), "center"); tblPr.append(jc)
        mar = OxmlElement("w:tblCellMar")
        for side in ("top", "bottom"):
            e = OxmlElement(f"w:{side}"); e.set(qn("w:w"), "60"); e.set(qn("w:type"), "dxa"); mar.append(e)
        tblPr.append(mar)

        def fill(cell, text, head=False, w=None, right=False, bold=False):
            cell.width = Cm(w)
            par = cell.paragraphs[0]
            par.style = self.doc.styles["NormalTabla10"]
            par.paragraph_format.space_before = Pt(2); par.paragraph_format.space_after = Pt(2)
            if right:
                par.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            lines = str(text).split("\n")
            for i, line in enumerate(lines):
                if i:
                    par.add_run().add_break()
                add_runs(par, line, size=font)
            for r in par.runs:
                if head or bold:
                    r.bold = True
            tcPr = cell._tc.get_or_add_tcPr()
            va = OxmlElement("w:vAlign"); va.set(qn("w:val"), "center"); tcPr.append(va)
            if head:
                shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "EDEDED"); tcPr.append(shd)

        for i, h in enumerate(header):
            fill(t.rows[0].cells[i], h, head=True, w=widths_cm[i])
        trPr = t.rows[0]._tr.get_or_add_trPr()
        th = OxmlElement("w:tblHeader"); trPr.append(th)
        num_re = re.compile(r"^-?[\d.,]+ ?%?$")
        for k, row in enumerate(rows):
            cells = t.add_row().cells
            for i, v in enumerate(row):
                s = str(v)
                fill(cells[i], s, w=widths_cm[i], right=align_num and bool(num_re.match(s)) and i > 0,
                     bold=bold_last and k == len(rows) - 1)
        for row in t.rows:
            trPr = row._tr.get_or_add_trPr()
            cs = OxmlElement("w:cantSplit"); trPr.append(cs)
        if note:
            self.note(note)
        else:
            sp = self.doc.add_paragraph(style="Normal"); sp.paragraph_format.space_before = Pt(0); sp.paragraph_format.space_after = Pt(0)
        return t

    # ---------- figuras ----------
    def figure(self, title, path, width_cm, note):
        self.n_fig += 1
        self._caption("Figura", title, "FiguraTitulo")
        par = self.doc.add_paragraph(style="Normal")
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.keep_with_next = True
        par.paragraph_format.space_before = Pt(0)
        par.add_run().add_picture(str(path), width=Cm(width_cm))
        self.note(note, style="FiguraPie")
