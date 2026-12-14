from math import isclose

import pytest
from pypdf import PdfReader
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from services.warehouse_qr_pdf import render_sheet


def _captions(page):
    found = {}

    def text(content, _cm, tm, _font, size):
        if content.strip():
            width = stringWidth(content.strip(), "Helvetica", size)
            found[content.strip()] = ((tm[4] + width / 2) / mm, tm[5] / mm)

    page.extract_text(visitor_text=text)
    return found


def test_full_avery_sheet_physical_positions_and_page_break():
    labels = ((f"T{i}", f"Turm {i}") for i in range(1, 98))
    reader = PdfReader(render_sheet(labels))
    assert len(reader.pages) == 2
    assert reader.trailer["/Root"]["/ViewerPreferences"]["/PrintScaling"] == "/None"
    first, second = reader.pages
    assert float(first.mediabox.width) / mm == pytest.approx(210, abs=0.01)
    assert float(first.mediabox.height) / mm == pytest.approx(297, abs=0.01)
    captions = _captions(first)
    assert len(captions) == 96
    assert captions["Turm 1"] == pytest.approx((21, 271.37), abs=0.01)
    assert captions["Turm 8"] == pytest.approx((189, 271.37), abs=0.01)
    assert captions["Turm 9"] == pytest.approx((21, 247.37), abs=0.01)
    assert captions["Turm 96"] == pytest.approx((189, 7.37), abs=0.01)
    assert _captions(second)["Turm 97"] == pytest.approx(captions["Turm 1"])


def test_partial_sheet_and_long_caption():
    first, second = PdfReader(
        render_sheet([("A", "A" * 100), ("B", "Box 13")], start=96)
    ).pages
    captions = list(_captions(first))
    assert len(captions) == 2 and any(line.endswith("…") for line in captions)
    assert all(stringWidth(line, "Helvetica", 5) <= 18.5 * mm for line in captions)
    assert _captions(second)["Box 13"] == pytest.approx((21, 271.37), abs=0.01)


def test_qr_finder_has_four_module_quiet_zone():
    page = PdfReader(render_sheet([("T28", "Turm 28")])).pages[0]
    rects = []

    def inspect(operator, operands, _cm, _tm):
        if operator == b"re":
            rects.append(tuple(map(float, operands)))

    page.extract_text(visitor_operand_before=inspect)
    # The outer rectangle is an invisible extent; the rest are filled QR runs.
    (_, _, width, height), *runs = rects
    module = width / (21 + 2 * 4)
    assert height == pytest.approx(width)
    assert min(x for x, _, _, _ in runs) == pytest.approx(4 * module)
    assert min(y for _, y, _, _ in runs) == pytest.approx(4 * module)
    assert max(x + w for x, _, w, _ in runs) == pytest.approx(width - 4 * module)
    assert max(y + h for _, y, _, h in runs) == pytest.approx(height - 4 * module)
    left, top, finder_width, run_height = runs[0]
    assert isclose(left, 4 * module, abs_tol=0.001)
    assert top == pytest.approx(height - 5 * module)
    assert finder_width == pytest.approx(7 * module)
    assert run_height == pytest.approx(module)


@pytest.mark.parametrize("start", [0, 97, True])
def test_invalid_start_is_rejected(start):
    with pytest.raises(ValueError, match="Startposition"):
        render_sheet([("X", "Box")], start)


def test_empty_selection_is_rejected():
    with pytest.raises(ValueError, match="Etikett"):
        render_sheet([])


def test_shelf_number_is_printed_in_full_and_oversized_address_is_rejected():
    name = "Regal 28 / Fach 14"
    page = PdfReader(render_sheet([('["Fach",32,"28","14"]', name)])).pages[0]
    assert page.extract_text().strip() == name
    with pytest.raises(ValueError, match="Etikett 1 ist zu lang"):
        render_sheet([("ü" * 1150, name)])
