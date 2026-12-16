"""Print warehouse QR labels on Avery Zweckform L7131-10 A4 sheets."""

from collections.abc import Iterable
from io import BytesIO

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from services.label_service import _wrap_label_name

# Avery's L7131 template has 8 × 12 squares of 20 mm with 4 mm gutters.
COLUMNS = 8
ROWS = 12
SLOTS = COLUMNS * ROWS
LEFT = 11 * mm
TOP = 6.43 * mm
PITCH = 24 * mm
LABEL_SIZE = 20 * mm
QR_SIZE = 16.8 * mm
CAPTION_WIDTH = LABEL_SIZE - 1.5 * mm
# ReportLab's automatic encoder selects through version 39 (byte mode, level M).
MAX_QR_BYTES = 2213


def render_sheet(labels: Iterable[tuple[str, str]], start: int = 1) -> BytesIO:
    """Render (payload, caption) pairs in reading order from a one-based slot."""
    if type(start) is not int or not 1 <= start <= SLOTS:
        raise ValueError("Die Startposition muss zwischen 1 und 96 liegen.")
    output = BytesIO()
    pdf = Canvas(output, pagesize=A4)
    pdf.setTitle("Lageretiketten – Avery L7131-10")
    pdf.setViewerPreference("PrintScaling", "None")
    count = 0
    for count, (payload, caption) in enumerate(labels, start=1):
        if len(payload.encode("utf-8")) > MAX_QR_BYTES:
            raise ValueError(f"Die Lageradresse für Etikett {count} ist zu lang.")
        index = (start + count - 2) % SLOTS
        if count > 1 and index == 0:
            pdf.showPage()
        row, column = divmod(index, COLUMNS)
        left = LEFT + column * PITCH
        top = A4[1] - TOP - row * PITCH
        caption = " ".join(caption.split())
        lines, size = (
            [caption],
            min(6, CAPTION_WIDTH / max(1, stringWidth(caption, "Helvetica", 1))),
        )
        if stringWidth(caption, "Helvetica", 5) > CAPTION_WIDTH:
            lines, size = _wrap_label_name(
                caption, CAPTION_WIDTH, max_size=6, min_size=5
            )
        qr_size = QR_SIZE if len(lines) == 1 else QR_SIZE - 2.4 * mm
        qr = QrCodeWidget(
            payload, barWidth=qr_size, barHeight=qr_size, barBorder=4, barLevel="M"
        )
        drawing = Drawing(qr_size, qr_size)
        drawing.add(qr)
        renderPDF.draw(
            drawing, pdf, left + (LABEL_SIZE - qr_size) / 2, top - qr_size - 0.3 * mm
        )
        pdf.setFont("Helvetica", size)
        for line_index, line in enumerate(reversed(lines)):
            pdf.drawCentredString(
                left + LABEL_SIZE / 2,
                top - LABEL_SIZE + (0.8 + line_index * 2.4) * mm,
                line,
            )
    if count == 0:
        raise ValueError("Bitte mindestens ein Etikett auswählen.")
    pdf.save()
    output.seek(0)
    return output
