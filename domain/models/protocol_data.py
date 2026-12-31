from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class ProtocolData:
    address: str
    bsn_id: str
    operator: str
    standart_in_use: list[str]
    freq_in_use: dict[str, list[float]]

    standart_builders: list[str]
    freq_builders: dict[str, list[float]]
    protocol_number: str
    protocol_date: date
    measurements_date: date
    job_title: str
    temperature: str | None = None
    humidity: str | None = None
