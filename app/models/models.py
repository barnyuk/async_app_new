from dataclasses import dataclass


@dataclass(frozen=True)
class ProtocolData:
    address: str
    bsn_id: str
    operator: str

    standart: list[str]
    freq: dict[str, list[float]]

    protocol_number: str
    protocol_date: str
    measurements_date: str
    job_title: str

    temperature: str | None = None
    humidity: str | None = None