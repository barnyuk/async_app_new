from typing import Protocol

from application.models.protocol_generation_request import ProtocolGenerationRequest



class DocxPort(Protocol):
    def generate_protocols(
        self,
        request: ProtocolGenerationRequest,
    ) -> None: ...
