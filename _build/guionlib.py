"""Helpers para documentos de apoyo (guiones y auditoría): Word con python-docx y Markdown."""
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

INK = RGBColor(0x1A, 0x1A, 0x1A); INK2 = RGBColor(0x55, 0x55, 0x55)
_TOKEN = re.compile(r"(\*\*.+?\*\*|`[^`]+?`|_[^_]+?_)")


def _shade(cell, hexfill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexfill)
    tcPr.append(shd)


def runs(p, text, size=None, color=None, bold=False):
    for part in _TOKEN.split(text):
        if not part:
            continue
        if part.startswith("**"):
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("`"):
            r = p.add_run(part[1:-1]); r.font.name = "Consolas"; r._element.get_or_add_rPr()
            r._element.rPr.get_or_add_rFonts().set(qn("w:hAnsi"), "Consolas")
        elif part.startswith("_") and len(part) > 2:
            r = p.add_run(part[1:-1]); r.italic = True
        else:
            r = p.add_run(part)
        if bold:
            r.bold = True
        if size:
            r.font.size = Pt(size)
        if color is not None:
            r.font.color.rgb = color
    return p


class Doc:
    def __init__(self, titulo, subtitulo, landscape=False):
        self.d = Document()
        sec = self.d.sections[0]
        if landscape:
            sec.orientation = WD_ORIENT.LANDSCAPE
            sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
        else:
            sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
        for m in ("left_margin", "right_margin"):
            setattr(sec, m, Cm(2.0))
        sec.top_margin = Cm(1.8); sec.bottom_margin = Cm(1.8)
        st = self.d.styles["Normal"]; st.font.name = "Arial"; st.font.size = Pt(10.5)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
        st.paragraph_format.space_after = Pt(4); st.paragraph_format.line_spacing = 1.12
        for name, size in (("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11.5)):
            h = self.d.styles[name]; h.font.name = "Arial"; h.font.size = Pt(size); h.font.bold = True
            h.font.color.rgb = INK
            rf = h.element.rPr.get_or_add_rFonts(); rf.set(qn("w:ascii"), "Arial"); rf.set(qn("w:hAnsi"), "Arial")
            for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                rf.attrib.pop(qn(a), None)
            h.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10); h.paragraph_format.space_after = Pt(4)
            h.paragraph_format.keep_with_next = True
        fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r = fp.add_run(f"{titulo} · pág. "); r.font.size = Pt(8); r.font.color.rgb = INK2
        self._pagefield(fp)
        bar = self.d.add_table(rows=1, cols=1); c = bar.rows[0].cells[0]; _shade(c, "FDB913")
        p = c.paragraphs[0]; runs(p, "UPN · Base de Datos Avanzadas y Big Data · T3 – Caso LogiFrío", size=9, bold=True)
        p = self.d.add_paragraph(); p.paragraph_format.space_before = Pt(10)
        runs(p, titulo, size=22, bold=True)
        p = self.d.add_paragraph(); runs(p, subtitulo, size=11, color=INK2)

    @staticmethod
    def _pagefield(p):
        for t, txt in (("begin", None), (None, " PAGE "), ("end", None)):
            r = p.add_run(); r.font.size = Pt(8)
            if t:
                fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), t); r._r.append(fc)
            else:
                it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; r._r.append(it)

    def h1(self, t):
        return self.d.add_heading(t, level=1)

    def h2(self, t):
        return self.d.add_heading(t, level=2)

    def h3(self, t):
        return self.d.add_heading(t, level=3)

    def p(self, t, size=None, color=None, italic=False):
        par = self.d.add_paragraph(); runs(par, t, size=size, color=color)
        if italic:
            for r in par.runs:
                r.italic = True
        return par

    def bullets(self, items, size=None):
        for it in items:
            par = self.d.add_paragraph(style="List Bullet"); runs(par, it, size=size)
            par.paragraph_format.space_after = Pt(2)

    def numbered(self, items):
        for it in items:
            par = self.d.add_paragraph(style="List Number"); runs(par, it)
            par.paragraph_format.space_after = Pt(2)

    def callout(self, t, fill="FFF4D6"):
        tb = self.d.add_table(rows=1, cols=1); c = tb.rows[0].cells[0]; _shade(c, fill)
        lines = t if isinstance(t, list) else [t]
        for i, line in enumerate(lines):
            par = c.paragraphs[0] if i == 0 else c.add_paragraph()
            par.paragraph_format.space_after = Pt(2); runs(par, line)
        self.d.add_paragraph().paragraph_format.space_after = Pt(0)

    def table(self, header, rows, widths, size=9.5, head_fill="1A1A1A", zebra=True, keep=True):
        t = self.d.add_table(rows=1, cols=len(header)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for j, h in enumerate(header):
            c = t.rows[0].cells[j]; c.width = Cm(widths[j]); _shade(c, head_fill)
            runs(c.paragraphs[0], h, size=size, color=RGBColor(0xFF, 0xFF, 0xFF), bold=True)
        tr = t.rows[0]._tr.get_or_add_trPr(); th = OxmlElement("w:tblHeader"); tr.append(th)
        for i, row in enumerate(rows):
            cells = t.add_row().cells
            for j, v in enumerate(row):
                c = cells[j]; c.width = Cm(widths[j])
                if zebra and i % 2 == 1:
                    _shade(c, "F4F4F2")
                lines = str(v).split("\n")
                for k, line in enumerate(lines):
                    par = c.paragraphs[0] if k == 0 else c.add_paragraph()
                    par.paragraph_format.space_after = Pt(1); runs(par, line, size=size)
            if keep:
                trp = t.rows[-1]._tr.get_or_add_trPr(); cs = OxmlElement("w:cantSplit"); trp.append(cs)
        self.d.add_paragraph().paragraph_format.space_after = Pt(0)
        return t

    def pagebreak(self):
        self.d.add_page_break()

    def save(self, path):
        self.d.save(path)


class MdDoc:
    """Misma interfaz que Doc, pero escribe Markdown."""

    def __init__(self, titulo, subtitulo, landscape=False):
        self.L = [f"# {titulo}", "", f"_{subtitulo}_", "", "> UPN · Base de Datos Avanzadas y Big Data · T3 – Caso LogiFrío", ""]

    @staticmethod
    def _cell(t):
        return str(t).replace("|", r"\|").replace("\n", "<br>")

    def h1(self, t):
        self.L += ["", f"## {t}", ""]

    def h2(self, t):
        self.L += ["", f"### {t}", ""]

    def h3(self, t):
        self.L += ["", f"#### {t}", ""]

    def p(self, t, size=None, color=None, italic=False):
        self.L += [f"_{t}_" if italic else t, ""]

    def bullets(self, items, size=None):
        self.L += [f"- {it}" for it in items] + [""]

    def numbered(self, items):
        self.L += [f"{i + 1}. {it}" for i, it in enumerate(items)] + [""]

    def callout(self, t, fill=None):
        lines = t if isinstance(t, list) else [t]
        out = []
        for i, line in enumerate(lines):
            out += ([">"] if i else []) + [f"> {line}"]
        self.L += out + [""]

    def table(self, header, rows, widths=None, size=None, **kw):
        self.L.append("| " + " | ".join(self._cell(h) or " " for h in header) + " |")
        self.L.append("|" + "|".join("---" for _ in header) + "|")
        for r in rows:
            self.L.append("| " + " | ".join(self._cell(c) for c in r) + " |")
        self.L.append("")

    def pagebreak(self):
        self.L += ["", "---", ""]

    def save(self, path):
        Path(path).write_text("\n".join(self.L).rstrip() + "\n", encoding="utf-8")


class Tee:
    """Escribe a la vez el .docx y el .md con las mismas llamadas."""

    def __init__(self, *a, **k):
        self.docs = [Doc(*a, **k), MdDoc(*a, **k)]

    def __getattr__(self, name):
        def call(*a, **k):
            for d in self.docs:
                if name == "save":
                    p = Path(a[0]); d.save(p if isinstance(d, Doc) else p.with_suffix(".md"))
                else:
                    getattr(d, name)(*a, **k)
        return call
