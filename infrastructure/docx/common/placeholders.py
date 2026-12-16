from datetime import date, datetime

from docx.text.paragraph import Paragraph

from domain.models.protocol_data import ProtocolData
from infrastructure.docx.common.protocol_utils import (
    get_frequencies,
)


def _format_value(value) -> str:
    """Преобразует значение в строку для DOCX."""

    if value is None:
        return ""

    if isinstance(value, (date, datetime)):
        return value.strftime("%d.%m.%Y")

    return str(value)


def get_protocol_placeholders(
    protocol: ProtocolData,
) -> dict[str, str]:
    """Формирует словарь маркеров и значений для протокола."""

    return {
        "{{НОМЕРБС}}": _format_value(protocol.bsn_id),
        "{{АДРЕСБС}}": _format_value(protocol.address),

        # Дополнительные маркеры для шаблонов:
        "{{НОМЕРПРОТОКОЛА}}": _format_value(protocol.number),
        "{{ДАТАПРОТОКОЛА}}": _format_value(protocol.protocol_date),
        "{{ДАТАИЗМЕРЕНИЙ}}": _format_value(protocol.measurements_date),
        "{{ДОЛЖНОСТЬ}}": _format_value(protocol.job_title),
        "{{ТЕМПЕРАТУРА}}": _format_value(protocol.temperature),
        "{{ВЛАЖНОСТЬ}}": _format_value(protocol.humidity),
        "{{СТАНДАРТЫ}}": "\n".join(protocol.standart),
        "{{ЧАСТОТЫ}}": ", ".join(get_frequencies(protocol)),
    }


def _replace_first(
    paragraph: Paragraph,
    marker: str,
    value: str,
) -> bool:
    """Заменяет первое вхождение маркера, в том числе между runs."""

    runs = paragraph.runs
    paragraph_text = "".join(run.text for run in runs)

    start = paragraph_text.find(marker)

    if start == -1:
        return False

    end = start + len(marker)

    start_index = None
    end_index = None

    start_offset = 0
    end_offset = 0

    position = 0

    for index, run in enumerate(runs):
        run_end = position + len(run.text)

        if (
            start_index is None
            and position <= start < run_end
        ):
            start_index = index
            start_offset = start - position

        if position < end <= run_end:
            end_index = index
            end_offset = end - position
            break

        position = run_end

    if start_index is None or end_index is None:
        return False

    if start_index == end_index:
        run = runs[start_index]

        run.text = (
            run.text[:start_offset]
            + value
            + run.text[end_offset:]
        )

    else:
        runs[start_index].text = (
            runs[start_index].text[:start_offset]
            + value
        )

        for index in range(start_index + 1, end_index):
            runs[index].text = ""

        runs[end_index].text = runs[end_index].text[end_offset:]

    return True


def replace_marker(
    paragraph: Paragraph,
    marker: str,
    value: str,
) -> None:
    """Заменяет все вхождения маркера в абзаце."""

    while marker in paragraph.text:
        if not _replace_first(paragraph, marker, value):
            break


def _iter_container_paragraphs(container):
    """Рекурсивно перебирает абзацы, включая вложенные таблицы."""

    seen = set()

    def walk(block):
        for paragraph in getattr(block, "paragraphs", []):
            paragraph_id = id(paragraph._p)

            if paragraph_id not in seen:
                seen.add(paragraph_id)
                yield paragraph

        for table in getattr(block, "tables", []):
            for row in table.rows:
                for cell in row.cells:
                    yield from walk(cell)

    yield from walk(container)


def iter_document_paragraphs(doc):
    """Перебирает абзацы основного документа и колонтитулов."""

    yield from _iter_container_paragraphs(doc)

    for section in doc.sections:
        for name in (
            "header",
            "footer",
            "first_page_header",
            "first_page_footer",
            "even_page_header",
            "even_page_footer",
        ):
            container = getattr(section, name, None)

            if container is not None:
                yield from _iter_container_paragraphs(container)


def replace_document_placeholders(
    doc,
    placeholders: dict[str, str],
) -> None:
    """Заменяет текстовые маркеры во всём DOCX."""

    for paragraph in iter_document_paragraphs(doc):
        for marker, value in placeholders.items():
            replace_marker(paragraph, marker, value)


def find_placeholder_paragraph(
    doc,
    marker: str,
) -> Paragraph:
    """Находит абзац с заданным маркером."""

    matches = [
        paragraph
        for paragraph in _iter_container_paragraphs(doc)
        if marker in paragraph.text
    ]

    if not matches:
        raise ValueError(
            f"В шаблоне не найден маркер {marker}"
        )

    if len(matches) > 1:
        raise ValueError(
            f"В шаблоне найдено несколько маркеров {marker}"
        )

    return matches[0]