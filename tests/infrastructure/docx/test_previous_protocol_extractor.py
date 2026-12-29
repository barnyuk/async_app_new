from __future__ import annotations

from io import BytesIO
from pathlib import Path

from docx import Document
from docx.shared import Inches
from lxml import etree
from PIL import Image
import pytest

from infrastructure.docx.previous_protocol_extractor import (
    PreviousProtocolExtractor,
)


@pytest.fixture

def extractor() -> PreviousProtocolExtractor:
    return PreviousProtocolExtractor()


def create_png(path: Path, color: tuple[int, int, int]) -> Path:
    image = Image.new("RGB", (40, 20), color=color)
    image.save(path, format="PNG")
    return path


def read_png_color(content: bytes) -> tuple[int, int, int]:
    with Image.open(BytesIO(content)) as image:
        return image.convert("RGB").getpixel((0, 0))


def get_table_text(table_xml: bytes) -> str:
    table = etree.fromstring(table_xml)
    return "".join(
        node.text or ""
        for node in table.xpath(
            ".//w:t",
            namespaces={"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"},
        )
    )


def test_extracts_last_table_and_last_image(
    tmp_path: Path,
    extractor: PreviousProtocolExtractor,
) -> None:
    first_image = create_png(tmp_path / "first.png", (255, 0, 0))
    last_image = create_png(tmp_path / "last.png", (0, 0, 255))
    protocol_path = tmp_path / "05-1111_A1_0123.docx"

    document = Document()
    document.add_paragraph("Previous protocol")
    document.add_picture(str(first_image), width=Inches(1))

    first_table = document.add_table(rows=1, cols=1)
    first_table.cell(0, 0).text = "First table"

    last_table = document.add_table(rows=1, cols=2)
    last_table.cell(0, 0).text = "Last table"
    last_table.cell(0, 1).text = "Preserved cell"

    document.add_picture(str(last_image), width=Inches(2))
    document.save(protocol_path)

    assets = extractor.extract(protocol_path)

    assert assets.source_path == protocol_path
    assert assets.table_xml is not None
    assert "Last table" in get_table_text(assets.table_xml)
    assert "Preserved cell" in get_table_text(assets.table_xml)
    assert "First table" not in get_table_text(assets.table_xml)

    assert assets.image is not None
    assert assets.image.content_type == "image/png"
    assert read_png_color(assets.image.content) == (0, 0, 255)
    assert assets.image.width_emu == Inches(2)
    assert assets.image.height_emu == Inches(1)


def test_returns_none_for_missing_table_and_image(
    tmp_path: Path,
    extractor: PreviousProtocolExtractor,
) -> None:
    protocol_path = tmp_path / "05-1111_A1_0123.docx"
    Document().save(protocol_path)

    assets = extractor.extract(protocol_path)

    assert assets.source_path == protocol_path
    assert assets.table_xml is None
    assert assets.image is None


def test_extracts_table_when_document_has_no_image(
    tmp_path: Path,
    extractor: PreviousProtocolExtractor,
) -> None:
    protocol_path = tmp_path / "05-1111_A1_0123.docx"
    document = Document()
    table = document.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "Results table"
    document.save(protocol_path)

    assets = extractor.extract(protocol_path)

    assert assets.table_xml is not None
    assert "Results table" in get_table_text(assets.table_xml)
    assert assets.image is None


def test_extracts_image_when_document_has_no_table(
    tmp_path: Path,
    extractor: PreviousProtocolExtractor,
) -> None:
    image_path = create_png(tmp_path / "plan.png", (0, 255, 0))
    protocol_path = tmp_path / "05-1111_A1_0123.docx"

    document = Document()
    document.add_picture(str(image_path), width=Inches(1.5))
    document.save(protocol_path)

    assets = extractor.extract(protocol_path)

    assert assets.table_xml is None
    assert assets.image is not None
    assert read_png_color(assets.image.content) == (0, 255, 0)


def test_raises_file_not_found_for_missing_file(
    tmp_path: Path,
    extractor: PreviousProtocolExtractor,
) -> None:
    missing_path = tmp_path / "missing.docx"

    with pytest.raises(FileNotFoundError, match="does not exist"):
        extractor.extract(missing_path)


def test_raises_value_error_for_invalid_docx(
    tmp_path: Path,
    extractor: PreviousProtocolExtractor,
) -> None:
    invalid_path = tmp_path / "invalid.docx"
    invalid_path.write_text("not a Word document", encoding="utf-8")

    with pytest.raises(ValueError, match="Cannot open previous-protocol DOCX"):
        extractor.extract(invalid_path)
