from pathlib import Path

import pytest

from infrastructure.docx.template_resolver import (
    ProtocolTemplateType,
    TemplateResolver,
)

OPERATORS = ("A1", "BE_CLOUD", "BEST")


def _touch(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()
    return path


@pytest.mark.parametrize("operator", OPERATORS)
def test_resolves_work_template_by_operator(tmp_path: Path, operator: str) -> None:
    template = _touch(tmp_path / "work" / f"{operator}.docx")
    resolver = TemplateResolver(tmp_path)

    result = resolver.resolve(ProtocolTemplateType.WORK, operator)

    assert result == template


@pytest.mark.parametrize("operator", OPERATORS)
def test_resolves_final_template_by_operator(tmp_path: Path, operator: str) -> None:
    template = _touch(tmp_path / "final" / f"{operator}.docx")
    resolver = TemplateResolver(tmp_path)

    result = resolver.resolve(ProtocolTemplateType.FINAL, operator)

    assert result == template


def test_measurements_type_is_backward_compatible_alias(tmp_path: Path) -> None:
    template = _touch(tmp_path / "final" / "A1.docx")
    resolver = TemplateResolver(tmp_path)

    result = resolver.resolve(ProtocolTemplateType.MEASUREMENTS, "A1")

    assert result == template
    assert ProtocolTemplateType.MEASUREMENTS is ProtocolTemplateType.FINAL


@pytest.mark.parametrize("operator", ["", "../A1", "A1/subdir", ".", ".."])
def test_rejects_empty_or_unsafe_operator(tmp_path: Path, operator: str) -> None:
    resolver = TemplateResolver(tmp_path)

    with pytest.raises(ValueError):
        resolver.resolve(ProtocolTemplateType.WORK, operator)


def test_raises_when_templates_root_does_not_exist(tmp_path: Path) -> None:
    resolver = TemplateResolver(tmp_path / "missing")

    with pytest.raises(NotADirectoryError, match="Templates directory"):
        resolver.resolve(ProtocolTemplateType.WORK, "A1")


def test_raises_when_type_directory_does_not_exist(tmp_path: Path) -> None:
    resolver = TemplateResolver(tmp_path)

    with pytest.raises(NotADirectoryError, match="Protocol template directory"):
        resolver.resolve(ProtocolTemplateType.FINAL, "A1")


def test_raises_when_selected_template_does_not_exist(tmp_path: Path) -> None:
    (tmp_path / "work").mkdir(parents=True)
    resolver = TemplateResolver(tmp_path)

    with pytest.raises(FileNotFoundError, match="Word template was not found"):
        resolver.resolve(ProtocolTemplateType.WORK, "A1")


def test_rejects_unknown_template_type(tmp_path: Path) -> None:
    resolver = TemplateResolver(tmp_path)

    with pytest.raises(ValueError, match="Unsupported protocol template type"):
        resolver.resolve("unknown", "A1")  # type: ignore[arg-type]


def test_work_and_final_use_separate_files_for_same_operator(tmp_path: Path) -> None:
    work_template = _touch(tmp_path / "work" / "A1.docx")
    final_template = _touch(tmp_path / "final" / "A1.docx")
    resolver = TemplateResolver(tmp_path)

    assert resolver.resolve(ProtocolTemplateType.WORK, "A1") == work_template
    assert resolver.resolve(ProtocolTemplateType.FINAL, "A1") == final_template
    assert work_template != final_template
