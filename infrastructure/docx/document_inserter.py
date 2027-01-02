from __future__ import annotations

from io import BytesIO

from docx.document import Document as DocumentObject
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Emu, Pt
from docx.text.paragraph import Paragraph
from lxml.etree import XMLSyntaxError

from .previous_protocol_extractor import ExtractedImage, PreviousProtocolAssets


class DocumentInserter:
    TABLE_MARKER_SPACER_FONT_SIZE_PT = 8

    """Insert content extracted from a previous protocol into a DOCX document.

    This class does not search for or open the previous protocol. It only uses
    the already extracted assets supplied by the caller.
    """

    def append_previous_assets(
        self,
        document: DocumentObject,
        assets: PreviousProtocolAssets,
    ) -> None:
        """Append the extracted table and then the image to the document body.

        Missing assets are ignored. This is useful when no previous protocol,
        table, or image is available.
        """
        if assets.table_xml is not None:
            self.append_table(document, assets.table_xml)

        if assets.image is not None:
            self.append_image(document, assets.image)

    def append_table(self, document: DocumentObject, table_xml: bytes) -> None:
        """Append a copied Word table immediately before the final section properties."""
        table = self._parse_table(table_xml)
        document._body._body.insert_element_before(table, "w:sectPr")

    def replace_table_marker(
        self,
        document: DocumentObject,
        marker: str,
        table_xml: bytes,
    ) -> None:
        """Replace a paragraph containing only ``marker`` with a copied table.

        Requiring a dedicated marker paragraph prevents accidental loss of
        surrounding text or formatting.
        """
        paragraph = self._find_unique_paragraph(document, marker)
        if paragraph.text.strip() != marker:
            raise ValueError(
                f"Table marker {marker!r} must be the only text in its paragraph"
            )

        table = self._parse_table(table_xml)
        paragraph._p.addprevious(table)
        paragraph._p.getparent().remove(paragraph._p)
        self._insert_empty_paragraph_after_table(
            table,
            paragraph._parent,
            font_size_pt=self.TABLE_MARKER_SPACER_FONT_SIZE_PT,
        )

    def append_image(
        self,
        document: DocumentObject,
        image: ExtractedImage,
    ) -> None:
        """Append an image in a new paragraph, preserving its stored dimensions."""
        paragraph = document.add_paragraph()
        self._add_image_to_paragraph(paragraph, image)

    def insert_image_after_paragraph(
        self,
        document: DocumentObject,
        anchor_text: str,
        image: ExtractedImage,
    ) -> None:
        """Insert an image paragraph immediately after a uniquely matching paragraph.

        The anchor may contain additional text; it is matched as a substring.
        For the situational plan, ``anchor_text`` can be ``"Ситуационный план"``.
        """
        anchor = self._find_unique_paragraph(document, anchor_text)
        new_p = OxmlElement("w:p")
        anchor._p.addnext(new_p)
        image_paragraph = Paragraph(new_p, anchor._parent)
        self._add_image_to_paragraph(image_paragraph, image)

    @staticmethod
    def _insert_empty_paragraph_after_table(table, parent, *, font_size_pt: float) -> None:
        """Insert a visually empty paragraph with an exact font/line size."""
        paragraph_element = OxmlElement("w:p")
        table.addnext(paragraph_element)
        paragraph = Paragraph(paragraph_element, parent)
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = Pt(font_size_pt)

        # An empty run carries the requested font size without adding visible text.
        paragraph.add_run().font.size = Pt(font_size_pt)

    @staticmethod
    def _find_unique_paragraph(document: DocumentObject, text: str) -> Paragraph:
        if not text:
            raise ValueError("Search text must not be empty")

        matches = [paragraph for paragraph in document.paragraphs if text in paragraph.text]
        if not matches:
            raise ValueError(f"Cannot find paragraph containing {text!r}")
        if len(matches) > 1:
            raise ValueError(f"More than one paragraph contains {text!r}")

        return matches[0]

    @staticmethod
    def _parse_table(table_xml: bytes):
        try:
            table = parse_xml(table_xml)
        except (TypeError, ValueError, XMLSyntaxError) as exc:
            raise ValueError("Invalid table XML") from exc

        if table.tag != qn("w:tbl"):
            raise ValueError("Provided XML root is not a Word table (w:tbl)")

        return table

    @staticmethod
    def _add_image_to_paragraph(
        paragraph: Paragraph,
        image: ExtractedImage,
    ) -> None:
        if not image.content:
            raise ValueError("Image content must not be empty")
        if not image.content_type.startswith("image/"):
            raise ValueError(
                f"Unsupported image content type: {image.content_type!r}"
            )
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run()
        image_stream = BytesIO(image.content)

        if (
            image.width_emu is not None
            and image.height_emu is not None
            and image.width_emu > 0
            and image.height_emu > 0
        ):
            run.add_picture(
                image_stream,
                width=Emu(image.width_emu),
                height=Emu(image.height_emu),
            )
        else:
            # Let python-docx use the image's intrinsic dimensions when the
            # extractor could not determine the original displayed size.
            run.add_picture(image_stream)
