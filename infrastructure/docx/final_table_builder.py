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
class FinalTableRow:
    """One physical data row in the six-column final measurement table."""

    description: str
    distance: str
    height: str
    frequency: str
    permissible_level: str
    measured_value: str


@dataclass(frozen=True)
class FinalTableData:
    """Prepared logical rows and mode information for a final protocol table."""

    rows: tuple[FinalTableRow, ...]
    point_count: int
    is_minsk: bool
    is_indor_mode: bool
    frequencies: tuple[str, ...]


class FinalTableBuilder:
    """Build the six-column fallback table for the final measurement protocol.

    This builder is used only when the previous protocol does not contain a
    reusable results table. If a previous table exists, the caller should pass
    that table to ``DocumentInserter`` instead of building a new one.

    The final table has one data row per measurement point. All frequency keys
    are displayed in the frequency cell, separated by ``/`` and a line break.
    Point count is based on the total number of azimuths, plus one base point
    and (outside the special indoor mode) one additional point for Minsk.
    """

    POINT_COUNT_INDOOR_MODE = 10
    POINT_PREFIX = "Точка"

    OUTDOOR_DESCRIPTION = "территория, прилегающая к антеннам"
    INDOOR_DESCRIPTION = "внутри здания"

    DISTANCE = ""
    OUTDOOR_HEIGHT = "2"
    INDOOR_HEIGHT = "1,7/1,0/0,5"
    PERMISSIBLE_LEVEL = "10"
    MEASURED_VALUE = "±"

    HEADERS = (
        "Описание точек измерения уровней ЭМП",
        "Ориентировочное расстояние, м",
        "Высота от опорной поверхности, м",
        "Частота (диапазон частот), МГц",
        "ПДУ, мкВт/см²",
        "Измеряемая величина ППЭ, мкВт/см²",
    )
    COLUMN_NUMBERS = ("1", "2", "3", "4", "5", "6")

    # The six widths fit the usable width of the supplied A1 final template
    # (A4 portrait, 6.693 inches between page margins).
    COLUMN_WIDTHS_INCHES = (2.18, 0.78, 0.82, 1.02, 0.62, 1.27)
    TABLE_WIDTH_INCHES = sum(COLUMN_WIDTHS_INCHES)

    # Join format follows the supplied table example: 1800/ (line break) 2600.
    MULTI_VALUE_SEPARATOR = "/\n"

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

    def build(
        self,
        freq: Mapping[str, Sequence[Real]],
        address: str,
    ) -> FinalTableData:
        """Prepare logical rows without modifying a Word document."""
        normalized_freq = self._validate_frequency_data(freq)
        if not isinstance(address, str):
            raise TypeError("address must be a string")

        is_minsk = self._is_minsk_address(address)
        is_indor_mode = self._is_indor_mode(normalized_freq)
        frequencies = tuple(normalized_freq)

        if is_indor_mode:
            point_count = self.POINT_COUNT_INDOOR_MODE
        else:
            total_azimuths = sum(len(azimuthes) for azimuthes in normalized_freq.values())
            point_count = 1 + total_azimuths + int(is_minsk)

        frequency_cell = self.MULTI_VALUE_SEPARATOR.join(frequencies)
        measured_value_cell = self.MULTI_VALUE_SEPARATOR.join(
            self.MEASURED_VALUE for _ in frequencies
        )

        rows: list[FinalTableRow] = []
        for point_number in range(1, point_count + 1):
            is_indoor_point = is_indor_mode or (is_minsk and point_number == point_count)
            point_type = self.INDOOR_DESCRIPTION if is_indoor_point else self.OUTDOOR_DESCRIPTION
            height = self.INDOOR_HEIGHT if is_indoor_point else self.OUTDOOR_HEIGHT

            rows.append(
                FinalTableRow(
                    description=f"{self.POINT_PREFIX} {point_number} {point_type}",
                    distance=self.DISTANCE,
                    height=height,
                    frequency=frequency_cell,
                    permissible_level=self.PERMISSIBLE_LEVEL,
                    measured_value=measured_value_cell,
                )
            )

        return FinalTableData(
            rows=tuple(rows),
            point_count=point_count,
            is_minsk=is_minsk,
            is_indor_mode=is_indor_mode,
            frequencies=frequencies,
        )

    def build_table_xml(self, data: FinalTableData) -> bytes:
        """Create a standalone six-column Word table and return its ``w:tbl`` XML."""
        if not isinstance(data, FinalTableData):
            raise TypeError("data must be FinalTableData")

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
            self._write_cell(table.cell(0, column_index), header, font_size=7.5, bold=False)
            self._write_cell(
                table.cell(1, column_index),
                self.COLUMN_NUMBERS[column_index],
                font_size=8,
                bold=False,
            )

        for row_index, row_data in enumerate(data.rows, start=2):
            values = (
                row_data.description,
                row_data.distance,
                row_data.height,
                row_data.frequency,
                row_data.permissible_level,
                row_data.measured_value,
            )
            for column_index, value in enumerate(values):
                self._write_cell(
                    table.cell(row_index, column_index),
                    value,
                    font_size=8,
                    bold=False,
                    alignment=(
                        WD_ALIGN_PARAGRAPH.LEFT
                        if column_index == 0
                        else WD_ALIGN_PARAGRAPH.CENTER
                    ),
                )

        # Repeat both header rows if the table continues onto another page.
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
                    element.set(qn("w:w"), "35")
                    element.set(qn("w:type"), "dxa")

    @staticmethod
    def _write_cell(
        cell,
        value: str,
        *,
        font_size: float,
        bold: bool,
        alignment=WD_ALIGN_PARAGRAPH.CENTER,
    ) -> None:
        cell.text = value
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for paragraph in cell.paragraphs:
            paragraph.alignment = alignment
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.line_spacing = 1.0
            for run in paragraph.runs:
                run.font.name = "Times New Roman"
                run.font.size = Pt(font_size)
                run.bold = bold
