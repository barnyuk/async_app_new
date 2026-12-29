from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import qn
import pytest

from infrastructure.docx.document_inserter import DocumentInserter
from infrastructure.docx.work_table_builder import WorkTableBuilder


@pytest.fixture
def builder() -> WorkTableBuilder:
    # The actual application's INDOR_AZIMUTHES constant must be passed here.
    return WorkTableBuilder(indor_azimuthes={0, 360})


def test_regular_city_uses_one_point_plus_total_azimuth_count(builder):
    data = builder.build(
        freq={"1800": [90.0]},
        address="г. Гродно, ул. Примерная, 1",
    )

    assert data.point_count == 2
    assert data.is_minsk is False
    assert data.is_indor_mode is False
    assert len(data.rows) == 2
    assert [row.point_name for row in data.rows] == ["Т1", "Т2"]


def test_multiple_azimuths_across_frequencies_determine_point_count(builder):
    data = builder.build(
        freq={"900": [150.0], "1800": [90.0, 270.0]},
        address="г. Гродно",
    )

    assert data.point_count == 4
    assert len(data.rows) == 8  # 4 points × 2 frequency keys
    assert [row.point_name for row in data.rows[::2]] == [
        "Т1", "Т2", "Т3", "Т4"
    ]
    assert [row.frequency for row in data.rows[:2]] == ["900", "1800"]


def test_minsk_adds_one_point(builder):
    data = builder.build(
        freq={"900": [150.0], "1800": [90.0, 270.0]},
        address="Республика Беларусь, г. Минск, ул. Примерная, 1",
    )

    assert data.is_minsk is True
    assert data.point_count == 5
    assert len(data.rows) == 10
    assert data.rows[-2].point_number == "5"
    assert data.rows[-2].point_name == "Т5"
    assert data.rows[-1].point_number == ""
    assert data.rows[-1].point_name == ""


def test_minsk_detection_is_case_insensitive_and_requires_city_word(builder):
    assert builder.build({"1800": [90]}, "МИНСК").is_minsk is True
    assert builder.build({"1800": [90]}, "Минский район").is_minsk is False


def test_special_indoor_azimuth_mode_creates_ten_points(builder):
    data = builder.build(
        freq={"900": [0], "1800": [360]},
        address="г. Гродно",
    )

    assert data.is_indor_mode is True
    assert data.point_count == 10
    assert len(data.rows) == 20
    assert [row.point_name for row in data.rows[::2]] == [
        f"Т{number}" for number in range(1, 11)
    ]


def test_special_indoor_mode_takes_precedence_over_minsk_extra_point(builder):
    data = builder.build(
        freq={"900": [0], "1800": [360]},
        address="г. Минск",
    )

    assert data.is_minsk is True
    assert data.is_indor_mode is True
    assert data.point_count == 10


def test_single_azimuth_outside_indoor_set_uses_regular_rule(builder):
    data = builder.build(
        freq={"900": [150], "1800": [90]},
        address="г. Гродно",
    )

    assert data.is_indor_mode is False
    assert data.point_count == 3


def test_frequency_order_is_preserved_and_rows_repeat_for_every_point(builder):
    data = builder.build(
        freq={"2600": [90], "900": [180]},
        address="г. Гродно",
    )

    assert data.frequencies == ("2600", "900")
    assert [row.frequency for row in data.rows[:4]] == [
        "2600", "900", "2600", "900"
    ]


def test_only_first_frequency_row_contains_point_metadata(builder):
    data = builder.build(
        freq={"900": [90], "1800": [180]},
        address="г. Гродно",
    )

    first, second = data.rows[:2]
    assert (first.point_number, first.point_name, first.distance) == ("1", "Т1", "")
    assert (second.point_number, second.point_name, second.distance) == ("", "", "")
    assert first.measurement == second.measurement == "/ /"


def test_empty_frequency_mapping_is_rejected(builder):
    with pytest.raises(ValueError, match="at least one frequency"):
        builder.build({}, "г. Гродно")


def test_empty_azimuth_sequence_is_rejected(builder):
    with pytest.raises(ValueError, match="at least one azimuth"):
        builder.build({"900": []}, "г. Гродно")


def test_invalid_frequency_or_azimuth_data_is_rejected(builder):
    with pytest.raises(ValueError, match="frequency keys"):
        builder.build({"": [90]}, "г. Гродно")

    with pytest.raises(TypeError, match="numeric"):
        builder.build({"900": ["east"]}, "г. Гродно")

    with pytest.raises(ValueError, match="finite"):
        builder.build({"900": [float("nan")]}, "г. Гродно")


def test_address_must_be_a_string(builder):
    with pytest.raises(TypeError, match="address must be a string"):
        builder.build({"900": [90]}, None)


def test_build_table_xml_creates_five_columns_and_expected_rows(builder):
    data = builder.build(
        freq={"1800": [90], "2600": [180]},
        address="г. Гродно",
    )
    table_xml = builder.build_table_xml(data)
    table_element = parse_xml(table_xml)

    assert table_element.tag == qn("w:tbl")
    assert len(table_element.xpath("./w:tr")) == 2 + len(data.rows)
    assert len(table_element.xpath("./w:tblGrid/w:gridCol")) == 5

    cell_texts = [
        "".join(cell.xpath(".//w:t/text()"))
        for cell in table_element.xpath("./w:tr[3]/w:tc")
    ]
    assert cell_texts == ["1", "Т1", "", "1800", "/ /"]


def test_table_xml_can_replace_work_table_marker_in_real_template(builder, tmp_path):
    template_path = Path(__file__).parents[3] / "templates" / "work" / "A1.docx"
    document = Document(template_path)
    data = builder.build(
        freq={"900": [150.0], "1800": [90.0, 270.0]},
        address="г. Минск",
    )
    table_xml = builder.build_table_xml(data)

    DocumentInserter().replace_table_marker(
        document,
        "{{work_table}}",
        table_xml,
    )

    output_path = tmp_path / "work_protocol_with_table.docx"
    document.save(output_path)

    reopened = Document(output_path)
    # One equipment table from the template + one generated measurement table.
    assert len(reopened.tables) == 2
    generated_table = reopened.tables[-1]
    assert len(generated_table.columns) == 5
    assert len(generated_table.rows) == 2 + len(data.rows)
    assert generated_table.cell(2, 1).text == "Т1"
    assert generated_table.cell(2, 3).text == "900"
    assert generated_table.cell(3, 3).text == "1800"

    all_paragraph_text = "\n".join(paragraph.text for paragraph in reopened.paragraphs)
    assert "{{work_table}}" not in all_paragraph_text
