from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from docx.document import Document as DocumentObject
from docx.text.paragraph import Paragraph
from docx.text.run import Run


@dataclass(frozen=True)
class _RunRange:
    run: Run
    start: int
    end: int


class MarkerReplacer:
    """Replace text markers in a DOCX while preserving surrounding run formatting.

    Markers may be split across several Word runs. Replacement text inherits
    the formatting of the run containing the first character of the marker.
    Text before and after the marker remains in its original runs.

    The replacer processes the document body (including table cells and nested
    tables) and all section headers/footers, including first-page and even-page
    variants. It does not modify footnotes, endnotes, or comments because
    python-docx does not expose those parts through its normal document model.
    """

    def replace_markers(
        self,
        document: DocumentObject,
        replacements: Mapping[str, str],
    ) -> int:
        """Replace every occurrence of each marker and return the count.

        Missing markers are ignored. Empty marker keys and non-string
        replacement values are rejected to prevent accidental broad changes.
        When replacement keys overlap, the longest matching marker wins.
        """
        self._validate_replacements(replacements)
        if not replacements:
            return 0

        total_replacements = 0
        for paragraph in self._iter_document_paragraphs(document):
            total_replacements += self._replace_in_paragraph(
                paragraph,
                replacements,
            )

        return total_replacements

    @staticmethod
    def _validate_replacements(replacements: Mapping[str, str]) -> None:
        for marker, value in replacements.items():
            if not isinstance(marker, str) or not marker:
                raise ValueError("Marker keys must be non-empty strings")
            if not isinstance(value, str):
                raise TypeError(
                    f"Replacement for marker {marker!r} must be a string"
                )

    @classmethod
    def _iter_document_paragraphs(
        cls,
        document: DocumentObject,
    ) -> Sequence[Paragraph]:
        """Collect paragraphs from the body and unique header/footer parts."""
        paragraphs: list[Paragraph] = []
        cls._append_paragraphs_from_container(document, paragraphs)

        processed_parts: set[int] = set()
        for section in document.sections:
            for attribute in (
                "header",
                "first_page_header",
                "even_page_header",
                "footer",
                "first_page_footer",
                "even_page_footer",
            ):
                container = getattr(section, attribute)
                part_identity = id(container.part)
                if part_identity in processed_parts:
                    continue

                processed_parts.add(part_identity)
                cls._append_paragraphs_from_container(container, paragraphs)

        return paragraphs

    @staticmethod
    def _append_paragraphs_from_container(container, output: list[Paragraph]) -> None:
        """Append all Word paragraphs under a document/header/footer container.

        Searching the XML for ``w:p`` also includes paragraphs inside tables,
        nested tables, and Word text boxes. Wrapping them with the container is
        sufficient for run-level text replacement and keeps access to the part.
        """
        root = container._element
        for paragraph_element in root.xpath(".//w:p"):
            output.append(Paragraph(paragraph_element, container))

    @classmethod
    def _replace_in_paragraph(
        cls,
        paragraph: Paragraph,
        replacements: Mapping[str, str],
    ) -> int:
        runs = [Run(run_element, paragraph) for run_element in paragraph._p.xpath(".//w:r")]
        if not runs:
            return 0

        paragraph_text = "".join(run.text for run in runs)
        matches = cls._find_matches(paragraph_text, replacements)
        if not matches:
            return 0

        # Replace from right to left so original character offsets stay valid.
        for start, end, replacement in reversed(matches):
            cls._replace_run_range(runs, start, end, replacement)

        return len(matches)

    @staticmethod
    def _find_matches(
        text: str,
        replacements: Mapping[str, str],
    ) -> list[tuple[int, int, str]]:
        """Find non-overlapping markers, preferring the longest at each offset."""
        markers = sorted(replacements, key=len, reverse=True)
        matches: list[tuple[int, int, str]] = []
        position = 0

        while position < len(text):
            matched_marker = next(
                (marker for marker in markers if text.startswith(marker, position)),
                None,
            )
            if matched_marker is None:
                position += 1
                continue

            end = position + len(matched_marker)
            matches.append((position, end, replacements[matched_marker]))
            position = end

        return matches

    @classmethod
    def _replace_run_range(
        cls,
        runs: Sequence[Run],
        start: int,
        end: int,
        replacement: str,
    ) -> None:
        """Replace a character range across one or more runs."""
        run_ranges: list[_RunRange] = []
        cursor = 0
        for run in runs:
            text = run.text
            run_end = cursor + len(text)
            if run_end > cursor:
                run_ranges.append(_RunRange(run=run, start=cursor, end=run_end))
            cursor = run_end

        start_range = next(
            (item for item in run_ranges if item.start <= start < item.end),
            None,
        )
        end_range = next(
            (item for item in run_ranges if item.start < end <= item.end),
            None,
        )
        if start_range is None or end_range is None:
            # This should not happen because matches were found in the
            # concatenated run text. Raise instead of silently corrupting text.
            raise RuntimeError("Could not map marker text offsets to Word runs")

        first_run = start_range.run
        last_run = end_range.run
        first_text = first_run.text
        last_text = last_run.text
        start_offset = start - start_range.start
        end_offset = end - end_range.start

        if first_run is last_run:
            first_run.text = (
                first_text[:start_offset]
                + replacement
                + first_text[end_offset:]
            )
            return

        first_run.text = first_text[:start_offset] + replacement

        start_index = runs.index(first_run)
        end_index = runs.index(last_run)
        for run in runs[start_index + 1:end_index]:
            run.text = ""

        last_run.text = last_text[end_offset:]
