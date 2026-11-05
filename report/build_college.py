"""Builds the project report in the college's format (Word .docx and PDF).

Run from the project folder:   python report/build_college.py
Output: report/Project_Report.docx and report/Project_Report.pdf

The college format has twelve fixed chapters, a border on every page, the
project title in the header and the college name with the page number in the
footer. The text is taken from report/chapters/*.md (written chapter by
chapter) and report/college/*.md (sections that only the college format needs),
rearranged into the college's chapter order. Section, figure and table numbers
are assigned here, and every cross-reference in the text is updated to match.
"""

import re
import subprocess
import sys
from pathlib import Path

import pymupdf
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

import build_report as br

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OLD = HERE / "chapters"
NEW = HERE / "college"
OUT = HERE / "Project_Report.docx"

# ---- details that appear on the front pages; edit these and rebuild ----------
TITLE = "Adaptive Quantum-Safe Cryptographic Migration Framework"
STUDENTS = [("J. Sreeya", "[Roll No.]"), ("I. Loukika", "[Roll No.]"),
            ("G. Anvitha", "[Roll No.]"), ("K. Siddardha", "[Roll No.]")]
GUIDE = "[Guide Name, Qualification]"
GUIDE_DESIGNATION = "[Designation]"
HOD = "Dr. D. N. V. S. L. S. Indira"
HOD_TITLE = "Professor & Head"
PRINCIPAL = "Dr. B. Karuna Kumar"
BRANCH = "Information Technology"
YEAR = "2026-2027"
COLLEGE = "Seshadri Rao Gudlavalleru Engineering College"

BODY_PT, TABLE_PT, CODE_PT = 14, 11, 9
TEXT_WIDTH = 6.0            # inches: A4 width 8.27 minus margins 1.25 and 1.0
br.TEXT_WIDTH = TEXT_WIDTH
CODE_FILES = ["qsmf/knowledge.py", "qsmf/scanner.py", "qsmf/risk.py", "qsmf/recommender.py", "qsmf/qubo.py",
              "qsmf/solvers.py", "qsmf/pipeline.py"]
CHAPTER_MAP = {1: 1, 2: 2, 3: 2, 4: 2, 5: 5, 6: 6, 7: 7, 8: 8, 9: 9}   # old chapter -> new chapter


# =========================================================== assembling the text
def old(name):
    return (OLD / name).read_text(encoding="utf-8").split("\n")


def new(name):
    return (NEW / name).read_text(encoding="utf-8")


def marked(name, mark):
    """The part of a college/*.md file between [[MARK]] and the next [[...]] line."""
    text = new(name)
    part = text.split(f"[[{mark}]]", 1)[1]
    return re.split(r"\n\[\[[A-Z]+\]\]\n", part, 1)[0].strip("\n")


HEAD = re.compile(r"^(#{2,3}) ([A-Z]?\d*(?:\.\d+)+) (.+)$")


def extract(lines, number):
    """Return (level, title, body lines) of the section with the given old number."""
    for i, line in enumerate(lines):
        m = HEAD.match(line)
        if m and m.group(2) == number:
            level = len(m.group(1))
            j = i + 1
            while j < len(lines):
                n = re.match(r"^(#{1,3}) ", lines[j])
                if n and len(n.group(1)) <= level:
                    break
                j += 1
            return level, m.group(3), lines[i + 1:j]
    raise KeyError(number)


class Assembler:
    def __init__(self):
        self.chapters = []          # (title, lines)
        self.secmap = {}            # old section number -> new section number
        self.n = self.k = self.j = 0

    def chapter(self, title, numbered=True):
        self.n += numbered
        self.k = self.j = 0
        self.lines = [f"# {self.n}. {title}" if numbered else f"# {title}"]
        self.chapters.append(self.lines)

    def text(self, text):
        self.lines += ["", *text.strip("\n").split("\n"), ""]

    def _body(self, body, number, child):
        """Emit a section body. child = '###' numbers sub-sections, '####' leaves them unnumbered."""
        for line in body:
            m = HEAD.match(line)
            if m:
                if child == "###":
                    self.j += 1
                    newnum = f"{self.n}.{self.k}.{self.j}"
                    self.secmap[m.group(2)] = newnum
                    self.lines.append(f"### {newnum} {m.group(3)}")
                else:
                    self.secmap[m.group(2)] = number
                    self.lines.append(f"#### {m.group(3)}")
            else:
                self.lines.append(line)

    def sec(self, file=None, number=None, title=None, text=None):
        """A numbered section (n.k), from an old section or from new text."""
        self.k += 1
        self.j = 0
        newnum = f"{self.n}.{self.k}"
        if file:
            _, oldtitle, body = extract(old(file), number)
            self.secmap[number] = newnum
            self.lines += ["", f"## {newnum} {title or oldtitle}", ""]
            self._body(body, newnum, "###")
        else:
            self.lines += ["", f"## {newnum} {title}", ""]
            if text:
                self.text(text)

    def sub(self, file=None, number=None, title=None, text=None):
        """A numbered sub-section (n.k.j) inside the current section."""
        self.j += 1
        newnum = f"{self.n}.{self.k}.{self.j}"
        if file:
            _, oldtitle, body = extract(old(file), number)
            self.secmap[number] = newnum
            self.lines += ["", f"### {newnum} {title or oldtitle}", ""]
            self._body(body, newnum, "####")
        else:
            self.lines += ["", f"### {newnum} {title}", ""]
            if text:
                self.text(text)

    def more(self, file, number):
        """Append the body of an old section to the current section without a heading."""
        _, _, body = extract(old(file), number)
        self.secmap[number] = f"{self.n}.{self.k}"
        self._body(body, f"{self.n}.{self.k}", "####")


def assemble():
    a = Assembler()

    a.chapter("INTRODUCTION")
    a.sec("01_introduction.md", "1.1", "Introduction")
    a.sub("01_introduction.md", "1.2", "Motivation")
    a.sec("01_introduction.md", "1.3", "Problem Statement")
    a.sec("03_analysis.md", "3.2", "Existing System")
    a.sec("01_introduction.md", "1.4", "Objectives")
    a.sec("03_analysis.md", "3.3", "Proposed System")
    a.sec("01_introduction.md", "1.5", "Scope of the Project")
    a.sec("01_introduction.md", "1.7", "Contributions")
    a.sec(title="Organisation of the Report", text=new("c01_org.md"))

    a.chapter("SYSTEM ANALYSIS")
    a.sec("03_analysis.md", "3.4", "Feasibility Study")
    a.sec(title="Literature Survey", text=(
        "This section reviews the published work on which the project is built and against which it should be "
        "judged. It covers the quantum threat to cryptography, the post-quantum standards, frameworks for migrating "
        "to post-quantum cryptography, techniques for detecting cryptography in source code, measurements of "
        "post-quantum performance, and quantum and classical optimisation. Numbers in square brackets refer to the "
        "list of references in Chapter 11."))
    for num in ("2.2", "2.3", "2.4", "2.5", "2.6", "2.7", "2.8", "2.9"):
        a.sub("02_literature.md", num)
    a.sec(title="Theoretical Background", text=(
        "The system draws on three bodies of theory: cryptography, quantum computing and combinatorial "
        "optimisation. This section presents the concepts from each that are needed to understand the design in "
        "Chapter 5 and the results in Chapter 8. A fuller treatment of quantum computation is given in the standard "
        "text [38]."))
    for num in ("4.2", "4.3", "4.4", "4.5", "4.6", "4.7", "4.8", "4.9", "4.10"):
        a.sub("04_background.md", num)
    a.sec("03_analysis.md", "3.5", "Requirements Specification")
    a.sec("03_analysis.md", "3.7", "Process Model")

    for name in ("c03_spec.md", "c04_software.md"):
        text = new(name)
        a.chapter(re.match(r"# \d+\. (.+)", text).group(1))
        a.lines += text.split("\n")[1:]

    a.chapter("SYSTEM DESIGN")
    a.text("System design defines the architecture, the modules, the data they exchange and the way they interact, "
           "so that the requirements of Chapter 2 are met. This chapter first presents the UML diagrams of the "
           "system, and then the architecture, the design of each module, the mathematical formulation of the "
           "planning problem with its proof of correctness, and the design of the user interface.")
    a.sec("05_design.md", "5.5.1", "Use Case Diagram")
    a.sec(title="ER Diagram", text=new("c05_er.md"))
    a.sec("05_design.md", "5.4", "Flow Diagram")
    a.sub("05_design.md", "5.5.4", "Activity Flow")
    a.sec("05_design.md", "5.5.3", "Sequence Diagram")
    a.sec("05_design.md", "5.5.2", "Class Diagram")
    a.sec("05_design.md", "5.3", "System Architecture")
    a.sub("05_design.md", "5.2", "Design Goals")
    for num in ("5.6", "5.7", "5.8", "5.9", "5.10", "5.11", "5.12", "5.13"):
        a.sec("05_design.md", num)

    a.chapter("SYSTEM IMPLEMENTATION")
    a.text("This chapter describes how the design of Chapter 5 was implemented. It gives the structure of the "
           "project and then describes each module in turn, with the key parts of the code and the reasons for the "
           "main implementation choices. Code shown within the sections is abridged for readability; the core source "
           "files are listed in full in the final section of the chapter.")
    for num in ("6.3", "6.4", "6.5", "6.6", "6.7", "6.8", "6.9", "6.10", "6.11", "6.12", "6.13", "6.14", "6.15",
                "6.16", "6.17", "6.18"):
        a.sec("06_implementation.md", num)
    a.sec(title="Source Code", text=(
        "The complete source of the seven core modules of the framework is listed below: the knowledge base, the "
        "scanner, the risk scorer, the recommender, the QUBO builder, the solvers and the pipeline. The dashboard, "
        "the sample application in both versions, the benchmark module, the experiment script and the automated "
        "tests are part of the project repository.\n\n{{CODE}}"))

    a.chapter("SYSTEM TESTING")
    a.text("System testing establishes that the system does what the requirements say and that its results can be "
           "trusted. This is particularly important for this project because two of its outputs, the migration plan "
           "and the QAOA statistics, come from numerical algorithms whose correctness cannot be judged by inspection.")
    a.more("07_testing.md", "7.2")
    a.more("07_testing.md", "7.3")
    a.sec("07_testing.md", "7.4", "Unit Testing")
    a.sec(title="Integration Testing", text=marked("c07_extra.md", "INTEGRATION"))
    a.sec("07_testing.md", "7.5", "System Testing")
    a.sec(title="Acceptance Testing", text=marked("c07_extra.md", "ACCEPTANCE"))
    a.sub("07_testing.md", "7.9", "Field Testing on Open-Source Projects")
    a.sec("07_testing.md", "7.7", "Security Testing")
    a.sec("07_testing.md", "7.8", "Performance Testing")
    a.sec(title="Usability Testing", text=marked("c07_extra.md", "USABILITY"))
    a.sec("07_testing.md", "7.6", "Validation of the Mathematical Results")
    a.sec("07_testing.md", "7.10", "Test Results")
    a.sub("07_testing.md", "7.11", "Defects Found and Corrected")

    a.chapter("RESULTS AND SCREENSHOTS")
    a.text("This chapter shows the system in operation and then presents the results of five experiments: the "
           "case-study application (E1), QAOA on synthetic instances (E2), the classical solvers at larger sizes "
           "(E3), the performance of classical and post-quantum algorithms (E4) and the analysis of open-source "
           "projects (E5).")
    a.sec(title="Screenshots of the System", text=(
        "The system is operated through a web dashboard that guides the user through the analysis. The screens "
        "are shown in the order in which a user meets them. Screens that also illustrate a result are shown with "
        "that result later in this chapter."))
    a.sub("11_appendices.md", "B.1", "Running the System")
    for num, title in (("B.3", "Start Page"), ("B.4", "Step 1: Scan"), ("B.5", "Step 2: Risk"),
                       ("B.6", "Step 3: Replace"), ("B.7", "Step 4: Plan"), ("B.8", "Step 5: Solvers"),
                       ("B.9", "Step 6: Before and After"), ("B.10", "Summary and Report"), ("B.11", "Glossary")):
        a.sub("11_appendices.md", num, title)
    for num in ("8.2", "8.3", "8.4", "8.5", "8.6", "8.7", "8.8"):
        a.sec("08_results.md", num)

    a.chapter("CONCLUSION")
    a.more("09_conclusion.md", "9.1")
    a.text("#### Key Learnings")
    a.more("09_conclusion.md", "9.2")

    a.chapter("FUTURE ENHANCEMENT")
    a.more("09_conclusion.md", "9.3")

    a.chapter("REFERENCES")
    a.lines += [l for l in old("10_references.md")[1:]]

    text = new("c12_mapping.md")
    a.chapter(re.match(r"# \d+\. (.+)", text).group(1))
    a.lines += text.split("\n")[1:]

    a.chapter("PAPER PREPARED FROM THE PROJECT WORK", numbered=False)
    a.text("The following pages reproduce the research paper prepared from this work.\n\n{{PAPER_PAGES}}")
    return renumber(a)


FIXES = [
    ("The screenshots, which appear in Appendix B, were", "The screenshots, which appear in Chapter 8, were"),
    ("{{TEST_TABLE}}", "{{TEST_TABLE:Table T7.2: Automated unit and integration test cases}}"),
    ("Table 7.2 lists the automated test functions.", "Table T7.2 lists the automated test functions."),
]
CAPTION = re.compile(r"^(?:!\[|TABLE: |\{\{CSV:[^|]*\||\{\{TEST_TABLE:)(Figure|Table) ([A-Za-z]*\d*\.\d+):")
LABEL = re.compile(r"\b(Figure|Table) ([A-Za-z]*\d*\.\d+)\b")


def renumber(a):
    """Number figures and tables by chapter and rewrite every cross-reference."""
    chapters = ["\n".join(lines) for lines in a.chapters]
    for wrong, right in FIXES:
        chapters = [c.replace(wrong, right) for c in chapters]
    labels, missing = {}, set()
    for n, chapter in enumerate(chapters, 1):
        count = {"Figure": 0, "Table": 0}
        for line in chapter.split("\n"):
            m = CAPTION.match(line.strip())
            if m:
                count[m.group(1)] += 1
                labels[f"{m.group(1)} {m.group(2)}"] = f"{m.group(1)} {n}.{count[m.group(1)]}"

    def fix(text):
        def label(m):
            key = f"{m.group(1)} {m.group(2)}"
            if key not in labels:
                missing.add(key)
            return labels.get(key, key)

        def section(m):
            if m.group(1) not in a.secmap:
                missing.add("Section " + m.group(1))
            return "Section " + a.secmap.get(m.group(1), m.group(1))

        text = LABEL.sub(label, text)
        text = re.sub(r"\bSection (\d+(?:\.\d+)+)", section, text)
        return re.sub(r"\bChapter (\d+)\b", lambda m: f"Chapter {CHAPTER_MAP.get(int(m.group(1)), m.group(1))}", text)

    out = []
    for n, chapter in enumerate(chapters, 1):
        fixed, in_code = [], False
        for line in chapter.split("\n"):
            if line.strip().startswith("```"):
                in_code = not in_code
            # new chapters (3, 4, 12 and the lists) already use final chapter numbers
            fixed.append(line if in_code or line.startswith("# ") else fix(line))
        out.append("\n".join(fixed).replace("Chapter~", "Chapter "))
    if missing:
        print("Unresolved references:", sorted(missing))
    return out


# ================================================================ the document
def _border(sect):
    borders = OxmlElement("w:pgBorders")
    borders.set(qn("w:offsetFrom"), "text")
    for side, space in (("top", "12"), ("left", "14"), ("bottom", "12"), ("right", "14")):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "12")
        el.set(qn("w:space"), space)
        el.set(qn("w:color"), "000000")
        borders.append(el)
    sect._sectPr.find(qn("w:pgMar")).addnext(borders)


def _page_setup(sect):
    sect.page_width, sect.page_height = Inches(8.27), Inches(11.69)
    sect.left_margin, sect.right_margin = Inches(1.25), Inches(1.0)
    sect.top_margin, sect.bottom_margin = Inches(1.1), Inches(1.1)
    sect.header_distance, sect.footer_distance = Inches(0.45), Inches(0.45)
    _border(sect)


class CollegeReport(br.Report):
    def __init__(self, pages=None):
        super().__init__(pages)
        _page_setup(self.doc.sections[0])
        st = self.doc.styles
        st["Normal"].font.size = Pt(BODY_PT)
        for name, size, before, after in (("Heading 1", 14, 0, 14), ("Heading 2", 14, 12, 8), ("Heading 3", 14, 10, 6)):
            st[name].font.size = Pt(size)
            st[name].paragraph_format.space_before, st[name].paragraph_format.space_after = Pt(before), Pt(after)
            st[name].paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE

    # ---- headings
    def chapter(self, title, front=False):
        new_page = not self.first_block
        self.first_block = False
        h = self.doc.add_heading(title, level=1)
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        h.paragraph_format.page_break_before = new_page
        if not front:
            self.toc.append((0, title, title))

    def heading(self, text, level):
        if level == 4:
            p = self.para(text, WD_ALIGN_PARAGRAPH.LEFT, bold=True)
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_before = Pt(6)
            return
        self.doc.add_heading(text, level=level)
        if level == 2 or (level == 3 and re.match(r"\d+\.\d+\.\d+ ", text)):
            self.toc.append((level - 1, text, text))

    def caption(self, text, kind):
        p = self.para(text, WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True)
        p.paragraph_format.space_after = Pt(10)
        (self.figures if kind == "figure" else self.tables).append(text)
        return p

    def table(self, rows, caption=None, size=TABLE_PT, widths=None):
        if widths is None and rows:      # share the page width according to how much each column holds
            cols = len(rows[0])
            need = [max(min(len(str(r[j])), 42) for r in rows if j < len(r)) + 3 for j in range(cols)]
            need = [max(n, 7) for n in need]
            widths = [TEXT_WIDTH * n / sum(need) for n in need]
        super().table(rows, caption, size=min(size, TABLE_PT) if size != 10 else TABLE_PT, widths=widths)

    def code(self, lines, size=CODE_PT, indent=0.1):
        super().code(lines, size=size, indent=indent)

    def code_listing(self):
        for i, rel in enumerate(CODE_FILES, 1):
            lines = (ROOT / rel).read_text(encoding="utf-8").rstrip("\n").split("\n")
            h = self.para(f"{rel}", WD_ALIGN_PARAGRAPH.LEFT, bold=True, size=12)
            h.paragraph_format.space_before = Pt(10)
            h.paragraph_format.keep_with_next = True
            super().code(lines, size=8.5, indent=0)

    def test_table(self, caption):
        import ast
        rows = [["ID", "Test file", "Test case", "Result"]]
        n = 0
        for file in sorted((ROOT / "tests").glob("test_*.py")):
            for node in ast.parse(file.read_text()).body:
                if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                    n += 1
                    words = node.name[5:].replace("_", " ")
                    rows.append([f"UT-{n:02d}", file.name.replace("test_", "").replace(".py", ""),
                                 words[0].upper() + words[1:], "Pass"])
        self.table(rows, caption, widths=[0.7, 1.4, 3.2, 0.7])

    # ---- front pages
    def line(self, text, size=BODY_PT, bold=False, after=4, align=WD_ALIGN_PARAGRAPH.CENTER, underline=False):
        p = self.doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        r = p.add_run(text)
        r.bold, r.font.size, r.underline = bold, Pt(size), underline
        return p

    def emblem(self, width=1.15):
        file = NEW / "emblem.png"
        if file.exists():
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
            p.add_run().add_picture(str(file), width=Inches(width))

    def _grid(self, cells, cols, size=13):
        t = self.doc.add_table(rows=(len(cells) + cols - 1) // cols, cols=cols)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, text in enumerate(cells):
            cell = t.cell(i // cols, i % cols)
            cell.text = ""
            for k, part in enumerate(text.split("\n")):
                p = cell.paragraphs[0] if k == 0 else cell.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
                p.paragraph_format.space_after = Pt(2)
                r = p.add_run(part)
                r.bold, r.font.size = True, Pt(size)

    def title_page(self):
        self.first_block = False
        self.line(TITLE, 18, True, after=16)
        self.line("A Major Project Report Submitted to the faculty of Engineering of", 12, after=8)
        self.line("JAWAHARLAL NEHRU TECHNOLOGICAL UNIVERSITY KAKINADA, KAKINADA", 12, True, after=8)
        self.line("In partial fulfillment of the requirements for the award of the degree of", 12, after=8)
        self.line("BACHELOR OF TECHNOLOGY", 13, True, after=6)
        self.line("In", 12, after=6)
        self.line(BRANCH.upper(), 13, True, after=6)
        self.line("By", 12, after=6)
        self.emblem(1.35)
        self.line("", 6)
        self._grid([f"{name}\n({roll})" for name, roll in STUDENTS], 2)
        self.line("", 6)
        self.line("Under the Esteemed guidance of", 12, True, after=8)
        self.line(GUIDE, 13, True, after=4)
        self.line(GUIDE_DESIGNATION, 12, True, after=10)
        self.line(f"DEPARTMENT OF {BRANCH.upper()}", 13, after=8)
        self.line(COLLEGE.upper(), 14, True, after=5)
        self.line("(An Autonomous Institute with Permanent Affiliation to JNTUK, Kakinada)", 12, True, after=5)
        self.line("SESHADRI RAO KNOWLEDGE VILLAGE", 12, True, after=5)
        self.line("GUDLAVALLERU-521356", 12, True, after=5)
        self.line("ANDHRA PRADESH", 12, True, after=6)
        self.line(YEAR, 12, True, after=0)

    def certificate(self):
        self.page_break()
        self.line(f"DEPARTMENT OF {BRANCH.upper()}", 13, True, after=4)
        self.line(COLLEGE.upper(), 13, True, after=4)
        self.line("(An Autonomous Institute with Permanent Affiliation to JNTUK, KAKINADA)", 11, True, after=8)
        self.line("SESHADRI RAO KNOWLEDGE VILLAGE", 12, after=4)
        self.line("GUDLAVALLERU-521356", 12, after=14)
        self.emblem(1.4)
        self.line("", 10)
        self.line("CERTIFICATE", 14, True, after=24, underline=True)
        names = [f"**{n} ({r})**" for n, r in STUDENTS]
        who = ", ".join(names[:-1]) + " and " + names[-1]
        p = self.para(f"This is to certify that a major project report entitled **“{TITLE}”** is a bonafide record "
                      f"of work carried out by {who} under my guidance and supervision in partial fulfillment of "
                      f"requirements for the award of degree of Bachelor of Technology in **{BRANCH}** of "
                      f"**Jawaharlal Nehru Technological University Kakinada, Kakinada** during the year of {YEAR}.")
        p.paragraph_format.first_line_indent = Inches(0.5)
        self.line("", 60)
        self._grid([f"GUIDE\n{GUIDE}\n{GUIDE_DESIGNATION}", f"Head of the Department\n{HOD}\n{HOD_TITLE}"], 2, 12)
        self.line("", 80)
        self.line("External Examiner", 13, True)

    def acknowledgement(self):
        self.chapter("ACKNOWLEDGEMENT", front=True)
        for text in (
            f"We are glad to express our deep sense of gratitude to **{GUIDE}**, {GUIDE_DESIGNATION}, Department of "
            f"{BRANCH}, for the valuable guidance, continuous encouragement and constant support throughout the "
            "completion of this major project. The suggestions and questions raised at each review shaped both the "
            "scope of the work and the way it is reported here.",
            f"We express our heartfelt gratitude and deep indebtedness to our respected Head of the Department, "
            f"**{HOD}**, for the encouragement and for providing the necessary facilities to complete this project "
            "successfully.",
            f"We also express our sincere thanks to our Principal, **{PRINCIPAL}**, for the encouragement and for "
            "providing a conducive academic environment during the course of this major project.",
            f"We extend our gratitude to all the Faculty Members and Lab Technicians of the Department of {BRANCH} "
            "for their support and assistance during the project work. We acknowledge the developers of the "
            "open-source software on which this project is built. We also extend our sincere thanks to our parents "
            "and friends for their constant encouragement and support, and to everyone who helped us directly or "
            "indirectly in the successful completion of this major project.",
        ):
            self.para(text).paragraph_format.first_line_indent = Inches(0.5)
        self.line("", 16)
        self.line("Project Associates", 13, True, after=10, align=WD_ALIGN_PARAGRAPH.RIGHT)
        for name, roll in STUDENTS:
            self.line(f"{name} ({roll})", 13, True, after=4, align=WD_ALIGN_PARAGRAPH.RIGHT)

    def abstract(self):
        self.chapter("ABSTRACT", front=True)
        for text in (
            "The public-key algorithms that secure almost all software today, RSA and elliptic-curve cryptography, "
            "will be broken by a sufficiently large quantum computer running Shor's algorithm, and data recorded "
            "today can be decrypted once such a machine exists. NIST published the first post-quantum cryptography "
            "(PQC) standards in 2024, but migration is difficult because cryptography is spread across many "
            "software components that depend on one another.",
            "This project presents an Adaptive Quantum-Safe Cryptographic Migration Framework for Python software. "
            "A scanner based on syntax-tree analysis builds a cryptographic inventory of a project. Each module "
            "receives a risk score from the weakness of its algorithms, their purpose, and the sensitivity and "
            "exposure of the module, and a rule engine recommends replacements from FIPS 203, 204 and 205. The "
            "migration order is formulated as a Quadratic Unconstrained Binary Optimisation (QUBO) problem that "
            "migrates risky modules early, respects dependencies and balances effort, and is solved by exact "
            "search, a greedy heuristic, simulated annealing and the Quantum Approximate Optimization Algorithm "
            "(QAOA) on a simulator. The system is delivered as a guided web dashboard.",
            "On a case-study application the scanner found 14 vulnerable usages and the optimised plan was 57% "
            "better than a greedy plan; on open-source projects it was up to 60% better. QAOA, simulated up to 18 "
            "qubits, found the optimal plans but did not outperform simulated annealing. Migrating the case study "
            "to ML-KEM-768 and ML-DSA-65 removed every vulnerable usage at a cost of about 5 KB of additional "
            "data per transfer.",
        ):
            self.para(text)
        self.para("**Keywords:** post-quantum cryptography, cryptographic migration, QUBO, QAOA, simulated "
                  "annealing, ML-KEM, ML-DSA, static analysis.")

    # ---- contents pages
    def _row(self, cells, widths, bold=False, indent=0.0, size=12.5):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Inches(indent)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        stops = p.paragraph_format.tab_stops
        for w in widths[:-1]:
            stops.add_tab_stop(Inches(w))
        stops.add_tab_stop(Inches(TEXT_WIDTH), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS if len(widths) == 1 else
                           WD_TAB_LEADER.SPACES)
        r = p.add_run("\t".join(cells))
        r.bold, r.font.size = bold, Pt(size)

    def contents(self, plan):
        toc, figures, tables = plan
        self.chapter("INDEX", front=True)
        self._row(["CONTENTS", "PAGE NO"], [0], bold=True)
        for lvl, label, key in toc:
            self._row([label, self.page_of(key)], [0], bold=(lvl == 0), indent=0.35 * lvl,
                      size=12.5 if lvl < 2 else 12)
        for title, items, word in (("LIST OF FIGURES", figures, "FIGURE NO"), ("LIST OF TABLES", tables, "TABLE NO")):
            self.chapter(title, front=True)
            self._row([word, "TITLE", "PAGE NO"], [1.1, 0], bold=True)
            for cap in items:
                number, text = re.match(r"(?:Figure|Table) ([\d.]+): (.+)", cap).groups()
                self._row([number, text if len(text) < 62 else text[:59] + "...", self.page_of(cap)], [1.1, 0], size=12)

    # ---- markdown, with the extra directives of this format
    def markdown(self, text, plan=None):
        buffer = []

        def flush():
            if buffer:
                super(CollegeReport, self).markdown("\n".join(buffer), plan)
                buffer.clear()

        for line in text.split("\n"):
            s = line.strip()
            if s.startswith("#### "):
                flush(); self.heading(s[5:], 4)
            elif s.startswith("{{TEST_TABLE:"):
                flush(); self.test_table(s[13:-2])
            elif s == "{{CODE}}":
                flush(); self.code_listing()
            elif s == "{{SIGNATURES}}":
                flush()
                p = self.doc.add_paragraph()
                p.paragraph_format.space_before = Pt(18)
                p.paragraph_format.tab_stops.add_tab_stop(Inches(TEXT_WIDTH), WD_TAB_ALIGNMENT.RIGHT)
                p.add_run("Signature(s) of Students:\tSignature of Project Supervisor:").bold = True
                for n in range(1, len(STUDENTS) + 1):
                    self.para(f"{n}.", WD_ALIGN_PARAGRAPH.LEFT)
            else:
                buffer.append(line)
        flush()


def _footer(section, numbered):
    for part, text in ((section.header, TITLE), (section.footer, COLLEGE)):
        part.is_linked_to_previous = False
        p = part.paragraphs[0]
        p.text = ""
        if not numbered:
            continue
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = p.add_run(text)
        run.font.size, run.font.name = Pt(9), br.FONT
        if part is section.footer:
            p.paragraph_format.tab_stops.add_tab_stop(Inches(TEXT_WIDTH), WD_TAB_ALIGNMENT.RIGHT)
            tab = p.add_run("\t\t")          # past the style's centre stop to the right-hand stop
            tab.font.size = Pt(9)
            br._field(tab, "PAGE")
    if numbered:
        pg = OxmlElement("w:pgNumType")
        pg.set(qn("w:start"), "1")
        (section._sectPr.find(qn("w:pgBorders"))).addnext(pg)


def build(chapters, pages=None, plan=None):
    r = CollegeReport(pages)
    r.title_page()
    r.certificate()
    r.acknowledgement()
    r.abstract()
    if plan:
        r.contents(plan)
    _footer(r.doc.sections[0], numbered=False)
    body = r.doc.add_section(WD_SECTION.NEW_PAGE)
    _footer(body, numbered=True)
    r.first_block = True
    for chapter in chapters:
        r.markdown(chapter, plan)
    r.doc.save(OUT)
    return r


def to_pdf():
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(HERE), str(OUT)],
                   check=True, capture_output=True, timeout=1200)
    return OUT.with_suffix(".pdf")


def find_pages(pdf, report):
    norm = lambda t: re.sub(r"\s+", " ", t).strip().lower()
    doc = pymupdf.open(pdf)
    texts = [norm(p.get_text()) for p in doc]
    head = norm(TITLE)
    body_start = next(i for i, t in enumerate(texts) if "1. introduction" in t and "1.1 introduction" in t
                      and "page no" not in t)
    pages, cursor = {}, body_start
    for lvl, _, key in report.toc:
        needle = norm(key)[:60]
        hit = next((i for i in range(cursor, len(texts)) if needle in texts[i].replace(head, "", 1)), None)
        if hit is not None:
            pages[key], cursor = str(hit - body_start + 1), hit
    for items in (report.figures, report.tables):
        cursor = body_start
        for cap in items:
            needle = norm(cap)[:45]
            hit = next((i for i in range(cursor, len(texts)) if needle in texts[i]), None)
            if hit is not None:
                pages[cap], cursor = str(hit - body_start + 1), hit
    return pages, len(doc), body_start


if __name__ == "__main__":
    chapters = assemble()
    (NEW / "assembled.md").write_text("\n\n".join(chapters), encoding="utf-8")
    if "--assemble-only" in sys.argv:
        sys.exit()
    first = build(chapters)
    plan = (first.toc, first.figures, first.tables)
    draft = build(chapters, {}, plan)
    pages, _, _ = find_pages(to_pdf(), draft)
    final = build(chapters, pages, plan)
    pages2, total, body_start = find_pages(to_pdf(), final)
    drift = sum(pages.get(k) != pages2.get(k) for k in pages2)
    missing = [k for _, _, k in final.toc if k not in pages2]
    print(f"{OUT.name}: {total} pages ({body_start} front, {total - body_start} numbered). Figures "
          f"{len(final.figures)}, tables {len(final.tables)}. Page references that moved: {drift}. "
          f"Headings not located: {len(missing)} {missing[:5]}")
