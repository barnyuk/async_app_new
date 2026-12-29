from dataclasses import dataclass
from pathlib import Path

from domain.models.protocol_data import ProtocolData


@dataclass(frozen=True)
class ProtocolGenerationRequest:
    protocols: list[ProtocolData]

    output_dir: Path
    prev_prot_dir: Path

    generate_work_protocols: bool
    generate_final_protocols: bool
    is_builders: bool
