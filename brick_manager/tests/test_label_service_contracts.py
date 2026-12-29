"""File and image contracts for generated storage labels."""

from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from PIL import Image, ImageFont
from reportlab.pdfbase.pdfmetrics import getAscentDescent, stringWidth
from services import label_service


def test_label_output_path_stays_in_upload_directory(tmp_path):
    with patch.object(label_service.Config, "UPLOAD_FOLDER", str(tmp_path)):
        output = Path(
            label_service._label_output_path(
                {"location": "../../outside", "level": "L1", "box": "A/B"},
                "png",
            )
        )

    assert output.parent == tmp_path.resolve()
    assert output.name == "outside_L1_A_B_label.png"


def test_download_image_returns_opened_image_and_handles_http_failure():
    opened = Image.new("RGB", (3, 4))
    successful_response = Mock(raw=object())
    with (
        patch(
            "services.label_service.requests.get", return_value=successful_response
        ) as get,
        patch("services.label_service.Image.open", return_value=opened) as open_image,
    ):
        assert (
            label_service.download_image("https://example.invalid/part.png") is opened
        )
    get.assert_called_once_with(
        "https://example.invalid/part.png", stream=True, timeout=10
    )
    successful_response.raise_for_status.assert_called_once()
    open_image.assert_called_once_with(successful_response.raw)

    with patch("services.label_service.requests.get", side_effect=OSError("offline")):
        assert label_service.download_image("https://example.invalid/part.png") is None
    assert label_service.download_image("") is None


def test_load_fonts_falls_back_to_pillow_default_fonts():
    with (
        patch("services.label_service.ImageFont.truetype", side_effect=OSError),
        patch(
            "services.label_service.ImageFont.load_default", return_value="default"
        ) as load_default,
    ):
        assert label_service.load_fonts() == (
            "default",
            "default",
            "default",
            "default",
        )
    assert load_default.call_count == 4


def test_create_empty_box_label_writes_jpg_inside_configured_directory(tmp_path):
    info = {"location": "hall", "level": "1", "box": "empty", "items": []}
    with patch.object(label_service.Config, "UPLOAD_FOLDER", str(tmp_path)):
        output = Path(label_service.create_box_label_image(info))

    assert output == tmp_path / "hall_1_empty_label.jpg"
    assert output.exists()
    assert Image.open(output).format == "JPEG"


def test_create_box_label_composes_item_images_and_writes_png(tmp_path):
    source_image = Image.new("RGB", (20, 20), color="red")
    info = {
        "location": "hall",
        "level": "1",
        "box": "filled",
        "items": [
            {"part_num": "3001", "category": "Bricks", "img_url": "cached-image"},
            {"part_num": "3002", "category": "Bricks", "img_url": None},
        ],
    }
    with (
        patch.object(label_service.Config, "UPLOAD_FOLDER", str(tmp_path)),
        patch("services.label_service.cache_image", side_effect=lambda value: value),
        patch(
            "services.label_service.download_image", side_effect=[source_image, None]
        ),
        patch(
            "services.label_service.load_fonts",
            return_value=(
                ImageFont.load_default(),
                ImageFont.load_default(),
                ImageFont.load_default(),
                ImageFont.load_default(),
            ),
        ),
    ):
        output = Path(label_service.create_box_label_image(info))

    assert output == tmp_path / "hall_1_filled_label.png"
    assert output.exists()
    assert Image.open(output).format == "PNG"


def test_create_box_label_jpg_converts_and_removes_temporary_png(tmp_path):
    png_path = tmp_path / "temporary.png"
    Image.new("RGB", (10, 10), color="blue").save(png_path)
    with patch(
        "services.label_service.create_box_label_image", return_value=str(png_path)
    ):
        output = Path(label_service.create_box_label_jpg({"box": "converted"}))

    assert output.exists()
    assert output.suffix == ".jpg"
    assert not png_path.exists()
    assert Image.open(output).format == "JPEG"


def test_create_box_label_jpg_requires_generator_output(tmp_path):
    missing_path = tmp_path / "missing.png"
    with (
        patch(
            "services.label_service.create_box_label_image",
            return_value=str(missing_path),
        ),
        pytest.raises(FileNotFoundError, match="Label image not created"),
    ):
        label_service.create_box_label_jpg({"box": "missing"})


def test_create_label_pdf_delegates_and_removes_temporary_image(tmp_path):
    image_path = tmp_path / "label.png"
    image_path.write_bytes(b"placeholder")
    output_path = tmp_path / "label.pdf"
    with (
        patch(
            "services.label_service.create_label_image", return_value=str(image_path)
        ),
        patch("services.label_service.save_image_as_pdf") as save_pdf,
    ):
        assert label_service.create_label_pdf(
            {"item_id": "p1"}, str(output_path)
        ) == str(output_path)

    save_pdf.assert_called_once_with(str(image_path), str(output_path))
    assert not image_path.exists()


def test_storage_label_delegates_to_box_label():
    info = {"box": "delegated"}
    with patch(
        "services.label_service.create_box_label_image", return_value="label.png"
    ) as create:
        assert label_service.create_storage_label(info) == "label.png"
    create.assert_called_once_with(info)


def test_label_category_summarizes_mixed_boxes():
    assert label_service._label_category([]) == "Empty box"
    assert (
        label_service._label_category([{"category": "Bricks"}, {"category": "Bricks"}])
        == "Bricks"
    )
    assert (
        label_service._label_category([{"category": "Bricks"}, {"category": "Plates"}])
        == "Bricks / Plates"
    )
    assert (
        label_service._label_category(
            [{"category": "Bricks"}, {"category": "Plates"}, {"category": "Tiles"}]
        )
        == "Mixed (3 categories)"
    )


@pytest.mark.parametrize("item_count", [1, 6, 7])
@pytest.mark.parametrize("image_size", [(100, 200), (400, 50)])
@pytest.mark.parametrize("compact", [False, True])
def test_avery_label_layout_keeps_content_clear_of_cut_edges(
    item_count, image_size, compact
):
    class PdfRecorder:
        def __init__(self):
            self.font_size = None
            self.text = []
            self.color = (0, 0, 0)
            self.text_colors = {}
            self.images = []
            self.bounds = []

        def setFont(self, _font, font_size):
            self.font_size = font_size

        def drawCentredString(self, x, y, text):
            self.text_colors[text] = self.color
            self.text.append((text, x, y, self.font_size))
            width = stringWidth(text, "Helvetica", self.font_size)
            ascent, descent = getAscentDescent("Helvetica", self.font_size)
            self.bounds.append((x - width / 2, y + descent, x + width / 2, y + ascent))

        def drawImage(self, _image, x, y, width, height, **_kwargs):
            bounds = (x, y, x + width, y + height)
            self.images.append(bounds)
            self.bounds.append(bounds)

        def drawRightString(self, x, y, text):
            width = stringWidth(text, "Helvetica", self.font_size)
            self.drawCentredString(x - width / 2, y, text)

        def setFillColorRGB(self, *channels):
            self.color = tuple(round(channel * 255) for channel in channels)

        def circle(self, x, y, radius, **_kwargs):
            outer_radius = radius + 0.5
            self.bounds.append(
                (x - outer_radius, y - outer_radius, x + outer_radius, y + outer_radius)
            )

    pdf = PdfRecorder()
    name = "Large articulated construction vehicle upper chassis assembly"
    item_image = Image.new("RGB", image_size)
    with patch("services.label_service.download_image", return_value=item_image):
        draw = (
            label_service._draw_avery_3657_label
            if compact
            else label_service._draw_avery_3474_label
        )
        draw(
            pdf,
            {
                "box": "47",
                "level": "12",
                "location": "1",
                "items": [
                    {
                        "name": name,
                        "part_num": str(3001 + i),
                        "category": "Bricks",
                        "img_url": "part-image",
                    }
                    for i in range(item_count)
                ],
            },
            0,
            0,
        )

    category = "Bricks (+1)" if item_count > 6 else "Bricks"
    texts = [entry[0] for entry in pdf.text]
    assert pdf.text_colors["1/12/47"] == label_service.ADDRESS_COLOR
    assert pdf.text_colors[category] == label_service.CATEGORY_COLOR
    assert pdf.text_colors["3001"] == (0, 0, 0)
    assert all(str(3001 + i) in texts for i in range(min(item_count, 6)))
    if item_count == 1:
        assert 4 <= len(texts) <= 6
        assert texts[-3:] == ["3001", "1/12/47", category]
        assert all(a[2] > b[2] for a, b in zip(pdf.text, pdf.text[1:], strict=False))
        left, bottom, right, top = pdf.images[0]
        assert max(right - left, top - bottom) >= 20 * label_service.mm
    assert len(pdf.images) == min(item_count, 6)
    assert next(t[3] for t in pdf.text if t[0] == "1/12/47") <= 9
    assert pdf.text[0][2] > next(t[2] for t in pdf.text if t[0] == "3001")
    assert pdf.text[-1][0] == category
    x_min, y_min, x_max, y_max = (2.5, 2.5, 46, 22.9) if compact else (5, 8, 65, 29)
    for left, bottom, right, top in pdf.bounds:
        assert left >= x_min * label_service.mm - 0.01
        assert bottom >= y_min * label_service.mm - 0.01
        assert right <= x_max * label_service.mm + 0.01
        assert top <= y_max * label_service.mm + 0.01
    for text, x, y, size in pdf.text:
        width = stringWidth(text, "Helvetica", size)
        ascent, descent = getAscentDescent("Helvetica", size)
        for left, bottom, right, top in pdf.images:
            assert (
                x + width / 2 <= left
                or x - width / 2 >= right
                or y + ascent <= bottom
                or y + descent >= top
            ), f"Text overlaps an image: {text}"


def test_avery_3474_pdf_has_exact_a4_output_and_valid_start_position():
    output = label_service.create_avery_3474_pdf(
        [{"location": "A", "level": "1", "box": "7", "items": []}],
        start_position=24,
    )

    assert output.read(4) == b"%PDF"
    with pytest.raises(ValueError, match="between 1 and 24"):
        label_service.create_avery_3474_pdf(
            [{"location": "A", "level": "1", "box": "7", "items": []}],
            start_position=25,
        )


def test_avery_3657_pdf_uses_40_positions_and_rejects_position_41():
    output = label_service.create_label_sheet_pdf(
        [{"location": "A", "level": "1", "box": "7", "items": []}],
        label_format="avery_3657",
        start_position=40,
    )

    assert output.read(4) == b"%PDF"
    assert label_service.LABEL_FORMATS["avery_3657"]["columns"] == 4
    assert label_service.LABEL_FORMATS["avery_3657"]["rows"] == 10
    with pytest.raises(ValueError, match="between 1 and 40"):
        label_service.create_label_sheet_pdf(
            [{"location": "A", "level": "1", "box": "7", "items": []}],
            label_format="avery_3657",
            start_position=41,
        )


def test_avery_3657_cut_lines_are_generated():
    output = label_service.create_label_cut_lines_pdf("avery_3657")

    assert output.read(4) == b"%PDF"
    with pytest.raises(ValueError, match="offsets"):
        label_service.create_avery_3474_pdf(
            [{"location": "A", "level": "1", "box": "7", "items": []}],
            horizontal_offset_mm=10.1,
        )


def test_compact_shared_label_lists_distinct_numbers_once():
    pdf = Mock()
    items = [{"part_num": n} for n in ("10884", "30239", "10884")]
    label_service._draw_avery_3657_label(
        pdf, {"level": "2", "box": "8", "items": items}, 0, 0
    )
    assert [call.args[2] for call in pdf.drawCentredString.call_args_list] == [
        "10884",
        "30239",
        "2/8",
        label_service._label_category(items),
    ]
    pdf.circle.assert_not_called()


def test_avery_3657_pdf_draws_the_first_part_image():
    part_image = Image.new("RGB", (20, 20), color="red")
    with patch(
        "services.label_service.download_image", return_value=part_image
    ) as image:
        output = label_service.create_label_sheet_pdf(
            [
                {
                    "location": "A",
                    "level": "1",
                    "box": "7",
                    "items": [
                        {
                            "name": "Brick 2 x 4",
                            "part_num": "3001",
                            "category": "Bricks",
                            "img_url": "https://example.test/3001.png",
                        }
                    ],
                }
            ],
            label_format="avery_3657",
        )

    assert output.read(4) == b"%PDF"
    image.assert_called_once_with("https://example.test/3001.png")


def test_avery_label_images_keep_300_dpi_print_resolution():
    source = Image.new("RGB", (1600, 1200), color="red")

    image, draw_width, draw_height = label_service._prepare_pdf_image(
        source, max_width=100, max_height=50
    )

    assert (draw_width, draw_height) == pytest.approx((66.67, 50), abs=0.01)
    assert image.size == (277, 208)
    assert image.width > round(draw_width)
    assert image.height > round(draw_height)


def test_cut_line_sample_matches_label_grid_without_content():
    with patch("services.label_service.canvas.Canvas") as canvas_factory:
        label_service.create_avery_3474_cut_lines_pdf(2, -1)
    pdf = canvas_factory.return_value
    lines = pdf.line.call_args_list
    assert len(lines) == 13
    left = 2 * label_service.mm
    top = label_service.A4[1] + 0.5 * label_service.mm
    right = left + 3 * label_service.AVERY_3474_LABEL_WIDTH
    bottom = top - 8 * label_service.AVERY_3474_LABEL_HEIGHT
    for row, call in enumerate(lines[:9]):
        y = top - row * label_service.AVERY_3474_LABEL_HEIGHT
        assert call.args == pytest.approx((left, y, right, y))
    for column, call in enumerate(lines[9:]):
        x = left + column * label_service.AVERY_3474_LABEL_WIDTH
        assert call.args == pytest.approx((x, bottom, x, top))
    pdf.drawString.assert_not_called()
    pdf.drawCentredString.assert_not_called()
    pdf.drawImage.assert_not_called()
