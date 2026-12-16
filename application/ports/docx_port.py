from typing import Protocol
from pathlib import Path
from domain.models.protocol_data import ProtocolData



class DocxPort(Protocol):
    def generate_protocols(
            self,
            protocols: list[ProtocolData],
            output_dir: Path,
            prev_prot_dir: Path,
            *,
            generate_work_protocols: bool,
            generate_final_protocols: bool,
    ) -> None:
        ...