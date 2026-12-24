from pathlib import Path

from application.models.parsed_station import ParsedStation
from application.models.source_data import SourceData
from application.ports.docx_port import DocxPort
from domain.models.protocol_data import ProtocolData




class GenerateProtocolsUseCase:
    def __init__(self, docx_port: DocxPort):
        self.docx_port = docx_port

    def execute(self, data: SourceData, stations: list[ParsedStation]) -> None:

        if not stations:
            raise ValueError("Нет данных базовых станций для формирования протоколов")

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
                standart_in_use=station.standart_in_use,
                freq_in_use=station.freq_in_use,
                standart_builders=station.standart_builders,
                freq_builders=station.freq_builders,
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
            protocols=protocols,
            output_dir=output_dir,
            prev_prot_dir=prev_prot_dir,
            generate_work_protocols=data.generate_work_protocols,
            generate_final_protocols=data.generate_final_protocols,
            is_builders=data.is_builders
        )
