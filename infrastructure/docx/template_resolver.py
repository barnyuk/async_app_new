"""Resolve operator-specific Word templates for work and final protocols."""

from enum import StrEnum
from pathlib import Path
import re


class ProtocolTemplateType(StrEnum):
    """Subdirectories containing a particular kind of protocol template."""

    WORK = "work"
    FINAL = "final"

    # Backwards-compatible alias for the previous name used by the project.
    MEASUREMENTS = "final"


class TemplateResolver:
    """Resolve ``templates/<type>/<operator>.docx`` paths.

    Expected directory layout::

        templates/
            work/
                A1.docx
                BE_CLOUD.docx
                BEST.docx
            final/
                A1.docx
                BE_CLOUD.docx
                BEST.docx

    The operator is required for both template types. The resolver only
    constructs and validates the path; it does not open or modify the DOCX.
    """

    TEMPLATE_FILENAME_PATTERN = "{operator}.docx"
    _OPERATOR_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*\Z")

    def __init__(self, templates_dir: Path) -> None:
        self._templates_dir = Path(templates_dir)

    def resolve(
        self,
        template_type: ProtocolTemplateType,
        operator: str,
    ) -> Path:
        """Return the path to the selected operator-specific template.

        Raises:
            ValueError: for an unsupported template type or invalid operator.
            NotADirectoryError: if the templates root or selected subdirectory
                does not exist or is not a directory.
            FileNotFoundError: if the selected DOCX template does not exist.
        """
        if not isinstance(template_type, ProtocolTemplateType):
            raise ValueError(f"Unsupported protocol template type: {template_type!r}")

        self._validate_operator(operator)

        if not self._templates_dir.is_dir():
            raise NotADirectoryError(
                "Templates directory does not exist or is not a directory: "
                f"{self._templates_dir}"
            )

        type_directory = self._templates_dir / template_type.value
        if not type_directory.is_dir():
            raise NotADirectoryError(
                "Protocol template directory does not exist or is not a directory: "
                f"{type_directory}"
            )

        template_path = type_directory / self.TEMPLATE_FILENAME_PATTERN.format(
            operator=operator
        )
        if not template_path.is_file():
            raise FileNotFoundError(
                f"Word template was not found or is not a file: {template_path}"
            )

        return template_path

    @classmethod
    def _validate_operator(cls, operator: str | None) -> None:
        if not operator:
            raise ValueError("operator must not be empty")
        if not cls._OPERATOR_PATTERN.fullmatch(operator):
            raise ValueError(
                "operator must contain only letters, digits, underscores or hyphens"
            )
