from pathlib import Path

from domain.models.protocol_data import ProtocolData
from application.ports.docx_port import DocxPort

from infrastructure.docx.common.source_image import (
    load_source_images,
)

from infrastructure.docx.work_protocol.generator import (
    generate_work_protocol as create_work_protocol,
)

from infrastructure.docx.final_protocol.generator import (
    generate_final_protocol as create_final_protocol,
)


class DocxAdapter(DocxPort):

    def generate_protocols(
        self,
        protocols: list[ProtocolData],
        output_dir: Path,
        prev_prot_dir: Path,
        *,
        generate_work_protocols: bool,
        generate_final_protocols: bool,
    ) -> None:
        """Создаёт рабочие и/или чистовые протоколы."""

        if not (
            generate_work_protocols
            or generate_final_protocols
        ):
            return

        for protocol in protocols:

            # Один раз находим исходный документ
            # и извлекаем все изображения для этой БС.
            source_images = load_source_images(
                prev_prot_dir,
                protocol,
            )

            # Генерируем рабочий протокол.
            if generate_work_protocols:
                create_work_protocol(
                    protocol,
                    output_dir,
                    source_images,
                )

            # Генерируем чистовой протокол.
            if generate_final_protocols:
                create_final_protocol(
                    protocol,
                    output_dir,
                    source_images,
                )