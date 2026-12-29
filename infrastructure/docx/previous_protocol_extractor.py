from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from zipfile import BadZipFile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from docx.oxml.ns import qn


@dataclass(frozen=True)
class ExtractedImage:
    """Image data extracted from a previous Word document."""

    content: bytes
    content_type: str
    width_emu: int | None = None
    height_emu: int | None = None


@dataclass(frozen=True)
class PreviousProtocolAssets:
    """Reusable content extracted from one previous protocol."""

    source_path: Path
    table_xml: bytes | None
    image: ExtractedImage | None


class PreviousProtocolExtractor:
    """Extract the last body table and the last embedded body image from DOCX."""

    def extract(self, path: Path) -> PreviousProtocolAssets:
        source_path = Path(path)

        if not source_path.is_file():
            raise FileNotFoundError(
                f"Previous-protocol file does not exist or is not a file: {source_path}"
            )

        try:
            document = Document(source_path)
        except (BadZipFile, PackageNotFoundError, KeyError, ValueError) as exc:
            raise ValueError(
                f"Cannot open previous-protocol DOCX file: {source_path}"
            ) from exc

        return PreviousProtocolAssets(
            source_path=source_path,
            table_xml=self._extract_last_table(document),
            image=self._extract_last_image(document),
        )

    @staticmethod
    def _extract_last_table(document) -> bytes | None:
        """Return the XML of the last top-level table in the main document body."""
        if not document.tables:
            return None

        return document.tables[-1]._tbl.xml.encode("utf-8")

    @staticmethod
    def _extract_last_image(document) -> ExtractedImage | None:
        """Return the last embedded DrawingML image in the main document body.

        The image is selected by its position in the document XML. Images in
        headers and footers are intentionally excluded; the protocol's
        situational plan is expected to be in the main document body.
        """
        blips = document.element.body.xpath(".//a:blip")

        for blip in reversed(blips):
            relationship_id = blip.get(qn("r:embed"))
            if not relationship_id:
                continue

            relationship = document.part.rels.get(relationship_id)
            if relationship is None or relationship.is_external:
                continue

            image_part = relationship.target_part
            content_type = getattr(image_part, "content_type", "")
            image_content = getattr(image_part, "blob", None)

            if not content_type.startswith("image/") or image_content is None:
                continue

            width_emu, height_emu = PreviousProtocolExtractor._get_image_size(blip)

            return ExtractedImage(
                content=bytes(image_content),
                content_type=content_type,
                width_emu=width_emu,
                height_emu=height_emu,
            )

        return None

    @staticmethod
    def _get_image_size(blip) -> tuple[int | None, int | None]:
        """Read the displayed image size from its inline or anchored drawing."""
        drawing = blip.getparent()
        drawing_tags = {qn("wp:inline"), qn("wp:anchor")}

        while drawing is not None and drawing.tag not in drawing_tags:
            drawing = drawing.getparent()

        if drawing is None:
            return None, None

        extent = drawing.find(qn("wp:extent"))
        if extent is None:
            return None, None

        width = extent.get("cx")
        height = extent.get("cy")

        return (
            int(width) if width is not None else None,
            int(height) if height is not None else None,
        )
