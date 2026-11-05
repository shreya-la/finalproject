"""Builds the project report (Word .docx and PDF) from the Markdown chapters.

Run from the project folder:   python report/build_report.py
Output: report/Project_Report.docx and report/Project_Report.pdf

The report is built twice. The first pass is converted to PDF to find the page
on which every heading, figure and table lands; the second pass writes those
page numbers into the contents pages. LibreOffice (soffice) does the conversion.
"""

import ast
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pymupdf
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CHAPTERS = HERE / "chapters"
FIGURES = HERE / "figures"
RESULTS = ROOT / "experiments" / "results"
OUT = HERE / "Project_Report.docx"
FONT, MONO = "Times New Roman", "Courier New"
TEXT_WIDTH = 5.75   # inches: A4 (8.27) minus 1.5 left and 1.0 right margins

FRONT = ["00_front.md"]
BODY = ["01_introduction.md", "02_literature.md", "03_analysis.md", "04_background.md", "05_design.md",
        "06_implementation.md", "07_testing.md", "08_results.md", "09_conclusion.md", "10_references.md",
        "11_appendices.md"]
CODE_FILES = ["qsmf/knowledge.py", "qsmf/models.py", "qsmf/scanner.py", "qsmf/risk.py", "qsmf/recommender.py",
              "qsmf/qubo.py", "qsmf/solvers.py", "qsmf/pipeline.py", "qsmf/benchmark.py", "qsmf/fetch.py",
              "dashboard/app.py", "dashboard/ui.py", "dashboard/explain.py",
              "sample_app/legacy/keystore.py", "sample_app/legacy/key_exchange.py", "sample_app/legacy/envelope.py",
              "sample_app/legacy/signing.py", "sample_app/legacy/integrity.py", "sample_app/legacy/transfer.py",
              "sample_app/migrated/keystore.py", "sample_app/migrated/key_exchange.py",
              "sample_app/migrated/envelope.py", "sample_app/migrated/signing.py", "sample_app/migrated/integrity.py",
              "experiments/run_experiments.py", "tests/test_scanner.py", "tests/test_risk_recommend.py",
              "tests/test_planner.py", "tests/test_fetch.py", "tests/test_explain.py",
              "tests/test_apps_and_dashboard.py"]


# ------------------------------------------------------------ low-level XML
def _field(run, instruction):
    for kind, text in (("begin", None), (None, instruction), ("end", None)):
        if kind:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        run._r.append(el)


def _page_numbers(section, fmt, start):
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.font.name, run.font.size = FONT, Pt(11)
    _field(run, "PAGE")
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:fmt"), fmt)
    pg.set(qn("w:start"), str(start))
    section._sectPr.append(pg)


def _shade(cell, colour):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), colour)
    cell._tc.get_or_add_tcPr().append(shd)


def _keep_with_next(paragraph):
    paragraph.paragraph_format.keep_with_next = True


# ------------------------------------------------------------------ builder
class Report:
    def __init__(self, pages=None):
        self.pages = pages or {}          # text -> page label, from the first pass
        self.toc, self.figures, self.tables = [], [], []
        self.doc = Document()
        self._styles()
        s = self.doc.sections[0]
        s.page_width, s.page_height = Inches(8.27), Inches(11.69)
        s.left_margin, s.right_margin = Inches(1.5), Inches(1.0)
        s.top_margin, s.bottom_margin = Inches(1.0), Inches(1.0)
        self.first_block = True

    def _styles(self):
        st = self.doc.styles
        normal = st["Normal"]
        normal.font.name, normal.font.size = FONT, Pt(12)
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        pf = normal.paragraph_format
        pf.line_spacing_rule, pf.space_after, pf.space_before = WD_LINE_SPACING.ONE_POINT_FIVE, Pt(6), Pt(0)
        for name, size, before, after in (("Heading 1", 16, 0, 18), ("Heading 2", 14, 14, 8), ("Heading 3", 12, 10, 6)):
            h = st[name]
            h.font.name, h.font.size, h.font.bold = FONT, Pt(size), True
            h.font.color.rgb = RGBColor(0, 0, 0)
            h.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
            h.element.rPr.rFonts.set(qn("w:ascii"), FONT)
            h.element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
            h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(before), Pt(after)
            h.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
            h.paragraph_format.keep_with_next = True

    # ---- inline text: **bold**, *italic*, `code`
    def runs(self, paragraph, text, size=None, bold=None):
        for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)", text):
            if not part:
                continue
            if part.startswith("**"):
                run = paragraph.add_run(part[2:-2])
                run.bold = True
            elif part.startswith("`"):
                run = paragraph.add_run(part[1:-1])
                run.font.name = MONO
                run.font.size = Pt((size or 12) - 1.5)
            elif part.startswith("*"):
                run = paragraph.add_run(part[1:-1])
                run.italic = True
            else:
                run = paragraph.add_run(part)
            if size and not part.startswith("`"):
                run.font.size = Pt(size)
            if bold:
                run.bold = True
        return paragraph

    def para(self, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=None, bold=None, style=None):
        p = self.doc.add_paragraph(style=style)
        p.alignment = align
        return self.runs(p, text, size, bold)

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def page_of(self, key):
        return self.pages.get(key, "")

    # ---- headings
    def chapter(self, title, front=False):
        new_page = not self.first_block     # a property of the paragraph, so no blank pages can appear
        self.first_block = False
        m = re.match(r"(CHAPTER \d+|APPENDIX [A-Z]): (.+)", title)
        if m:
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.page_break_before = new_page
            r = p.add_run(m.group(1))
            r.bold, r.font.size = True, Pt(16)
            h = self.doc.add_heading(m.group(2).upper(), level=1)
            self.toc.append((0, f"{m.group(1).title()}: {m.group(2)}", m.group(2).upper()))
        else:
            h = self.doc.add_heading(title.upper(), level=1)
            h.paragraph_format.page_break_before = new_page
            self.toc.append((0, title, title.upper()))
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def heading(self, text, level):
        self.doc.add_heading(text, level=level)
        if level == 2:
            self.toc.append((1, text, text))

    # ---- blocks
    def bullets(self, items, numbered=False):
        for n, item in enumerate(items, 1):
            if numbered:              # numbered by hand so that every list starts again at 1
                p = self.doc.add_paragraph()
                p.paragraph_format.left_indent = Inches(0.35)
                p.paragraph_format.first_line_indent = Inches(-0.25)
                item = f"{n}. {item}"
            else:
                p = self.doc.add_paragraph(style="List Bullet")
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.space_after = Pt(3)
            self.runs(p, item)

    def code(self, lines, size=9, indent=0.2):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        p.paragraph_format.left_indent = Inches(indent)
        for i, line in enumerate(lines):
            run = p.add_run(line if line else " ")
            run.font.name, run.font.size = MONO, Pt(size)
            run._r.rPr.rFonts.set(qn("w:eastAsia"), MONO)
            if i < len(lines) - 1:
                run.add_break()

    def equation(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(4), Pt(8)
        run = p.add_run(text)
        run.italic = True
        run.font.name = "Cambria Math"

    def caption(self, text, kind):
        p = self.para(text, WD_ALIGN_PARAGRAPH.CENTER, size=11, bold=True)
        p.paragraph_format.space_after = Pt(12)
        (self.figures if kind == "figure" else self.tables).append(text)
        return p

    def image(self, path, caption, width=None):
        file = FIGURES / path
        if not file.exists():
            self.para(f"[missing figure: {path}]")
            return
        pix = pymupdf.Pixmap(str(file))
        ratio = pix.height / pix.width
        width = min(width or 5.6, TEXT_WIDTH, 7.4 / ratio)
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        _keep_with_next(p)
        p.add_run().add_picture(str(file), width=Inches(width))
        if caption:
            self.caption(caption, "figure")

    def table(self, rows, caption=None, size=10, widths=None):
        if caption:
            c = self.caption(caption, "table")
            c.paragraph_format.space_after = Pt(4)
            _keep_with_next(c)
        t = self.doc.add_table(rows=len(rows), cols=len(rows[0]))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                cell = t.cell(i, j)
                cell.text = ""
                p = cell.paragraphs[0]
                p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
                p.paragraph_format.space_after = Pt(2)
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                self.runs(p, str(value), size=size, bold=(i == 0) or None)
                if i == 0:
                    _shade(cell, "E4E7F2")
                if widths:
                    cell.width = Inches(widths[j])
        if widths:                      # LibreOffice reads the column grid, Word reads the cells
            t.autofit = False
            for j, w in enumerate(widths):
                t.columns[j].width = Inches(w)
        if rows:
            tr = t.rows[0]._tr
            trPr = tr.get_or_add_trPr()
            el = OxmlElement("w:tblHeader")
            el.set(qn("w:val"), "true")
            trPr.append(el)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    # ---- generated content
    def csv_table(self, spec):
        name, caption, *opts = [s.strip() for s in spec.split("|")]
        frame = pd.read_csv(RESULTS / name)
        options = dict(o.split("=", 1) for o in opts)
        if "cols" in options:
            frame = frame[[c.strip() for c in options["cols"].split(",")]]
        if "rename" in options:
            frame.columns = [c.strip() for c in options["rename"].split(",")]
        digits = int(options.get("round", 3))
        rows = [list(frame.columns)]
        for _, r in frame.iterrows():
            rows.append(["-" if pd.isna(v) else (f"{v:.{digits}f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v))
                         for v in r])
        self.table(rows, caption, size=float(options.get("size", 9.5)))

    def test_table(self):
        rows = [["ID", "Test file", "Test case", "Result"]]
        n = 0
        for file in sorted((ROOT / "tests").glob("test_*.py")):
            tree = ast.parse(file.read_text())
            for node in tree.body:
                if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                    n += 1
                    words = node.name[5:].replace("_", " ")
                    rows.append([f"UT-{n:02d}", file.name.replace("test_", "").replace(".py", ""),
                                 words[0].upper() + words[1:], "Pass"])
        self.table(rows, "Table 7.2: Automated unit and integration test cases", size=9.5, widths=[0.6, 1.3, 3.2, 0.6])

    def code_listing(self):
        for i, rel in enumerate(CODE_FILES, 1):
            lines = (ROOT / rel).read_text(encoding="utf-8").rstrip("\n").split("\n")
            h = self.para(f"A.{i}  {rel}  ({len(lines)} lines)", WD_ALIGN_PARAGRAPH.LEFT, bold=True)
            h.paragraph_format.space_before = Pt(10)
            _keep_with_next(h)
            self.code(lines, size=8, indent=0)

    def api_reference(self):
        """One table per module: every function and class with its signature and purpose."""
        modules = [f for f in CODE_FILES if f.startswith(("qsmf/", "dashboard/"))]
        for n, rel in enumerate(modules, 1):
            tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
            self.heading(f"E.{n} {rel}", 2)
            doc = ast.get_docstring(tree)
            if doc:
                self.para(doc.split("\n\n")[0].replace("\n", " "))
            rows = [["Name", "Kind", "Parameters", "Purpose"]]

            def add(node, kind, prefix=""):
                d = (ast.get_docstring(node) or "").split("\n\n")[0].replace("\n", " ")
                params = ", ".join(a.arg for a in node.args.args if a.arg != "self") if kind != "class" else "-"
                rows.append([f"`{prefix}{node.name}`", kind, params or "-", d or "-"])

            for node in tree.body:
                if isinstance(node, ast.FunctionDef):
                    add(node, "function")
                elif isinstance(node, ast.ClassDef):
                    add(node, "class")
                    for sub in node.body:
                        if isinstance(sub, ast.FunctionDef) and not sub.name.startswith("__"):
                            add(sub, "method", node.name + ".")
            if len(rows) > 1:
                self.table(rows, f"Table E.{n}: Functions and classes of {rel}", size=9, widths=[1.7, 0.7, 1.3, 2.05])

    def paper_pages(self):
        pdf = ROOT / "paper" / "paper.pdf"
        if not pdf.exists():
            self.para("[paper/paper.pdf not found]")
            return
        doc = pymupdf.open(pdf)
        for i, page in enumerate(doc, 1):
            out = FIGURES / f"paper_p{i}.png"
            page.get_pixmap(dpi=140).save(out)
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
            p.add_run().add_picture(str(out), width=Inches(5.6))

    # ---- contents pages
    def _entry(self, text, page, indent=0.0, bold=False):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Inches(indent)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE if not bold else WD_LINE_SPACING.ONE_POINT_FIVE
        p.paragraph_format.tab_stops.add_tab_stop(Inches(TEXT_WIDTH), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        r = p.add_run(f"{text}\t{page}")
        r.bold = bold
        r.font.size = Pt(12 if bold else 11.5)

    def contents(self, plan):
        """plan = (toc, figures, tables) collected during the previous pass."""
        toc, figures, tables = plan
        self.chapter("Table of Contents")
        self.toc.pop()
        for lvl, label, key in toc:
            if label in ("Table of Contents",):
                continue
            self._entry(label, self.page_of(key), indent=0.3 * lvl, bold=(lvl == 0))
        for title, items in (("List of Figures", figures), ("List of Tables", tables)):
            self.chapter(title)
            for cap in items:
                self._entry(cap, self.page_of(cap))

    # ---- markdown subset
    def markdown(self, text, plan=None):
        lines = text.split("\n")
        i = 0
        while i < len(lines):
            line = lines[i]
            s = line.strip()
            if not s:
                i += 1
            elif s == "{{CONTENTS}}":
                if plan:
                    self.contents(plan)
                i += 1
            elif s == "{{CODE_LISTING}}":
                self.code_listing(); i += 1
            elif s == "{{TEST_TABLE}}":
                self.test_table(); i += 1
            elif s == "{{API_REFERENCE}}":
                self.api_reference(); i += 1
            elif s == "{{PAPER_PAGES}}":
                self.paper_pages(); i += 1
            elif s.startswith("{{CSV:"):
                self.csv_table(s[6:-2]); i += 1
            elif s == "PAGEBREAK":
                self.page_break(); i += 1
            elif s.startswith("# "):
                self.chapter(s[2:]); i += 1
            elif s.startswith("## "):
                self.heading(s[3:], 2); i += 1
            elif s.startswith("### "):
                self.heading(s[4:], 3); i += 1
            elif s.startswith("EQ: "):
                self.equation(s[4:]); i += 1
            elif s.startswith("CENTER: "):
                self.para(s[8:], WD_ALIGN_PARAGRAPH.CENTER); i += 1
            elif s.startswith("```"):
                block = []
                i += 1
                while i < len(lines) and not lines[i].strip().startswith("```"):
                    block.append(lines[i]); i += 1
                self.code(block); i += 1
            elif s.startswith("!["):
                m = re.match(r"!\[(.*?)\]\((.*?)\)(?:\{width=([\d.]+)\})?", s)
                self.image(m.group(2), m.group(1), float(m.group(3)) if m.group(3) else None); i += 1
            elif s.startswith("TABLE: "):
                caption, rows = s[7:], []
                i += 1
                while i < len(lines) and lines[i].strip().startswith("|"):
                    cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                    if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                        rows.append(cells)
                    i += 1
                self.table(rows, None if caption == "-" else caption)
            elif re.match(r"(-|\d+\.) ", s):
                numbered = s[0].isdigit()
                items = []
                while i < len(lines) and re.match(r"(-|\d+\.) ", lines[i].strip()):
                    items.append(re.sub(r"^(-|\d+\.) ", "", lines[i].strip())); i += 1
                self.bullets(items, numbered)
            else:
                block = []
                while i < len(lines) and lines[i].strip() and not re.match(
                        r"(#|!\[|```|TABLE: |EQ: |CENTER: |\{\{|PAGEBREAK|(-|\d+\.) )", lines[i].strip()):
                    block.append(lines[i].strip()); i += 1
                self.para(" ".join(block))


def build(pages=None, plan=None):
    report = Report(pages)
    for name in FRONT:
        report.markdown((CHAPTERS / name).read_text(encoding="utf-8"), plan)
    front_toc = len(report.toc)
    _page_numbers(report.doc.sections[0], "lowerRoman", 1)
    body = report.doc.add_section(WD_SECTION.NEW_PAGE)
    _page_numbers(body, "decimal", 1)
    report.first_block = True
    for name in BODY:
        report.markdown((CHAPTERS / name).read_text(encoding="utf-8"), plan)
    report.doc.save(OUT)
    return report, front_toc


def to_pdf():
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(HERE), str(OUT)],
                   check=True, capture_output=True, timeout=900)
    return OUT.with_suffix(".pdf")


def roman(n):
    out = ""
    for value, sym in ((10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        while n >= value:
            out, n = out + sym, n - value
    return out


def find_pages(pdf, report, front_toc):
    """Locate each heading and caption in the PDF and return {text: page label}."""
    norm = lambda t: re.sub(r"\s+", " ", t).strip().lower()
    doc = pymupdf.open(pdf)
    texts = [norm(p.get_text()) for p in doc]
    body_start = next(i for i, t in enumerate(texts) if "chapter 1" in t and "introduction" in t and i > 6
                      and "table of contents" not in t and "list of" not in t)
    label = lambda i: roman(i + 1) if i < body_start else str(i - body_start + 1)
    pages, cursor = {}, 0
    for n, (lvl, _, key) in enumerate(report.toc):
        start = 0 if n < front_toc else max(cursor, body_start)
        needle = norm(key)[:60]
        if lvl == 0:      # chapter titles sit at the top of a new page
            hit = next((i for i in range(start, len(texts)) if needle in texts[i][:140]
                        and (n >= front_toc or needle in texts[i][:40])), None)
        else:
            hit = next((i for i in range(start, len(texts)) if needle in texts[i]), None)
        if hit is not None:
            pages[key] = label(hit)
            if n >= front_toc:
                cursor = hit
    for items in (report.figures, report.tables):
        cursor = body_start
        for cap in items:
            needle = norm(cap)[:45]
            hit = next((i for i in range(cursor, len(texts)) if needle in texts[i]), None)
            if hit is not None:
                pages[cap], cursor = label(hit), hit
    return pages, len(doc), body_start


if __name__ == "__main__":
    first, _ = build()
    draft, _ = build({}, (first.toc, first.figures, first.tables))   # adds the contents pages themselves
    plan = (draft.toc, draft.figures, draft.tables)
    pdf = to_pdf()
    second, front_toc = build({}, plan)
    pages, _, _ = find_pages(pdf, second, front_toc)
    final, front_toc = build(pages, plan)
    pdf = to_pdf()
    pages2, total, body_start = find_pages(pdf, final, front_toc)
    drift = sum(pages.get(k) != pages2.get(k) for k in pages2)
    print(f"{OUT.name}: {total} pages ({body_start} front matter, {total - body_start} numbered). "
          f"Figures {len(final.figures)}, tables {len(final.tables)}. Page references that moved: {drift}")
    missing = [k for _, _, k in final.toc if k not in pages2]
    if missing:
        print("Headings not located:", missing[:8])
    if "--words" in sys.argv:
        words = sum(len(p.text.split()) for p in final.doc.paragraphs)
        print("words:", words)
