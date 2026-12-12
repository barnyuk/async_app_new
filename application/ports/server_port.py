from typing import Protocol

from application.models.parsed_station import ParsedStation


class ServerPort(Protocol):
    async def fetch_info(self, bsn_data: list[tuple[str, str]]) -> list[ParsedStation]: ...
