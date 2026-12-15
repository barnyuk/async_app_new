from pathlib import Path

from domain.models.protocol_data import ProtocolData
from application.use_cases.generate_protocols_use_case import _prepare_station_data

class FakeDocxPort:

    def __init__(self):
        self.work_calls = []
        self.final_calls = []

    def generate_work_protocol(
        self,
        protocols: list[ProtocolData],
        output_dir: Path
    ) -> None:
        self.work_calls.append((protocols, output_dir))

    def generate_final_protocol(
        self,
        protocols: list[ProtocolData],
        output_dir: Path
    ) -> None:
        self.final_calls.append((protocols, output_dir))


from application.models.source_data import SourceData


def make_source_data(**overrides) -> SourceData:

    data = {
        "output_dir": "/tmp/protocols",
        "prev_prot_dir": "/tmp/previous",
        "bsn_data": [
            ("A1", "123"),
            ("BEST", "456"),
        ],
        "start_protocol_number": "100",
        "protocol_date": "15.12.2026",
        "measurements_date": "14.12.2026",
        "temperature": "22",
        "humidity": "50",
        "job_title": "Инженер",
        "generate_work_protocols": True,
        "generate_final_protocols": False,
        "is_builders": False,
    }

    data.update(overrides)

    return SourceData(**data)

from application.models.parsed_station import ParsedStation


def make_station(
    operator: str,
    bsn_id: str,
    city: str
) -> ParsedStation:

    return ParsedStation(
        operator=operator,
        address=f"Минская обл., Минский р-н., н.п. {city}, Ленина",
        bsn_id=bsn_id,
        standart_in_use=["LTE"],
        freq_in_use={"1800": [90.0]},
        standart_builders=["NR"],
        freq_builders={"3500": [180.0]},
    )

stations = [
    make_station("A1", "123", "Минск"),
    make_station("BEST", "456", "Брест"),
]

from application.use_cases.generate_protocols_use_case import (
    GenerateProtocolsUseCase,
)

def make_stations() -> list[ParsedStation]:
    return [
        make_station("A1", "123", "Минск"),
        make_station("BEST", "456", "Брест"),
    ]

def test_execute_builds_protocols_from_source_data():

    # Arrange — подготовка
    data = make_source_data()
    stations = make_stations()

    docx_port = FakeDocxPort()

    use_case = GenerateProtocolsUseCase(
        docx_port=docx_port
    )

    # Act — выполнение
    use_case.execute(data, stations)

    # Assert — проверка
    assert len(docx_port.work_calls) == 1
    assert len(docx_port.final_calls) == 0

    protocols, output_dir = docx_port.work_calls[0]

    assert output_dir == Path(data.output_dir)
    assert len(protocols) == 2

    first, second = protocols

    # Проверяем первую станцию
    assert first.operator == "A1"
    assert first.bsn_id == "123"
    assert first.address == (
        "Минская обл., Минский р-н., н.п. Минск, Ленина"
    )

    # Проверяем вторую станцию
    assert second.operator == "BEST"
    assert second.bsn_id == "456"

    # Проверяем нумерацию
    assert first.protocol_number == "100"
    assert second.protocol_number == "101"

    # Проверяем данные из UI
    assert first.protocol_date == data.protocol_date
    assert first.measurements_date == data.measurements_date
    assert first.job_title == data.job_title
    assert first.temperature == data.temperature
    assert first.humidity == data.humidity

    # Проверяем данные из сервера
    assert first.standart == ["LTE"]
    assert first.freq == {"1800": [90.0]}


def test_execute_generates_only_final_protocols():

    # Arrange
    data = make_source_data(
        generate_work_protocols=False,
        generate_final_protocols=True,
    )

    stations = make_stations()
    docx_port = FakeDocxPort()

    use_case = GenerateProtocolsUseCase(
        docx_port=docx_port
    )

    # Act
    use_case.execute(data, stations)

    # Assert
    assert len(docx_port.work_calls) == 0
    assert len(docx_port.final_calls) == 1

    protocols, output_dir = docx_port.final_calls[0]

    assert len(protocols) == 2
    assert output_dir == Path(data.output_dir)

def test_execute_generates_both_protocol_types():

    # Arrange
    data = make_source_data(
        generate_work_protocols=True,
        generate_final_protocols=True,
    )

    stations = make_stations()
    docx_port = FakeDocxPort()

    use_case = GenerateProtocolsUseCase(
        docx_port=docx_port
    )

    # Act
    use_case.execute(data, stations)

    # Assert
    assert len(docx_port.work_calls) == 1
    assert len(docx_port.final_calls) == 1

    work_protocols, work_dir = docx_port.work_calls[0]
    final_protocols, final_dir = docx_port.final_calls[0]

    assert work_protocols == final_protocols
    assert len(work_protocols) == 2

    assert work_dir == Path(data.output_dir)
    assert final_dir == Path(data.output_dir)

import pytest


def test_execute_raises_when_stations_are_empty():

    data = make_source_data()
    docx_port = FakeDocxPort()

    use_case = GenerateProtocolsUseCase(
        docx_port=docx_port
    )

    with pytest.raises(
        ValueError,
        match="Нет данных базовых станций"
    ):
        use_case.execute(data, [])

    # Ни один генератор не должен запускаться
    assert docx_port.work_calls == []
    assert docx_port.final_calls == []

def test_prepare_station_data_without_builders():
    station = ParsedStation(
        operator="BE_CLOUD",
        address="Минск, ул. Налибокская, 28",
        bsn_id="704190",
        standart_in_use=["LTE", "NR"],
        freq_in_use={
            "1800": [80, 160, 260],
            "2600": [80, 160, 260],
        },
        standart_builders=["GSM"],
        freq_builders={
            "900": [120, 240],
        },
    )

    standart, freq = _prepare_station_data(
        station=station,
        is_builders=False,
    )

    assert standart == ["LTE", "NR"]

    assert freq == {
        "1800": [80, 160, 260],
        "2600": [80, 160, 260],
    }

def test_prepare_station_data_with_builders():
    station = ParsedStation(
        operator="BE_CLOUD",
        address="Уша",
        bsn_id="712242",
        standart_in_use=["LTE"],
        freq_in_use={
            "800": [60, 180, 300],
        },
        standart_builders=["LTE", "NR"],
        freq_builders={
            "1800": [300],
            "800": [60, 120],
        },
    )

    standart, freq = _prepare_station_data(
        station=station,
        is_builders=True,
    )

    assert standart == ["LTE", "NR"]

    assert freq == {
        "800": [60, 120, 180, 300],
        "1800": [300],
    }

def test_prepare_station_data_does_not_modify_station():
    station = ParsedStation(
        operator="BE_CLOUD",
        address="Уша",
        bsn_id="712242",
        standart_in_use=["LTE"],
        freq_in_use={
            "800": [60, 180, 300],
        },
        standart_builders=["NR"],
        freq_builders={
            "1800": [300],
        },
    )

    original_standart = station.standart_in_use.copy()
    original_freq = {
        frequency: azimuths.copy()
        for frequency, azimuths in station.freq_in_use.items()
    }

    _prepare_station_data(
        station=station,
        is_builders=False,
    )

    assert station.standart_in_use == original_standart
    assert station.freq_in_use == original_freq

from unittest.mock import Mock

from application.use_cases.generate_protocols_use_case import GenerateProtocolsUseCase
from application.models.source_data import SourceData

def test_generate_protocols_calls_work_generator():
    docx_port = Mock()
    use_case = GenerateProtocolsUseCase(docx_port=docx_port)

    data = SourceData(
        output_dir="output",
        prev_prot_dir="previous",
        bsn_data=[("BE_CLOUD", "712242")],
        start_protocol_number="10",
        protocol_date="15.12.2026",
        measurements_date="14.12.2026",
        job_title="Инженер",
        generate_work_protocols=True,
        generate_final_protocols=False,
        is_builders=False,
    )

    station = ParsedStation(
        operator="BE_CLOUD",
        address="Уша",
        bsn_id="712242",
        standart_in_use=["LTE"],
        freq_in_use={"800": [60, 180, 300]},
        standart_builders=["NR"],
        freq_builders={"1800": [300]},
    )

    use_case.execute(data=data, stations=[station])

    protocols = docx_port.generate_work_protocol.call_args.args[0]

    assert len(protocols) == 1

    protocol = protocols[0]

    assert protocol.operator == "BE_CLOUD"
    assert protocol.bsn_id == "712242"
    assert protocol.address == "Уша"

    assert protocol.standart == ["LTE"]
    assert protocol.freq == {
        "800": [60, 180, 300],
    }

    assert protocol.protocol_number == "10"
    assert protocol.protocol_date == "15.12.2026"
    assert protocol.measurements_date == "14.12.2026"
    assert protocol.job_title == "Инженер"

    docx_port.generate_work_protocol.assert_called_once()

    docx_port.generate_final_protocol.assert_not_called()

def test_generate_protocols_increments_protocol_numbers():
    docx_port = Mock()
    use_case = GenerateProtocolsUseCase(docx_port=docx_port)

    data = SourceData(
        output_dir="output",
        prev_prot_dir="previous",
        bsn_data=[
            ("BE_CLOUD", "712242"),
            ("A1", "704190"),
        ],
        start_protocol_number="10",
        protocol_date="15.12.2026",
        measurements_date="14.12.2026",
        job_title="Инженер",
        generate_work_protocols=True,
        generate_final_protocols=False,
        is_builders=False,
    )

    stations = [
        ParsedStation(
            operator="BE_CLOUD",
            address="Уша",
            bsn_id="712242",
            standart_in_use=["LTE"],
            freq_in_use={"800": [60, 180, 300]},
            standart_builders=[],
            freq_builders={},
        ),
        ParsedStation(
            operator="A1",
            address="Минск",
            bsn_id="704190",
            standart_in_use=["LTE", "NR"],
            freq_in_use={"1800": [80, 160, 260]},
            standart_builders=[],
            freq_builders={},
        ),
    ]

    use_case.execute(data=data, stations=stations)

    protocols = docx_port.generate_work_protocol.call_args.args[0]

    assert len(protocols) == 2
    assert protocols[0].protocol_number == "10"
    assert protocols[1].protocol_number == "11"

def test_generate_protocols_calls_both_generators():
    docx_port = Mock()
    use_case = GenerateProtocolsUseCase(docx_port=docx_port)

    data = SourceData(
        output_dir="output",
        prev_prot_dir="previous",
        bsn_data=[("BE_CLOUD", "712242")],
        start_protocol_number="10",
        protocol_date="15.12.2026",
        measurements_date="14.12.2026",
        temperature="22",
        humidity="50",
        job_title="Инженер",
        generate_work_protocols=True,
        generate_final_protocols=True,
        is_builders=True,
    )

    station = ParsedStation(
        operator="BE_CLOUD",
        address="Уша",
        bsn_id="712242",
        standart_in_use=["LTE"],
        freq_in_use={"800": [60, 180, 300]},
        standart_builders=["NR"],
        freq_builders={"1800": [300]},
    )

    use_case.execute(data=data, stations=[station])

    docx_port.generate_work_protocol.assert_called_once()
    docx_port.generate_final_protocol.assert_called_once()
    work_protocols = (
        docx_port.generate_work_protocol.call_args.args[0]
    )

    final_protocols = (
        docx_port.generate_final_protocol.call_args.args[0]
    )

    assert work_protocols == final_protocols

    protocol = work_protocols[0]

    assert protocol.standart == ["LTE", "NR"]

    assert protocol.freq == {
        "800": [60, 180, 300],
        "1800": [300],
    }

def test_generate_protocols_raises_error_when_stations_empty():
    docx_port = Mock()
    use_case = GenerateProtocolsUseCase(docx_port=docx_port)

    data = SourceData(
        output_dir="output",
        prev_prot_dir="previous",
        bsn_data=[("BE_CLOUD", "712242")],
        start_protocol_number="10",
        protocol_date="15.12.2026",
        measurements_date="14.12.2026",
        job_title="Инженер",
        generate_work_protocols=True,
        generate_final_protocols=False,
        is_builders=False,
    )

    with pytest.raises(ValueError, match="Нет данных базовых станций"):
        use_case.execute(data=data, stations=[])

    docx_port.generate_work_protocol.assert_not_called()
    docx_port.generate_final_protocol.assert_not_called()

