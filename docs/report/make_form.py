import sys
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

S = '/tmp/claude-0/s/727904204617/scratchpad'
d = Document()
st = d.styles['Normal']; st.font.name = 'Times New Roman'; st.font.size = Pt(10)
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
st.paragraph_format.space_after = Pt(0); st.paragraph_format.line_spacing = 1.0
sec = d.sections[0]
sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
sec.top_margin = sec.bottom_margin = Inches(0.4); sec.left_margin = sec.right_margin = Inches(0.55)
W = 8.27 - 1.1

def run(p, text, bold=False, size=None, underline=False, italic=False):
    r = p.add_run(text); r.bold = bold; r.underline = underline; r.italic = italic
    if size: r.font.size = Pt(size)
    return r

def no_borders(t):
    tblPr = t._tbl.tblPr; b = OxmlElement('w:tblBorders')
    for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        e = OxmlElement(f'w:{side}'); e.set(qn('w:val'), 'nil'); b.append(e)
    tblPr.append(b)

def widths(t, ws):
    t.autofit = False
    for j, w in enumerate(ws):
        t.columns[j].width = Inches(w)
        for c in t.columns[j].cells: c.width = Inches(w)

# ---- header
h = d.add_table(rows=1, cols=2); no_borders(h); widths(h, [1.1, W - 1.1])
h.cell(0, 0).paragraphs[0].add_run().add_picture(f'{S}/lnct_logo.png', width=Inches(0.95))
c = h.cell(0, 1); c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run(p, 'LAKSHMI NARAIN COLLEGE OF TECHNOLOGY,\nBHOPAL', bold=True, size=17)
p = d.add_paragraph(); pPr = p._p.get_or_add_pPr(); bd = OxmlElement('w:pBdr'); bt = OxmlElement('w:bottom')
bt.set(qn('w:val'), 'single'); bt.set(qn('w:sz'), '18'); bt.set(qn('w:color'), '000000'); bd.append(bt); pPr.append(bd)

p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(6)
run(p, 'PROJECT EVALUATION SHEET', bold=True, size=12, underline=True)

def heading(text):
    p = d.add_paragraph(); p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(3)
    run(p, text, bold=True, size=11.5)

def fields(rows):
    t = d.add_table(rows=len(rows), cols=4); no_borders(t); widths(t, [1.95, 2.0, 1.15, W - 5.1])
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            p = t.cell(i, j).paragraphs[0]; p.paragraph_format.space_after = Pt(2)
            if j % 2 == 0: run(p, v, bold=True)
            else: run(p, v, underline=bool(v.strip()))

heading('1.  TEAM DETAILS')
fields([
    ['•  Project: Major/Minor:', 'Minor (Mini Project, BT-107)', 'Group No:', ' '],
    ['•  Name of Students: (S.1)', 'Prakhar Porwal', '(S.2)', 'Ojashva Prateek Jadia'],
    ['•                            (S.3)', 'Piyush Shivnani', '(S.4)', 'Prabhanshu Choubey'],
    ['•  Branch :', 'CSE (Section III-D)', 'Semester:', 'III'],
    ["•  Guide's Name :", 'Prof. Susheel Gupta', 'Specialization:', 'AI & Full-Stack Web Development'],
])

heading('2.  PROJECT DETAIL')
t = d.add_table(rows=3, cols=4); no_borders(t); widths(t, [1.95, 2.6, 1.75, W - 6.3])
data = [
    ['•  Project Title:', 'ClaimCheck – AI-Powered Dispute Defence Assistant for PayPal Merchants', 'Approved Date:', ' '],
    ['•  Tools Required:', 'React, Tailwind CSS, AG Grid / AG Studio, Python FastAPI, Google Gemini API, Tesseract OCR, PostgreSQL / SQLite, Render, PayPal Sandbox API, Git & GitHub', '', ''],
    ['•  Starting Date:', '15-10-2026', 'Expected completion:', '16-12-2026'],
]
for i, row in enumerate(data):
    for j, v in enumerate(row):
        p = t.cell(i, j).paragraphs[0]; p.paragraph_format.space_after = Pt(2)
        if j % 2 == 0: run(p, v, bold=True)
        else: run(p, v, underline=bool(v.strip()))
m = t.cell(1, 1).merge(t.cell(1, 3))
for extra in m.paragraphs[1:]: extra._p.getparent().remove(extra._p)
d.add_paragraph().paragraph_format.space_after = Pt(0)

PH = [
    ('15-10-2026 to 25-10-2026', 'Problem identification, study of the PayPal dispute process, literature review and requirement analysis.'),
    ('26-10-2026 to 05-11-2026', 'Learning the tools (React, FastAPI, Gemini, OCR); system design: architecture, database and UI design.'),
    ('06-11-2026 to 07-11-2026', 'Core web app (React + FastAPI), evidence upload and OCR (English + Hindi), PayPal Sandbox API, deployment on Render.'),
    ('08-11-2026 to 10-11-2026', 'AI pipeline (PII masking, claim cross-check, evidence score), AG Grid / AG Studio analytics, security and 72 automated tests.'),
    ('11-11-2026 to 15-12-2026', 'Testing with demo cases, bug fixing, UI refinement, project report and presentation preparation.'),
]
g = d.add_table(rows=6, cols=6); g.style = 'Table Grid'; g.alignment = WD_TABLE_ALIGNMENT.CENTER
widths(g, [0.75, 0.95, 2.2, 1.2, 1.1, W - 6.2])
for j, v in enumerate(['S. No.', 'Date', 'Details of Works Carried out', 'Grade', 'Suggestion For Improvement', 'Remark']):
    p = g.cell(0, j).paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; run(p, v, bold=True)
for i, (dt, work) in enumerate(PH, 1):
    g.cell(i, 0).vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    run(g.cell(i, 0).paragraphs[0], f'Phase {i}', bold=True)
    run(g.cell(i, 1).paragraphs[0], dt, size=9.5)
    run(g.cell(i, 2).paragraphs[0], work, size=9.5)
    gp = g.cell(i, 3).paragraphs[0]
    for k in range(1, 5): run(gp, f'S.{k} ________' + ('\n' if k < 4 else ''), size=9.5)

t = d.add_table(rows=1, cols=3); no_borders(t); widths(t, [2.5, 2.45, W - 4.95])
for j, (a, b) in enumerate([('Date of Submission: ', '16-12-2026'), ('Date of Presentation: ', '__________'), ('Approved/Not Approved: ', '________')]):
    p = t.cell(0, j).paragraphs[0]; p.paragraph_format.space_before = Pt(6); run(p, a, bold=True); run(p, b, underline=b[0] != '_')

heading('3.  EVALUATION (by Project Enhancement Cell)')
e = d.add_table(rows=5, cols=6); e.style = 'Table Grid'; widths(e, [1.25, 1.35, 1.25, 1.2, 1.3, W - 6.35])
for j, v in enumerate(['Signature: Students', 'Individual Performance', 'Innovativeness', 'Overall Grade', 'Any Comments', '']):
    run(e.cell(0, j).paragraphs[0], v, bold=True)
for i, n in enumerate(['(S.1)', '(S.2)', '(S.3)', '(S.4)'], 1):
    p = e.cell(i, 0).paragraphs[0]; run(p, n, size=9.5)
    e.rows[i].height = Inches(0.26)

t = d.add_table(rows=2, cols=2); no_borders(t); widths(t, [W / 2, W / 2])
for (i, j), v in {(0, 0): '•  Paper Published / Award ________ (Yes/No)', (0, 1): '•  Recommended for Competition ________ (Yes/No)',
                  (1, 0): '•  Financial Support ________ (Yes/No)', (1, 1): '•  Any Other ________ (Yes/No)'}.items():
    p = t.cell(i, j).paragraphs[0]; p.paragraph_format.space_before = Pt(6); run(p, v, bold=True)

d.save(sys.argv[1])
