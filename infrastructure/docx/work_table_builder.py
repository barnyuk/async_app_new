from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
import math
from numbers import Real
import re

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt


@dataclass(frozen=True)
class WorkTableRow:
    """One physical row in the work-protocol measurement table."""

    point_number: str
    point_name: str
    distance: str
    frequency: str
    measurement: str


@dataclass(frozen=True)
class WorkTableData:
    """Prepared rows and mode information for a work-protocol table."""

    rows: tuple[WorkTableRow, ...]
    point_count: int
    is_minsk: bool
    is_indor_mode: bool
    frequencies: tuple[str, ...]


class WorkTableBuilder:
    """Build the five-column measurement table used in work protocols.

    ``indor_azimuthes`` must be supplied from the application's existing
    ``INDOR_AZIMUTHES`` constant. It is intentionally injected instead of
    duplicated here, so the generator and the rest of the application use the
    same set of indoor azimuth values.

    Point-count rules:
      * indoor special mode: exactly 10 points;
      * otherwise: 1 + total number of azimuths + one extra point for Minsk.

    Each point gets one physical data row per frequency key. The point number,
    point name and distance are written only in the first frequency row of the
    point group. The fifth column is the constant ``/ /``.
    """

    POINT_COUNT_INDOOR_MODE = 10
    POINT_PREFIX = "Т"
    MEASUREMENT_VALUE = "/ /"

    HEADERS = (
        "№\nп/п",
        "Наименование места измерений\n(географические координаты)",
        "Ориентировочное расстояние, м",
        "Частота, МГц\n(диапазон частот)",
        "Измеряемая величина, размерность\n"
        "(Напряжённость электромагнитного поля, дБмкВ "
        "(ППЭ, мкВт/см²))",
    )

    COLUMN_NUMBERS = ("1", "2", "3", "4", "5")
    COLUMN_WIDTHS_INCHES = (0.40, 2.15, 1.10, 0.90, 1.95)
    TABLE_WIDTH_INCHES = sum(COLUMN_WIDTHS_INCHES)

    _MINSK_PATTERN = re.compile(r"(?<![\w])минск(?![\w])", re.IGNORECASE)

    def __init__(self, indor_azimuthes: Iterable[Real]) -> None:
        try:
            indoor_values = frozenset(indor_azimuthes)
        except TypeError as exc:
            raise TypeError("indor_azimuthes must be an iterable of numbers") from exc

        for value in indoor_values:
            if isinstance(value, bool) or not isinstance(value, Real):
                raise TypeError("indor_azimuthes must contain only numeric values")
            if not math.isfinite(float(value)):
                raise ValueError("indor_azimuthes must contain only finite values")

        self._indor_azimuthes = indoor_values

    def build(self, freq: Mapping[str, Sequence[Real]], address: str) -> WorkTableData:
        """Prepare logical rows for the Word table without modifying a document."""
        normalized_freq = self._validate_frequency_data(freq)
        if not isinstance(address, str):
            raise TypeError("address must be a string")

        is_minsk = self._is_minsk_address(address)
        is_indor_mode = self._is_indor_mode(normalized_freq)

        if is_indor_mode:
            point_count = self.POINT_COUNT_INDOOR_MODE
        else:
            azimuth_count = sum(len(azimuthes) for azimuthes in normalized_freq.values())
            point_count = 1 + azimuth_count + int(is_minsk)

        frequency_names = tuple(normalized_freq.keys())
        rows: list[WorkTableRow] = []

        for point_index in range(1, point_count + 1):
            point_name = f"{self.POINT_PREFIX}{point_index}"
            for frequency_index, frequency in enumerate(frequency_names):
                first_frequency_row = frequency_index == 0
                rows.append(
                    WorkTableRow(
                        point_number=str(point_index) if first_frequency_row else "",
                        point_name=point_name if first_frequency_row else "",
                        distance="",
                        frequency=frequency,
                        measurement=self.MEASUREMENT_VALUE,
                    )
                )

        return WorkTableData(
            rows=tuple(rows),
            point_count=point_count,
            is_minsk=is_minsk,
            is_indor_mode=is_indor_mode,
            frequencies=frequency_names,
        )

    def build_table_xml(self, data: WorkTableData) -> bytes:
        """Create a standalone Word table and return its ``w:tbl`` XML.

        The XML can be passed directly to ``DocumentInserter.replace_table_marker``
        for insertion at ``{{work_table}}``. The table uses direct formatting and
        the built-in Table Grid style so it can be copied into the real template.
        """
        if not isinstance(data, WorkTableData):
            raise TypeError("data must be WorkTableData")

        temporary_document = Document()
        table = temporary_document.add_table(
            rows=2 + len(data.rows),
            cols=len(self.HEADERS),
        )
        table.style = "Table Grid"
        table.autofit = False
        self._set_table_width_and_layout(table)
        self._set_table_borders(table)
        self._set_cell_margins(table)

        for column_index, header in enumerate(self.HEADERS):
            self._write_cell(
                table.cell(0, column_index),
                header,
                font_size=8.5,
                bold=False,
            )
            self._write_cell(
                table.cell(1, column_index),
                self.COLUMN_NUMBERS[column_index],
                font_size=9,
                bold=False,
            )

        for row_index, row_data in enumerate(data.rows, start=2):
            values = (
                row_data.point_number,
                row_data.point_name,
                row_data.distance,
                row_data.frequency,
                row_data.measurement,
            )
            for column_index, value in enumerate(values):
                self._write_cell(
                    table.cell(row_index, column_index),
                    value,
                    font_size=9,
                    bold=False,
                )

        # Mark the two heading rows as repeating rows if the table continues
        # onto another page.
        for row in table.rows[:2]:
            row_properties = row._tr.get_or_add_trPr()
            repeat = OxmlElement("w:tblHeader")
            repeat.set(qn("w:val"), "true")
            row_properties.append(repeat)

        return table._tbl.xml.encode("utf-8")

    @classmethod
    def _validate_frequency_data(
        cls,
        freq: Mapping[str, Sequence[Real]],
    ) -> dict[str, tuple[Real, ...]]:
        if not isinstance(freq, Mapping):
            raise TypeError("freq must be a mapping of frequency to azimuths")
        if not freq:
            raise ValueError("freq must contain at least one frequency")

        normalized: dict[str, tuple[Real, ...]] = {}
        for frequency, azimuthes in freq.items():
            if not isinstance(frequency, str) or not frequency.strip():
                raise ValueError("frequency keys must be non-empty strings")
            if isinstance(azimuthes, (str, bytes)) or not isinstance(azimuthes, Sequence):
                raise TypeError(
                    f"azimuths for frequency {frequency!r} must be a sequence of numbers"
                )

            values = tuple(azimuthes)
            if not values:
                raise ValueError(
                    f"at least one azimuth is required for frequency {frequency!r}"
                )
            for value in values:
                if isinstance(value, bool) or not isinstance(value, Real):
                    raise TypeError(
                        f"azimuths for frequency {frequency!r} must be numeric"
                    )
                if not math.isfinite(float(value)):
                    raise ValueError(
                        f"azimuths for frequency {frequency!r} must be finite"
                    )

            normalized[frequency] = values

        return normalized

    def _is_indor_mode(self, freq: Mapping[str, Sequence[Real]]) -> bool:
        return bool(freq) and all(
            len(azimuthes) == 1 and azimuthes[0] in self._indor_azimuthes
            for azimuthes in freq.values()
        )

    @classmethod
    def _is_minsk_address(cls, address: str) -> bool:
        return cls._MINSK_PATTERN.search(address) is not None

    @classmethod
    def _set_table_width_and_layout(cls, table) -> None:
        table.autofit = False
        for column, width in zip(table.columns, cls.COLUMN_WIDTHS_INCHES, strict=False):
            column.width = Inches(width)
            for cell in column.cells:
                cell.width = Inches(width)

        table_properties = table._tbl.tblPr
        layout = table_properties.find(qn("w:tblLayout"))
        if layout is None:
            layout = OxmlElement("w:tblLayout")
            table_properties.append(layout)
        layout.set(qn("w:type"), "fixed")

        table_width = table_properties.find(qn("w:tblW"))
        if table_width is None:
            table_width = OxmlElement("w:tblW")
            table_properties.append(table_width)
        table_width.set(qn("w:w"), str(round(cls.TABLE_WIDTH_INCHES * 1440)))
        table_width.set(qn("w:type"), "dxa")

    @staticmethod
    def _set_table_borders(table) -> None:
        table_properties = table._tbl.tblPr
        borders = table_properties.find(qn("w:tblBorders"))
        if borders is None:
            borders = OxmlElement("w:tblBorders")
            table_properties.append(borders)

        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            tag = qn(f"w:{edge}")
            element = borders.find(tag)
            if element is None:
                element = OxmlElement(f"w:{edge}")
                borders.append(element)
            element.set(qn("w:val"), "single")
            element.set(qn("w:sz"), "4")
            element.set(qn("w:space"), "0")
            element.set(qn("w:color"), "000000")

    @staticmethod
    def _set_cell_margins(table) -> None:
        for row in table.rows:
            for cell in row.cells:
                cell_properties = cell._tc.get_or_add_tcPr()
                margins = cell_properties.first_child_found_in("w:tcMar")
                if margins is None:
                    margins = OxmlElement("w:tcMar")
                    cell_properties.append(margins)

                for edge in ("top", "left", "bottom", "right"):
                    tag = qn(f"w:{edge}")
                    element = margins.find(tag)
                    if element is None:
                        element = OxmlElement(f"w:{edge}")
                        margins.append(element)
                    element.set(qn("w:w"), "40")
                    element.set(qn("w:type"), "dxa")

    @staticmethod
    def _write_cell(cell, value: str, *, font_size: float, bold: bool) -> None:
        cell.text = value
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.line_spacing = 1.0
            for run in paragraph.runs:
                run.font.name = "Times New Roman"
                run.font.size = Pt(font_size)
                run.bold = bold
