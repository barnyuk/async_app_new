from pathlib import Path

from application.ports.docx_port import DocxPort
from application.models.protocol_generation_request import ProtocolGenerationRequest
from infrastructure.docx.common.source_image import (
    load_source_images,
)
from infrastructure.docx.final_protocol.generator import (
    generate_final_protocol as create_final_protocol,
)
from infrastructure.docx.work_protocol.generator import (
    generate_work_protocol as create_work_protocol,
)


class DocxAdapter(DocxPort):
    def generate_protocols(
        self,
        request: ProtocolGenerationRequest,
    ) -> None:
        """Создаёт рабочие и/или чистовые протоколы."""

        if not (request.generate_work_protocols or request.generate_final_protocols):
            return

        for protocol in request.protocols:

            source_images = load_source_images(
                request.prev_prot_dir,
                protocol,
            )

            if request.generate_work_protocols:
                create_work_protocol(
                    protocol,
                    request.output_dir,
                    source_images,
                )

            if request.generate_final_protocols:
                create_final_protocol(
                    protocol,
                    request.output_dir,
                    source_images,
                )
