"""Ekspor laporan ke Excel (openpyxl) dan PDF (reportlab) dengan kop instansi."""
import io
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.platypus.flowables import HRFlowable

INSTANSI = "DINAS PEKERJAAN UMUM DAN PENATAAN RUANG KOTA PADANG"
PEMDA = "PEMERINTAH KOTA PADANG"
SUBJUDUL = "Sistem Prediksi Prioritas Penanganan Jalan (SIPRIJA)"
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September",
         "Oktober", "November", "Desember"]


def tanggal_indo(d=None) -> str:
    d = d or datetime.now()
    return f"{d.day} {BULAN[d.month - 1]} {d.year}"


def to_excel(title: str, filter_text: str, headers: list[str], rows: list[list], widths: list[int]) -> io.BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = "Laporan"
    ncol = len(headers)
    last = get_column_letter(ncol)
    thin = Side(style="thin", color="999999")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    kop = [(PEMDA, 12, True), (INSTANSI, 14, True), (SUBJUDUL, 10, False)]
    for i, (text, size, bold) in enumerate(kop, start=1):
        ws.merge_cells(f"A{i}:{last}{i}")
        c = ws[f"A{i}"]
        c.value, c.font, c.alignment = text, Font(size=size, bold=bold), Alignment(horizontal="center")
    for col in range(1, ncol + 1):
        ws.cell(row=3, column=col).border = Border(bottom=Side(style="medium"))
    ws.merge_cells(f"A5:{last}5")
    ws["A5"].value, ws["A5"].font = title.upper(), Font(size=12, bold=True)
    ws["A5"].alignment = Alignment(horizontal="center")
    ws.merge_cells(f"A6:{last}6")
    ws["A6"].value = f"{filter_text}   |   Dicetak: {tanggal_indo()} {datetime.now():%H:%M}"
    ws["A6"].alignment = Alignment(horizontal="center")
    ws["A6"].font = Font(size=9, italic=True)

    hr = 8
    for j, h in enumerate(headers, start=1):
        c = ws.cell(row=hr, column=j, value=h)
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="E7EBF0")
        c.border = border
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for i, row in enumerate(rows, start=hr + 1):
        for j, v in enumerate(row, start=1):
            c = ws.cell(row=i, column=j, value=v)
            c.border = border
            c.alignment = Alignment(vertical="top", wrap_text=True)
    for j, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = ws.cell(row=hr + 1, column=1)
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.print_title_rows = f"{hr}:{hr}"

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def to_pdf(title: str, filter_text: str, headers: list[str], rows: list[list], col_widths_cm: list[float],
           penandatangan: str = "Kepala Bidang Bina Marga") -> io.BytesIO:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                            topMargin=1.2 * cm, bottomMargin=1.5 * cm, title=title)
    ss = getSampleStyleSheet()
    c_small = ParagraphStyle("c_small", parent=ss["Normal"], alignment=TA_CENTER, fontSize=11, leading=14)
    c_big = ParagraphStyle("c_big", parent=c_small, fontSize=14, leading=18, fontName="Helvetica-Bold")
    c_sub = ParagraphStyle("c_sub", parent=c_small, fontSize=9, leading=11)
    judul = ParagraphStyle("judul", parent=c_small, fontName="Helvetica-Bold", fontSize=12, spaceBefore=6)
    cell = ParagraphStyle("cell", parent=ss["Normal"], fontSize=7.5, leading=9)
    head = ParagraphStyle("head", parent=cell, fontName="Helvetica-Bold", alignment=TA_CENTER)

    story = [
        Paragraph(f"<b>{PEMDA}</b>", c_small),
        Paragraph(INSTANSI, c_big),
        Paragraph(SUBJUDUL, c_sub),
        Spacer(1, 4),
        HRFlowable(width="100%", thickness=1.6, color=colors.black, spaceAfter=1),
        HRFlowable(width="100%", thickness=0.5, color=colors.black, spaceAfter=8),
        Paragraph(title.upper(), judul),
        Paragraph(f"{_esc(filter_text)} &nbsp;|&nbsp; Dicetak: {tanggal_indo()} {datetime.now():%H:%M}", c_sub),
        Spacer(1, 8),
    ]
    data = [[Paragraph(_esc(h), head) for h in headers]]
    data += [[Paragraph(_esc("" if v is None else str(v)), cell) for v in r] for r in rows]
    if not rows:
        data.append([Paragraph("Tidak ada data", cell)] + [""] * (len(headers) - 1))
    tbl = Table(data, colWidths=[w * cm for w in col_widths_cm], repeatRows=1)
    style = [
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#888888")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E7EBF0")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]
    if not rows:
        style.append(("SPAN", (0, 1), (-1, 1)))
    tbl.setStyle(TableStyle(style))
    story += [tbl, Spacer(1, 20)]

    ttd = Table([
        ["", f"Padang, {tanggal_indo()}"],
        ["", penandatangan + ","],
        ["", ""], ["", ""], ["", ""],
        ["", "(...........................................)"],
        ["", "NIP. ......................................."],
    ], colWidths=[17 * cm, 8 * cm])
    ttd.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 9), ("ALIGN", (1, 0), (1, -1), "CENTER")]))
    story.append(ttd)

    def footer(canvas, doc_):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.drawString(1.5 * cm, 0.9 * cm, f"SIPRIJA - {INSTANSI.title()}")
        canvas.drawRightString(landscape(A4)[0] - 1.5 * cm, 0.9 * cm, f"Halaman {doc_.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    buf.seek(0)
    return buf


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
