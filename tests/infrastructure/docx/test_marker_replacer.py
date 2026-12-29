from __future__ import annotations

from docx import Document
import pytest

from infrastructure.docx.marker_replacer import MarkerReplacer


@pytest.fixture
def replacer() -> MarkerReplacer:
    return MarkerReplacer()


def test_replaces_marker_in_one_run(replacer: MarkerReplacer) -> None:
    document = Document()
    document.add_paragraph("Station {{bsn_id}} address")

    count = replacer.replace_markers(document, {"{{bsn_id}}": "0123"})

    assert count == 1
    assert document.paragraphs[0].text == "Station 0123 address"


def test_replaces_marker_split_across_runs_and_preserves_surrounding_text(
    replacer: MarkerReplacer,
) -> None:
    document = Document()
    paragraph = document.add_paragraph()
    prefix_run = paragraph.add_run("Before ")
    first_marker_run = paragraph.add_run("{{proto")
    first_marker_run.bold = True
    second_marker_run = paragraph.add_run("col_number}}")
    second_marker_run.italic = True
    suffix_run = paragraph.add_run(" after")

    count = replacer.replace_markers(
        document,
        {"{{protocol_number}}": "1234"},
    )

    assert count == 1
    assert paragraph.text == "Before 1234 after"
    assert prefix_run.text == "Before "
    assert first_marker_run.text == "1234"
    assert first_marker_run.bold is True
    assert second_marker_run.text == ""
    assert second_marker_run.italic is True
    assert suffix_run.text == " after"


def test_replaces_multiple_markers_and_repeated_occurrences(
    replacer: MarkerReplacer,
) -> None:
    document = Document()
    document.add_paragraph("{{bsn_id}} / {{bsn_id}} / {{address}}")

    count = replacer.replace_markers(
        document,
        {
            "{{bsn_id}}": "0123",
            "{{address}}": "Minsk, Test street",
        },
    )

    assert count == 3
    assert document.paragraphs[0].text == "0123 / 0123 / Minsk, Test street"


def test_replaces_marker_inside_table_cell(replacer: MarkerReplacer) -> None:
    document = Document()
    table = document.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "BSN: {{bsn_id}}"

    count = replacer.replace_markers(document, {"{{bsn_id}}": "0123"})

    assert count == 1
    assert table.cell(0, 0).text == "BSN: 0123"


def test_replaces_marker_inside_nested_table(replacer: MarkerReplacer) -> None:
    document = Document()
    outer_table = document.add_table(rows=1, cols=1)
    nested_table = outer_table.cell(0, 0).add_table(rows=1, cols=1)
    nested_table.cell(0, 0).text = "{{address}}"

    count = replacer.replace_markers(document, {"{{address}}": "Minsk"})

    assert count == 1
    assert nested_table.cell(0, 0).text == "Minsk"


def test_replaces_markers_in_header_and_footer(replacer: MarkerReplacer) -> None:
    document = Document()
    section = document.sections[0]

    header_paragraph = section.header.paragraphs[0]
    header_paragraph.add_run("№ 05-")
    header_paragraph.add_run("{{protocol_")
    header_paragraph.add_run("number}}")

    footer_paragraph = section.footer.paragraphs[0]
    footer_paragraph.add_run("Date: {{protocol_date}}")

    count = replacer.replace_markers(
        document,
        {
            "{{protocol_number}}": "1111",
            "{{protocol_date}}": "28.12.2026",
        },
    )

    assert count == 2
    assert header_paragraph.text == "№ 05-1111"
    assert footer_paragraph.text == "Date: 28.12.2026"


def test_replaces_marker_in_first_page_header(replacer: MarkerReplacer) -> None:
    document = Document()
    section = document.sections[0]
    section.different_first_page_header_footer = True
    paragraph = section.first_page_header.paragraphs[0]
    paragraph.add_run("{{bsn_")
    paragraph.add_run("id}}")

    count = replacer.replace_markers(document, {"{{bsn_id}}": "0123"})

    assert count == 1
    assert paragraph.text == "0123"


def test_missing_markers_are_ignored(replacer: MarkerReplacer) -> None:
    document = Document()
    document.add_paragraph("No placeholder here")

    count = replacer.replace_markers(document, {"{{bsn_id}}": "0123"})

    assert count == 0
    assert document.paragraphs[0].text == "No placeholder here"


def test_longest_overlapping_marker_wins(replacer: MarkerReplacer) -> None:
    document = Document()
    document.add_paragraph("{{station_id}}")

    count = replacer.replace_markers(
        document,
        {
            "{{station}}": "short",
            "{{station_id}}": "full",
        },
    )

    assert count == 1
    assert document.paragraphs[0].text == "full"


def test_replacement_is_not_processed_again(replacer: MarkerReplacer) -> None:
    document = Document()
    document.add_paragraph("{{first}}")

    count = replacer.replace_markers(
        document,
        {
            "{{first}}": "{{second}}",
            "{{second}}": "value",
        },
    )

    assert count == 1
    assert document.paragraphs[0].text == "{{second}}"


def test_rejects_empty_marker_key(replacer: MarkerReplacer) -> None:
    document = Document()

    with pytest.raises(ValueError, match="non-empty strings"):
        replacer.replace_markers(document, {"": "value"})


def test_rejects_non_string_replacement(replacer: MarkerReplacer) -> None:
    document = Document()

    with pytest.raises(TypeError, match="must be a string"):
        replacer.replace_markers(document, {"{{bsn_id}}": 123})  # type: ignore[dict-item]
