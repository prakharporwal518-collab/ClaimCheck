"""Builds the ClaimCheck project report (.docx). Run twice: pages.json (from the PDF) fills the index."""
import json, os, sys
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

S = os.path.dirname(os.path.abspath(__file__))
REPO = '/home/user/ClaimCheck'
OUT = sys.argv[1]
PAGES = json.load(open(f'{S}/pages.json')) if os.path.exists(f'{S}/pages.json') else {}
BLUE = RGBColor(0x1F, 0x3A, 0x93)

d = Document()
st = d.styles['Normal']
st.font.name = 'Times New Roman'; st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = 1.15
for s in d.sections:
    s.top_margin = s.bottom_margin = Inches(1); s.left_margin = Inches(1.25); s.right_margin = Inches(1)


def para(text='', bold=False, size=None, align=None, italic=False, color=None, after=None, before=None):
    p = d.add_paragraph()
    if align == 'c': p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == 'j': p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if after is not None: p.paragraph_format.space_after = Pt(after)
    if before is not None: p.paragraph_format.space_before = Pt(before)
    add_runs(p, text, bold, size, italic, color)
    return p


def add_runs(p, text, bold=False, size=None, italic=False, color=None):
    # **bold** spans inside text
    for i, part in enumerate(text.split('**')):
        if not part: continue
        r = p.add_run(part); r.bold = bold or i % 2 == 1; r.italic = italic
        if size: r.font.size = Pt(size)
        if color: r.font.color.rgb = color


def body(text): return para(text, align='j')


def bullets(items):
    for t in items:
        p = d.add_paragraph(style='List Bullet'); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(3); add_runs(p, t)


def numbered(items):
    # numbers written as text, so every list starts again at 1
    for i, t in enumerate(items, 1):
        p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.35); p.paragraph_format.first_line_indent = Inches(-0.3)
        p.paragraph_format.space_after = Pt(3); add_runs(p, f'{i}.  ' + t)


def chapter(num, title):
    p = d.add_paragraph(); p.paragraph_format.page_break_before = True
    p.paragraph_format.space_after = Pt(14)
    r = p.add_run(f'CHAPTER {num}' if num else ''); r.bold = True; r.font.size = Pt(13); r.font.color.rgb = BLUE
    h = d.add_heading(title.upper(), level=1)
    for r in h.runs: r.font.name = 'Times New Roman'; r.font.size = Pt(18); r.font.color.rgb = BLUE
    h.paragraph_format.space_after = Pt(12)


def sub(title):
    h = d.add_heading(title, level=2)
    for r in h.runs: r.font.name = 'Times New Roman'; r.font.size = Pt(14); r.font.color.rgb = RGBColor(0x11, 0x18, 0x27)
    h.paragraph_format.space_before = Pt(10); h.paragraph_format.space_after = Pt(4)


def shade(cell, hex_):
    tc = cell._tc.get_or_add_tcPr(); sh = OxmlElement('w:shd')
    sh.set(qn('w:val'), 'clear'); sh.set(qn('w:color'), 'auto'); sh.set(qn('w:fill'), hex_); tc.append(sh)


def table(rows, widths=None, header=True):
    t = d.add_table(rows=len(rows), cols=len(rows[0])); t.style = 'Table Grid'; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.text = ''
            p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(0)
            add_runs(p, str(v), bold=header and i == 0, size=10.5)
            if header and i == 0: shade(c, 'DCE4F7')
            if widths: c.width = Inches(widths[j])
    if widths:
        t.autofit = False
        for j, w in enumerate(widths): t.columns[j].width = Inches(w)
    # keep the whole table on one page: rows never split, every row stays with the next one
    for i, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr(); cs = OxmlElement('w:cantSplit'); trPr.append(cs)
        if i < len(t.rows) - 1:
            for c_ in row.cells:
                for p_ in c_.paragraphs: p_.paragraph_format.keep_with_next = True
    d.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


fig_no = [0]
def figure(path, caption, width=5.0):
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Inches(width))
    fig_no[0] += 1
    para(f'Figure {fig_no[0]}: {caption}', italic=True, size=10.5, align='c', after=10)


def page_number_footer(section):
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    for tag, txt in (('begin', None), (None, 'PAGE'), ('end', None)):
        if tag:
            e = OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'), tag)
        else:
            e = OxmlElement('w:instrText'); e.set(qn('xml:space'), 'preserve'); e.text = txt
        r._r.append(e)
    r.font.size = Pt(10)


# ------------------------------------------------------------------ FRONT PAGE (LNCT format)
def page_border(section):
    sp = section._sectPr; b = OxmlElement('w:pgBorders'); b.set(qn('w:offsetFrom'), 'page')
    for side in ('top', 'left', 'bottom', 'right'):
        e = OxmlElement(f'w:{side}'); e.set(qn('w:val'), 'double'); e.set(qn('w:sz'), '6')
        e.set(qn('w:space'), '24'); e.set(qn('w:color'), '000000'); b.append(e)
    sp.find(qn('w:pgMar')).addnext(b)
page_border(d.sections[0])

para('LAKSHMI NARAIN COLLEGE OF TECHNOLOGY', size=14, align='c', after=2, before=20)
para('BHOPAL', size=14, align='c', after=10)
lp = d.add_paragraph(); lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
lp.add_run().add_picture(f'{S}/lnct_logo.png', width=Inches(2.0))
para('INTERNSHIP / MINI PROJECT', size=12, align='c', before=10, after=2)
para('BT-107', size=12, align='c', after=8)
para('A PROJECT REPORT ON', size=10, align='c', after=2)
para('CLAIMCHECK', bold=True, size=18, align='c', after=0)
para('(AI-Powered Dispute Defence Assistant for PayPal Merchants)', size=12, align='c', after=6)
para('SESSION 2026-27', size=12, align='c', after=50)

t = d.add_table(rows=1, cols=2); t.alignment = WD_TABLE_ALIGNMENT.CENTER
t.autofit = False
for j, w in enumerate((3.4, 2.6)): t.columns[j].width = Inches(w); t.cell(0, j).width = Inches(w)
def lines(cell, items):
    first = True
    for txt, gap in items:
        q = cell.paragraphs[0] if first else cell.add_paragraph(); first = False
        q.paragraph_format.space_after = Pt(0); q.paragraph_format.space_before = Pt(gap)
        q.paragraph_format.line_spacing = 1.0
        add_runs(q, txt, size=10.5)
TEAM = [('PRAKHAR PORWAL', '283', '0103CS251286'),
        ('OJASHVA PRATEEK JADIA', '259', '0103CS251262'),
        ('PIYUSH SHIVNANI', '276', '0103CS251279'),
        ('PRABHANSHU CHOUBEY', '279', '0103CS25182')]
items = [('SUBMITTED BY:', 0)]
for i, (n, roll, enr) in enumerate(TEAM):
    items += [(f'**NAME – {n}**', 8 if i else 6), (f'CLASS ROLL NO. – {roll}', 0), (f'ENROLLMENT NO. – **{enr}**', 0)]
items += [('BRANCH – **CSE**', 8), ('SECTION – **III-D**', 0)]
lines(t.cell(0, 0), items)
lines(t.cell(0, 1), [('SUBMITTED TO:', 0), ('**PROF. SUSHEEL GUPTA**', 6)])

# ------------------------------------------------------------------ PRELIMINARY PAGES (numbered section)
sec = d.add_section(WD_SECTION.NEW_PAGE); page_number_footer(sec)
sec._sectPr.remove(sec._sectPr.find(qn('w:pgBorders'))) if sec._sectPr.find(qn('w:pgBorders')) is not None else None

def prelim(title):
    h = d.add_heading(title, level=1); h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in h.runs: r.font.name = 'Times New Roman'; r.font.size = Pt(18); r.font.color.rgb = BLUE
    h.paragraph_format.space_after = Pt(16)

prelim('ACKNOWLEDGEMENT')
body('We would like to express our sincere gratitude to **Prof. Susheel Gupta**, our project guide, for his valuable guidance, encouragement and constant support throughout the development of this project. His suggestions helped us shape the idea of ClaimCheck into a working system.')
body('We are thankful to the Head of the Department of Computer Science & Engineering and to the management of **Lakshmi Narain College of Technology, Bhopal** for providing us with the facilities and the opportunity to work on this Internship / Mini Project (BT-107).')
body('Finally, we thank our families and friends for their patience and motivation during the long hours of development and testing.')
para('')
sig = d.add_paragraph(); sig.alignment = WD_ALIGN_PARAGRAPH.RIGHT
add_runs(sig, '**Prakhar Porwal** (0103CS251286)\n**Ojashva Prateek Jadia** (0103CS251262)\n**Piyush Shivnani** (0103CS251279)\n**Prabhanshu Choubey** (0103CS25182)')

d.add_paragraph().paragraph_format.page_break_before = True
prelim('ABSTRACT')
body('When a buyer opens an "Item Not Received" dispute on PayPal, a small merchant has only a few days to prove that the parcel was delivered. Most sellers handle this by hand: they read the buyer\'s message, search through tracking PDFs, invoices and chat screenshots, and write a reply, often without knowing which evidence matters. Weak or late replies lose money that the seller should have kept.')
body('**ClaimCheck** is an AI-powered web application that automates this work while keeping the merchant in control. It fetches disputes from the PayPal Disputes API (or receives them instantly through a webhook), reads the merchant\'s evidence using OCR in English and Hindi, and splits the buyer\'s complaint into separate atomic claims. Each claim is checked against the evidence and marked **Contradicted**, **Supported** or **Unverified**, and every verdict must cite a specific piece of evidence. The system lists missing evidence, computes an explainable evidence-strength score from 0 to 10 using fixed rules in code, and drafts a defence report that the merchant edits and approves before it is sent to PayPal.')
body('The project is built with React, Tailwind CSS, AG Grid and AG Studio on the frontend, Python FastAPI on the backend, Google Gemini and Tesseract OCR for document understanding, and Render with PostgreSQL for deployment. Buyer personal data is masked before any AI call, file contents are treated strictly as data to prevent prompt injection, and the system honestly recommends a refund when the evidence shows the buyer is right. In testing, ClaimCheck drafted a complete, evidence-backed defence in about one minute, compared with roughly twenty minutes by hand, and the backend is covered by 72 automated tests.')
p_ = para('**Keywords:** PayPal disputes, claim verification, large language models, OCR, PII masking, FastAPI, React, explainable scoring.', align='j', before=10)

# ------------------------------------------------------------------ INDEX
d.add_paragraph().paragraph_format.page_break_before = True
prelim('INDEX')
INDEX = [
    ('1', 'Introduction', ['1.1 Background', '1.2 Problem Statement', '1.3 Why this Project is Important', '1.4 Objectives']),
    ('2', 'Literature Review', ['2.1 Existing Approaches', '2.2 Related Research', '2.3 Research Gap and How ClaimCheck Resolves It']),
    ('3', 'Technology Stack', ['3.1 Frontend', '3.2 Backend', '3.3 AI and Document Processing', '3.4 Cloud, Database and Tools', '3.5 System Requirements']),
    ('4', 'Specific Parts Used in the Project', ['4.1 System Modules', '4.2 AI Pipeline Components', '4.3 Sponsor Integrations']),
    ('5', 'Implementation', ['5.1 System Architecture', '5.2 Workflow', '5.3 Evidence Strength Score', '5.4 Security and Privacy', '5.5 Database Design', '5.6 API Endpoints', '5.7 Testing']),
    ('6', 'Results', ['6.1 Owner (Admin) View', '6.2 Merchant (User) View', '6.3 Analysis Output', '6.4 Dark Mode', '6.5 Summary of Results']),
    ('7', 'Conclusion', []),
    ('8', 'Future Scope', []),
    ('9', 'References', []),
]
rows = [['S. No.', 'Chapter / Topic', 'Page No.'], ['', '**Acknowledgement**', PAGES.get('Acknowledgement', '')], ['', '**Abstract**', PAGES.get('Abstract', '')]]
for n, title, subs in INDEX:
    rows.append([n, f'**{title}**', PAGES.get(title, '')])
    for s_ in subs: rows.append(['', '      ' + s_, ''])
it = table(rows, widths=[0.8, 4.4, 1.0])
for row in it.rows:
    row.cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    row.cells[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for c_ in row.cells:
        for p_ in c_.paragraphs:
            p_.paragraph_format.line_spacing = 1.0
            for r_ in p_.runs: r_.font.size = Pt(10.5)

# ------------------------------------------------------------------ 1 INTRODUCTION
chapter(1, 'Introduction')
sub('1.1 Background')
body('Online selling has made it easy for small businesses to reach customers across the world, and PayPal is one of the most widely used payment platforms for this. When a buyer is unhappy with an order, they can open a **dispute** with PayPal. The most common type is **"Item Not Received" (INR)**, where the buyer says the parcel never arrived. The seller then has a short, fixed time to respond with evidence such as tracking records, invoices, delivery photos and chat messages. If the seller does not respond in time, or responds with weak evidence, PayPal usually decides in favour of the buyer and the money is refunded.')
body('Large companies have dedicated teams and paid software for this work. A small merchant usually handles it alone: they read the buyer\'s message, search through files and screenshots, and write a reply by hand. This takes time, and many sellers do not know which evidence actually matters for a particular dispute reason.')
sub('1.2 Problem Statement')
body('A buyer\'s complaint is usually not one statement but several, for example: "I never received the headphones, the tracking says delivered but nothing came to my house, and the seller ignored my messages." Each of these is a separate claim, and each one may be true, false or unprovable depending on the evidence. Existing tools treat the complaint as one block of text and fill a template. Nobody shows the merchant, claim by claim, **exactly where the buyer\'s story breaks** and which piece of evidence proves it.')
sub('1.3 Why this Project is Important')
bullets([
    '**Money and reputation:** every lost dispute means a refund, a fee and a mark against the seller\'s account. For a small merchant this directly affects survival.',
    '**Time pressure:** responses must be sent within days. ClaimCheck drafts a full, evidence-backed defence in about one minute instead of roughly twenty minutes by hand.',
    '**Fairness and honesty:** the system is not built to "win at any cost". If the evidence shows the buyer is right (for example, the parcel was returned to the sender), ClaimCheck says so and recommends a refund. This builds trust on both sides.',
    '**Responsible AI:** buyer personal data is masked before any AI call, every AI conclusion must cite real evidence, and the merchant approves the final response. It shows how AI can assist a decision without taking it away from a human.',
])
sub('1.4 Objectives')
numbered([
    'Fetch disputes automatically from the PayPal Disputes API and show them sorted by deadline.',
    'Read uploaded evidence (PDFs, images, chat screenshots) using OCR and AI, including Hindi text.',
    'Split the buyer\'s complaint into separate atomic claims and check each claim against the evidence.',
    'Show missing evidence and compute an explainable evidence-strength score out of 10.',
    'Generate an editable defence report and submit it to PayPal only after the merchant approves it.',
    'Protect privacy by masking buyer personal information before it reaches the AI model.',
])

# ------------------------------------------------------------------ 2 LITERATURE REVIEW
chapter(2, 'Literature Review')
sub('2.1 Existing Approaches')
body('Dispute and chargeback management is an established industry. Commercial services such as **Chargebacks911**, **Chargeflow** and **Midigator** help merchants respond to chargebacks. They mainly work by collecting order data automatically and filling standard response templates. Payment platforms, including PayPal, also publish guidelines that explain which documents are acceptable for each dispute reason [1].')
table([
    ['Approach', 'How it works', 'Limitation'],
    ['Manual response', 'Merchant reads the claim and writes a reply by hand', 'Slow, error-prone, depends on the seller\'s knowledge'],
    ['Template-based tools', 'Order data is auto-filled into a standard response', 'Treats the complaint as one block; no claim-level reasoning'],
    ['Rule-based fraud scoring', 'Scores the transaction risk from metadata', 'Does not read evidence documents or the buyer\'s words'],
    ['General chatbots (LLMs)', 'Merchant pastes text and asks for a reply', 'Can hallucinate facts, no citations, privacy risk with raw PII'],
], widths=[1.5, 2.4, 2.4])
sub('2.2 Related Research')
body('**Fact verification.** Thorne et al. introduced the FEVER dataset [6], which frames verification as checking a claim against evidence and labelling it Supported, Refuted or Not Enough Info. ClaimCheck uses the same three-way idea in a practical setting: Supported (buyer is right), Contradicted, and Unverified.')
body('**Atomic claims.** Min et al. showed with FActScore [7] that long texts are judged more accurately when broken into small "atomic facts" that are checked one by one. ClaimCheck applies this to the buyer\'s complaint, so each sentence gets its own verdict and its own evidence.')
body('**Hallucination in language models.** Ji et al. [8] survey how language models produce fluent but unsupported statements. ClaimCheck therefore adds a guardrail: any verdict that does not cite a valid evidence ID is automatically downgraded to Unverified.')
body('**Prompt injection.** Greshake et al. [9] demonstrated that instructions hidden inside documents can take over an AI system. Since evidence files come from outside, ClaimCheck treats all file text strictly as data, never as instructions.')
body('**Optical character recognition.** The Tesseract engine described by Smith [5] is a widely used open-source OCR system and supports many scripts, including Devanagari, which lets ClaimCheck read Hindi and Hinglish chat screenshots.')
body('**Privacy.** India\'s Digital Personal Data Protection Act, 2023 [10] and tools such as Microsoft Presidio [11] emphasise minimising and de-identifying personal data before processing. ClaimCheck masks names, emails, phone numbers, addresses and card numbers before any AI call.')
sub('2.3 Research Gap and How ClaimCheck Resolves It')
table([
    ['Gap in existing work', 'How ClaimCheck resolves it'],
    ['Complaints handled as one block', 'Splits the complaint into atomic claims and judges each one'],
    ['AI answers without proof', 'Every verdict must cite an evidence ID, otherwise it is downgraded'],
    ['Black-box "win chance" numbers', 'A transparent score computed in code with visible rules'],
    ['Raw personal data sent to AI', 'Buyer PII masked first; mapping stays on the server'],
    ['Tools that always fight the buyer', 'Honest mode recommends a refund when the buyer is right'],
    ['English-only document reading', 'OCR in English and Hindi, with AI vision only when needed'],
], widths=[2.8, 3.5])

# ------------------------------------------------------------------ 3 TECH STACK
chapter(3, 'Technology Stack')
body('ClaimCheck is a full-stack web application. The frontend is a single-page React app, the backend is a Python REST API, and the AI pipeline runs either inside the web service or as separate cloud workflow tasks.')
sub('3.1 Frontend')
table([
    ['Technology', 'Purpose in ClaimCheck'],
    ['React 19 + Vite', 'Single-page app and fast development build'],
    ['React Router', 'Pages: Landing, Inbox, Dispute, Deadlines, Analytics, Settings'],
    ['Tailwind CSS 4', 'Styling with design tokens for light and dark mode; glassmorphism surfaces'],
    ['AG Grid (Enterprise)', 'Dispute inbox, claim-vs-evidence master-detail grid, editable evidence grid'],
    ['AG Studio', 'Analytics dashboard with charts and an AI assistant'],
    ['GSAP', 'Animations: page transitions, navbar, toasts, scroll reveals'],
    ['Lucide React', 'Icon set'],
], widths=[2.0, 4.3])
sub('3.2 Backend')
table([
    ['Technology', 'Purpose in ClaimCheck'],
    ['Python 3.11 + FastAPI', 'REST API, webhook endpoint, serves the built React app'],
    ['SQLAlchemy', 'Database access (SQLite locally, PostgreSQL in production)'],
    ['httpx', 'Calls to the PayPal REST API and Gemini'],
    ['fpdf2', 'Exports the defence report as a PDF'],
    ['pytest', '72 automated tests for the pipeline, API and safety rules'],
], widths=[2.0, 4.3])
sub('3.3 AI and Document Processing')
table([
    ['Technology', 'Purpose in ClaimCheck'],
    ['Google Gemini API', 'Fact extraction, claim breakdown, cross-check and report writing using strict JSON schemas'],
    ['Rules engine (fallback)', 'Works fully offline when no Gemini key is set'],
    ['Tesseract OCR (eng + hin)', 'Reads text from images, including Hindi chats'],
    ['pdfplumber', 'Reads the text layer of PDF documents'],
], widths=[2.0, 4.3])
sub('3.4 Cloud, Database and Tools')
table([
    ['Technology', 'Purpose in ClaimCheck'],
    ['PayPal Disputes API (Sandbox)', 'List disputes, provide evidence, accept claims, dispute webhooks'],
    ['Render (Docker web service)', 'Hosting from one Blueprint file'],
    ['Render Workflows', 'Runs evidence extraction in parallel on separate workers'],
    ['Neon PostgreSQL', 'Shared production database'],
    ['APIMatic ContextMatic', 'Reviewed the PayPal client against official API specifications'],
    ['Git, GitHub, Postman', 'Version control and API testing'],
], widths=[2.2, 4.1])

sub('3.5 System Requirements')
table([
    ['Requirement', 'Development / Server', 'Client (Merchant)'],
    ['Processor', 'Intel i3 / Ryzen 3 or better', 'Any modern CPU'],
    ['RAM', '8 GB (4 GB minimum)', '4 GB'],
    ['Storage', '2 GB free (dependencies + database)', '—'],
    ['Operating system', 'Windows 10/11, Linux or macOS', 'Any OS with a modern browser'],
    ['Software', 'Python 3.11+, Node.js 20+, Tesseract OCR (eng + hin), Git', 'Chrome, Edge, Firefox or Safari'],
    ['Network', 'Internet for PayPal Sandbox and Gemini (optional)', 'Internet connection'],
], widths=[1.4, 2.7, 2.2])

# ------------------------------------------------------------------ 4 SPECIFIC PARTS
chapter(4, 'Specific Parts Used in the Project')
sub('4.1 System Modules')
table([
    ['Module', 'Description'],
    ['Dispute Inbox', 'All disputes with amount, reason, days left and status. Rows turn red when 3 days or fewer remain.'],
    ['Evidence Upload', 'Drag-and-drop for PDF, PNG and JPG (max 5 MB each, 10 files). Images are compressed in the browser.'],
    ['Claim Breakdown', 'The buyer\'s message is split into numbered claims (c1, c2, c3 ...).'],
    ['Claim vs Evidence Grid', 'Each claim with its status, cited evidence IDs and strength; rows expand to show the facts and source files.'],
    ['Evidence Checklist', 'Six items required for Item Not Received, shown as covered or missing.'],
    ['Evidence Strength', 'A score from 0 to 10 with a label (High / Medium / Low) and the reasoning.'],
    ['Defence Report', 'Editable draft within PayPal\'s 2000-character limit; submit, export PDF, or accept claim and refund.'],
    ['Deadlines Calendar', 'Month view of response deadlines.'],
    ['Analytics', 'Money at risk, win rate, fight vs refund, average time to draft.'],
    ['Settings', 'Merchant details (never masked), appearance, system status and demo reset.'],
    ['Audit Log', 'Keeps the AI draft next to the final version for accountability.'],
], widths=[1.8, 4.5])
sub('4.2 AI Pipeline Components')
table([
    ['File', 'Role'],
    ['masking.py', 'Replaces buyer name, email, phone, address, card numbers (Luhn check) and PIN codes with placeholders'],
    ['extract.py', 'OCR-first fact extraction; AI vision only if confidence < 60% or the file is a delivery photo'],
    ['integrity.py', 'Checks that tracking numbers, order IDs, amounts and addresses agree across files and with PayPal'],
    ['analyse.py', 'Claim breakdown and cross-check with the evidence-ID guardrail'],
    ['scoring.py', 'Computes the evidence-strength score in code'],
    ['playbooks/*.json', 'Rules per dispute reason (Item Not Received complete, Not as Described stub)'],
    ['llm.py', 'Gemini calls with retries, exponential backoff, fallback model and response cache'],
], widths=[1.6, 4.7])
sub('4.3 Sponsor Integrations')
bullets([
    '**PayPal:** one client interface with a Sandbox implementation (OAuth, provide-evidence, accept-claim, webhook signature verification) and a mock implementation in the same JSON shape. A "hybrid" mode shows demo and real Sandbox disputes in one labelled inbox.',
    '**AG Grid and AG Studio:** three grids and an analytics dashboard whose AI assistant is connected to Gemini through a custom adapter.',
    '**Render:** Docker deployment and a Workflow that extracts evidence files in parallel, with a safety net so an analysis never gets stuck.',
    '**APIMatic ContextMatic:** found five gaps in the PayPal integration (webhook verification and evidence upload format), all fixed and tested.',
])

# ------------------------------------------------------------------ 5 IMPLEMENTATION
chapter(5, 'Implementation')
sub('5.1 System Architecture')
body('The React dashboard talks to the FastAPI backend over REST. The backend fetches disputes from PayPal and also receives the CUSTOMER.DISPUTE.CREATED webhook, so a new dispute is analysed with no clicks. The analysis runs as a Render Workflow on separate workers, or inside the web service when workflows are not enabled. All data, including uploaded files, is stored in the database so every worker can read it.')
arch = d.add_paragraph(); arch.alignment = WD_ALIGN_PARAGRAPH.LEFT
r = arch.add_run(
    'React dashboard (Inbox, Claims grid, Analytics, Calendar)\n'
    '        |  REST API\n'
    'FastAPI backend  <---->  PayPal Disputes API  <---  Dispute webhook\n'
    '        |\n'
    '        +--> Render Workflows (or in-process fallback)\n'
    '        |       +-- extract_evidence  (one task per file, in parallel)\n'
    '        |       +-- analyse_dispute   (mask > claims > cross-check > gaps > score > report)\n'
    '        |\n'
    '        +--> PostgreSQL / SQLite  (disputes, files, analyses, audit log)')
r.font.name = 'Courier New'; r.font.size = Pt(9.5)
para('Figure A: System architecture', italic=True, size=10.5, align='c')
sub('5.2 Workflow')
numbered([
    '**Dispute arrives:** synced from the PayPal API or pushed by the webhook.',
    '**Evidence upload:** the merchant drops in files or loads sample evidence; each file is tagged (Tracking, Invoice, Chat, Delivery photo).',
    '**Fact extraction:** pdfplumber reads PDFs, Tesseract reads images; low-confidence facts (< 60%) are shown in amber and must be confirmed.',
    '**Integrity check:** values must match across files and with the PayPal transaction; each file gets an OK or Check badge.',
    '**PII masking:** buyer details are replaced by [BUYER], [ADDRESS], etc. before the AI sees anything.',
    '**Claim breakdown and cross-check:** each claim is marked Contradicted, Supported or Unverified with evidence IDs.',
    '**Gaps and score:** missing checklist items are listed and the score is calculated.',
    '**Report and approval:** the merchant edits the draft, ticks the confirmation box, and only then is it sent to PayPal.',
])
sub('5.3 Evidence Strength Score')
body('The score is computed in code, never guessed by the AI, so it can always be explained:')
table([
    ['Rule', 'Points'],
    ['Starting value', '4'],
    ['Each claim contradicted by strong evidence', '+2'],
    ['Each claim contradicted by weak evidence', '+1'],
    ['Each missing critical checklist item', '−2'],
    ['Each claim where the buyer is right', '−3'],
    ['Final result (clamped)', '0 to 10'],
], widths=[4.3, 1.5])
body('Labels: **High** 7–10 (fight the dispute), **Medium** 4–6, **Low** 0–3 (consider a refund). Example: three claims contradicted by strong evidence and no gaps gives 4 + 6 = 10, shown as High.')
sub('5.4 Security and Privacy')
bullets([
    'Buyer PII is masked before every AI call; a test scans all logged prompts for the test buyer\'s data.',
    'Every PayPal webhook is verified with PayPal using the exact signed bytes; unsigned requests are refused.',
    'Text inside evidence files is treated as data, never as instructions (prompt-injection defence).',
    'On the public demo, Save settings, Reset demo and real Sandbox actions require the owner\'s **action key**.',
    'Per-visitor rate limits protect the AI quota (10 analyses, 30 file actions, 30 assistant questions per hour).',
])
sub('5.5 Database Design')
body('The database is defined with SQLAlchemy models. SQLite is used locally and PostgreSQL (Neon) in production. Uploaded files are stored inside the database so that the web service and the Render Workflow workers can share them.')
table([
    ['Table', 'Main contents'],
    ['disputes', 'Dispute ID, buyer, item, amount, reason, buyer message, deadline, status, source (demo / Sandbox)'],
    ['evidence', 'File name, tag, file bytes, OCR confidence, extracted facts, integrity result'],
    ['analyses', 'Claims, cross-check verdicts, gaps, score, label, report draft, engine used, timings'],
    ['audit_log', 'Every action with time: analysis run, report edited, submitted, refunded'],
    ['merchant_settings', 'Business name, address, email, website (the PII allowlist)'],
    ['llm_cache', 'Hash of each AI request and its response, to save quota'],
    ['prompt_log', 'Masked prompts sent to the AI, used by the privacy test'],
], widths=[1.6, 4.7])
sub('5.6 API Endpoints')
table([
    ['Method', 'Endpoint', 'Purpose'],
    ['GET', '/api/disputes', 'List disputes for the inbox'],
    ['GET', '/api/disputes/{id}', 'Dispute details with evidence and analysis'],
    ['POST', '/api/disputes/{id}/evidence', 'Upload evidence files'],
    ['POST', '/api/disputes/{id}/analyse', 'Start the AI analysis'],
    ['PUT', '/api/disputes/{id}/report', 'Save the edited report'],
    ['POST', '/api/disputes/{id}/submit', 'Send evidence to PayPal (provide-evidence)'],
    ['POST', '/api/disputes/{id}/accept-claim', 'Refund the buyer (accept-claim)'],
    ['GET', '/api/disputes/{id}/report.pdf', 'Download the report as PDF'],
    ['POST', '/api/webhooks/paypal', 'Receive and verify PayPal dispute webhooks'],
    ['GET', '/api/analytics', 'Data for the analytics dashboard'],
], widths=[0.8, 2.6, 2.9])
sub('5.7 Testing')
body('The backend has **72 automated pytest tests** covering extraction (including a Hindi chat image), PII masking, the scoring rules, the claim cross-check, the PayPal client against both mock and Sandbox response shapes, the API endpoints, rate limits and the workflow safety net. The frontend was checked with axe-core for accessibility in light and dark mode.')
table([
    ['Test file', 'What it verifies'],
    ['test_extraction.py', 'Facts are read from PDFs and images, including a Hindi chat screenshot'],
    ['test_masking.py', 'Names, emails, phones, addresses and card numbers are masked; merchant details are not'],
    ['test_pipeline.py', 'The three demo cases give the expected verdicts and scores'],
    ['test_crosscheck_matching.py', 'Verdicts without a valid evidence ID are downgraded'],
    ['test_paypal_client.py', 'Requests and parsing for PayPal Sandbox and mock data, webhook verification'],
    ['test_api.py', 'All REST endpoints, uploads and report export'],
    ['test_protections.py', 'Action key and per-visitor rate limits'],
    ['test_workflow_safety_net.py', 'An analysis never gets stuck or runs twice'],
], widths=[2.3, 4.0])

# ------------------------------------------------------------------ 6 RESULTS
chapter(6, 'Results')
body('ClaimCheck has no username/password login screen. Access is divided into two roles: the **owner (admin)**, who holds the secret action key and can change settings, reset the demo and act on real PayPal Sandbox disputes; and the **merchant / visitor (user)**, who can browse disputes, upload evidence and generate defences, within rate limits. The screenshots below show both views.')
sub('6.1 Owner (Admin) View')
figure(f'{S}/rep/settings.png', 'Settings page: merchant details, system status and Reset demo, locked behind the owner\'s action key')
figure(f'{S}/rep/analytics.png', 'Analytics dashboard (AG Studio): money at risk, win rate, disputes by status, fight vs refund')
sub('6.2 Merchant (User) View')
figure(f'{S}/rep/landing.png', 'Landing page with the glassmorphism design')
figure(f'{S}/rep/inbox.png', 'Dispute inbox sorted by deadline; urgent disputes highlighted in red')
figure(f'{S}/rep/calendar.png', 'Deadlines calendar showing response due dates')
figure(f'{S}/rep/evidence.png', 'Dispute page after loading evidence: extracted facts, OCR confidence and the amber confirmation warning')
sub('6.3 Analysis Output')
figure(f'{S}/rep/cve.png', 'Strong-evidence case: score High 9/10, evidence checklist and the editable defence report', width=5.4)
figure(f'{S}/rep/hon.png', 'Honesty case: both buyer claims are Supported (parcel returned to sender), score Low 0/10, so ClaimCheck recommends a refund', width=5.4)
sub('6.4 Dark Mode')
body('Every page supports light and dark mode. The colours come from one set of design tokens, so text contrast stays readable in both themes.')
figure(f'{S}/final/dispute-dark.png', 'Dispute page in dark mode with the frosted-glass cards')
sub('6.5 Summary of Results')
table([
    ['Demo case', 'Expected outcome', 'ClaimCheck result'],
    ['PP-D-48213 (strong evidence)', 'Merchant should win', 'High 9/10 – Fight this dispute'],
    ['PP-D-48377 (weak evidence)', 'Missing signature flagged', 'Medium – gap shown in checklist'],
    ['PP-D-48402 (buyer is right)', 'Merchant should refund', 'Low – Refund recommended'],
], widths=[2.2, 2.0, 2.1])
body('Measured with Gemini, a full defence is drafted in about **50–80 seconds**, compared with roughly 20 minutes when done by hand.')

# ------------------------------------------------------------------ 7 CONCLUSION
chapter(7, 'Conclusion')
body('ClaimCheck shows that AI can make dispute handling faster, clearer and fairer for small merchants. Instead of producing one generic reply, it breaks the buyer\'s complaint into individual claims, checks each one against real evidence and shows exactly where the story breaks. The evidence-strength score is computed with simple visible rules, so the merchant always understands why a dispute is strong or weak.')
body('The project also follows responsible-AI practice throughout: personal data is masked before any AI call, every AI verdict must cite evidence, file contents cannot give the AI instructions, and nothing is sent to PayPal without the merchant\'s explicit approval. When the evidence shows the buyer is right, the system recommends a refund rather than a weak fight.')
body('Building ClaimCheck gave our team practical experience with full-stack development (React and FastAPI), working with a real payment API and webhooks, OCR and large language models, cloud deployment with background workers, and writing automated tests. The main limitation is that the system checks consistency, not authenticity, and the MVP covers only the Item Not Received reason.')

# ------------------------------------------------------------------ 8 FUTURE
chapter(8, 'Future Scope')
bullets([
    '**More dispute reasons:** complete the "Not as Described" playbook using product data (for example, from Channel3) to compare claims with real specifications.',
    '**Live tracking verification:** use a cloud browser (Kernel) or carrier APIs to check the carrier\'s live tracking page, so forged PDFs are caught.',
    '**Similar-case search:** use Elastic to show past disputes like the current one and how they ended.',
    '**Login and multi-merchant accounts:** proper authentication with roles (owner, staff, viewer) instead of a single action key.',
    '**E-commerce integrations:** import orders directly from Shopify and WooCommerce.',
    '**Better PII detection:** add Microsoft Presidio named-entity recognition on top of the current rules.',
    '**More languages:** add Tesseract packs for other Indian languages such as Tamil, Bengali and Marathi.',
    '**Mobile app and notifications:** alerts when a dispute is close to its deadline.',
    '**Long-running agent:** host the dispute agent (Astropods) so it can follow a case until PayPal closes it.',
])

# ------------------------------------------------------------------ 9 REFERENCES
chapter(9, 'References')
refs = [
    'PayPal Developer, "Disputes API v1 – Reference", https://developer.paypal.com/docs/api/customer-disputes/v1/',
    'PayPal Developer, "Webhooks API and Event Names", https://developer.paypal.com/api/rest/webhooks/',
    'Google, "Gemini API Documentation", https://ai.google.dev/gemini-api/docs',
    'FastAPI Documentation, https://fastapi.tiangolo.com/ ; React Documentation, https://react.dev/',
    'R. Smith, "An Overview of the Tesseract OCR Engine," Proc. 9th Int. Conf. on Document Analysis and Recognition (ICDAR), IEEE, 2007, pp. 629–633.',
    'J. Thorne, A. Vlachos, C. Christodoulopoulos and A. Mittal, "FEVER: a Large-scale Dataset for Fact Extraction and VERification," Proc. NAACL-HLT, 2018.',
    'S. Min et al., "FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation," Proc. EMNLP, 2023.',
    'Z. Ji et al., "Survey of Hallucination in Natural Language Generation," ACM Computing Surveys, vol. 55, no. 12, 2023.',
    'K. Greshake et al., "Not What You\'ve Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection," Proc. ACM AISec Workshop, 2023.',
    'Government of India, "The Digital Personal Data Protection Act, 2023," Ministry of Electronics and IT, https://www.meity.gov.in/',
    'Microsoft, "Presidio – Data Protection and De-identification SDK," https://microsoft.github.io/presidio/',
    'AG Grid Documentation, https://www.ag-grid.com/react-data-grid/ ; AG Studio Documentation, https://www.ag-grid.com/',
    'Render Documentation (Web Services, Blueprints and Workflows), https://render.com/docs',
    'Tailwind CSS Documentation, https://tailwindcss.com/docs ; GSAP Documentation, https://gsap.com/docs/',
    'pdfplumber, https://github.com/jsvine/pdfplumber ; SQLAlchemy, https://www.sqlalchemy.org/',
    'OWASP, "Top 10 for Large Language Model Applications," https://owasp.org/www-project-top-10-for-large-language-model-applications/',
    'ClaimCheck source code and README, https://github.com/prakharporwal518-collab/ClaimCheck',
]
for i, ref in enumerate(refs, 1):
    p = para(f'[{i}]  {ref}', align='j', after=3, size=11)
    p.paragraph_format.left_indent = Inches(0.4); p.paragraph_format.first_line_indent = Inches(-0.4)

d.save(OUT)
print('saved', OUT)
