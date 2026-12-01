"""Build the BIBD milestone deck (python-pptx). All figures come from the project folder / local warehouse."""
import sys
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.oxml.ns import qn
from lxml import etree

HERE = Path(__file__).parent
LOGO = str(HERE / "assets/p1_x98.jpeg")
BANNER = str(HERE / "assets/p19_x100.png")
OUT = sys.argv[1] if len(sys.argv) > 1 else str(HERE / "deck.pptx")

# HFU palette (sampled from the official logo / course template)
GREEN = RGBColor(0x00, 0x8C, 0x57)
DKGREEN = RGBColor(0x12, 0x30, 0x4A)  # navy (primary)
LIME = RGBColor(0x8C, 0xC6, 0x3F)
GREY = RGBColor(0x70, 0x76, 0x76)
INK = RGBColor(0x14, 0x28, 0x3A)
MUTED = RGBColor(0x5B, 0x66, 0x69)
TINT = RGBColor(0xE8, 0xEE, 0xF4)
LIGHT = RGBColor(0xF3, 0xF5, 0xF8)
LINE = RGBColor(0xD5, 0xDB, 0xDB)
AMBER = RGBColor(0xC9, 0x7A, 0x00)
AMBERT = RGBColor(0xFD, 0xF3, 0xE1)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Arial"
NAVY = DKGREEN
NAVY2 = RGBColor(0x1A, 0x3F, 0x5E)
NAVY3 = RGBColor(0x22, 0x4E, 0x72)
PALE = RGBColor(0xD7, 0xE0, 0xE8)
GOLD = RGBColor(0xF2, 0xB5, 0x44)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
SW = 13.333


def _font(run, size, bold=False, color=INK, italic=False, name=FONT):
    f = run.font
    f.size = Pt(size); f.bold = bold; f.italic = italic; f.name = name
    f.color.rgb = color


def text(slide, x, y, w, h, content, size=14, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, margin=0.0, spacing=4, name=None, italic=False):
    """content: str | list of paragraphs; paragraph = str | list of runs (text, {opts}) | dict(bullet=..)"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name: tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    paras = content if isinstance(content, list) else [content]
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.space_after = Pt(spacing)
        bullet = False
        if isinstance(p, dict):
            bullet = p.get("bullet", False); p = p["t"]
        runs = p if isinstance(p, list) else [(p, {})]
        if bullet:
            pPr = para._p.get_or_add_pPr()
            pPr.set("marL", str(Emu(Inches(0.2)))); pPr.set("indent", str(-Emu(Inches(0.2))))
            bu = etree.SubElement(pPr, qn("a:buChar")); bu.set("char", "•")
        for r_text, o in runs:
            r = para.add_run(); r.text = r_text
            _font(r, o.get("size", size), o.get("bold", bold), o.get("color", color), o.get("italic", italic))
    return tb


def rect(slide, x, y, w, h, fill=TINT, line=None, shape=MSO_SHAPE.RECTANGLE, radius=None, name=None, lw=0.75):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name: s.name = name
    if fill is None: s.fill.background()
    else:
        s.fill.solid(); s.fill.fore_color.rgb = fill
    if line is None: s.line.fill.background()
    else:
        s.line.color.rgb = line; s.line.width = Pt(lw)
    s.shadow.inherit = False
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.text_frame.margin_left = s.text_frame.margin_right = Inches(0.08)
    return s


def shape_text(s, content, size=12, color=INK, bold=False, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE):
    tf = s.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    paras = content if isinstance(content, list) else [content]
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        runs = p if isinstance(p, list) else [(p, {})]
        for r_text, o in runs:
            r = para.add_run(); r.text = r_text
            _font(r, o.get("size", size), o.get("bold", bold), o.get("color", color), o.get("italic", False))
    return s


def line(slide, x1, y1, x2, y2, color=GREY, w=1.25, arrow=True, dash=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color; c.line.width = Pt(w)
    ln = c.line._get_or_add_ln()
    if dash:
        d = etree.SubElement(ln, qn("a:prstDash")); d.set("val", "dash")
    if arrow:
        t = etree.SubElement(ln, qn("a:tailEnd")); t.set("type", "triangle"); t.set("w", "med"); t.set("len", "med")
    return c


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t


slide_no = [0]


def base(title, tag, subtitle=None):
    s = prs.slides.add_slide(BLANK)
    slide_no[0] += 1
    s.shapes.add_picture(LOGO, Inches(11.05), Inches(0.28), height=Inches(0.72))
    text(s, 0.55, 0.32, 10.2, 0.3, tag.upper(), size=11, color=GREEN, bold=True, name="Section tag")
    text(s, 0.55, 0.58, 10.3, 0.65, title, size=28, bold=True, color=INK, name="Title")
    if subtitle:
        text(s, 0.55, 1.2, 10.3, 0.4, subtitle, size=14, color=MUTED, name="Subtitle")
    text(s, 0.55, 7.05, 9, 0.3, "Transit BI  ·  Business Intelligence and Big Data  ·  AIM2 WS2026/27  ·  Milestone Presentation",
         size=10, color=GREY, name="Footer")
    text(s, 12.2, 7.05, 0.6, 0.3, str(slide_no[0]), size=10, color=GREY, align=PP_ALIGN.RIGHT, name="Slide number")
    return s


def table(slide, x, y, w, rows, col_w, font=11, header_fill=DKGREEN, row_h=0.3, zebra=True, bold_first_col=False,
          header_size=None, name=None):
    nr, nc = len(rows), len(rows[0])
    gt = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(row_h * nr))
    if name: gt.name = name
    tbl = gt.table
    tblPr = tbl._tbl.tblPr
    # drop default style banding look
    tblPr.set("bandRow", "0"); tblPr.set("firstRow", "1")
    for i, cw in enumerate(col_w):
        tbl.columns[i].width = Inches(cw)
    for r in range(nr):
        tbl.rows[r].height = Inches(row_h)
        for c in range(nc):
            cell = tbl.cell(r, c)
            val = rows[r][c]
            cell.margin_left = cell.margin_right = Inches(0.07)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame; tf.word_wrap = True
            runs = val if isinstance(val, list) else [(str(val), {})]
            p = tf.paragraphs[0]
            for rt, o in runs:
                run = p.add_run(); run.text = rt
                if r == 0:
                    _font(run, header_size or font, True, WHITE)
                else:
                    _font(run, o.get("size", font), o.get("bold", bold_first_col and c == 0), o.get("color", INK),
                          o.get("italic", False))
            cell.fill.solid()
            if r == 0: cell.fill.fore_color.rgb = header_fill
            else: cell.fill.fore_color.rgb = LIGHT if (zebra and r % 2 == 0) else WHITE
    return tbl


def pill(slide, x, y, w, label, fill, color=WHITE, size=10, h=0.26):
    s = rect(slide, x, y, w, h, fill=fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    shape_text(s, label, size=size, color=color, bold=True)
    s.text_frame.margin_top = s.text_frame.margin_bottom = 0
    return s


def chart_style(ch, size=11):
    ch.font.size = Pt(size); ch.font.name = FONT; ch.font.color.rgb = MUTED




def dark(slide):
    rect(slide, 0, 0, SW, 7.5, fill=NAVY, name="Background")
    rect(slide, 8.3, 2.6, 4.6, 4.6, fill=NAVY2, shape=MSO_SHAPE.OVAL)
    rect(slide, 9.45, 3.75, 2.3, 2.3, fill=NAVY3, shape=MSO_SHAPE.OVAL)
    rect(slide, 10.0, 0.4, 2.8, 1.15, fill=WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12, name="Logo chip")
    slide.shapes.add_picture(LOGO, Inches(10.24), Inches(0.52), height=Inches(0.9))


def divider(num, title, task, bullets, note):
    s = prs.slides.add_slide(BLANK); slide_no[0] += 1
    dark(s)
    text(s, 0.75, 1.5, 3.5, 1.7, num, size=96, bold=True, color=LIME)
    text(s, 0.75, 3.3, 7.4, 0.9, title, size=44, bold=True, color=WHITE, name="Title")
    text(s, 0.75, 4.2, 7.4, 0.4, task, size=16, bold=True, color=LIME)
    text(s, 0.75, 4.75, 7.3, 1.8, [{"t": b, "bullet": True} for b in bullets], size=16, color=PALE, spacing=6)
    text(s, 12.2, 7.05, 0.6, 0.3, str(slide_no[0]), size=10, color=PALE, align=PP_ALIGN.RIGHT)
    notes(s, note)
    return s


def code(slide, x, y, w, h, lines, size=10):
    rect(slide, x, y, w, h, fill=LIGHT, line=LINE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.03)
    tb = slide.shapes.add_textbox(Inches(x + 0.15), Inches(y + 0.12), Inches(w - 0.3), Inches(h - 0.24))
    tf = tb.text_frame; tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, l in enumerate(lines):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.space_after = Pt(0)
        r = para.add_run(); r.text = l if l else " "
        _font(r, size, False, GREEN if l.strip().startswith("--") else INK, name="Courier New")
        if "--" in l and not l.strip().startswith("--"):
            a, b = l.split("--", 1)
            r.text = a
            r2 = para.add_run(); r2.text = "--" + b; _font(r2, size, False, MUTED, name="Courier New")
    return tb

DONE = (GREEN, "Done")
PROG = (LIME, "In progress")
PEND = (AMBER, "Pending")

# =====================================================================================  1 TITLE
s = prs.slides.add_slide(BLANK); slide_no[0] += 1
dark(s)
text(s, 0.75, 1.3, 9, 0.4, "BUSINESS INTELLIGENCE AND BIG DATA  ·  AIM2 WS2026/27", size=14, color=LIME, bold=True)
text(s, 0.75, 1.75, 9, 1.0, "Transit BI", size=60, bold=True, color=WHITE, name="Title")
text(s, 0.75, 2.85, 7.6, 1.0, "Public Transport Performance Analytics for Baden-Württemberg", size=24, color=PALE)
pill(s, 0.75, 4.05, 5.2, "Milestone Presentation  ·  Phase 1 (Tasks 1–5)", GREEN, size=15, h=0.5)
for i, (lab, val, col) in enumerate([("PROFESSOR", "Prof. Dr. Monika Frey-Luxemburger", WHITE),
                                     ("TEAM", "[team member names – to be added]", GOLD),
                                     ("DATE", "12 November 2026", WHITE)]):
    x = 0.75 + i * 2.5
    rect(s, x, 4.95, 2.35, 1.2, fill=NAVY2, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.1)
    text(s, x + 0.18, 5.05, 2.0, 0.3, lab, size=10, bold=True, color=LIME)
    text(s, x + 0.18, 5.35, 2.05, 0.75, val, size=13, color=col)
text(s, 0.75, 6.75, 9, 0.4, "Data: gtfs.de / DELFI e.V. (CC BY-SA 4.0) · OpenStreetMap (ODbL) · NVBW / MobiData BW", size=10, color=PALE)
notes(s, "Welcome. We are presenting the Phase 1 milestone of our BI and Big Data project, Transit BI. "
         "We act as a small analytics team for a regional rail operator in Baden-Württemberg. We combine the official "
         "timetable with live delay forecasts in a PostgreSQL data warehouse. Today we cover Tasks 1 to 4 from the course roadmap "
         "(project definition, business case, dataset and warehouse design) and close with our status, open questions "
         "and next steps for Phase 2. [Introduce team members here.]")

# =====================================================================================  2 AGENDA
s = base("Agenda", "Milestone presentation")
items = [("1", "Introduction", "Task 1", ["Project definition: motivation, scope, team, approach", "Project planning: phases, milestones, plan"]),
         ("2", "Business Case", "Task 2", ["Domain and business problem", "Requirements analysis, KPIs, success criteria"]),
         ("3", "Dataset", "Task 3", ["Data acquisition and source inventory", "Understanding, exploration, preparation"]),
         ("4", "Design", "Task 4", ["BI and analytics solution architecture", "DWH design (psa, dwh, mart, dim tables), ETL design"]),
         ("5", "Milestone", "Task 5", ["Phase 1 status and evidence", "Challenges, feedback questions, next steps"])]
x0, cw, gap = 0.55, 2.35, 0.13
for i, (n, t, task, sub) in enumerate(items):
    x = x0 + i * (cw + gap)
    c = rect(s, x, 1.7, cw, 4.6, fill=TINT if i < 4 else LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
    circ = rect(s, x + 0.25, 1.95, 0.75, 0.75, fill=GREEN if i < 4 else DKGREEN, shape=MSO_SHAPE.OVAL)
    shape_text(circ, n, size=24, bold=True, color=WHITE)
    text(s, x + 0.25, 2.9, cw - 0.3, 0.4, t, size=18, bold=True)
    text(s, x + 0.25, 3.35, cw - 0.4, 0.3, task, size=12, bold=True, color=GREEN)
    text(s, x + 0.25, 3.8, cw - 0.45, 2.3, [{"t": b, "bullet": True} for b in sub], size=14, color=INK, spacing=8)
notes(s, "Our structure follows the milestone roadmap from the course: Introduction (Task 1), Business Case (Task 2), "
         "Dataset (Task 3) and Design (Task 4), and we close with the milestone summary, the questions we would like "
         "feedback on, and our next steps.")

# =====================================================================================  3 MOTIVATION
divider("1", "Introduction", "TASK 1 · PROJECT DEFINITION AND PLANNING", ["Motivation and background", "Scope, objectives and goals", "Team and roles", "Approach, phases, timeline and milestones"],
        "Section 1: the introduction. We explain why we chose this project, what is in and out of scope, who does what, and how we planned the work.")
s = base("Why this project: motivation and background", "1 · Introduction – Project definition")
text(s, 0.55, 1.55, 5.9, 0.4, "Course motivation", size=18, bold=True, color=GREEN)
text(s, 0.55, 2.0, 5.9, 3.2, [
    {"t": "Apply the full BI life cycle on real data: acquisition → marshalling → analysis → action", "bullet": True},
    {"t": "Design a dimensional data warehouse (star schema, SQL DDL) following the top-down, requirements-driven approach", "bullet": True},
    {"t": "Build automated ETL/ELT with open tools, then dashboards and advanced analytics in Phase 2", "bullet": True},
    {"t": "Work with a big, fast-changing data stream rather than a static textbook file", "bullet": True}],
     size=15, spacing=9)
text(s, 6.9, 1.55, 5.9, 0.4, "Domain motivation", size=18, bold=True, color=GREEN)
text(s, 6.9, 2.0, 5.9, 3.2, [
    {"t": "Punctuality of regional trains matters to commuters and to operators' service quality", "bullet": True},
    {"t": "Germany publishes open timetable and live delay data (DELFI e.V. via gtfs.de)", "bullet": True},
    {"t": [("But: ", {"bold": True}), ("the live feed is overwritten about every 10 s and keeps ", {}),
           ("no history", {"bold": True}), (" – reliability cannot be analysed unless someone records it", {})], "bullet": True},
    {"t": "A BI system that records, integrates and measures this data creates the missing history", "bullet": True}],
     size=15, spacing=9)
stats = [("~49,000", "trips in every Germany-wide realtime snapshot"),
         ("535", "realtime snapshots loaded, 8–11 Nov 2026"),
         ("3.88 M", "raw delay-forecast rows in our staging area")]
for i, (big, lab) in enumerate(stats):
    x = 0.55 + i * 4.15
    rect(s, x, 5.2, 3.95, 1.55, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08)
    text(s, x + 0.25, 5.3, 3.5, 0.75, big, size=36, bold=True, color=DKGREEN)
    text(s, x + 0.25, 6.05, 3.5, 0.6, lab, size=13, color=MUTED)
notes(s, "Two motivations. Course: we want to practise the whole BI life cycle the course describes, from acquisition to action, "
         "including a proper dimensional warehouse and automated ETL. Domain: train punctuality matters, and Germany publishes "
         "open realtime delay forecasts. The catch is that the feed has no archive: it is replaced roughly every 10 seconds. "
         "So the value of our system is that it builds the history that does not exist anywhere else. "
         "The numbers at the bottom are real: each snapshot holds about 49,000 trips for Germany; between 8 and 11 November "
         "we loaded 535 snapshots, which produced 3.88 million raw forecast rows in our staging area (psa.rt_stop_update).")

# =====================================================================================  4 SCOPE
s = base("Scope, objectives and goals", "1 · Introduction – Project definition")
q = rect(s, 0.55, 1.5, 12.25, 0.85, fill=DKGREEN, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12)
shape_text(q, [[("Business question:  ", {"bold": True}),
                ("Where and when are regional trains in Baden-Württemberg late, and which lines and stations are the least reliable?", {"italic": False})]],
           size=17, color=WHITE)
objs = [("1", "Collect", "Record GTFS-Realtime delay forecasts automatically every 5 minutes to build our own history"),
        ("2", "Integrate", "Combine forecasts with the official timetable in a layered PostgreSQL warehouse (psa → dwh → mart)"),
        ("3", "Measure", "Define and compute reliability KPIs per day, hour, line and station"),
        ("4", "Visualise & analyse", "Dashboard and one advanced-analytics model (Phase 2)")]
for i, (n, h, d) in enumerate(objs):
    y = 2.65 + i * 1.0
    c = rect(s, 0.55, y, 0.6, 0.6, fill=GREEN, shape=MSO_SHAPE.OVAL); shape_text(c, n, size=18, bold=True, color=WHITE)
    text(s, 1.35, y - 0.02, 4.9, 0.35, h, size=16, bold=True)
    text(s, 1.35, y + 0.3, 4.9, 0.65, d, size=13, color=MUTED)
# in / out scope
rect(s, 6.6, 2.65, 2.95, 3.95, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
text(s, 6.8, 2.78, 2.6, 0.35, "In scope", size=16, bold=True, color=DKGREEN)
text(s, 6.8, 3.2, 2.6, 3.3, [{"t": t, "bullet": True} for t in [
    "Regional rail feed (GTFS rv_free)",
    "Trips running entirely inside BW (exact state outline)",
    "Delays, skipped stops, cancellations",
    "Collection 05:00–22:00, 8–15 Nov 2026"]], size=13, spacing=6)
rect(s, 9.8, 2.65, 3.0, 3.95, fill=LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
text(s, 10.0, 2.78, 2.6, 0.35, "Out of scope", size=16, bold=True, color=MUTED)
text(s, 10.0, 3.2, 2.65, 3.3, [{"t": t, "bullet": True} for t in [
    "Cross-border trips (e.g. Stuttgart–Würzburg, Freiburg–Basel)",
    "Buses, trams (nv_free feed)",
    "Measured actual times (feed gives forecasts)",
    "Train-level delay × passenger link"]], size=13, spacing=6)
pill(s, 6.6, 6.68, 6.2, "Open decision: integration of passenger counts into the DWH", AMBERT, color=AMBER, size=11, h=0.3)
notes(s, "Our business question drives everything: where and when are regional trains in Baden-Württemberg late, and which lines and "
         "stations are the least reliable. Four objectives: collect, integrate, measure, and in Phase 2 visualise and analyse. "
         "Scope: the regional rail feed, and only trips whose every stop lies inside the exact Baden-Württemberg outline; "
         "collection runs every 5 minutes between 05:00 and 22:00 from 8 to 15 November. Cross-border trips, buses and trams, "
         "and train-level linking of delays with passenger counts are out of scope. Whether the passenger counts dataset "
         "becomes part of the warehouse is still open – we would like your feedback on that.")

# =====================================================================================  5 TEAM
s = base("Team and roles", "1 · Introduction – Project definition",
         "Role areas as proposed in our team briefing (4 Nov 2026), mapped to the artefacts each role owns")
roles = [("Data collection & ETL", "pipeline/collect_realtime.py, load_timetable.py, scheduler (launchd / GitHub Actions)"),
         ("Warehouse & SQL", "sql/00–60: schemas, PSA, star schema DDL, transforms, quality checks"),
         ("Dashboard (BI)", "mart views → Power BI pages: Overview, Lines, Stations, Time, Data quality"),
         ("Analytics & ML", "Task 8 model (delay ≥ 5 min classification or boardings forecast), analysis queries")]
for i, (r, a) in enumerate(roles):
    x = 0.55 + i * 3.1
    rect(s, x, 1.85, 2.9, 3.95, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
    av = rect(s, x + 0.95, 2.1, 1.0, 1.0, fill=WHITE, line=GREEN, shape=MSO_SHAPE.OVAL, lw=2)
    shape_text(av, "?", size=28, bold=True, color=GREEN)
    text(s, x + 0.2, 3.3, 2.5, 0.4, "[Name – to be added]", size=14, bold=True, color=AMBER, align=PP_ALIGN.CENTER)
    text(s, x + 0.2, 3.75, 2.5, 0.45, r, size=16, bold=True, color=DKGREEN, align=PP_ALIGN.CENTER)
    text(s, x + 0.25, 4.3, 2.4, 1.4, a, size=12, color=MUTED, align=PP_ALIGN.LEFT)
rect(s, 0.55, 6.05, 12.25, 0.75, fill=AMBERT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.1)
text(s, 0.8, 6.13, 11.8, 0.6, [[("To complete before presenting: ", {"bold": True, "color": AMBER}),
                                ("team member names, final role assignment and the responsibility matrix (Task 1 deliverable) are not documented in the project folder.", {})]],
     size=13, anchor=MSO_ANCHOR.MIDDLE)
notes(s, "[Each team member introduces themselves and their role.] Our team briefing proposed four role areas: data collection and ETL, "
         "warehouse and SQL, dashboard, and analytics/ML. Under each role we list the concrete project artefacts it is responsible for. "
         "NOTE FOR THE TEAM: names and the final assignment were not found in the project files – fill them in before the presentation.")

# =====================================================================================  6 APPROACH
s = base("Project approach and justification", "1 · Introduction – Project definition")
steps = [("Requirements", "Business question → KPIs → model (top-down)"),
         ("Acquire early", "Start the collector on day one – no history at source"),
         ("Layered DWH", "PSA → DWH star schema → data mart views"),
         ("Automated ELT", "Python ingestion + SQL transforms, scheduled every 5 min"),
         ("Deliver", "Dashboard and analytics on the mart layer (Phase 2)")]
for i, (h, d) in enumerate(steps):
    x = 0.55 + i * 2.48
    ch = rect(s, x, 1.6, 2.38, 1.25, fill=GREEN if i < 4 else LIME, shape=MSO_SHAPE.CHEVRON if i else MSO_SHAPE.PENTAGON)
    ch.adjustments[0] = 0.25
    shape_text(ch, h, size=15, bold=True, color=WHITE)
    text(s, x + 0.12, 3.0, 2.15, 0.9, d, size=13, color=MUTED)
just = [("Why top-down?", "The course's dimensional-modelling approach (Haertzen): facts and dimensions are derived from what users need to measure, not from the source files."),
        ("Why collect first?", "gtfs.de keeps no realtime archive. Every snapshot we miss is lost for good, so ingestion had to run before the model was final."),
        ("Why PSA → DWH → Mart?", "Raw data stays reproducible (PSA, all text); cleaned star schema for analysis; KPI logic defined once in mart views."),
        ("Why this stack?", "Free and reproducible: PostgreSQL, Python 3.12, plain SQL scripts that are safe to re-run, 9 automated end-to-end tests.")]
for i, (h, d) in enumerate(just):
    x = 0.55 + (i % 2) * 6.2; y = 4.05 + (i // 2) * 1.45
    rect(s, x, y, 6.0, 1.3, fill=LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08)
    text(s, x + 0.25, y + 0.12, 5.5, 0.35, h, size=15, bold=True, color=DKGREEN)
    text(s, x + 0.25, y + 0.48, 5.55, 0.8, d, size=12.5, color=INK)
notes(s, "Our approach is requirements-driven, as in the Haertzen dimensional-modelling material: we start from the business question, "
         "derive the KPIs, and from the KPIs the facts and dimensions. One thing is specific to our data: the realtime feed has no history, "
         "so we started collecting before the design was finished. The warehouse is layered: a persistent staging area keeps data as delivered, "
         "the dwh layer holds the star schema, and the mart layer holds the KPI views. Everything is plain SQL and Python, safe to re-run, "
         "and covered by nine end-to-end tests.")

# =====================================================================================  7 PLAN
s = base("Project planning: phases, timeline and milestones", "1 · Introduction – Project planning")
# timeline grid: 26 Oct .. 6 Dec (6 weeks) + "later" column
gx, gy, gw = 3.35, 1.75, 8.6
weeks = ["26 Oct", "2 Nov", "9 Nov", "16 Nov", "23 Nov", "30 Nov"]
later_x = gx + gw + 0.05
ww = gw / len(weeks)
for i, wk in enumerate(weeks):
    text(s, gx + i * ww, gy - 0.35, ww, 0.3, wk, size=11, color=MUTED, align=PP_ALIGN.CENTER)
    line(s, gx + i * ww, gy - 0.05, gx + i * ww, 6.15, color=LINE, w=0.75, arrow=False)
text(s, later_x, gy - 0.35, 0.9, 0.3, "later", size=11, color=MUTED, align=PP_ALIGN.CENTER)
phases = [("I  Project initialization", "Tasks 1–2", 0.0, 2.43, GREEN, False),
          ("II  Architecture & design", "Tasks 3–4", 0.0, 2.43, GREEN, False),
          ("Realtime collection window", "8–15 Nov, 05–22 h", 1.86, 3.0, LIME, False),
          ("III  Milestone presentation", "Task 5 · 12 Nov", 2.43, 2.62, DKGREEN, False),
          ("IV  Data engineering", "Task 6 · ETL prototype since 8 Nov", 1.86, 6.5, GREY, True),
          ("V  Dashboard & analytics", "Tasks 7–8 · dates TBC", 2.62, 6.5, GREY, True),
          ("VI  Finalize & deliver", "Tasks 9–12 · dates TBC", 2.62, 6.5, GREY, True)]
rh = 0.62
for i, (n, sub, a, b, col, dashed) in enumerate(phases):
    y = gy + 0.12 + i * rh
    text(s, 0.55, y - 0.02, 2.75, 0.3, n, size=13, bold=True)
    text(s, 0.55, y + 0.24, 2.75, 0.3, sub, size=11, color=MUTED)
    bx = gx + a * ww; bw = max((b - a) * ww, 0.18)
    if b > 6: bw = (6 - a) * ww + 0.9
    bar = rect(s, bx, y + 0.06, bw, 0.36, fill=None if dashed else col, line=col if dashed else None,
               shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.3, lw=1.5)
    if dashed:
        ln = bar.line._get_or_add_ln(); d = etree.SubElement(ln, qn("a:prstDash")); d.set("val", "dash")
        text(s, bx + 0.15, y + 0.08, bw - 0.3, 0.32, "dates to be confirmed", size=11, color=GREY, italic=True,
             anchor=MSO_ANCHOR.MIDDLE)
# milestones
ms = [(0.0, "26 Oct", "Project tasks issued"), (1.29, "4 Nov", "Topic briefing"),
      (1.86, "8 Nov", "Collector started"), (2.43, "12 Nov", "Milestone presentation"),
      (2.86, "15 Nov", "Collection window ends")]
for i, (pos, d, lab) in enumerate(ms):
    x = gx + pos * ww
    dm = rect(s, x - 0.13, 6.3, 0.26, 0.26, fill=AMBER, shape=MSO_SHAPE.DIAMOND)
for i, (pos, d, lab) in enumerate(ms):
    x = 0.55 + i * 2.5
    dm = rect(s, x, 6.68, 0.2, 0.2, fill=AMBER, shape=MSO_SHAPE.DIAMOND)
    text(s, x + 0.28, 6.6, 2.2, 0.4, [[(d + "  ", {"bold": True}), (lab, {"color": MUTED})]], size=11)
text(s, 0.55, 6.27, 2.7, 0.3, "Milestones", size=13, bold=True, color=AMBER)
notes(s, "This is our plan along the six parts of the course roadmap. Parts I and II, the project initialization and the "
         "architecture and design work, ran from the task release on 26 October until now. Because the provider keeps no history, "
         "we started the realtime collector on 8 November; it runs every five minutes, 05:00 to 22:00, until 15 November. "
         "Today's milestone is Part III. A working ETL prototype for Part IV already exists. Dates for Parts V and VI (dashboard, "
         "analytics, integration, testing, documentation, final presentation) are not fixed yet and are shown dashed – to be confirmed "
         "once the final presentation date is known.")

# =====================================================================================  8 DOMAIN
divider("2", "Business Case", "TASK 2 · BUSINESS CASE AND REQUIREMENTS ANALYSIS", ["Domain and business problem", "Requirements analysis", "KPI definitions", "Success criteria"],
        "Section 2: the business case. We describe the domain and the business problem, derive the requirements, define our KPIs with the course schema, and state how we measure success.")
s = base("Domain and business problem", "2 · Business case")
text(s, 0.55, 1.55, 6.0, 0.4, "Domain", size=18, bold=True, color=GREEN)
text(s, 0.55, 1.98, 6.0, 1.6, [
    {"t": "Regional passenger rail (SPNV) in Baden-Württemberg", "bullet": True},
    {"t": "Role play: we are the analytics team of a regional rail operator", "bullet": True},
    {"t": "Stakeholders: operations managers, quality managers (users); professor and tutors (project)", "bullet": True}],
     size=15, spacing=7)
text(s, 0.55, 3.65, 6.0, 0.4, "Business problem", size=18, bold=True, color=GREEN)
probs = [("Live only", "Delay forecasts exist only as a live feed, replaced about every 10 s, with no archive"),
         ("No overview", "Operators cannot see where and when reliability is poor across lines, stations and hours"),
         ("Hard to integrate", "Realtime, timetable versions and calendars must be joined correctly – by trip, service day and stop")]
for i, (h, d) in enumerate(probs):
    y = 4.1 + i * 0.92
    c = rect(s, 0.55, y, 0.5, 0.5, fill=AMBER, shape=MSO_SHAPE.OVAL); shape_text(c, "!", size=18, bold=True, color=WHITE)
    text(s, 1.25, y - 0.04, 5.2, 0.35, h, size=15, bold=True)
    text(s, 1.25, y + 0.27, 5.3, 0.6, d, size=13, color=MUTED)
ps = rect(s, 7.0, 1.6, 5.8, 5.2, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.04)
text(s, 7.35, 1.85, 5.2, 0.4, "Problem statement", size=18, bold=True, color=DKGREEN)
text(s, 7.35, 2.35, 5.15, 2.2, "Without a recorded history of delay forecasts, an operator in Baden-Württemberg cannot measure punctuality "
     "by line, station or time of day – and therefore cannot target improvements where they matter most.",
     size=17, color=INK, italic=True)
text(s, 7.35, 4.55, 5.2, 0.4, "Our answer", size=16, bold=True, color=DKGREEN)
text(s, 7.35, 4.95, 5.15, 1.8, [
    {"t": "Record the feed ourselves and integrate it with the timetable", "bullet": True},
    {"t": "Report reliability KPIs by day, hour, line and station", "bullet": True},
    {"t": "Make data gaps visible (collection health)", "bullet": True}], size=14, spacing=6)
notes(s, "Our domain is regional passenger rail in Baden-Württemberg; we play the analytics team of an operator, and our users are "
         "operations and quality managers. The problem has three parts: the delay data exists only live and is gone after a few seconds; "
         "there is therefore no overview of where and when service is unreliable; and integrating realtime with the timetable is not trivial "
         "because trips must be matched by trip ID, service day and stop sequence. Our answer is to record the feed, integrate it, "
         "and report reliability KPIs – including how complete our own data collection is.")

# =====================================================================================  9 REQUIREMENTS
s = base("Requirements analysis", "2 · Business case",
         "User needs translated into functional requirements – each one is served by a data mart view")
rows = [["User need (operations / quality manager)", "Functional requirement", "Delivered by"],
        ["How reliable is service overall, day by day?", "Daily KPI cards and trend line", "mart.kpi_daily"],
        ["Which lines are the least reliable?", "Ranking of lines by on-time % and average delay", "mart.route_reliability"],
        ["Which stations are hotspots?", "Station map with coordinates, coloured by delay", "mart.station_reliability"],
        ["When do delays happen – peak or off-peak?", "Day type × hour heatmap with time bands", "mart.hourly_profile"],
        ["How many trips are cancelled?", "Cancelled trips per day and line", "mart.trip_status_daily"],
        ["Can we trust the numbers?", "Collection coverage and automated quality checks", "mart.collection_health, ops.quality_result"]]
table(s, 0.55, 1.75, 8.1, rows, [3.25, 2.95, 1.9], font=12, row_h=0.52)
rect(s, 8.95, 1.75, 3.85, 4.95, fill=LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
text(s, 9.2, 1.9, 3.4, 0.4, "Non-functional requirements", size=15, bold=True, color=DKGREEN)
text(s, 9.2, 2.35, 3.45, 4.3, [{"t": t, "bullet": True} for t in [
    "Automated collection every 5 min, failures logged",
    "History kept in the warehouse (source keeps none)",
    "Re-runnable setup and loads (idempotent SQL)",
    "Free tools only (student budget)",
    "Read-only database user for the dashboard",
    "Attribution of CC BY-SA 4.0 data sources",
    "Known limitations reported honestly"]], size=13, spacing=6)
notes(s, "We translated the users' questions into functional requirements, and each requirement maps to a view in our mart layer: "
         "kpi_daily for the overall trend, route_reliability for the lines, station_reliability for a map, hourly_profile for peak versus "
         "off-peak, trip_status_daily for cancellations, and collection_health plus ops.quality_result for trust in the data. "
         "On the right are the non-functional requirements: automation, history, re-runnable loads, free tools, a read-only user for "
         "the dashboard, licence attribution, and transparent limitations.")

# =====================================================================================  10 KPI CATALOGUE
s = base("KPI definitions", "2 · Business case – KPIs",
         "Defined in sql/40_marts.sql · base population: completed stop events of trips inside BW")
rows = [["KPI", "Definition / formula", "Unit", "Dimensions", "Mart column"],
        ["Average delay", "mean(delay_s) / 60 over non-skipped stop events", "min", "date, hour, line, station", "avg_delay_min"],
        ["On-time performance", "events with delay_s < 300 ÷ non-skipped events with a delay", "%", "date, hour, line, station", "on_time_pct"],
        ["Delayed 5+ min", "events with delay_s ≥ 300 ÷ non-skipped events with a delay", "%", "date, hour, line, station", "delayed_5min_pct"],
        ["Skipped-stop rate", "events with stop SKIPPED or trip CANCELED ÷ all events", "%", "date, line, station", "skipped_pct"],
        ["Cancelled trips", "trips with trip_status = CANCELED per day and line", "count, %", "date, line", "trips_cancelled, cancelled_pct"],
        ["Collection coverage", "snapshots per hour ÷ 12 (one every 5 minutes)", "%", "hour", "coverage_pct"]]
table(s, 0.55, 1.75, 12.25, rows, [2.1, 4.65, 0.95, 2.35, 2.2], font=12, row_h=0.5, bold_first_col=True)
rect(s, 0.55, 5.45, 12.25, 1.35, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
text(s, 0.8, 5.55, 11.8, 1.2, [
    [("Delay = ", {"bold": True}), ("last forecast seen for a stop: arrival delay, else departure delay; missing values filled forward from the previous stop of the same trip (GTFS-RT rule).", {})],
    [("Completed = ", {"bold": True}), ("planned time + delay is in the past – forecasts for future stops are not final and are excluded.  ", {}),
     ("Skipped stops ", {"bold": True}), ("count neither as on time nor as late.", {})]], size=13, spacing=6)
notes(s, "These are our six KPIs, exactly as implemented in sql/40_marts.sql. Average delay in minutes; on-time performance, which is "
         "the share of stop events with less than five minutes delay; its complement, delayed five minutes or more; the skipped-stop rate, "
         "which also counts stops of cancelled trips; cancelled trips per day and line; and collection coverage, which tells us how complete "
         "our own data is. Two definitions matter: delay is the last forecast we saw for a stop, filled forward along the trip, and only "
         "completed stops count, because forecasts for future stops can still change.")

# =====================================================================================  11 KPI SHEET
s = base("KPI definition sheet: on-time performance", "2 · Business case – KPIs",
         "Structured with the course's KPI definition schema (Parts I–III)")
fields = [("Identification", "On-time performance – mart column on_time_pct", None),
          ("Description", "Share of train stops served with less than 5 minutes delay; core reliability measure", None),
          ("Addressee", "Operations and quality managers", None),
          ("Formula", "count(delay_s < 300) ÷ count(non-skipped, completed events with delay) × 100", None),
          ("Unit / periodicity", "% · daily (data refreshed every 5 min)", None),
          ("Dimensions", "dim_date (day type, holiday), dim_hour (time band), dim_stop (station), dim_route (line), dim_trip", None),
          ("Aggregation", "Ratio – not additive: recompute from event counts at each level, never average percentages", None),
          ("Dependency", "Complement of Delayed 5+ min (both sum to 100 %); depends on the skipped-stop rule", None),
          ("Target / tolerance / escalation", "Not yet defined – to be agreed", AMBER),
          ("Person in charge", "To be assigned", AMBER),
          ("Data sources & measuring", "GTFS-Realtime + GTFS timetable · snapshot every 5 min, 05:00–22:00", None),
          ("Data flow (Part III)", "psa.rt_stage_stop → dwh.fact_stop_event → mart.v_stop_event → mart.kpi_daily", None)]
for i, (k, v, col) in enumerate(fields):
    c = i % 2; r = i // 2
    x = 0.55 + c * 6.2; y = 1.75 + r * 0.72
    rect(s, x, y, 6.0, 0.64, fill=AMBERT if col else (TINT if (r + c) % 2 == 0 else LIGHT),
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12)
    text(s, x + 0.15, y + 0.03, 1.85, 0.58, k, size=12, bold=True, color=col or DKGREEN, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 2.05, y + 0.03, 3.85, 0.58, v, size=12, color=INK, anchor=MSO_ANCHOR.MIDDLE)
ex = rect(s, 0.55, 6.15, 12.25, 0.7, fill=DKGREEN, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12)
shape_text(ex, [[("Example (preliminary, 8–11 Nov 2026):  ", {"bold": True}),
                 ("76.2 % overall · Sunday 8 Nov 90.7 % · Tuesday 10 Nov 73.2 % · weekday 18:00 hour 63.9 %", {})]],
           size=14, color=WHITE)
notes(s, "Here we apply the course's KPI definition schema to our main KPI, on-time performance. Identification, description, addressee, "
         "formula, unit and periodicity, dimensions and aggregation behaviour are all defined. Important: it is a ratio, so it must be "
         "recomputed from event counts at every aggregation level rather than averaging percentages. The fields in amber – target value, "
         "tolerance, escalation and person in charge – are not defined yet; we would like your input on a sensible target. "
         "The example values are real but preliminary, computed from the first three and a half days of collected data.")

# =====================================================================================  12 SUCCESS CRITERIA
s = base("Success criteria", "2 · Business case")
rows = [["Criterion", "Measure / threshold", "Evidence today", "Status"],
        ["Continuous data collection", "≥ 10 of 12 snapshots per hour; no gap > 30 min (quality checks)", "535 snapshots; daily coverage 91–100 % (8–10 Nov), 72 % on 11 Nov (feed outage)", ""],
        ["Timetable ↔ realtime integration", "Every stop event has planned time and stop, route, trip keys", "190,844 of 190,844 stop events matched", ""],
        ["KPIs computable", "All 6 KPIs available from mart views", "All mart views return results (preliminary)", ""],
        ["Automated quality checks", "8 rules in sql/50_quality_checks.sql run hourly", "Rules defined; not yet run on local DB (ops.quality_result empty)", ""],
        ["Tested pipeline", "End-to-end tests pass", "9 tests; last recorded run without failures", ""],
        ["Enough history", "Collection window 8–15 Nov completed", "Day 4 of 7", ""],
        ["Business value", "Dashboard answers the business question for users", "Phase 2 (Task 7)", ""]]
tbl = table(s, 0.55, 1.6, 12.25, rows, [2.75, 3.85, 4.35, 1.3], font=12, row_h=0.6, bold_first_col=True)
status = [PROG, DONE, DONE, PEND, DONE, PROG, PEND]
for i, (col, lab) in enumerate(status):
    cell = tbl.cell(i + 1, 3)
    p = cell.text_frame.paragraphs[0]
    r = p.add_run(); r.text = "● " + lab; _font(r, 12, True, col)
notes(s, "We measure project success with seven criteria. Collection: the threshold comes from our quality checks – at least 10 of 12 snapshots "
         "per hour and no gap above 30 minutes. Coverage was 91 to 100 percent on the first days and dropped on 11 November because of a feed "
         "outage. Integration is complete: every one of the 190,844 stop events has its planned time and all dimension keys. All KPIs can be "
         "computed. The quality checks are written but have not been run on our local database yet. Nine end-to-end tests exist and the last "
         "recorded run had no failures. Business value will be shown with the dashboard in Phase 2.")

# =====================================================================================  13 SOURCES
divider("3", "Dataset", "TASK 3 · DATA ACQUISITION AND EXPLORATION", ["Data acquisition and source inventory", "Data understanding and sample data", "Data exploration and initial findings", "Data preparation and data quality"],
        "Section 3: the dataset. We show where the data comes from, how it is structured, what we found when exploring it, and how we prepare it for the warehouse.")
s = base("Data acquisition and data source inventory", "3 · Dataset – Data acquisition")
rows = [["Source", "Provider · licence", "Format · update", "Volume (our copy)", "Acquisition", "Status"],
        ["GTFS timetable (regional rail, rv_free)", "gtfs.de / DELFI e.V. · CC BY-SA 4.0", "ZIP of 9 CSV files · weekly",
         "100,912 trips · 1,473,009 stop times · 15,742 stops · 945 routes · 221 agencies (valid 7 Nov–7 Dec 2026)", "load_timetable.py", ""],
        ["GTFS-Realtime (TripUpdates)", "realtime.gtfs.de · CC BY-SA 4.0", "Protocol Buffer (.pb) · ~10 s, no archive",
         "Sample 8 Nov 13:34 UTC: 51,463 entities, 323,096 stop updates (13.9 MB)", "collect_realtime.py, every 5 min", ""],
        ["Passenger counts", "NVBW / MobiData BW · licence to be checked", "Semicolon CSV, gzip (458 MB) · half-yearly",
         "14,653,961 rows · 19 columns · 15 Dec 2024–14 Jun 2025", "Manual download", ""],
        ["Baden-Württemberg outline", "OpenStreetMap relation 62611 · ODbL", "GeoJSON · static",
         "1 state polygon (224 KB)", "bw_area.py", ""]]
tbl = table(s, 0.55, 1.55, 12.25, rows, [2.2, 2.05, 2.0, 3.25, 1.6, 1.15], font=12, row_h=0.95, bold_first_col=True)
for i, (col, lab) in enumerate([(GREEN, "Loaded"), (LIME, "Collecting"), (AMBER, "Profiled; DWH pending"), (GREEN, "In use")]):
    p = tbl.cell(i + 1, 5).text_frame.paragraphs[0]; r = p.add_run(); r.text = lab; _font(r, 12, True, col)
text(s, 0.55, 6.45, 12.25, 0.5, "Sources: DATA#/DATASET (01_static_gtfs, 02_realtime_gtfs, 03_passenger_counts), psa row counts, "
     "realtime_gtfs.ipynb, team briefing (4 Nov 2026).", size=11, color=GREY)
notes(s, "Our data source inventory. One: the regional-rail GTFS timetable from gtfs.de, provided by DELFI under CC BY-SA 4.0 – about 101,000 "
         "trips and 1.47 million stop times for Germany. Two: the GTFS-Realtime feed, a binary protocol buffer that is replaced about every "
         "10 seconds; our sample snapshot had 51,463 entities and 323,096 stop updates. Three: passenger counts from NVBW, 14.65 million rows "
         "from December 2024 to June 2025 – downloaded and profiled, but not yet integrated in the warehouse, because the time periods do not "
         "overlap and the station IDs differ. Four: the exact Baden-Württemberg outline from OpenStreetMap, which we use to filter trips.")

# =====================================================================================  14 DATA UNDERSTANDING
s = base("Data understanding: structure and join keys", "3 · Dataset – Data understanding")
text(s, 0.55, 1.5, 7.0, 0.35, "Static GTFS (timetable) – relational", size=16, bold=True, color=GREEN)
def ent(sl, x, y, w, name, pk, extra, fill=TINT):
    b = rect(sl, x, y, w, 0.95, fill=fill, line=GREEN, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08, lw=1)
    text(sl, x + 0.1, y + 0.05, w - 0.2, 0.3, name, size=13, bold=True, color=DKGREEN)
    text(sl, x + 0.1, y + 0.36, w - 0.2, 0.55, [[("PK ", {"bold": True, "color": AMBER}), (pk, {})], extra], size=11)
    return b
ent(s, 0.55, 2.0, 2.15, "agency", "agency_id", "agency_name")
ent(s, 3.05, 2.0, 2.15, "routes", "route_id", "→ agency_id")
ent(s, 5.55, 2.0, 2.15, "trips", "trip_id", "→ route_id, service_id")
ent(s, 3.05, 3.55, 2.15, "stop_times", "trip_id + stop_sequence", "→ stop_id; arrival/departure")
ent(s, 0.55, 3.55, 2.15, "stops", "stop_id", "parent_station → stops")
ent(s, 5.55, 3.55, 2.15, "calendar (+ _dates)", "service_id", "weekday flags; exceptions")
line(s, 2.7, 2.47, 3.05, 2.47, arrow=False); line(s, 5.2, 2.47, 5.55, 2.47, arrow=False)
line(s, 6.62, 2.95, 6.62, 3.55, arrow=False); line(s, 2.7, 4.02, 3.05, 4.02, arrow=False)
line(s, 5.85, 2.95, 4.9, 3.55, arrow=False)
text(s, 0.55, 4.7, 7.0, 0.35, "GTFS-Realtime – nested message (Protocol Buffer)", size=16, bold=True, color=GREEN)
nest = [("FeedMessage", "header.timestamp = snapshot time"),
        ("TripUpdate.trip", "trip_id, start_date, schedule_relationship"),
        ("StopTimeUpdate", "stop_sequence, stop_id, arrival/departure delay (s), status")]
for i, (h, d) in enumerate(nest):
    x = 0.55 + i * 0.35; y = 5.15 + i * 0.55
    b = rect(s, x, y, 7.05 - i * 0.35, 0.48, fill=LIGHT if i % 2 == 0 else TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.15)
    text(s, x + 0.15, y + 0.06, 6.8 - i * 0.35, 0.38, [[(h + "  ", {"bold": True, "color": DKGREEN}), (d, {})]], size=12)
k = rect(s, 7.95, 1.55, 4.85, 2.2, fill=DKGREEN, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
text(s, 8.2, 1.7, 4.4, 0.35, "Join key realtime ↔ timetable", size=15, bold=True, color=WHITE)
text(s, 8.2, 2.1, 4.45, 0.5, "trip_id + start_date + stop_sequence", size=16, bold=True, color=WHITE)
text(s, 8.2, 2.7, 4.4, 1.0, "start_date picks the service day; stop_sequence the planned stop in trip_schedule (sql/60_realtime_upsert.sql)",
     size=12, color=WHITE)
text(s, 7.95, 3.95, 4.85, 0.35, "Important attributes", size=15, bold=True, color=GREEN)
text(s, 7.95, 4.35, 4.85, 2.6, [{"t": t, "bullet": True} for t in [
    "Delays in seconds; negative = early",
    "Stop status: SCHEDULED, SKIPPED, NO_DATA",
    "Trip status: SCHEDULED, CANCELED, ADDED …",
    "Updates are sparse → fill forward along the trip",
    "route_id often blank → recovered via trips",
    "Times can exceed 24:00 (service-day based)"]], size=13, spacing=5)
notes(s, "To understand the data: the static timetable is relational. Agency has routes, routes have trips, trips have stop times, stop times "
         "reference stops, and calendar plus calendar_dates say on which days a service runs. Stops have a parent-station hierarchy. "
         "The realtime feed is a nested protocol-buffer message: a header with the snapshot time, trip updates with trip_id and start_date, "
         "and stop-time updates with the delays in seconds. The key insight is the join: trip_id plus start_date plus stop_sequence links "
         "a forecast to exactly one planned stop on one service day. Updates are sparse, so delays are filled forward, and route_id is often "
         "empty in the feed, so we recover it from the timetable.")

# =====================================================================================  15 EXPLORATION volumes
s = base("Sample data: what the raw sources look like", "3 · Dataset – Data understanding",
         "Real rows from our files – no values invented")
text(s, 0.55, 1.6, 7.0, 0.35, "GTFS-Realtime, flattened stop updates (snapshot 8 Nov 2026, 13:34 UTC)", size=14, bold=True, color=GREEN)
rows = [["trip_id", "start_date", "stop_sequence", "stop_id", "arrival_delay", "departure_delay"],
        ["696241", "20261108", "0", "574025", "NaN", "0"],
        ["696241", "20261108", "3", "602133", "42", "42"],
        ["696241", "20261108", "4", "249323", "59", "59"],
        ["696241", "20261108", "5", "289519", "69", "69"],
        ["696241", "20261108", "6", "401659", "59", "59"]]
table(s, 0.55, 1.98, 7.2, rows, [1.0, 1.2, 1.4, 1.0, 1.25, 1.35], font=11, row_h=0.29)
rect(s, 8.0, 1.98, 4.8, 1.74, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
text(s, 8.2, 2.05, 4.45, 1.65, [
    {"t": "One trip, five stop updates; delays in seconds", "bullet": True},
    {"t": "First stop has no arrival delay → departure delay is used", "bullet": True},
    {"t": "Stop sequences 1–2 are missing: updates are sparse → fill forward", "bullet": True}], size=12, spacing=4)
text(s, 0.55, 3.9, 12, 0.35, "Passenger counts, NVBW (first rows of 2025_1.HJ_20241215-20250614.csv.gz, 12 of 19 columns)", size=14, bold=True, color=GREEN)
rows = [["Datum", "Tagtyp", "Teilnetz", "Vertrag", "Zugnummer", "Linie", "Abfahrtszeit", "Stationsname", "DHID", "Einsteiger", "Aussteiger", "Belegung abg."],
        ["15.12.2024", "So/Ft", "ddb", "Netz 6b", "38081", "S 51_RN", "00:02", "Meckesheim", "de:08226:2835", "10,6", "0,0", "10,6"],
        ["15.12.2024", "So/Ft", "ddb", "Netz 6b", "38081", "S 51_RN", "00:06", "Eschelbronn", "de:08226:710", "0,1", "3,0", "7,7"]]
table(s, 0.55, 4.28, 12.25, rows, [1.05, 0.75, 0.8, 0.85, 1.0, 0.9, 1.1, 1.25, 1.4, 1.0, 1.0, 1.15], font=10.5, row_h=0.29)
text(s, 0.55, 5.35, 12, 0.35, "Collector log (DATA#/logs/collect.log)", size=14, bold=True, color=GREEN)
code(s, 0.55, 5.72, 12.25, 0.92, [
    "snapshot 2026-11-08 17:01:49 UTC: 49,214 trips in feed, 1,024 in our timetable, 5,464 stop updates loaded",
    "snapshot 2026-11-11 16:56:31 UTC: EMPTY feed from gtfs.de (0 trips) - nothing loaded",
    "snapshot 2026-11-11 17:39:44 UTC: 27,249 trips in feed, 355 in our timetable, 2,017 stop updates loaded"], size=10.5)
notes(s, "To make the data tangible, these are real rows. Top: one trip from our sample realtime snapshot after flattening the protocol buffer. "
         "You can see the properties we just described: delays in seconds, no arrival delay at the first stop, and missing stop sequences, "
         "which is why we fill forward. Middle: the first two rows of the passenger-count file with its German column names – date, day type, "
         "network, train number, line, departure time, station, the national stop ID, boardings, alightings and load. Note that the station ID "
         "is a DHID, not a GTFS stop_id. Bottom: three lines from our collector log – a normal run, the empty feed on 11 November, and the recovery.")

s = base("Data exploration: volumes, scope and collection", "3 · Dataset – Data exploration")
text(s, 0.55, 1.5, 6.0, 0.35, "From Germany-wide feed to Baden-Württemberg scope", size=16, bold=True, color=GREEN)
fun = [("Trips", 100912, 11936), ("Stops", 15742, 2417), ("Planned stop times", 1473009, 191848), ("Routes / lines", 945, 140)]
for i, (lab, a, b) in enumerate(fun):
    y = 2.0 + i * 1.05
    text(s, 0.55, y, 2.1, 0.35, lab, size=14, bold=True)
    rect(s, 2.65, y + 0.02, 3.8, 0.34, fill=LIGHT)
    rect(s, 2.65, y + 0.02, max(3.8 * b / a, 0.08), 0.34, fill=GREEN)
    text(s, 2.65, y + 0.42, 3.9, 0.4, [[(f"{b:,}", {"bold": True, "color": DKGREEN}), (f" in BW of {a:,}  ({100 * b / a:.1f} %)", {"color": MUTED})]], size=12)
text(s, 0.55, 6.25, 6.0, 0.6, "Stops: psa.bw_stop (inside the outline). Trips: only those whose every stop is in BW (dim_trip, feed rv_20261108).",
     size=11, color=GREY)
cd = CategoryChartData(); cd.categories = ["8 Nov*", "9 Nov", "10 Nov", "11 Nov*"]
cd.add_series("Snapshots loaded", (48, 197, 204, 86))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(6.95), Inches(1.5), Inches(5.85), Inches(3.3), cd)
ch = gf.chart; chart_style(ch)
ch.has_title = True; ch.chart_title.text_frame.text = "Realtime snapshots loaded per day (UTC)"
tr = ch.chart_title.text_frame.paragraphs[0].runs[0]; _font(tr, 14, True, INK)
ch.has_legend = False
pl = ch.plots[0]; pl.gap_width = 60; pl.has_data_labels = True
pl.data_labels.font.size = Pt(12); pl.data_labels.font.bold = True; pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
pl.series[0].format.fill.solid(); pl.series[0].format.fill.fore_color.rgb = GREEN
va = ch.value_axis; va.has_major_gridlines = True; va.major_gridlines.format.line.color.rgb = LINE; va.maximum_scale = 240
va.format.line.fill.background(); va.tick_labels.font.size = Pt(11)
ch.category_axis.tick_labels.font.size = Pt(12); ch.category_axis.format.line.color.rgb = LINE
text(s, 6.95, 4.82, 5.85, 0.45, "* partial days: start 8 Nov 17:01 UTC; data until 11 Nov 17:39 UTC. Max 204 per day (05–22 h local).",
     size=10, color=GREY)
st = [("3,875,614", "raw forecast rows\npsa.rt_stop_update"), ("190,844", "stop events\ndwh.fact_stop_event"), ("15,154", "trip-days\ndwh.fact_trip_day")]
for i, (v, l) in enumerate(st):
    x = 6.95 + i * 1.98
    rect(s, x, 5.3, 1.86, 1.5, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08)
    text(s, x + 0.1, 5.38, 1.66, 0.5, v, size=20, bold=True, color=DKGREEN, align=PP_ALIGN.CENTER)
    text(s, x + 0.1, 5.9, 1.66, 0.85, l.split("\n"), size=11, color=MUTED, align=PP_ALIGN.CENTER, spacing=0)
notes(s, "Exploration of volumes. The national feed is large, but our scope is Baden-Württemberg: of about 101,000 trips, 11,936 run "
         "entirely inside the state; 2,417 of 15,742 stops lie inside the outline; 191,848 planned stops and 140 lines remain. "
         "On the right is the evidence that collection works: 48 snapshots on the first evening, then 197 and 204 on the two full days – 204 is "
         "the maximum for 05:00 to 22:00 – and 86 on 11 November up to the time of this extract, with an outage in the afternoon. "
         "From each snapshot we keep roughly 1,000 BW trips and about 5,500 stop updates. In total: 3.88 million raw forecast rows, "
         "condensed into 190,844 stop events and 15,154 trip-days in the facts.")

# =====================================================================================  16 INITIAL FINDINGS
s = base("Initial findings from the collected data", "3 · Dataset – Data exploration",
         "Preliminary: 188,470 completed BW stop events, 8–11 Nov 2026 · delays are forecasts, not measurements")
cd = CategoryChartData()
cats = ["< 0", "0–1", "1–3", "3–5", "5–10", "10–20", "20+"]
vals = (6183, 52646, 53133, 26552, 28571, 10965, 3718)
cd.categories = cats; cd.add_series("Stop events", vals)
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.55), Inches(1.75), Inches(6.0), Inches(3.55), cd)
ch = gf.chart; chart_style(ch); ch.has_legend = False
ch.has_title = True; ch.chart_title.text_frame.text = "Delay distribution (minutes)"
_font(ch.chart_title.text_frame.paragraphs[0].runs[0], 14, True, INK)
pl = ch.plots[0]; pl.gap_width = 40; pl.has_data_labels = True
pl.data_labels.font.size = Pt(11); pl.data_labels.number_format = '#,##0'; pl.data_labels.number_format_is_linked = False
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
for idx, pt in enumerate(pl.series[0].points):
    pt.format.fill.solid(); pt.format.fill.fore_color.rgb = GREEN if idx < 4 else AMBER
va = ch.value_axis; va.visible = False; va.has_major_gridlines = False; va.maximum_scale = 62000
ch.category_axis.tick_labels.font.size = Pt(12); ch.category_axis.format.line.color.rgb = LINE
# hourly OTP weekday
hours = list(range(5, 22))
otp = [88.8, 83.0, 71.2, 68.0, 71.0, 77.0, 76.6, 81.4, 76.9, 75.2, 74.6, 68.9, 65.6, 63.9, 64.4, 76.8, 81.3]
cd = CategoryChartData(); cd.categories = [f"{h:02d}" for h in hours]; cd.add_series("On-time %", otp)
gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(6.8), Inches(1.75), Inches(6.0), Inches(3.55), cd)
ch = gf.chart; chart_style(ch); ch.has_legend = False
ch.has_title = True; ch.chart_title.text_frame.text = "Weekday on-time % by planned hour"
_font(ch.chart_title.text_frame.paragraphs[0].runs[0], 14, True, INK)
ser = ch.plots[0].series[0]; ser.format.line.color.rgb = DKGREEN; ser.format.line.width = Pt(2.5); ser.smooth = False
ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = DKGREEN; ser.marker.format.line.color.rgb = DKGREEN
va = ch.value_axis; va.minimum_scale = 50; va.maximum_scale = 100; va.major_gridlines.format.line.color.rgb = LINE
va.format.line.fill.background(); va.tick_labels.font.size = Pt(11)
ch.category_axis.tick_labels.font.size = Pt(11); ch.category_axis.format.line.color.rgb = LINE
finds = [("3.21 min", "average delay"), ("76.2 %", "on time (< 5 min)"), ("3.6 %", "stops skipped"),
         ("63.9 %", "weekday on-time, 18:00 hour"), ("RE55 · RB41", "lowest line on-time (47–50 %)*")]
for i, (v, l) in enumerate(finds):
    x = 0.55 + i * 2.48
    rect(s, x, 5.5, 2.33, 1.25, fill=TINT if i < 3 else AMBERT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08)
    text(s, x + 0.12, 5.58, 2.1, 0.55, v, size=22, bold=True, color=DKGREEN if i < 3 else AMBER, align=PP_ALIGN.CENTER)
    text(s, x + 0.12, 6.15, 2.1, 0.55, l, size=12, color=MUTED, align=PP_ALIGN.CENTER)
text(s, 0.55, 6.8, 12.2, 0.25, "* lines with ≥ 1,000 stop events. Sources: mart.v_stop_event, mart.kpi_daily, mart.hourly_profile, mart.route_reliability.",
     size=10, color=GREY)
notes(s, "First findings – clearly preliminary, three and a half days of data, and delays are forecasts. Most stop events are within three "
         "minutes, but there is a long tail: about 43,000 events are five minutes or more late. Over the whole period the average delay is 3.21 "
         "minutes, 76.2 percent of stops are on time and 3.6 percent are skipped. The weekday curve already shows the pattern the business "
         "question is about: reliability falls in the morning peak and is worst in the evening peak, around 64 percent at 18:00. Sunday was much "
         "better than the weekdays, 90.7 against 73 to 79 percent. Among lines with enough data, RE55 and RB41 have the lowest on-time rate. "
         "We will confirm all of this once the full collection window is in.")

# =====================================================================================  17 PREPARATION
s = base("Data preparation and data quality findings", "3 · Dataset – Data preparation")
def steps_col(sl, x, title, items, col):
    text(sl, x, 1.5, 4.1, 0.35, title, size=16, bold=True, color=col)
    for i, t in enumerate(items):
        y = 1.95 + i * 0.78
        c = rect(sl, x, y + 0.05, 0.42, 0.42, fill=col, shape=MSO_SHAPE.OVAL); shape_text(c, str(i + 1), size=13, bold=True, color=WHITE)
        text(sl, x + 0.55, y, 3.55, 0.75, t, size=12.5, anchor=MSO_ANCHOR.MIDDLE)
steps_col(s, 0.55, "Timetable (sql/30)", [
    "Load all GTFS files as text into PSA, tagged with feed_version",
    "Point-in-polygon test of every stop against the exact BW outline",
    "Keep only trips whose every stop is inside BW",
    "Convert HH:MM:SS (also > 24:00) to seconds after service-day midnight",
    "Expand calendar + calendar_dates (added / removed days) to service_day",
    "Derive station_name from parent station; line_name from short/long name"], GREEN)
steps_col(s, 4.75, "Realtime (collect_realtime.py, sql/60)", [
    "Flatten protobuf into stop and trip rows; drop updates without start_date",
    "Keep only trips that exist in our timetable",
    "Upsert facts: newest snapshot wins (last forecast = best estimate)",
    "Planned times from Europe/Berlin service day to UTC",
    "Mart: fill delay forward, flag completed, on-time, skipped",
    "Duplicate snapshots skipped; every run logged in ops.etl_log"], DKGREEN)
q = rect(s, 9.0, 1.5, 3.8, 5.35, fill=AMBERT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.04)
text(s, 9.2, 1.62, 3.4, 0.35, "Quality findings", size=16, bold=True, color=AMBER)
text(s, 9.2, 2.05, 3.45, 4.75, [
    {"t": [("38 stop events ", {"bold": True}), ("outside −60 min … +6 h; min −86,741 s ≈ −24 h (day roll-over near midnight) → caught by delay_out_of_range, fix in Phase 2", {})], "bullet": True},
    {"t": [("Arrival delay present in 88.6 %", {"bold": True}), (", departure in 90.3 % of events → fill forward", {})], "bullet": True},
    {"t": [("7,471 skipped", {"bold": True}), (" stop events (3.9 %), 15 NO_DATA", {})], "bullet": True},
    {"t": [("No cancelled trips", {"bold": True}), (" observed yet in 15,154 trip-days", {})], "bullet": True},
    {"t": [("16 failed runs", {"bold": True}), (" (DNS error, connection refused, empty feed) + 66 duplicate snapshots", {})], "bullet": True}],
     size=12, spacing=6)
notes(s, "Data preparation follows the course pattern: data lands unchanged in the staging area and is cleaned on its way into the star schema. "
         "For the timetable we filter to Baden-Württemberg with an exact point-in-polygon test, keep only trips that never leave the state, "
         "convert GTFS times – which can exceed 24:00 – into offsets, and expand the calendar with its exceptions into actual service days. "
         "For realtime we flatten the protobuf, keep our trips, and upsert so that the newest forecast wins. The mart then fills delays forward "
         "and flags completed, on-time and skipped stops. Quality findings so far: 38 events with implausible delays of about minus 24 hours – "
         "a day roll-over issue around midnight that our quality rule already flags – about 11 percent of events without an arrival delay, "
         "3.9 percent skipped stops, no cancellations yet, and 16 failed collector runs caused by network errors and an empty feed.")

# =====================================================================================  18 SOLUTION ARCHITECTURE
divider("4", "Design", "TASK 4 · DATA WAREHOUSE DESIGN", ["BI and analytics solution architecture", "DWH design: psa, dwh, mart and dimension tables", "Conceptual and logical model, SQL DDL", "ETL design and data flow"],
        "Section 4: the design. We go from the overall solution architecture to the warehouse layers, the star schema with all keys, the data mart views, the SQL DDL and finally the ETL design.")
s = base("BI and analytics solution architecture", "4 · Design – Solution architecture")
heads = [("Acquisition", GREEN), ("Marshalling", DKGREEN), ("Analysis", LIME), ("Action", GREY)]
cols_x = [0.55, 3.75, 7.4, 10.35]; cols_w = [2.9, 3.35, 2.65, 2.45]
for (h, c), x, w in zip(heads, cols_x, cols_w):
    p = rect(s, x, 1.5, w, 0.42, fill=c, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.3); shape_text(p, h, size=14, bold=True, color=WHITE)
def box(sl, x, y, w, h, title, body, fill=TINT, tcol=DKGREEN, dashed=False, line_col=None):
    b = rect(sl, x, y, w, h, fill=fill, line=line_col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08, lw=1.25)
    if dashed:
        ln = b.line._get_or_add_ln(); d = etree.SubElement(ln, qn("a:prstDash")); d.set("val", "dash")
    text(sl, x + 0.12, y + 0.06, w - 0.24, 0.3, title, size=13, bold=True, color=tcol)
    text(sl, x + 0.12, y + 0.38, w - 0.24, h - 0.42, body, size=11, color=WHITE if fill == DKGREEN else INK, spacing=2)
    return b
box(s, 0.55, 2.15, 2.9, 1.15, "GTFS timetable", ["download.gtfs.de rv_free ZIP", "weekly new version"], fill=LIGHT)
box(s, 0.55, 3.45, 2.9, 1.15, "GTFS-Realtime", ["realtime.gtfs.de .pb", "replaced ~10 s, no history"], fill=LIGHT)
box(s, 0.55, 4.75, 2.9, 1.15, "Passenger counts", ["NVBW CSV 2024/25", "integration pending"], fill=WHITE, tcol=AMBER, dashed=True, line_col=AMBER)
box(s, 3.75, 2.15, 3.35, 1.55, "Python ingestion jobs", ["load_timetable.py · collect_realtime.py", "maintenance.py (quality checks, clean-up)", "bw_area.py (BW outline filter)"])
box(s, 3.75, 3.85, 3.35, 1.35, "Scheduling", ["macOS launchd: every 5 min, 05–22 h (running)", "GitHub Actions workflows (prepared)"])
box(s, 3.75, 5.35, 3.35, 1.25, "PostgreSQL warehouse “transit”", ["psa · dwh · mart · ops", "local Postgres.app (Azure option prepared)"], fill=DKGREEN, tcol=WHITE)
for shp in s.shapes:
    pass
box(s, 7.4, 2.15, 2.65, 1.5, "Data mart views", ["kpi_daily, route_ / station_ reliability, hourly_profile, …"])
box(s, 7.4, 3.8, 2.65, 1.3, "SQL analysis", ["DBeaver · sql/queries/ analysis_examples.sql"])
box(s, 7.4, 5.25, 2.65, 1.35, "Advanced analytics", ["Task 8 model – Phase 2"], fill=WHITE, tcol=GREY, dashed=True, line_col=GREY)
box(s, 10.35, 2.15, 2.45, 1.95, "Power BI Desktop", ["Read-only user", "Overview · Lines · Stations · Time · Data quality", "(Phase 2)"], fill=WHITE, tcol=GREY, dashed=True, line_col=GREY)
box(s, 10.35, 4.3, 2.45, 1.4, "Users", ["Operations and quality managers"], fill=LIGHT)
# arrows
line(s, 3.45, 2.72, 3.75, 2.72); line(s, 3.45, 4.02, 3.75, 3.2)
line(s, 5.42, 3.7, 5.42, 3.85, arrow=False); line(s, 5.42, 5.2, 5.42, 5.35)
line(s, 7.1, 5.95, 7.4, 3.0); line(s, 7.1, 6.1, 7.4, 4.45)
line(s, 10.05, 2.9, 10.35, 2.9); line(s, 11.57, 4.1, 11.57, 4.3)
text(s, 0.55, 6.7, 12.2, 0.3, "Solid = implemented and running · dashed = planned for Phase 2 or pending decision. Framework columns follow the course overview (Acquisition → Marshalling → Analysis → Action).",
     size=10, color=GREY)
notes(s, "The solution architecture, arranged along the course framework of acquisition, marshalling, analysis and action. Acquisition: the "
         "timetable ZIP and the realtime feed; the passenger counts are dashed because their integration is still open. Marshalling: Python jobs "
         "load the timetable and collect realtime snapshots; on our machine macOS launchd triggers the collector every five minutes between 05:00 "
         "and 22:00, and GitHub Actions workflows for a cloud run are prepared in the repository. Everything lands in one PostgreSQL database "
         "called transit, currently local, with an Azure deployment described as an option. Analysis happens on the mart views with SQL today; "
         "the advanced analytics model and the Power BI dashboard for operations and quality managers follow in Phase 2.")

# =====================================================================================  19 DWH LAYERS
s = base("Data warehouse architecture: layers and tables", "4 · Design – DWH design",
         "One PostgreSQL database, four schemas (sql/00_schemas.sql) · row counts from the local warehouse, 11 Nov 2026")
layers = [("psa", "Persistent staging area – data exactly as delivered (all text)", GREY, LIGHT,
           [("gtfs_agency", "221"), ("gtfs_routes", "945"), ("gtfs_trips", "100,912"), ("gtfs_stop_times", "1,473,009"), ("gtfs_stops", "15,742"),
            ("bw_stop", "2,417"), ("gtfs_calendar", "4,282"), ("gtfs_calendar_dates", "12,018"), ("rt_stage_stop / rt_stage_trip", "unlogged"),
            ("rt_stop_update", "3,875,614")]),
          ("dwh", "Cleaned star schema – dimensions and facts", DKGREEN, TINT,
           [("dim_date", "2,191"), ("dim_hour", "24"), ("dim_feed_version", "1"), ("dim_route", "140"), ("dim_stop", "2,340"),
            ("dim_trip", "11,936"), ("trip_schedule", "191,848"), ("service_day", "9,932"), ("fact_stop_event", "190,844"), ("fact_trip_day", "15,154")]),
          ("mart", "KPI views read by dashboard and report", GREEN, TINT,
           [("v_stop_event", "view"), ("kpi_daily", "view"), ("route_reliability", "view"), ("station_reliability", "view"),
            ("hourly_profile", "view"), ("trip_status_daily", "view"), ("collection_health", "view")]),
          ("ops", "Pipeline operations", GREY, LIGHT, [("etl_log", "618"), ("quality_result", "0")])]
xs = [0.55, 3.75, 6.95, 10.15]; ws = [3.0, 3.0, 3.0, 2.65]
for (nm, desc, col, fill, tabs), x, w in zip(layers, xs, ws):
    hdr = rect(s, x, 1.75, w, 0.5, fill=col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2)
    shape_text(hdr, nm, size=18, bold=True, color=WHITE)
    text(s, x, 2.3, w, 0.55, desc, size=11, color=MUTED, align=PP_ALIGN.CENTER)
    for i, (t, n) in enumerate(tabs):
        y = 2.9 + i * 0.39
        isfact = t.startswith("fact_")
        r = rect(s, x, y, w, 0.33, fill=GREEN if isfact else fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2)
        text(s, x + 0.12, y + 0.02, w - 1.05, 0.3, t, size=11.5, bold=isfact or t.startswith("dim_"), color=WHITE if isfact else INK, anchor=MSO_ANCHOR.MIDDLE)
        text(s, x + w - 1.0, y + 0.02, 0.9, 0.3, n, size=11, color=WHITE if isfact else MUTED, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
    if x < 10:
        line(s, x + w + 0.03, 2.0, x + w + 0.17, 2.0, color=GREY, w=2)
text(s, 10.15, 4.0, 2.65, 2.6, [
    [("ops.quality_result", {"bold": True}), (" is empty: maintenance.py has not been scheduled on the local setup yet.", {})],
    [("rt_stop_update", {"bold": True}), (" keeps raw forecasts for RAW_RETENTION_DAYS (default 7).", {})]], size=11, color=MUTED, spacing=8)
notes(s, "Our warehouse is one PostgreSQL database with four schemas, which correspond to the PSA, DWH and data-mart layers from the course, "
         "plus an ops schema for monitoring. The psa layer stores the timetable files exactly as delivered, all as text, and the raw realtime "
         "forecasts. The dwh layer is the star schema: six dimension tables, two helper tables and two fact tables, in green. The mart layer "
         "consists of seven views with the KPI logic. Ops holds the run log and data-quality results. The counts are real, from our local "
         "database: for example 3.9 million raw forecasts become 190,844 stop events. Note that the quality-result table is still empty "
         "because the maintenance job is not yet scheduled locally.")

# =====================================================================================  20 CONCEPTUAL STAR
s = base("Conceptual model: star schema with two facts", "4 · Design – DWH design",
         "Galaxy / fact constellation: two facts at different grains share conformed dimensions · one snowflaked branch")
def node(sl, x, y, w, h, title, sub, fill, tcol=WHITE, scol=None):
    b = rect(sl, x, y, w, h, fill=fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.15)
    text(sl, x + 0.1, y + 0.08, w - 0.2, 0.32, title, size=14, bold=True, color=tcol, align=PP_ALIGN.CENTER)
    text(sl, x + 0.1, y + 0.42, w - 0.2, h - 0.45, sub, size=11, color=scol or tcol, align=PP_ALIGN.CENTER)
    return b
FX = (4.4, 2.35, 2.8, 1.25); FT = (4.4, 4.85, 2.8, 1.15)
node(s, *FX, "fact_stop_event", "grain: one train at one stop on one service day", GREEN)
node(s, *FT, "fact_trip_day", "grain: one train run on one service day", GREEN)
dims = {"dim_date": (0.55, 1.75), "dim_hour": (0.55, 3.25), "dim_stop": (8.5, 1.75), "dim_route": (0.55, 5.0), "dim_trip": (8.5, 4.2)}
subs = {"dim_date": "date_key (yyyymmdd) · day_type, holiday", "dim_hour": "hour_key 0–23 · time_band",
        "dim_stop": "stop_key · station_name, lat/lon, in_bw", "dim_route": "route_key · line_name, agency_name",
        "dim_trip": "trip_key · origin, destination, first_departure"}
DW, DH = 2.85, 1.0
for k, (x, y) in dims.items():
    node(s, x, y, DW, DH, k, subs[k], TINT, tcol=DKGREEN, scol=INK)
node(s, 8.5, 5.75, DW, 0.95, "dim_feed_version", "feed_version · valid_from / valid_to", LIGHT, tcol=DKGREEN, scol=INK)
def rel(x1, y1, x2, y2, lab=None, lx=None, ly=None):
    line(s, x1, y1, x2, y2, color=GREY, w=1.25, arrow=False)
fx, fy, fw, fh = FX; tx, ty, tw, th = FT
# stop_event links
rel(0.55 + DW, 2.25, fx, fy + 0.4)       # date
rel(0.55 + DW, 3.75, fx, fy + 0.9)       # hour
rel(8.5, 2.25, fx + fw, fy + 0.4)        # stop
rel(0.55 + DW, 5.5, fx, fy + fh - 0.1)   # route
rel(8.5, 4.7, fx + fw, fy + fh - 0.15)   # trip
# trip_day links
rel(0.55 + DW, 2.4, tx, ty + 0.25)       # date
rel(0.55 + DW, 5.5, tx, ty + 0.6)        # route
rel(8.5, 4.75, tx + tw, ty + 0.5)        # trip
rel(8.5 + DW / 2, 5.2, 8.5 + DW / 2, 5.75)   # trip -> feed_version
text(s, 8.5 + DW / 2 + 0.08, 5.27, 1.4, 0.4, "snowflake", size=10, italic=True, color=MUTED)
leg = rect(s, 4.4, 6.15, 2.8, 0.62, fill=LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.15)
text(s, 4.5, 6.17, 2.6, 0.6, ["Each line = 1 : n (dimension : fact)", "via surrogate key FK in the fact"], size=10, color=MUTED, align=PP_ALIGN.CENTER, spacing=0)
text(s, 11.55, 1.75, 1.3, 2.3, "", size=10)
notes(s, "The conceptual model. We have two fact tables at different grains: fact_stop_event, one train at one stop on one service day, "
         "and fact_trip_day, one train run on one service day, which also captures fully cancelled trips. They share the conformed dimensions "
         "dim_date, dim_route and dim_trip; the stop event additionally uses dim_hour and dim_stop. In the course's terminology this is a "
         "galaxy or fact constellation. It is a star schema with one snowflaked branch: dim_trip references dim_feed_version, because a trip "
         "ID only has meaning within one timetable version. Every relationship is one-to-many from dimension to fact.")

# =====================================================================================  21 FACT TABLES
s = base("Logical model: fact tables", "4 · Design – DWH design", "Exact DDL from sql/20_dwh_tables.sql · PK = primary key, FK = foreign key")
def erd(sl, x, y, w, name, cols, hdr=GREEN, font=11, rh=0.255, kw=0.45, tw=1.25):
    rows = [["", name, ""]] + [[k, c, t] for k, c, t in cols]
    tb = table(sl, x, y, w, rows, [kw, w - kw - tw, tw], font=font, header_fill=hdr, row_h=rh, zebra=True)
    # merge header
    tb.cell(0, 0).merge(tb.cell(0, 2))
    p = tb.cell(0, 0).text_frame.paragraphs[0]
    for r in list(p.runs): r.text = ""
    p.runs[0].text = name if p.runs else None
    for r in range(1, len(rows)):
        k = rows[r][0]
        for run in tb.cell(r, 0).text_frame.paragraphs[0].runs:
            _font(run, font - 1, True, AMBER if k.startswith("PK") else (GREEN if k == "FK" else MUTED))
        for run in tb.cell(r, 2).text_frame.paragraphs[0].runs:
            _font(run, font - 1, False, MUTED)
        if k:
            for run in tb.cell(r, 1).text_frame.paragraphs[0].runs: run.font.bold = True
    return tb
fse = [("PK", "trip_id", "text"), ("PK", "start_date", "date"), ("PK", "stop_sequence", "int"),
       ("FK", "date_key → dim_date", "int"), ("FK", "hour_key → dim_hour", "smallint"), ("FK", "stop_key → dim_stop", "int"),
       ("FK", "route_key → dim_route", "int"), ("FK", "trip_key → dim_trip", "int"),
       ("", "planned_arrival_utc", "timestamptz"), ("", "planned_departure_utc", "timestamptz"),
       ("", "arrival_delay_s", "int"), ("", "departure_delay_s", "int"), ("", "stop_status", "text"), ("", "trip_status", "text"),
       ("", "first_snapshot_utc", "timestamptz"), ("", "last_snapshot_utc", "timestamptz"), ("", "n_snapshots", "int")]
erd(s, 0.55, 1.75, 4.3, "dwh.fact_stop_event", fse, rh=0.285)
ftd = [("PK", "trip_id", "text"), ("PK", "start_date", "date"), ("FK", "date_key → dim_date", "int"),
       ("FK", "route_key → dim_route", "int"), ("FK", "trip_key → dim_trip", "int"), ("", "trip_status", "text"),
       ("", "n_stop_updates", "int"), ("", "first_snapshot_utc", "timestamptz"), ("", "last_snapshot_utc", "timestamptz"), ("", "n_snapshots", "int")]
erd(s, 5.15, 1.75, 4.1, "dwh.fact_trip_day", ftd, rh=0.285)
info = [("Grain", "stop event: train × stop × service day · trip day: train × service day"),
        ("Fact type", "Event facts; updated in place – newest snapshot wins (ON CONFLICT … WHERE newer)"),
        ("Measures", "arrival_delay_s, departure_delay_s, n_snapshots, n_stop_updates; statuses as flags"),
        ("Keys", "Natural composite PK; trip_id + start_date act as degenerate dimension"),
        ("Indexes", "fact_stop_event on date_key, stop_key, route_key")]
for i, (k, v) in enumerate(info):
    y = 1.75 + i * 1.02
    rect(s, 9.55, y, 3.25, 0.92, fill=TINT if i % 2 == 0 else LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.1)
    text(s, 9.7, y + 0.05, 3.0, 0.3, k, size=12, bold=True, color=DKGREEN)
    text(s, 9.7, y + 0.33, 3.0, 0.6, v, size=11, color=INK)
text(s, 5.15, 5.05, 4.1, 1.6, [[("Delay convention: ", {"bold": True}), ("seconds, negative = early. ", {})],
                               [("stop_status: ", {"bold": True}), ("SCHEDULED / SKIPPED / NO_DATA", {})],
                               [("trip_status: ", {"bold": True}), ("SCHEDULED / CANCELED / ADDED …", {})]], size=11.5, color=MUTED, spacing=5)
notes(s, "Here are the two fact tables exactly as defined in our DDL. fact_stop_event has a composite primary key of trip_id, start_date and "
         "stop_sequence, five foreign keys to dim_date, dim_hour, dim_stop, dim_route and dim_trip, the planned times in UTC, the arrival and "
         "departure delay in seconds, the stop and trip status, and three columns that document how many snapshots contributed. "
         "fact_trip_day has trip_id and start_date as key and three foreign keys. Both are event facts that are updated in place: when a newer "
         "snapshot arrives, the forecast is overwritten, so the stored value is the last forecast before the train passed. trip_id and "
         "start_date behave as a degenerate dimension.")

# =====================================================================================  22 DIM TABLES
s = base("Logical model: dimension tables", "4 · Design – DWH design",
         "Surrogate keys (serial) with unique business keys · dim_date uses a smart key yyyymmdd")
dd = [("PK", "date_key", "int"), ("UK", "full_date", "date"), ("", "year", "smallint"), ("", "quarter", "smallint"), ("", "month", "smallint"),
      ("", "month_name", "text"), ("", "day", "smallint"), ("", "iso_weekday", "smallint"), ("", "weekday_name", "text"), ("", "iso_week", "smallint"),
      ("", "is_weekend", "boolean"), ("", "is_public_holiday", "boolean"), ("", "holiday_name", "text"), ("", "day_type", "text")]
dh = [("PK", "hour_key", "smallint"), ("", "hour_label", "text"), ("", "time_band", "text")]
ds = [("PK", "stop_key", "serial"), ("UK", "stop_id", "text"), ("", "stop_name", "text"), ("", "stop_lat", "float8"), ("", "stop_lon", "float8"),
      ("", "location_type", "smallint"), ("", "parent_station", "text"), ("", "station_name", "text"), ("", "platform_code", "text"),
      ("", "in_bw", "boolean"), ("", "last_feed_version", "text")]
dfv = [("PK", "feed_version", "text"), ("", "loaded_at", "timestamptz"), ("", "valid_from", "date"), ("", "valid_to", "date"),
       ("", "n_trips", "int"), ("", "n_stops", "int")]
dr = [("PK", "route_key", "serial"), ("UK", "route_id", "text"), ("", "route_short_name", "text"), ("", "route_long_name", "text"),
      ("", "route_type", "smallint"), ("", "agency_id", "text"), ("", "agency_name", "text"), ("", "line_name", "text"), ("", "last_feed_version", "text")]
dt = [("PK", "trip_key", "serial"), ("UK*", "trip_id", "text"), ("FK", "feed_version → dim_feed_version", "text"), ("", "route_id", "text"),
      ("", "service_id", "text"), ("", "origin_stop_name", "text"), ("", "destination_stop_name", "text"), ("", "first_departure", "text"), ("", "n_stops", "smallint")]
ts = [("PK", "feed_version", "text"), ("PK", "trip_id", "text"), ("PK", "stop_sequence", "int"), ("", "stop_id", "text"),
      ("", "arrival_offset_s", "int"), ("", "departure_offset_s", "int")]
sd = [("PK", "feed_version", "text"), ("PK", "service_id", "text"), ("PK", "service_date", "date")]
RH = 0.235; F = 10.5
erd(s, 0.55, 1.65, 3.0, "dim_date", dd, hdr=DKGREEN, font=F, rh=RH, kw=0.42, tw=0.95)
erd(s, 0.55, 5.4, 3.0, "dim_hour", dh, hdr=DKGREEN, font=F, rh=RH, kw=0.42, tw=0.95)
erd(s, 3.7, 1.65, 3.0, "dim_stop", ds, hdr=DKGREEN, font=F, rh=RH, kw=0.42, tw=0.95)
erd(s, 3.7, 4.75, 3.0, "dim_feed_version", dfv, hdr=DKGREEN, font=F, rh=RH, kw=0.42, tw=0.95)
erd(s, 6.85, 1.65, 3.0, "dim_route", dr, hdr=DKGREEN, font=F, rh=RH, kw=0.42, tw=0.95)
erd(s, 6.85, 4.2, 3.0, "dim_trip", dt, hdr=DKGREEN, font=F, rh=RH, kw=0.42, tw=0.95)
erd(s, 10.0, 1.65, 2.8, "trip_schedule", ts, hdr=GREY, font=F, rh=RH, kw=0.42, tw=0.75)
erd(s, 10.0, 3.55, 2.8, "service_day", sd, hdr=GREY, font=F, rh=RH, kw=0.42, tw=0.75)
text(s, 10.0, 4.65, 2.8, 2.1, [
    [("UK", {"bold": True, "color": MUTED}), (" = unique business key", {})],
    [("UK* (dim_trip): ", {"bold": True}), ("composite UNIQUE (trip_id, feed_version)", {})],
    [("Grey = ETL helper tables ", {"bold": True}), ("(planned stops, running days) – keyed by feed_version, no FK to facts", {})],
    [("SCD: ", {"bold": True}), ("dim_route / dim_stop overwrite (type 1); dim_trip versioned per timetable", {})]], size=10.5, color=MUTED, spacing=5)
notes(s, "All dimension tables with every column from the DDL. Following the Haertzen recommendations, dimensions use generated surrogate keys "
         "– stop_key, route_key, trip_key – while the GTFS IDs are kept as unique business keys. dim_date uses the smart key yyyymmdd, filled "
         "for 2025 to 2030 with Baden-Württemberg holidays and a day type; dim_hour has 24 rows with time bands such as morning and evening peak. "
         "dim_trip is unique per trip and timetable version and references dim_feed_version. In grey are two helper tables used by the ETL: the "
         "planned stops of every trip and the expanded running days. Slowly changing behaviour: route and stop attributes are overwritten, "
         "type 1, while trips are versioned by timetable.")

# =====================================================================================  23 ETL DESIGN
s = base("Data mart layer: KPI views for the dashboard", "4 · Design – DWH design",
         "Views in schema mart (sql/40_marts.sql) · KPI logic is defined once, on top of the star schema")
rows = [["View", "Grain (one row per)", "Main columns", "Serves"],
        ["v_stop_event", "stop event, joined to all dimensions", "delay_s, delay_min, is_on_time, is_delayed_5min, is_skipped, is_completed", "Drill-down; base of the KPI views"],
        ["kpi_daily", "full_date", "stop_events, trips, avg_delay_min, on_time_pct, delayed_5min_pct, skipped_pct", "KPI cards, trend line"],
        ["route_reliability", "line_name, agency_name", "stop_events, trip_days, avg_delay_min, on_time_pct, delayed_5min_pct, skipped_pct", "Line ranking"],
        ["station_reliability", "station_name", "lat, lon, stop_events, lines, avg_delay_min, on_time_pct, skipped_pct", "Station map"],
        ["hourly_profile", "day_type × hour_key", "hour_label, time_band, stop_events, avg_delay_min, on_time_pct", "Peak vs off-peak heatmap"],
        ["trip_status_daily", "full_date × line_name", "trips_seen, trips_cancelled, cancelled_pct", "Cancellations (from fact_trip_day)"],
        ["collection_health", "hour_utc", "snapshots, coverage_pct, stop_rows_loaded", "Data quality (from ops.etl_log)"]]
table(s, 0.55, 1.75, 12.25, rows, [2.05, 2.75, 4.75, 2.7], font=11.5, row_h=0.52, bold_first_col=True)
rect(s, 0.55, 6.1, 12.25, 0.7, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12)
text(s, 0.8, 6.13, 11.8, 0.64, [[("Common filter of the reliability views: ", {"bold": True}),
                                 ("WHERE is_completed AND in_bw – only stops whose planned time + delay is in the past, inside Baden-Württemberg.", {})]],
     size=12.5, anchor=MSO_ANCHOR.MIDDLE)
notes(s, "The data mart layer consists of seven views. v_stop_event is the wide, denormalised view: every stop event joined to all dimensions, "
         "with the derived delay and the flags on-time, delayed, skipped and completed. The four reliability views aggregate it by day, by line, "
         "by station and by day type and hour. trip_status_daily comes from the second fact table and counts cancelled trips, and "
         "collection_health is computed from our run log. Because the KPI logic lives only here, the dashboard and any SQL analysis "
         "will always show the same numbers.")

s = base("SQL DDL: fact tables", "4 · Design – DWH design",
         "Excerpt from sql/20_dwh_tables.sql (comments shortened) · executed by pipeline/setup_db.py")
code(s, 0.55, 1.75, 6.75, 4.95, [
    "CREATE TABLE IF NOT EXISTS dwh.fact_stop_event (",
    "    trip_id               text NOT NULL,",
    "    start_date            date NOT NULL,   -- service day",
    "    stop_sequence         int  NOT NULL,",
    "    date_key              int      REFERENCES dwh.dim_date,",
    "    hour_key              smallint REFERENCES dwh.dim_hour,",
    "    stop_key              int      REFERENCES dwh.dim_stop,",
    "    route_key             int      REFERENCES dwh.dim_route,",
    "    trip_key              int      REFERENCES dwh.dim_trip,",
    "    planned_arrival_utc   timestamptz,",
    "    planned_departure_utc timestamptz,",
    "    arrival_delay_s       int,         -- negative = early",
    "    departure_delay_s     int,",
    "    stop_status           text,        -- SCHEDULED / SKIPPED / NO_DATA",
    "    trip_status           text,        -- SCHEDULED / CANCELED / ADDED",
    "    first_snapshot_utc    timestamptz,",
    "    last_snapshot_utc     timestamptz,",
    "    n_snapshots           int,",
    "    PRIMARY KEY (trip_id, start_date, stop_sequence)",
    ");"], size=10.5)
code(s, 7.5, 1.75, 5.3, 3.4, [
    "CREATE TABLE IF NOT EXISTS dwh.fact_trip_day (",
    "    trip_id            text NOT NULL,",
    "    start_date         date NOT NULL,",
    "    date_key           int REFERENCES dwh.dim_date,",
    "    route_key          int REFERENCES dwh.dim_route,",
    "    trip_key           int REFERENCES dwh.dim_trip,",
    "    trip_status        text,",
    "    n_stop_updates     int,",
    "    first_snapshot_utc timestamptz,",
    "    last_snapshot_utc  timestamptz,",
    "    n_snapshots        int,",
    "    PRIMARY KEY (trip_id, start_date)",
    ");"], size=10.5)
rect(s, 7.5, 5.3, 5.3, 1.4, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
text(s, 7.7, 5.38, 4.95, 1.3, [
    {"t": "DDL files: sql/00_schemas, 10_psa_tables, 20_dwh_tables", "bullet": True},
    {"t": "Safe to re-run: IF NOT EXISTS, ON CONFLICT DO NOTHING", "bullet": True},
    {"t": "Indexes on fact_stop_event: date_key, stop_key, route_key", "bullet": True}], size=12, spacing=4)
notes(s, "The roadmap asks for the SQL DDL of the warehouse schema as a deliverable, so here is an excerpt: the two fact tables as they are "
         "defined in sql/20_dwh_tables.sql. You can see the composite primary keys and the REFERENCES clauses that implement the foreign keys "
         "to the dimensions. All DDL scripts are safe to re-run, because they use IF NOT EXISTS, and they are executed by one setup job. "
         "The complete DDL for all layers is in the sql folder of our project.")

s = base("ETL design and data flow", "4 · Design – ETL design",
         "ELT inside PostgreSQL: Python extracts and stages, SQL transforms · dimensions are loaded before facts")
def flow(sl, y, title, freq, col, items):
    lab = rect(sl, 0.55, y, 1.9, 1.35, fill=col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.1)
    shape_text(lab, [[(title, {"bold": True, "size": 14})], [(freq, {"size": 11})]], color=WHITE)
    n = len(items); bw = (12.8 - 2.7 - (n - 1) * 0.3) / n
    for i, (h, d) in enumerate(items):
        x = 2.7 + i * (bw + 0.3)
        b = rect(sl, x, y, bw, 1.35, fill=TINT if i % 2 == 0 else LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08)
        text(sl, x + 0.1, y + 0.06, bw - 0.2, 0.32, h, size=12, bold=True, color=DKGREEN)
        text(sl, x + 0.1, y + 0.4, bw - 0.2, 0.95, d, size=10.5, color=INK, spacing=1)
        if i < n - 1: line(sl, x + bw + 0.03, y + 0.67, x + bw + 0.27, y + 0.67, color=GREY, w=1.5)
flow(s, 1.7, "Timetable", "per new version", GREEN, [
    ("Extract", "load_timetable.py downloads rv_free ZIP; skips known versions"),
    ("Stage (psa)", "gtfs_* as text, truncated per load; bw_stop via point-in-polygon"),
    ("Transform", "30_timetable_to_dwh.sql in one transaction"),
    ("Load dimensions", "dim_feed_version, dim_route, dim_stop (upsert), dim_trip"),
    ("Load helpers", "trip_schedule, service_day (calendar ± exceptions)")])
flow(s, 3.25, "Realtime", "every 5 min, 05–22 h", DKGREEN, [
    ("Extract", "collect_realtime.py downloads realtime-free.pb"),
    ("Flatten & filter", "protobuf → rows; only trips in dim_trip"),
    ("Stage (psa)", "rt_stage_stop / rt_stage_trip; raw copy to rt_stop_update"),
    ("Load facts", "60_realtime_upsert.sql: fact_stop_event, fact_trip_day"),
    ("Log", "ops.etl_log: status, snapshot time, row counts")])
flow(s, 4.8, "Maintenance", "hourly (designed)", GREY, [
    ("Quality checks", "50_quality_checks.sql: 8 rules → ops.quality_result"),
    ("Retention", "delete raw rt_stop_update rows older than 7 days"),
    ("Alerting", "error severity fails the job; e-mail via notify.py"),
    ("Serve", "40_marts.sql views read by Power BI / DBeaver")])
rect(s, 0.55, 6.35, 12.25, 0.5, fill=AMBERT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2)
text(s, 0.75, 6.38, 11.9, 0.45, [[("Status: ", {"bold": True, "color": AMBER}),
                                  ("timetable and realtime flows implemented and running; maintenance job and e-mail alerts implemented but not yet scheduled locally (Task 6).", {})]],
     size=12, anchor=MSO_ANCHOR.MIDDLE)
notes(s, "Our ETL design is really ELT: Python extracts and stages the data, SQL inside PostgreSQL does the transformation. There are three flows. "
         "The timetable flow runs whenever gtfs.de publishes a new version: download, stage as text, filter to Baden-Württemberg, then one "
         "transaction loads the dimensions and helper tables. As the course material stresses, dimensions are always loaded before facts, so the "
         "foreign keys can be resolved. The realtime flow runs every five minutes: download, flatten, keep our trips, stage, and upsert the two "
         "facts, logging every run. The maintenance flow runs the eight quality rules and the retention clean-up; it is implemented but not yet "
         "scheduled on our local machine – that is part of Task 6.")

# =====================================================================================  24 SUMMARY
divider("5", "Milestone", "TASK 5 · PHASE 1 RESULTS AND NEXT STEPS", ["Status and evidence per task", "Challenges and how we handle them", "Feedback questions", "Next steps for Phase 2"],
        "Section 5: the milestone summary. Where we stand against the roadmap, what was difficult, what we would like feedback on, and what comes next.")
s = base("Phase 1 summary: status and evidence", "5 · Milestone")
rows = [["Task", "Deliverable (roadmap)", "Evidence in our project", "Status"],
        ["1  Project definition", "Project charter, responsibility matrix", "Scope, objectives, approach, plan (this deck); names/roles to be added", ""],
        ["2  Business case", "Business case report, requirements spec.", "Business question, 6 user needs, 6 KPIs in sql/40_marts.sql", ""],
        ["3  Data acquisition & EDA", "Data source inventory, EDA report", "4 sources inventoried; 535 snapshots collected; EDA from warehouse", ""],
        ["4  DWH design", "ERD, SQL DDL", "Star schema DDL (sql/20_dwh_tables.sql) created and loaded", ""],
        ["5  Milestone", "Slides and demo, feedback log", "This presentation; feedback log to be recorded today", ""],
        ["6  ETL (ahead of plan)", "ETL scripts, DQ report", "Working prototype: 2 flows running, 9 tests; DQ report pending", ""]]
tbl = table(s, 0.55, 1.55, 8.5, rows, [2.1, 2.3, 3.0, 1.1], font=11.5, row_h=0.6, bold_first_col=True)
for i, (col, lab) in enumerate([PROG, DONE, DONE, DONE, PROG, PROG]):
    p = tbl.cell(i + 1, 3).text_frame.paragraphs[0]; r = p.add_run(); r.text = "● " + lab; _font(r, 11.5, True, col)
ev = [("10", "warehouse tables in dwh"), ("7", "KPI views in mart"), ("190,844", "stop events loaded"), ("9", "end-to-end tests")]
for i, (v, l) in enumerate(ev):
    y = 1.55 + i * 1.3
    rect(s, 9.35, y, 3.45, 1.15, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.1)
    text(s, 9.55, y + 0.08, 1.6, 0.95, v, size=30, bold=True, color=DKGREEN, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 11.15, y + 0.08, 1.6, 0.95, l, size=13, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)
notes(s, "Summary against the roadmap. Task 1 is in progress only because the team names and the responsibility matrix still have to be added. "
         "Tasks 2, 3 and 4 are done: the business case with KPIs, the source inventory with exploration from our own warehouse, and the star "
         "schema DDL, which is not only designed but created and loaded. Task 5 is today; we will record your feedback in a feedback log. "
         "We are also ahead of plan on Task 6: the timetable and realtime ETL flows already run, with nine end-to-end tests. "
         "Key evidence on the right: ten warehouse tables, seven KPI views, 190,844 loaded stop events, nine tests.")

# =====================================================================================  25 CHALLENGES
s = base("Challenges and how we handle them", "5 · Milestone")
ch_ = [("No history at the source", "The feed is overwritten every ~10 s.", "Collector runs every 5 min since 8 Nov; history lives in our DWH."),
       ("Forecasts, not measurements", "The feed gives expected delays.", "Last forecast before the stop is our best estimate; documented as limitation."),
       ("Feed and network outages", "16 failed runs: DNS error, connection refused, empty feed (11 Nov).", "Every run logged in ops.etl_log; coverage visible in mart.collection_health."),
       ("Midnight day roll-over", "38 events with delays near −24 h.", "Flagged by delay_out_of_range; correction planned in Task 6."),
       ("Defining Baden-Württemberg", "Rough lat/lon box caught neighbouring regions.", "Exact OSM outline; trips that leave BW excluded completely."),
       ("Passenger data does not join", "2024/25 period; DHID ≠ GTFS stop_id.", "Only profile-level link possible (station, weekday, hour) – decision pending.")]
for i, (h, p, a) in enumerate(ch_):
    c = i % 3; r = i // 3
    x = 0.55 + c * 4.15; y = 1.6 + r * 2.65
    rect(s, x, y, 3.95, 2.45, fill=LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
    ic = rect(s, x + 0.2, y + 0.2, 0.45, 0.45, fill=AMBER, shape=MSO_SHAPE.OVAL); shape_text(ic, str(i + 1), size=14, bold=True, color=WHITE)
    text(s, x + 0.8, y + 0.18, 3.0, 0.55, h, size=15, bold=True, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.2, y + 0.85, 3.6, 0.65, p, size=12.5, color=MUTED)
    text(s, x + 0.2, y + 1.5, 3.6, 0.9, [[("→ ", {"bold": True, "color": GREEN}), (a, {})]], size=12.5, color=INK)
notes(s, "Six challenges we met in Phase 1. The biggest is that the source keeps no history, so collection had to start early and must not "
         "stop. Delays are forecasts, which we state openly. The feed itself had outages – a DNS error, a refused connection and an empty feed "
         "on 11 November – which our run log and coverage view make visible. We found a day roll-over problem around midnight that produces "
         "delays of about minus 24 hours; the quality rule catches it and we will fix it in Task 6. An early bounding-box filter caught "
         "neighbouring regions, so we switched to the exact state outline. And the passenger data cannot be joined row by row, which is why "
         "its role is still open.")

# =====================================================================================  26 FEEDBACK + NEXT
s = base("Feedback questions and next steps", "5 · Milestone – Next steps")
text(s, 0.55, 1.5, 5.9, 0.4, "Questions for feedback", size=18, bold=True, color=AMBER)
qs = ["Passenger counts: integrate as a second fact at station × weekday × hour level, or keep out of scope?",
      "BI tool: is Power BI Desktop acceptable, or should we use an open-source tool (Metabase / Superset)?",
      "Is a 7-day collection window (8–15 Nov) enough history, or should we extend it?",
      "Is the last forecast an acceptable proxy for the actual delay?",
      "Which target value for on-time performance would you consider realistic?"]
for i, qq in enumerate(qs):
    y = 2.0 + i * 0.95
    c = rect(s, 0.55, y + 0.05, 0.45, 0.45, fill=AMBERT, line=AMBER, shape=MSO_SHAPE.OVAL); shape_text(c, "?", size=15, bold=True, color=AMBER)
    text(s, 1.15, y, 5.3, 0.9, qq, size=13.5, anchor=MSO_ANCHOR.MIDDLE)
text(s, 6.9, 1.5, 5.9, 0.4, "Next steps – Phase 2", size=18, bold=True, color=GREEN)
nx = [("Task 6", "ETL & data quality", "Schedule maintenance, fix midnight roll-over, weekly timetable reload, DQ report"),
      ("Task 7", "BI dashboard", "Pages: Overview, Lines, Stations, Time, Data quality"),
      ("Task 8", "Advanced analytics", "Delay ≥ 5 min classification or boardings forecast (decide after collection)"),
      ("Tasks 9–12", "Integrate & deliver", "Integration, testing & KPI reconciliation, documentation, final presentation")]
for i, (t, h, d) in enumerate(nx):
    y = 2.0 + i * 1.18
    p = pill(s, 6.9, y + 0.05, 1.25, t, GREEN, size=11, h=0.34)
    text(s, 8.3, y - 0.02, 4.5, 0.35, h, size=15, bold=True)
    text(s, 8.3, y + 0.33, 4.5, 0.75, d, size=12.5, color=MUTED)
notes(s, "We would value your feedback on five points. First, whether to integrate the passenger counts as a second fact at station, weekday and "
         "hour level. Second, whether Power BI is acceptable, since the roadmap mentions open-source BI tools. Third, whether seven days of "
         "collection is enough. Fourth, whether the last forecast is an acceptable proxy for the actual delay. And fifth, a realistic target "
         "for on-time performance. Our next steps: Task 6 completes the ETL with scheduled quality checks and the midnight fix; Task 7 builds the "
         "dashboard on the mart views; Task 8 adds a model; Tasks 9 to 12 integrate, test, document and deliver.")

# =====================================================================================  27 THANK YOU
s = prs.slides.add_slide(BLANK); slide_no[0] += 1
dark(s)
text(s, 0.75, 1.7, 9, 1.0, "Thank you – questions?", size=48, bold=True, color=WHITE, name="Title")
text(s, 0.75, 2.75, 9, 0.5, "Transit BI · Public Transport Performance Analytics for Baden-Württemberg", size=18, color=PALE)
text(s, 0.75, 3.85, 7.4, 0.4, "DATA SOURCES AND LICENCES", size=12, bold=True, color=LIME)
text(s, 0.75, 4.25, 7.4, 1.9, [{"t": t, "bullet": True} for t in [
    "GTFS timetable and GTFS-Realtime: gtfs.de, data by DELFI e.V. – CC BY-SA 4.0",
    "Baden-Württemberg outline: © OpenStreetMap contributors – ODbL",
    "Passenger counts: NVBW / MobiData BW – licence to be confirmed"]], size=14, color=WHITE, spacing=6)
text(s, 0.75, 6.6, 9.2, 0.5, "References: Haertzen (2012) The Analytical Puzzle · course material Prof. Dr. Monika Frey-Luxemburger (KPI Definition, Data Modelling)",
     size=10, color=PALE)
notes(s, "Thank you. We are happy to take questions, and we will record your feedback in our feedback log for Phase 2. "
         "The data sources and their licences are listed here, as the CC BY-SA licence requires attribution.")

prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")
