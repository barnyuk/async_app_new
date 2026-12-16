from typing import Protocol
from pathlib import Path
from domain.models.protocol_data import ProtocolData



class DocxPort(Protocol):
    def generate_work_protocol(
            self,
            protocols: list[ProtocolData],
            output_dir: Path,
            prev_prot_dir: Path
    ) -> None:
        ...

    def generate_final_protocol(
            self,
            protocols: list[ProtocolData],
            output_dir: Path,
            prev_prot_dir: Path
    ) -> None:
        ...