from pathlib import Path

from config.paths import TEMPLATES_DIR


def get_work_template(operator: str) -> Path:
    """Возвращает путь к шаблону рабочего протокола."""

    path = (
        TEMPLATES_DIR
        / f"{operator}_temp.docx"
    )

    if not path.is_file():
        raise FileNotFoundError(
            f"Не найден шаблон рабочего протокола: {path}"
        )

    return path


def get_final_template(operator: str) -> Path:
    """Возвращает путь к шаблону чистового протокола."""

    path = (
        TEMPLATES_DIR
        / f"{operator}.docx"
    )

    if not path.is_file():
        raise FileNotFoundError(
            f"Не найден шаблон чистового протокола: {path}"
        )

    return path