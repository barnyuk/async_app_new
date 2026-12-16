import re
from pathlib import Path

from domain.models.protocol_data import ProtocolData

from infrastructure.docx.common.constants import PREFIX


def _sanitize_filename_part(value: object) -> str:
    """Удаляет недопустимые символы из части имени файла."""
    return re.sub(r"[^\w.-]", "_", str(value))


def _build_output_path(
    output_dir: Path,
    protocol: ProtocolData,
    prefix: str = "",
) -> Path:
    """Формирует путь сохранения протокола."""

    output_dir.mkdir(parents=True, exist_ok=True)

    filename_parts = [
        _sanitize_filename_part(protocol.protocol_number),
        _sanitize_filename_part(protocol.bsn_id),
        _sanitize_filename_part(protocol.operator),
    ]

    filename = f"{prefix}{'_'.join(filename_parts)}.docx"

    return output_dir / filename


def get_final_output_path(
    output_dir: Path,
    protocol: ProtocolData,
) -> Path:
    return _build_output_path(output_dir, protocol)


def get_work_output_path(
    output_dir: Path,
    protocol: ProtocolData,
) -> Path:
    return _build_output_path(
        output_dir,
        protocol,
        prefix=PREFIX,
    )