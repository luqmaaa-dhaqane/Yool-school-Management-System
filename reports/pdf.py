"""Draws report cards as PDF with ReportLab (pure Python: installs everywhere, including Windows).

Print-friendly by design: black text on plain white paper, thin black rules, no fills, no colour.
It looks the same on a laser printer, an inkjet, a photocopier or a fax, and uses almost no ink.
"""
import io
from datetime import date
from xml.sax.saxutils import escape

from django.conf import settings
from django.contrib.staticfiles import finders
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BLACK = colors.black
GREY = colors.HexColor("#555555")   # only used for small secondary text; still prints dark and readable
HAIRLINE = colors.HexColor("#777777")
WIDTH = A4[0] - 30 * mm
LOGO_BOX = 24 * mm                  # the logo area; an equal blank area on the right keeps the title truly centred

_base = getSampleStyleSheet()


def _style(name, **kw):
    kw.setdefault("parent", _base["Normal"])
    kw.setdefault("textColor", BLACK)
    return ParagraphStyle(name, **kw)


STYLE = {
    "school": _style("school", fontName="Helvetica-Bold", fontSize=18, leading=22, alignment=TA_CENTER),
    "address": _style("address", fontSize=9, leading=11, alignment=TA_CENTER),
    "title": _style("title", fontName="Helvetica-Bold", fontSize=13, leading=16, alignment=TA_CENTER),
    "sub": _style("sub", fontSize=9.5, leading=12, alignment=TA_CENTER),
    "cell": _style("cell", fontSize=8.5, leading=10.5),
    "cellc": _style("cellc", fontSize=8.5, leading=10.5, alignment=TA_CENTER),
    "cellb": _style("cellb", fontName="Helvetica-Bold", fontSize=8.5, leading=10.5),
    "cellbc": _style("cellbc", fontName="Helvetica-Bold", fontSize=8.5, leading=10.5, alignment=TA_CENTER),
    "head": _style("head", fontName="Helvetica-Bold", fontSize=8, leading=10, alignment=TA_CENTER),
    "headl": _style("headl", fontName="Helvetica-Bold", fontSize=8, leading=10),
    "label": _style("label", fontSize=7.5, leading=9, textColor=GREY),
    "value": _style("value", fontName="Helvetica-Bold", fontSize=10, leading=12),
    "h2": _style("h2", fontName="Helvetica-Bold", fontSize=10.5, leading=13, spaceBefore=8, spaceAfter=3),
    "comment": _style("comment", fontSize=9, leading=11.5),
    "small": _style("small", fontSize=7.5, leading=9.5),
    "warn": _style("warn", fontName="Helvetica-Bold", fontSize=9, leading=11, alignment=TA_CENTER),
}


def _p(text, style="cell"):
    return Paragraph(escape("" if text is None else str(text)), STYLE[style])


def _num(value):
    return "-" if value is None else f"{value:.1f}"


def _logo():
    """The school logo converted to greyscale, so it prints cleanly on any printer."""
    path = finders.find(settings.SITE_LOGO_STATIC)
    if not path:
        return None
    try:
        from PIL import Image as PILImage

        with PILImage.open(path) as source:
            grey = source.convert("L")
        data = io.BytesIO()
        grey.save(data, format="PNG")
        data.seek(0)
        image = Image(data)
        scale = min(LOGO_BOX / image.imageHeight, LOGO_BOX / image.imageWidth)
        image.drawWidth, image.drawHeight = image.imageWidth * scale, image.imageHeight * scale
        return image
    except Exception:  # an unreadable logo must never stop report cards
        return None


def _card_story(card):
    story = []
    # --- header: logo on the left, school and title centred ---------------------
    address = " ".join((card.school.address or "").split())
    title = [_p(card.school.name, "school")]
    if address:
        title.append(_p(address, "address"))
    title += [Spacer(1, 3 * mm),
              _p(f"Student Report Card \u2013 {card.term.name}, {card.term.academic_year.name}", "title")]
    logo = _logo()
    if logo:
        header = Table([[logo, title, ""]], colWidths=[LOGO_BOX + 2 * mm, WIDTH - 2 * (LOGO_BOX + 2 * mm), LOGO_BOX + 2 * mm])
    else:
        header = Table([[title]], colWidths=[WIDTH])
    header.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, 0), 1, BLACK),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 6), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    story += [header, Spacer(1, 4)]
    if card.provisional:
        banner = Table([[_p("PROVISIONAL: this term is not locked yet, so grades may still change.", "warn")]], colWidths=[WIDTH])
        banner.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1, BLACK), ("TOPPADDING", (0, 0), (-1, -1), 3),
                                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        story += [banner, Spacer(1, 3)]

    # --- student: plain labels over values, framed by a thin rule -----------------
    s = card.student
    dob = f"{s.date_of_birth:%d %b %Y} (age {s.age(card.term.ends_on)})"
    info = [
        [_p("Student", "label"), _p("Student ID", "label"), _p("Class", "label")],
        [_p(s.full_name, "value"), _p(s.student_no, "value"), _p(card.section.display_name, "value")],
        [_p("Date of birth", "label"), _p("Gender", "label"), _p("Class teacher", "label")],
        [_p(dob, "value"), _p(s.get_gender_display(), "value"), _p(card.homeroom_teacher or "-", "value")],
    ]
    info_table = Table(info, colWidths=[WIDTH * 0.42, WIDTH * 0.24, WIDTH * 0.34])
    info_table.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, BLACK), ("LEFTPADDING", (0, 0), (-1, -1), 6),
                                    ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    story += [info_table, Spacer(1, 6)]

    # --- results: bold header between two rules, hairlines between rows -----------
    story.append(_p("Academic results", "h2"))
    if not card.has_grades:
        story.append(_p("No grades have been recorded for this term yet."))
    else:
        n_types = len(card.type_names)
        fixed = [32 * mm, 27 * mm] + [16 * mm] * n_types + [15 * mm, 13 * mm, 17 * mm]
        widths = fixed + [max(WIDTH - sum(fixed), 18 * mm)]
        head = [_p("Subject", "headl"), _p("Teacher", "headl")] + [_p(t, "head") for t in card.type_names] + [
            _p("Term %", "head"), _p("Grade", "head"), _p("Rank", "head"), _p("Remark", "headl")]
        rows = [head]
        for line in card.lines:
            rows.append([_p(line.subject), _p(line.teacher)] + [_p(_num(line.by_type.get(t)), "cellc") for t in card.type_names] + [
                _p(_num(line.percent), "cellbc"), _p(line.label or "-", "cellbc"),
                _p(f"{line.rank} / {line.ranked_students}" if line.rank else "-", "cellc"), _p(line.remark)])
        table = Table(rows, colWidths=widths, repeatRows=1)
        table.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), 1, BLACK), ("LINEBELOW", (0, 0), (-1, 0), 1, BLACK),
                                   ("LINEBELOW", (0, 1), (-1, -2), 0.3, HAIRLINE), ("LINEBELOW", (0, -1), (-1, -1), 1, BLACK),
                                   ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 3),
                                   ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        story.append(table)
        summary = Table([[_p("Overall average", "label"), _p("Overall grade", "label"), _p("Class rank", "label"), _p("Remark", "label")],
                         [_p(_num(card.overall) + ("%" if card.overall is not None else ""), "value"), _p(card.overall_label or "-", "value"),
                          _p(f"{card.rank} of {card.class_size}" if card.rank else "-", "value"), _p(card.overall_remark or "-", "value")]],
                        colWidths=[WIDTH * 0.25] * 4)
        summary.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1, BLACK), ("LEFTPADDING", (0, 0), (-1, -1), 6),
                                     ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        story += [Spacer(1, 6), summary]

    # --- attendance --------------------------------------------------------
    a = card.attendance
    att = Table([[_p(h, "head") for h in ("Days school was open", "Days recorded", "Present", "Late", "Excused", "Absent", "Attendance")],
                 [_p(card.days_open, "cellc"), _p(a.days, "cellc"), _p(a.present, "cellc"), _p(a.late, "cellc"), _p(a.excused, "cellc"),
                  _p(a.absent, "cellc"), _p("-" if a.rate is None else f"{a.rate:.1f}%", "cellc")]], colWidths=[WIDTH / 7] * 7)
    att.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), 1, BLACK), ("LINEBELOW", (0, 0), (-1, 0), 1, BLACK),
                             ("LINEBELOW", (0, 1), (-1, 1), 1, BLACK), ("TOPPADDING", (0, 0), (-1, -1), 3),
                             ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story += [_p("Attendance", "h2"), att]

    # --- comments and signatures -------------------------------------------
    def comment_box(title, text):
        box = Table([[_p(title, "label")], [Paragraph(escape(text).replace("\n", "<br/>") if text else "&nbsp;", STYLE["comment"])]],
                    colWidths=[WIDTH], rowHeights=[None, None])
        box.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, BLACK), ("LINEBELOW", (0, 0), (-1, 0), 0.3, HAIRLINE),
                                 ("LEFTPADDING", (0, 0), (-1, -1), 6),
                                 ("TOPPADDING", (0, 1), (0, 1), 6), ("BOTTOMPADDING", (0, 1), (0, 1), 16)]))
        return box
    gap = 6 * mm
    cell = (WIDTH - 3 * gap) / 4
    sign = Table([[_p("Class teacher", "label"), "", _p("Principal", "label"), "", _p("Parent / guardian", "label"), "",
                   _p(f"Date issued: {date.today():%d %b %Y}", "label")]],
                 colWidths=[cell, gap, cell, gap, cell, gap, cell])
    sign.setStyle(TableStyle([("LINEABOVE", (0, 0), (0, 0), 0.6, BLACK), ("LINEABOVE", (2, 0), (2, 0), 0.6, BLACK),
                              ("LINEABOVE", (4, 0), (4, 0), 0.6, BLACK), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                              ("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 2)]))
    story.append(KeepTogether([_p("Comments", "h2"), comment_box("Class teacher's comment", card.teacher_comment), Spacer(1, 4),
                               comment_box("Principal's comment", card.principal_comment), Spacer(1, 16 * mm), sign]))

    if card.grade_key:
        story += [Spacer(1, 6), _p("Grading key:  " + "   |   ".join(f"{label} {rng} {remark}".strip() for label, rng, remark in card.grade_key), "small")]
    return story


def render_report_cards(cards, compress=True):
    """One PDF with every card on its own page(s). Returns the PDF bytes."""
    buffer = io.BytesIO()
    footer_name = settings.SITE_NAME

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(GREY)
        canvas.drawString(15 * mm, 9 * mm, f"{footer_name}  |  {settings.SITE_SUBTITLE}")
        canvas.drawRightString(A4[0] - 15 * mm, 9 * mm, f"Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=12 * mm, bottomMargin=16 * mm,
                            title="Report cards", author=footer_name, pageCompression=1 if compress else 0)
    story = []
    for i, card in enumerate(cards):
        if i:
            story.append(PageBreak())
        story += _card_story(card)
    if not story:
        story = [Paragraph("No students to show.", STYLE["cell"])]
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
