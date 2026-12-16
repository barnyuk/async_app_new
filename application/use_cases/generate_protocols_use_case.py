from pathlib import Path

from application.models.source_data import SourceData
from application.models.parsed_station import ParsedStation
from application.ports.docx_port import DocxPort
from domain.models.protocol_data import ProtocolData
from infrastructure.docx.final_protocol.generator import generate_final_protocol


def _prepare_station_data(
    station: ParsedStation,
    is_builders: bool,
) -> tuple[list[str], dict[str, list[float]]]:

    if not is_builders:
        return (
            station.standart_in_use.copy(),
            {
                frequency: azimuths.copy()
                for frequency, azimuths in station.freq_in_use.items()
            },
        )

    # Объединяем стандарты и удаляем дубликаты
    standart = sorted(
        set(station.standart_in_use)
        | set(station.standart_builders)
    )

    # Объединяем частоты и азимуты
    merged_freq: dict[str, set[float]] = {}

    for freq_data in (
        station.freq_in_use,
        station.freq_builders,
    ):
        for frequency, azimuths in freq_data.items():
            merged_freq.setdefault(frequency, set()).update(azimuths)

    freq = {
        frequency: sorted(merged_freq[frequency])
        for frequency in sorted(merged_freq)
    }

    return standart, freq


class GenerateProtocolsUseCase:

    def __init__(self, docx_port: DocxPort):
        self.docx_port = docx_port

    def execute(
        self,
        data: SourceData,
        stations: list[ParsedStation]
    ) -> None:

        if not stations:
            raise ValueError(
                "Нет данных базовых станций для формирования протоколов"
            )

        protocols = []
        number = int(data.start_protocol_number)

        for station in stations:
            standart, freq = _prepare_station_data(
                station=station,
                is_builders=data.is_builders,
            )

            protocol = ProtocolData(
                address=station.address,
                bsn_id=station.bsn_id,
                operator=station.operator,
                standart=standart,
                freq=freq,
                protocol_number=str(number),
                protocol_date=data.protocol_date,
                measurements_date=data.measurements_date,
                job_title=data.job_title,
                temperature=data.temperature,
                humidity=data.humidity,
            )

            protocols.append(protocol)
            number += 1

        output_dir, prev_prot_dir = Path(data.output_dir), Path(data.prev_prot_dir)

        self.docx_port.generate_protocols(
            self,
            protocols=protocols,
            output_dir=output_dir,
            prev_prot_dir=prev_prot_dir,
            generate_work_protocols=data.generate_work_protocols,
            generate_final_protocols=data.generate_final_protocols
        )
