from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import re

from docx import Document
from docx.shared import Emu
from docx.oxml.ns import qn

from domain.models.protocol_data import ProtocolData


@dataclass(frozen=True)
class SourceImage:
    """Изображение, извлечённое из исходного DOCX."""

    data: bytes
    width: int | None = None
    height: int | None = None


def _sanitize_filename_part(value: object) -> str:
    return re.sub(r"[^\w.-]", "_", str(value))


def find_latest_source_docx(
    prev_prot_dir: Path,
    protocol: ProtocolData,
) -> Path:
    """Находит самый свежий подходящий исходный DOCX."""

    if not prev_prot_dir.is_dir():
        raise NotADirectoryError(
            f"Каталог исходных протоколов не найден: {prev_prot_dir}"
        )

    bsn_id = _sanitize_filename_part(protocol.bsn_id).casefold()
    operator = _sanitize_filename_part(protocol.operator).casefold()

    suffixes = (
        f"_{bsn_id}_{operator}",
        f"_{operator}_{bsn_id}",
    )

    matches = []

    for path in prev_prot_dir.iterdir():

        if not path.is_file() or path.suffix.casefold() != ".docx":
            continue

        filename = path.stem.strip().casefold()

        for suffix in suffixes:
            if filename.endswith(suffix):
                prefix = filename[:-len(suffix)].rstrip("_ -")

                if prefix:
                    matches.append(path)

                break

    if not matches:
        raise FileNotFoundError(
            f"Не найден исходный протокол для "
            f"БС {protocol.bsn_id}, оператор {protocol.operator} "
            f"в каталоге {prev_prot_dir}"
        )

    return max(
        matches,
        key=lambda path: path.stat().st_mtime_ns,
    )


def load_source_images(
    prev_prot_dir: Path,
    protocol: ProtocolData,
) -> tuple[SourceImage, ...]:
    """Находит исходный DOCX и извлекает из него изображения."""

    source_path = find_latest_source_docx(
        prev_prot_dir,
        protocol,
    )

    source_doc = Document(source_path)
    images = []

    for blip in source_doc.part.element.body.xpath(".//a:blip"):

        relationship_id = blip.get(qn("r:embed"))

        if not relationship_id:
            continue

        image_part = source_doc.part.related_parts.get(
            relationship_id
        )

        if image_part is None:
            continue

        width = None
        height = None

        element = blip

        while (
            element is not None
            and element.tag not in (
                qn("wp:inline"),
                qn("wp:anchor"),
            )
        ):
            element = element.getparent()

        if element is not None:
            extent = element.find(qn("wp:extent"))

            if extent is not None:
                cx = extent.get("cx")
                cy = extent.get("cy")

                if cx and cy:
                    width = int(cx)
                    height = int(cy)

        images.append(
            SourceImage(
                data=image_part.blob,
                width=width,
                height=height,
            )
        )

    if not images:
        raise ValueError(
            f"В исходном документе отсутствуют изображения: {source_path}"
        )

    return tuple(images)


def append_source_images(
    doc,
    images: tuple[SourceImage, ...],
) -> None:
    """Вставляет предварительно загруженные изображения в конец документа."""

    for image in images:

        kwargs = {}

        if image.width is not None:
            kwargs["width"] = Emu(image.width)

        if image.height is not None:
            kwargs["height"] = Emu(image.height)

        doc.add_picture(
            BytesIO(image.data),
            **kwargs,
        )