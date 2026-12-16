from pathlib import Path

from docx import Document

from domain.models.protocol_data import ProtocolData

from infrastructure.docx.templates import get_final_template

from infrastructure.docx.common.placeholders import (
    get_protocol_placeholders,
    replace_document_placeholders,
    find_placeholder_paragraph,
)

from infrastructure.docx.common.output_utils import (
    get_final_output_path,
)

from infrastructure.docx.common.source_image import (
    SourceImage,
    append_source_images,
)

from infrastructure.docx.final_protocol.table_builder import (
    build_final_table,
)


def generate_final_protocol(
    protocol: ProtocolData,
    output_dir: Path,
    source_images: tuple[SourceImage, ...],
) -> None:
    """Создаёт и сохраняет чистовой протокол."""

    # 1. Получаем шаблон по оператору
    template_path = get_final_template(protocol.operator)

    # 2. Открываем шаблон
    doc = Document(template_path)

    # 3. Заполняем текстовые маркеры
    placeholders = get_protocol_placeholders(protocol)

    replace_document_placeholders(
        doc,
        placeholders,
    )

    # 4. Находим место вставки чистовой таблицы
    paragraph = find_placeholder_paragraph(
        doc,
        "{{ЧИСТОВАЯТАБЛИЦА}}",
    )

    # 5. Формируем чистовую таблицу
    build_final_table(
        doc,
        protocol,
        paragraph,
    )

    # 6. Добавляем изображения в конец документа
    append_source_images(
        doc,
        source_images,
    )

    # 7. Сохраняем документ
    output_path = get_final_output_path(
        output_dir,
        protocol,
    )

    doc.save(output_path)