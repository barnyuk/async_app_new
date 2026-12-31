from datetime import date

from zipfile import ZipFile

from docx import Document

from domain.models.protocol_data import ProtocolData
from application.models.protocol_generation_request import (
    ProtocolGenerationRequest,
)

from tests.infrastructure.docx.confest import docx_adapter


def test_generates_both_protocols_without_previous(
    docx_adapter,
    tmp_path,
):
    output_dir = tmp_path / "output"
    prev_prot_dir = tmp_path / "previous"
    prev_prot_dir.mkdir()

    protocol = ProtocolData(
        address="г. Гродно, ул. Тестовая, 1",
        bsn_id="0123",
        operator="A1",
        standart_in_use=["LTE"],
        freq_in_use={"1800": [90.0]},
        standart_builders=[],
        freq_builders={},
        protocol_number="1111",
        protocol_date=date(2026, 12, 31),
        measurements_date=date(2026, 12, 30),
        job_title="Инженер",
        temperature="22",
        humidity="45",
    )

    request = ProtocolGenerationRequest(
        protocols=[protocol],
        output_dir=output_dir,
        prev_prot_dir=prev_prot_dir,
        generate_work_protocols=True,
        generate_final_protocols=True,
        is_builders=False,
    )

    docx_adapter.generate_protocols(request)

    work_path = (
        output_dir / "work" / "05-1111_A1_0123.docx"
    )

    final_path = (
        output_dir / "final_protocol" / "05-1111_A1_0123.docx"
    )

    # Проверяем создание документов.
    assert work_path.is_file()
    assert final_path.is_file()

    # Проверяем, что документы открываются.
    work_document = Document(work_path)
    final_document = Document(final_path)

    # В каждом документе есть статическая таблица
    # оборудования и сформированная динамическая таблица.
    assert len(work_document.tables) >= 2
    assert len(final_document.tables) >= 2

    # Предыдущего протокола нет, поэтому изображений нет.
    assert len(work_document.inline_shapes) == 0
    assert len(final_document.inline_shapes) == 0

    # Проверяем отсутствие незаменённых маркеров.
    for path in (work_path, final_path):
        with ZipFile(path) as archive:
            xml_files = [
                name
                for name in archive.namelist()
                if name.startswith("word/")
                and name.endswith(".xml")
            ]

            for name in xml_files:
                assert b"{{" not in archive.read(name), (
                    f"Unresolved marker in {path.name}: {name}"
                )


from datetime import date
from pathlib import Path

from docx import Document
from docx.shared import Inches
from PIL import Image


def create_previous_protocol(
    path: Path,
    image_path: Path,
) -> None:
    document = Document()

    document.add_paragraph("Предыдущий протокол")

    # Первая таблица — не должна переноситься.
    first_table = document.add_table(rows=1, cols=1)
    first_table.cell(0, 0).text = "OLD_TABLE"

    # Последняя таблица — должна переноситься.
    last_table = document.add_table(rows=1, cols=2)
    last_table.cell(0, 0).text = "PREVIOUS_TABLE"
    last_table.cell(0, 1).text = "PRESERVED_CELL"

    document.add_picture(
        str(image_path),
        width=Inches(1),
    )

    document.save(path)


def test_generates_both_protocols_with_previous_assets(
    docx_adapter,
    tmp_path,
):
    output_dir = tmp_path / "output"
    prev_prot_dir = tmp_path / "previous"
    prev_prot_dir.mkdir()

    # Создаём тестовое изображение.
    image_path = tmp_path / "situation_plan.png"

    Image.new(
        "RGB",
        (100, 100),
        color="red",
    ).save(image_path)

    # Создаём предыдущий протокол.
    previous_path = (
        prev_prot_dir / "05-1000_A1_0123.docx"
    )

    create_previous_protocol(
        previous_path,
        image_path,
    )

    protocol = ProtocolData(
        address="г. Гродно, ул. Тестовая, 1",
        bsn_id="0123",
        operator="A1",
        standart_in_use=["LTE"],
        freq_in_use={"1800": [90.0]},
        standart_builders=[],
        freq_builders={},
        protocol_number="1111",
        protocol_date=date(2026, 12, 31),
        measurements_date=date(2026, 12, 30),
        job_title="Инженер",
        temperature="22",
        humidity="45",
    )

    request = ProtocolGenerationRequest(
        protocols=[protocol],
        output_dir=output_dir,
        prev_prot_dir=prev_prot_dir,
        generate_work_protocols=True,
        generate_final_protocols=True,
        is_builders=False,
    )

    docx_adapter.generate_protocols(request)

    work_path = (
        output_dir / "work" / "05-1111_A1_0123.docx"
    )

    final_path = (
        output_dir / "final_protocol" / "05-1111_A1_0123.docx"
    )

    assert work_path.is_file()
    assert final_path.is_file()

    work_document = Document(work_path)
    final_document = Document(final_path)

    # Проверяем перенос последней таблицы.
    for document in (work_document, final_document):
        all_text = [
            cell.text
            for table in document.tables
            for row in table.rows
            for cell in row.cells
        ]

        assert any(
            "PREVIOUS_TABLE" in text
            for text in all_text
        )

        assert any(
            "PRESERVED_CELL" in text
            for text in all_text
        )

        assert not any(
            "OLD_TABLE" in text
            for text in all_text
        )

    # Изображение должно присутствовать в обоих документах.
    assert len(work_document.inline_shapes) == 1
    assert len(final_document.inline_shapes) == 1