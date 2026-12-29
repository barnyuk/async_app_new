from datetime import date, datetime

from docx import Document
import pytest

from infrastructure.docx.marker_replacer import MarkerReplacer
from infrastructure.docx.protocol_marker_builder import ProtocolMarkerBuilder


@pytest.fixture
def builder() -> ProtocolMarkerBuilder:
    return ProtocolMarkerBuilder()


def test_build_work_markers_formats_date_and_standards_and_azimuths(builder):
    replacements = builder.build_work_markers(
        bsn_id="0123",
        address="г. Минск, ул. Тестовая, 1",
        measurements_date=date(2026, 12, 28),
        standarts=["LTE", "UMTS"],
        freq={"900": [150.0], "1800": [90.0, 270.0]},
    )

    assert replacements == {
        "{{bsn_id}}": "0123",
        "{{address}}": "г. Минск, ул. Тестовая, 1",
        "{{measurements_date}}": "28.12.2026",
        "{{standart_azimuthes_freq}}": (
            "Стандарты: LTE, UMTS\n"
            "Разрешения: 900: 150; 1800: 90, 270"
        ),
    }


def test_build_work_markers_preserves_input_order(builder):
    replacements = builder.build_work_markers(
        bsn_id="0123",
        address="Minsk",
        measurements_date=date(2026, 1, 2),
        standarts=["UMTS", "LTE"],
        freq={"1800": [90], "900": [150]},
    )

    assert replacements["{{standart_azimuthes_freq}}"] == (
        "Стандарты: UMTS, LTE\nРазрешения: 1800: 90; 900: 150"
    )


def test_build_final_markers_returns_all_text_markers(builder):
    replacements = builder.build_final_markers(
        protocol_date=date(2026, 12, 28),
        protocol_number="1111",
        bsn_id="0123",
        address="г. Минск, ул. Тестовая, 1",
        temperature=23.5,
        humidity=61,
        measurements_date=datetime(2026, 12, 27, 15, 30),
        standarts=["LTE", "UMTS"],
        freq={"900": [150.0], "1800": [90.0, 270.0]},
    )

    assert replacements == {
        "{{protocol_date}}": "28.12.2026",
        "{{protocol_number}}": "1111",
        "{{bsn_id}}": "0123",
        "{{address}}": "г. Минск, ул. Тестовая, 1",
        "{{temperature}}": "23.5",
        "{{humidity}}": "61",
        "{{standart}}": "LTE, UMTS",
        "{{freq}}": "900, 1800",
        "{{measurements_date}}": "27.12.2026",
    }


def test_build_final_markers_leaves_none_temperature_and_humidity_blank(builder):
    replacements = builder.build_final_markers(
        protocol_date=date(2026, 12, 28),
        protocol_number=1234,
        bsn_id="0123",
        address="Minsk",
        temperature=None,
        humidity=None,
        measurements_date=date(2026, 12, 27),
        standarts=["LTE"],
        freq={"1800": [90]},
    )

    assert replacements["{{temperature}}"] == ""
    assert replacements["{{humidity}}"] == ""
    assert replacements["{{protocol_number}}"] == "1234"


def test_work_markers_can_be_applied_to_document_and_split_runs(builder):
    document = Document()
    paragraph = document.add_paragraph()
    paragraph.add_run("Станция: {{bsn_")
    paragraph.add_run("id}}; дата: {{measurements_date}}")
    paragraph2 = document.add_paragraph("{{standart_azimuthes_freq}}")

    replacements = builder.build_work_markers(
        bsn_id="0123",
        address="Минск",
        measurements_date=date(2026, 12, 28),
        standarts=["LTE"],
        freq={"1800": [90.0]},
    )
    replaced_count = MarkerReplacer().replace_markers(document, replacements)

    assert replaced_count == 3
    assert paragraph.text == "Станция: 0123; дата: 28.12.2026"
    assert paragraph2.text == "Стандарты: LTE\nРазрешения: 1800: 90"


def test_final_markers_can_be_applied_to_header_and_body(builder):
    document = Document()
    document.sections[0].header.paragraphs[0].text = "Дата {{protocol_date}}"
    document.add_paragraph("Номер 05-{{protocol_number}}")

    replacements = builder.build_final_markers(
        protocol_date=date(2026, 12, 28),
        protocol_number="1111",
        bsn_id="0123",
        address="Минск",
        temperature=22,
        humidity=50,
        measurements_date=date(2026, 12, 27),
        standarts=["LTE"],
        freq={"1800": [90]},
    )
    replaced_count = MarkerReplacer().replace_markers(document, replacements)

    assert replaced_count == 2
    assert document.sections[0].header.paragraphs[0].text == "Дата 28.12.2026"
    assert document.paragraphs[0].text == "Номер 05-1111"


def test_rejects_empty_standards(builder):
    with pytest.raises(ValueError, match="at least one standard"):
        builder.build_work_markers(
            bsn_id="0123",
            address="Minsk",
            measurements_date=date(2026, 12, 28),
            standarts=[],
            freq={"1800": [90]},
        )


def test_rejects_empty_frequency_mapping(builder):
    with pytest.raises(ValueError, match="freq must contain at least one frequency"):
        builder.build_work_markers(
            bsn_id="0123",
            address="Minsk",
            measurements_date=date(2026, 12, 28),
            standarts=["LTE"],
            freq={},
        )


def test_rejects_empty_azimuth_list(builder):
    with pytest.raises(ValueError, match="must not be empty"):
        builder.build_work_markers(
            bsn_id="0123",
            address="Minsk",
            measurements_date=date(2026, 12, 28),
            standarts=["LTE"],
            freq={"1800": []},
        )


def test_rejects_non_numeric_azimuth(builder):
    with pytest.raises(TypeError, match="must be numeric"):
        builder.build_work_markers(
            bsn_id="0123",
            address="Minsk",
            measurements_date=date(2026, 12, 28),
            standarts=["LTE"],
            freq={"1800": ["north"]},  # type: ignore[list-item]
        )


def test_rejects_wrong_date_type(builder):
    with pytest.raises(TypeError, match="datetime.date"):
        builder.build_work_markers(
            bsn_id="0123",
            address="Minsk",
            measurements_date="28.12.2026",  # type: ignore[arg-type]
            standarts=["LTE"],
            freq={"1800": [90]},
        )


def test_rejects_non_string_station_values(builder):
    with pytest.raises(TypeError, match="bsn_id must be a string"):
        builder.build_work_markers(
            bsn_id=123,  # type: ignore[arg-type]
            address="Minsk",
            measurements_date=date(2026, 12, 28),
            standarts=["LTE"],
            freq={"1800": [90]},
        )


def test_final_builder_rejects_empty_protocol_number(builder):
    with pytest.raises(ValueError, match="protocol_number must not be empty"):
        builder.build_final_markers(
            protocol_date=date(2026, 12, 28),
            protocol_number="",
            bsn_id="0123",
            address="Minsk",
            temperature=22,
            humidity=50,
            measurements_date=date(2026, 12, 27),
            standarts=["LTE"],
            freq={"1800": [90]},
        )
