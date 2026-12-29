from __future__ import annotations

from io import BytesIO
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt
from PIL import Image
import pytest

from infrastructure.docx.document_inserter import DocumentInserter
from infrastructure.docx.previous_protocol_extractor import (
    ExtractedImage,
    PreviousProtocolAssets,
)


@pytest.fixture
def inserter() -> DocumentInserter:
    return DocumentInserter()


def make_image(color: tuple[int, int, int] = (20, 120, 220)) -> ExtractedImage:
    stream = BytesIO()
    Image.new("RGB", (40, 20), color=color).save(stream, format="PNG")
    return ExtractedImage(
        content=stream.getvalue(),
        content_type="image/png",
        width_emu=Inches(2),
        height_emu=Inches(1),
    )


def make_table_xml(text: str = "Extracted table") -> bytes:
    source = Document()
    table = source.add_table(rows=1, cols=1)
    table.cell(0, 0).text = text
    return table._tbl.xml.encode("utf-8")


def get_table_text(table) -> str:
    return " ".join(cell.text for row in table.rows for cell in row.cells)


def body_child_names(document) -> list[str]:
    return [child.tag.rsplit("}", 1)[-1] for child in document._body._body]


def test_append_previous_assets_adds_table_then_image(
    tmp_path: Path,
    inserter: DocumentInserter,
) -> None:
    target_path = tmp_path / "target.docx"
    document = Document()
    document.add_paragraph("Existing content")
    document.save(target_path)
    document = Document(target_path)

    assets = PreviousProtocolAssets(
        source_path=tmp_path / "previous.docx",
        table_xml=make_table_xml("Copied results"),
        image=make_image(),
    )

    inserter.append_previous_assets(document, assets)

    assert len(document.tables) == 1
    assert get_table_text(document.tables[0]) == "Copied results"
    assert len(document.inline_shapes) == 1
    assert body_child_names(document)[-4:-1] == ["p", "tbl", "p"]

    saved_path = tmp_path / "with_assets.docx"
    document.save(saved_path)
    reopened = Document(saved_path)
    assert len(reopened.tables) == 1
    assert len(reopened.inline_shapes) == 1


def test_append_previous_assets_ignores_missing_assets(
    tmp_path: Path,
    inserter: DocumentInserter,
) -> None:
    document = Document()
    document.add_paragraph("Existing content")
    before_children = body_child_names(document)

    assets = PreviousProtocolAssets(
        source_path=tmp_path / "missing_previous.docx",
        table_xml=None,
        image=None,
    )
    inserter.append_previous_assets(document, assets)

    assert len(document.tables) == 0
    assert len(document.inline_shapes) == 0
    assert body_child_names(document) == before_children


def test_replace_table_marker_with_table(
    inserter: DocumentInserter,
    tmp_path: Path,
) -> None:
    document = Document()
    document.add_paragraph("Before table")
    document.add_paragraph("{{final_table}}")
    document.add_paragraph("After table")

    inserter.replace_table_marker(
        document,
        marker="{{final_table}}",
        table_xml=make_table_xml("Previous final results"),
    )

    assert [paragraph.text for paragraph in document.paragraphs] == [
        "Before table",
        "",
        "After table",
    ]
    assert len(document.tables) == 1
    assert get_table_text(document.tables[0]) == "Previous final results"

    table_element = document.tables[0]._tbl
    spacer_element = table_element.getnext()
    assert spacer_element.tag.endswith("}p")
    spacer = document.paragraphs[1]
    assert spacer.text == ""
    assert spacer.runs[0].font.size == Pt(8)
    assert spacer.paragraph_format.line_spacing == Pt(8)
    assert spacer.paragraph_format.space_before == Pt(0)
    assert spacer.paragraph_format.space_after == Pt(0)
    assert body_child_names(document)[-5:-1] == ["p", "tbl", "p", "p"]

    saved_path = tmp_path / "table_with_8pt_spacer.docx"
    document.save(saved_path)
    reopened = Document(saved_path)
    reopened_spacer = reopened.paragraphs[1]
    assert reopened_spacer.text == ""
    assert reopened_spacer.runs[0].font.size == Pt(8)
    assert reopened_spacer.paragraph_format.line_spacing == Pt(8)


def test_replace_table_marker_requires_marker_to_be_in_its_own_paragraph(
    inserter: DocumentInserter,
) -> None:
    document = Document()
    document.add_paragraph("Results: {{final_table}}")

    with pytest.raises(ValueError, match="only text in its paragraph"):
        inserter.replace_table_marker(
            document,
            marker="{{final_table}}",
            table_xml=make_table_xml(),
        )


def test_replace_table_marker_raises_when_marker_is_missing(
    inserter: DocumentInserter,
) -> None:
    document = Document()
    document.add_paragraph("No marker here")

    with pytest.raises(ValueError, match="Cannot find paragraph"):
        inserter.replace_table_marker(
            document,
            marker="{{final_table}}",
            table_xml=make_table_xml(),
        )


def test_insert_image_after_situational_plan_heading(
    inserter: DocumentInserter,
) -> None:
    document = Document()
    document.add_paragraph("Page 3")
    document.add_paragraph("Ситуационный план")
    document.add_paragraph("Following content")

    inserter.insert_image_after_paragraph(
        document,
        anchor_text="Ситуационный план",
        image=make_image(),
    )

    assert len(document.inline_shapes) == 1
    children = body_child_names(document)
    assert children[-4:-1] == ["p", "p", "p"]

    # The new image drawing is in the paragraph immediately after the heading.
    paragraphs = document.paragraphs
    heading_index = next(
        index for index, paragraph in enumerate(paragraphs)
        if paragraph.text == "Ситуационный план"
    )
    assert paragraphs[heading_index + 1]._p.xpath(".//w:drawing")
    assert paragraphs[heading_index + 2].text == "Following content"


def test_missing_image_anchor_raises(
    inserter: DocumentInserter,
) -> None:
    document = Document()
    document.add_paragraph("Some other heading")

    with pytest.raises(ValueError, match="Cannot find paragraph"):
        inserter.insert_image_after_paragraph(
            document,
            anchor_text="Ситуационный план",
            image=make_image(),
        )


def test_invalid_table_xml_raises(inserter: DocumentInserter) -> None:
    document = Document()

    with pytest.raises(ValueError, match="Invalid table XML"):
        inserter.append_table(document, b"not xml")


def test_non_table_xml_raises(inserter: DocumentInserter) -> None:
    document = Document()

    with pytest.raises(ValueError, match="root is not a Word table"):
        inserter.append_table(document, b'<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>')



def test_append_table_preserves_cell_text_formatting(
    inserter: DocumentInserter,
) -> None:
    source = Document()
    table = source.add_table(rows=1, cols=1)
    run = table.cell(0, 0).paragraphs[0].add_run("Bold result")
    run.bold = True
    table_xml = table._tbl.xml.encode("utf-8")

    target = Document()
    inserter.append_table(target, table_xml)

    saved = BytesIO()
    target.save(saved)
    saved.seek(0)
    reopened = Document(saved)

    copied_run = reopened.tables[0].cell(0, 0).paragraphs[0].runs[0]
    assert copied_run.text == "Bold result"
    assert copied_run.bold is True

def test_image_with_empty_content_raises(inserter: DocumentInserter) -> None:
    document = Document()
    image = ExtractedImage(content=b"", content_type="image/png")

    with pytest.raises(ValueError, match="Image content must not be empty"):
        inserter.append_image(document, image)
