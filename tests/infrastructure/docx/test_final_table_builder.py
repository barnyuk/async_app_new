from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import qn
import pytest

from infrastructure.docx.document_inserter import DocumentInserter
from infrastructure.docx.final_table_builder import FinalTableBuilder


@pytest.fixture
def builder() -> FinalTableBuilder:
    # The real application's INDOR_AZIMUTHES constant is injected here.
    return FinalTableBuilder(indor_azimuthes={0, 360})


def test_regular_city_uses_one_point_plus_total_azimuth_count(builder):
    data = builder.build(
        freq={"1800": [90.0]},
        address="г. Гродно, ул. Примерная, 1",
    )

    assert data.point_count == 2
    assert data.is_minsk is False
    assert data.is_indor_mode is False
    assert len(data.rows) == 2
    assert data.rows[0].description == (
        "Точка 1 территория, прилегающая к антеннам"
    )
    assert data.rows[1].description == (
        "Точка 2 территория, прилегающая к антеннам"
    )


def test_multiple_azimuths_across_frequencies_determine_point_count(builder):
    data = builder.build(
        freq={"900": [150.0], "1800": [90.0, 270.0]},
        address="г. Гродно",
    )

    assert data.point_count == 4
    assert len(data.rows) == 4  # One physical row per point in final protocol.
    assert data.rows[0].frequency == "900/\n1800"
    assert data.rows[0].measured_value == "±/\n±"
    assert all(row.height == "2" for row in data.rows)


def test_minsk_adds_inside_building_point(builder):
    data = builder.build(
        freq={"900": [150.0], "1800": [90.0, 270.0]},
        address="Республика Беларусь, г. Минск, ул. Примерная, 1",
    )

    assert data.is_minsk is True
    assert data.point_count == 5
    assert len(data.rows) == 5

    assert all(
        row.description.endswith("территория, прилегающая к антеннам")
        for row in data.rows[:-1]
    )
    last_row = data.rows[-1]
    assert last_row.description == "Точка 5 внутри здания"
    assert last_row.height == "1,7/1,0/0,5"
    assert last_row.distance == ""
    assert last_row.permissible_level == "10"


def test_minsk_detection_is_case_insensitive_and_requires_city_word(builder):
    assert builder.build({"1800": [90]}, "МИНСК").is_minsk is True
    assert builder.build({"1800": [90]}, "Минский район").is_minsk is False


def test_special_indoor_azimuth_mode_creates_ten_indoor_points(builder):
    data = builder.build(
        freq={"900": [0], "1800": [360]},
        address="г. Гродно",
    )

    assert data.is_indor_mode is True
    assert data.point_count == 10
    assert len(data.rows) == 10
    assert [row.description for row in data.rows] == [
        f"Точка {number} внутри здания" for number in range(1, 11)
    ]
    assert all(row.height == "1,7/1,0/0,5" for row in data.rows)


def test_special_indoor_mode_takes_precedence_over_minsk_extra_point(builder):
    data = builder.build(
        freq={"900": [0], "1800": [360]},
        address="г. Минск",
    )

    assert data.is_minsk is True
    assert data.is_indor_mode is True
    assert data.point_count == 10
    assert len(data.rows) == 10


def test_single_frequency_appears_without_separator(builder):
    data = builder.build(
        freq={"1800": [90]},
        address="г. Гродно",
    )

    assert data.rows[0].frequency == "1800"
    assert data.rows[0].measured_value == "±"


def test_frequency_mapping_order_is_preserved(builder):
    data = builder.build(
        freq={"2600": [90], "900": [180]},
        address="г. Гродно",
    )

    assert data.frequencies == ("2600", "900")
    assert data.rows[0].frequency == "2600/\n900"
    assert data.rows[0].measured_value == "±/\n±"


def test_constant_values_are_applied_to_outdoor_points(builder):
    data = builder.build(
        freq={"1800": [90, 270]},
        address="г. Гродно",
    )

    for row in data.rows:
        assert row.distance == ""
        assert row.height == "2"
        assert row.permissible_level == "10"
        assert row.measured_value == "±"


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


def test_build_table_xml_creates_six_columns_and_expected_rows(builder):
    data = builder.build(
        freq={"1800": [90], "2600": [180]},
        address="г. Гродно",
    )
    table_xml = builder.build_table_xml(data)
    table_element = parse_xml(table_xml)

    assert table_element.tag == qn("w:tbl")
    assert len(table_element.xpath("./w:tr")) == 2 + len(data.rows)
    assert len(table_element.xpath("./w:tblGrid/w:gridCol")) == 6

    cell_texts = [
        "".join(cell.xpath(".//w:t/text()"))
        for cell in table_element.xpath("./w:tr[3]/w:tc")
    ]
    assert cell_texts == [
        "Точка 1 территория, прилегающая к антеннам",
        "",
        "2",
        "1800/2600",
        "10",
        "±/±",
    ]


def test_table_xml_can_replace_final_table_marker_in_real_template(builder, tmp_path):
    template_path = Path(__file__).parents[3] / "templates" / "final" / "A1.docx"
    document = Document(template_path)
    data = builder.build(
        freq={"900": [150.0], "1800": [90.0, 270.0]},
        address="г. Минск",
    )
    table_xml = builder.build_table_xml(data)

    DocumentInserter().replace_table_marker(
        document,
        "{{final_table}}",
        table_xml,
    )

    output_path = tmp_path / "final_protocol_with_table.docx"
    document.save(output_path)

    reopened = Document(output_path)
    generated_table = reopened.tables[-1]
    assert len(generated_table.columns) == 6
    assert len(generated_table.rows) == 2 + data.point_count
    assert generated_table.cell(2, 0).text == (
        "Точка 1 территория, прилегающая к антеннам"
    )
    assert generated_table.cell(2, 3).text == "900/\n1800"
    assert generated_table.cell(2, 4).text == "10"
    assert generated_table.cell(2, 5).text == "±/\n±"
    assert generated_table.cell(2 + data.point_count - 1, 0).text == (
        "Точка 5 внутри здания"
    )
    assert generated_table.cell(2 + data.point_count - 1, 2).text == "1,7/1,0/0,5"

    paragraph_text = "\n".join(paragraph.text for paragraph in reopened.paragraphs)
    assert "{{final_table}}" not in paragraph_text


def test_first_column_data_rows_are_left_aligned_and_headers_remain_centered(builder):
    data = builder.build(
        freq={"1800": [90.0]},
        address="г. Гродно",
    )
    table_xml = builder.build_table_xml(data)
    table_element = parse_xml(table_xml)

    # The first two rows are headers; data starts at the third Word table row.
    header_first_cell = table_element.xpath("./w:tr[1]/w:tc[1]")[0]
    second_header_first_cell = table_element.xpath("./w:tr[2]/w:tc[1]")[0]
    first_data_cell = table_element.xpath("./w:tr[3]/w:tc[1]")[0]
    second_column_data_cell = table_element.xpath("./w:tr[3]/w:tc[2]")[0]

    def paragraph_alignment(cell):
        alignment = cell.xpath(".//w:pPr/w:jc")
        return alignment[0].get(qn("w:val")) if alignment else None

    assert paragraph_alignment(header_first_cell) == "center"
    assert paragraph_alignment(second_header_first_cell) == "center"
    assert paragraph_alignment(first_data_cell) == "left"
    assert paragraph_alignment(second_column_data_cell) == "center"

    # Every first-column data cell, not just the first one, must be left-aligned.
    for row in table_element.xpath("./w:tr[position() >= 3]"):
        first_cell = row.xpath("./w:tc[1]")[0]
        assert paragraph_alignment(first_cell) == "left"
