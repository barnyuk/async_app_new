from pathlib import Path

import pytest

from infrastructure.docx.document_inserter import DocumentInserter
from infrastructure.docx.docx_adapter import DocxAdapter
from infrastructure.docx.final_table_builder import FinalTableBuilder
from infrastructure.docx.marker_replacer import MarkerReplacer
from infrastructure.docx.previous_protocol_extractor import (
    PreviousProtocolExtractor,
)
from infrastructure.docx.previous_protocol_finder import (
    PreviousProtocolFinder,
)
from infrastructure.docx.protocol_marker_builder import (
    ProtocolMarkerBuilder,
)
from infrastructure.docx.template_resolver import TemplateResolver
from infrastructure.docx.work_table_builder import WorkTableBuilder


@pytest.fixture
def docx_adapter() -> DocxAdapter:
    project_root = Path(__file__).resolve().parents[3]

    return DocxAdapter(
        template_resolver=TemplateResolver(
            templates_dir=project_root / "templates",
        ),
        previous_protocol_finder=PreviousProtocolFinder(),
        previous_protocol_extractor=PreviousProtocolExtractor(),
        marker_replacer=MarkerReplacer(),
        marker_builder=ProtocolMarkerBuilder(),
        document_inserter=DocumentInserter(),
        work_table_builder=WorkTableBuilder(
            indor_azimuthes=(),
        ),
        final_table_builder=FinalTableBuilder(
            indor_azimuthes=(),
        ),
    )
