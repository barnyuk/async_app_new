from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt


def set_table_borders(table) -> None:
    tbl_pr = table._tbl.tblPr

    existing = tbl_pr.find(qn("w:tblBorders"))

    if existing is not None:
        tbl_pr.remove(existing)

    tbl_borders = OxmlElement("w:tblBorders")

    for name in (
        "top",
        "left",
        "bottom",
        "right",
        "insideH",
        "insideV",
    ):
        border = OxmlElement(f"w:{name}")
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), "4")
        border.set(qn("w:space"), "0")
        border.set(qn("w:color"), "000000")

        tbl_borders.append(border)

    tbl_pr.append(tbl_borders)


def insert_table(table, paragraph) -> None:
    paragraph._p.addprevious(table._tbl)
    paragraph.text = ""


def fill_table(
    table,
    matrix,
    col_widths=None,
    center_cols=(),
    font_size=10,
) -> None:

    for row_index, row_data in enumerate(matrix):
        row = table.rows[row_index]

        for col_idx, text in enumerate(row_data):
            cell = row.cells[col_idx]

            if col_widths:
                cell.width = col_widths[col_idx]

            cell.text = str(text)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

            for paragraph in cell.paragraphs:
                if col_idx in center_cols:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

                for run in paragraph.runs:
                    run.font.size = Pt(font_size)
                    run.font.name = "Times New Roman"
