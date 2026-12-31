from datetime import date
from pathlib import Path
from unittest.mock import Mock, call

from domain.models.protocol_data import ProtocolData
from application.models.protocol_generation_request import (
    ProtocolGenerationRequest,
)
from infrastructure.docx.docx_adapter import DocxAdapter


# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------

def make_protocol(
    bsn_id: str = "0123",
) -> ProtocolData:
    return ProtocolData(
        address="г. Минск, ул. Тестовая, 1",
        bsn_id=bsn_id,
        operator="A1",
        standart_in_use=["LTE"],
        freq_in_use={
            "1800": [90.0],
        },
        standart_builders=["UMTS"],
        freq_builders={
            "900": [150.0],
        },
        protocol_number="1111",
        protocol_date=date(2026, 12, 31),
        measurements_date=date(2026, 12, 30),
        job_title="Инженер",
        temperature="22",
        humidity="45",
    )


def make_request(
    protocols: list[ProtocolData] | None = None,
    generate_work: bool = True,
    generate_final: bool = True,
    is_builders: bool = False,
) -> ProtocolGenerationRequest:

    return ProtocolGenerationRequest(
        protocols=protocols if protocols is not None else [make_protocol()],
        output_dir=Path("output"),
        prev_prot_dir=Path("previous"),
        generate_work_protocols=generate_work,
        generate_final_protocols=generate_final,
        is_builders=is_builders,
    )


def make_adapter():
    previous_finder = Mock()
    previous_extractor = Mock()

    adapter = DocxAdapter(
        template_resolver=Mock(),
        previous_protocol_finder=previous_finder,
        previous_protocol_extractor=previous_extractor,
        marker_replacer=Mock(),
        marker_builder=Mock(),
        document_inserter=Mock(),
        work_table_builder=Mock(),
        final_table_builder=Mock(),
    )

    return adapter, previous_finder, previous_extractor


# ---------------------------------------------------------
# Generation orchestration
# ---------------------------------------------------------

def test_does_nothing_when_generation_is_disabled(
    monkeypatch,
):
    adapter, finder, extractor = make_adapter()

    work_generator = Mock()
    final_generator = Mock()

    monkeypatch.setattr(
        adapter,
        "_generate_work_protocol",
        work_generator,
    )
    monkeypatch.setattr(
        adapter,
        "_generate_final_protocol",
        final_generator,
    )

    request = make_request(
        generate_work=False,
        generate_final=False,
    )

    adapter.generate_protocols(request)

    finder.find_latest.assert_not_called()
    extractor.extract.assert_not_called()

    work_generator.assert_not_called()
    final_generator.assert_not_called()


def test_generates_only_work_protocol(
    monkeypatch,
):
    adapter, finder, extractor = make_adapter()

    previous_path = Path("previous/05-1111_A1_0123.docx")
    previous_assets = object()

    finder.find_latest.return_value = previous_path
    extractor.extract.return_value = previous_assets

    work_generator = Mock()
    final_generator = Mock()

    monkeypatch.setattr(
        adapter,
        "_generate_work_protocol",
        work_generator,
    )
    monkeypatch.setattr(
        adapter,
        "_generate_final_protocol",
        final_generator,
    )

    request = make_request(
        generate_work=True,
        generate_final=False,
    )

    adapter.generate_protocols(request)

    finder.find_latest.assert_called_once_with(
        directory=request.prev_prot_dir,
        operator="A1",
        bsn_id="0123",
    )

    extractor.extract.assert_called_once_with(previous_path)

    work_generator.assert_called_once()
    final_generator.assert_not_called()

    assert (
        work_generator.call_args.kwargs["previous_assets"]
        is previous_assets
    )


def test_both_generators_receive_same_previous_assets(
    monkeypatch,
):
    adapter, finder, extractor = make_adapter()

    previous_path = Path("previous/05-1111_A1_0123.docx")
    previous_assets = object()

    finder.find_latest.return_value = previous_path
    extractor.extract.return_value = previous_assets

    work_generator = Mock()
    final_generator = Mock()

    monkeypatch.setattr(
        adapter,
        "_generate_work_protocol",
        work_generator,
    )
    monkeypatch.setattr(
        adapter,
        "_generate_final_protocol",
        final_generator,
    )

    request = make_request(
        generate_work=True,
        generate_final=True,
    )

    adapter.generate_protocols(request)

    # Поиск и извлечение выполняются только один раз.
    finder.find_latest.assert_called_once()
    extractor.extract.assert_called_once()

    work_generator.assert_called_once()
    final_generator.assert_called_once()

    # Оба генератора получают один и тот же объект.
    work_assets = work_generator.call_args.kwargs["previous_assets"]
    final_assets = final_generator.call_args.kwargs["previous_assets"]

    assert work_assets is previous_assets
    assert final_assets is previous_assets
    assert work_assets is final_assets


def test_generates_documents_when_previous_protocol_is_missing(
    monkeypatch,
):
    adapter, finder, extractor = make_adapter()

    finder.find_latest.return_value = None

    work_generator = Mock()
    final_generator = Mock()

    monkeypatch.setattr(
        adapter,
        "_generate_work_protocol",
        work_generator,
    )
    monkeypatch.setattr(
        adapter,
        "_generate_final_protocol",
        final_generator,
    )

    request = make_request()

    adapter.generate_protocols(request)

    finder.find_latest.assert_called_once()
    extractor.extract.assert_not_called()

    work_generator.assert_called_once()
    final_generator.assert_called_once()

    assert work_generator.call_args.kwargs["previous_assets"] is None
    assert final_generator.call_args.kwargs["previous_assets"] is None


def test_searches_previous_protocol_once_per_station(
    monkeypatch,
):
    adapter, finder, extractor = make_adapter()

    protocols = [
        make_protocol("0123"),
        make_protocol("0456"),
    ]

    previous_paths = [
        Path("previous/05-1111_A1_0123.docx"),
        Path("previous/05-2222_A1_0456.docx"),
    ]

    previous_assets = [
        object(),
        object(),
    ]

    finder.find_latest.side_effect = previous_paths
    extractor.extract.side_effect = previous_assets

    work_generator = Mock()
    final_generator = Mock()

    monkeypatch.setattr(
        adapter,
        "_generate_work_protocol",
        work_generator,
    )
    monkeypatch.setattr(
        adapter,
        "_generate_final_protocol",
        final_generator,
    )

    request = make_request(protocols=protocols)

    adapter.generate_protocols(request)

    assert finder.find_latest.call_count == 2
    assert extractor.extract.call_count == 2

    finder.find_latest.assert_has_calls([
        call(
            directory=request.prev_prot_dir,
            operator="A1",
            bsn_id="0123",
        ),
        call(
            directory=request.prev_prot_dir,
            operator="A1",
            bsn_id="0456",
        ),
    ])

    assert work_generator.call_count == 2
    assert final_generator.call_count == 2

    for index in range(2):
        assert (
            work_generator.call_args_list[index]
            .kwargs["previous_assets"]
            is previous_assets[index]
        )

        assert (
            final_generator.call_args_list[index]
            .kwargs["previous_assets"]
            is previous_assets[index]
        )


# ---------------------------------------------------------
# Station data preparation
# ---------------------------------------------------------

def test_prepare_station_data_without_builders():
    protocol = make_protocol()

    station_data = DocxAdapter._prepare_station_data(
        protocol,
        is_builders=False,
    )

    assert station_data.standarts == ["LTE"]

    assert station_data.freq == {
        "1800": [90.0],
    }


def test_prepare_station_data_with_builders():
    protocol = make_protocol()

    # Добавляем повторяющиеся значения для проверки
    # объединения и удаления дубликатов.
    protocol = ProtocolData(
        address=protocol.address,
        bsn_id=protocol.bsn_id,
        operator=protocol.operator,
        standart_in_use=["LTE"],
        freq_in_use={
            "1800": [90.0, 270.0],
        },
        standart_builders=["UMTS", "LTE"],
        freq_builders={
            "900": [150.0],
            "1800": [270.0, 90.0],
        },
        protocol_number=protocol.protocol_number,
        protocol_date=protocol.protocol_date,
        measurements_date=protocol.measurements_date,
        job_title=protocol.job_title,
        temperature=protocol.temperature,
        humidity=protocol.humidity,
    )

    station_data = DocxAdapter._prepare_station_data(
        protocol,
        is_builders=True,
    )

    assert station_data.standarts == ["LTE", "UMTS"]

    assert station_data.freq == {
        "900": [150.0],
        "1800": [90.0, 270.0],
    }