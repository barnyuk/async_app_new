from __future__ import annotations

import os
from pathlib import Path

import pytest

from infrastructure.docx.previous_protocol_finder import PreviousProtocolFinder


@pytest.fixture

def finder() -> PreviousProtocolFinder:
    return PreviousProtocolFinder()

@pytest.mark.parametrize(
    "filename",
    [
        "05-10_A1_1111.docx",
        "05-10_1111_A1.docx",
    ],
)
def test_matches_station_with_different_filename_order(filename):
    path = Path(filename)

    assert PreviousProtocolFinder._matches_station(
        path=path,
        operator="A1",
        bsn_id="1111",
    )


def test_does_not_match_different_station():
    path = Path("05-10_A1_2222.docx")

    assert not PreviousProtocolFinder._matches_station(
        path,
        operator="A1",
        bsn_id="1111",
    )


def create_file(path: Path, mtime: float) -> Path:
    """Create a placeholder file with a controlled modification time."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"placeholder")
    os.utime(path, (mtime, mtime))
    return path


def test_returns_matching_file_with_newest_mtime(
    tmp_path: Path,
    finder: PreviousProtocolFinder,
) -> None:
    create_file(tmp_path / "04-1020_A1_0123.docx", 100.0)
    newest = create_file(tmp_path / "05-1111_A1_0123.docx", 200.0)
    create_file(tmp_path / "06-1200_A1_0123.docx", 150.0)

    result = finder.find_latest(tmp_path, operator="A1", bsn_id="0123")

    assert result == newest


def test_uses_filename_as_tiebreaker_when_mtimes_are_equal(
    tmp_path: Path,
    finder: PreviousProtocolFinder,
) -> None:
    create_file(tmp_path / "04-1000_A1_0123.docx", 100.0)
    lexicographically_last = create_file(
        tmp_path / "05-1000_A1_0123.docx",
        100.0,
    )

    result = finder.find_latest(tmp_path, operator="A1", bsn_id="0123")

    assert result == lexicographically_last


def test_ignores_files_for_other_operator_or_station(
    tmp_path: Path,
    finder: PreviousProtocolFinder,
) -> None:
    create_file(tmp_path / "01-0001_BEST_0123.docx", 500.0)
    create_file(tmp_path / "02-0002_A1_9999.docx", 600.0)
    create_file(tmp_path / "03-0003_A1_0123_extra.docx", 700.0)
    expected = create_file(tmp_path / "04-0004_A1_0123.docx", 100.0)

    result = finder.find_latest(tmp_path, operator="A1", bsn_id="0123")

    assert result == expected


def test_ignores_non_docx_files(
    tmp_path: Path,
    finder: PreviousProtocolFinder,
) -> None:
    create_file(tmp_path / "01-0001_A1_0123.pdf", 500.0)
    create_file(tmp_path / "02-0002_A1_0123.docx.bak", 600.0)
    expected = create_file(tmp_path / "03-0003_A1_0123.docx", 100.0)

    result = finder.find_latest(tmp_path, operator="A1", bsn_id="0123")

    assert result == expected


def test_ignores_directories_with_docx_suffix(
    tmp_path: Path,
    finder: PreviousProtocolFinder,
) -> None:
    candidate_directory = tmp_path / "01-0001_A1_0123.docx"
    candidate_directory.mkdir()
    expected = create_file(tmp_path / "02-0002_A1_0123.docx", 100.0)

    result = finder.find_latest(tmp_path, operator="A1", bsn_id="0123")

    assert result == expected


def test_accepts_uppercase_docx_extension(
    tmp_path: Path,
    finder: PreviousProtocolFinder,
) -> None:
    expected = create_file(tmp_path / "05-1111_A1_0123.DOCX", 100.0)

    result = finder.find_latest(tmp_path, operator="A1", bsn_id="0123")

    assert result == expected


def test_supports_underscores_in_protocol_number_prefix(
    tmp_path: Path,
    finder: PreviousProtocolFinder,
) -> None:
    expected = create_file(
        tmp_path / "archive_2026_05-1111_A1_0123.docx",
        100.0,
    )

    result = finder.find_latest(tmp_path, operator="A1", bsn_id="0123")

    assert result == expected


def test_raises_value_error_when_directory_does_not_exist(
    tmp_path: Path,
    finder: PreviousProtocolFinder,
) -> None:
    missing_directory = tmp_path / "missing"

    with pytest.raises(ValueError, match="Previous-protocol directory"):
        finder.find_latest(
            missing_directory,
            operator="A1",
            bsn_id="0123",
        )


def test_raises_value_error_when_path_is_not_a_directory(
    tmp_path: Path,
    finder: PreviousProtocolFinder,
) -> None:
    file_path = create_file(tmp_path / "not_a_directory.txt", 100.0)

    with pytest.raises(ValueError, match="Previous-protocol directory"):
        finder.find_latest(file_path, operator="A1", bsn_id="0123")


def test_rejects_empty_operator_or_bsn(
    tmp_path: Path,
    finder: PreviousProtocolFinder,
) -> None:
    with pytest.raises(ValueError, match="operator must not be empty"):
        finder.find_latest(tmp_path, operator="", bsn_id="0123")

    with pytest.raises(ValueError, match="bsn_id must not be empty"):
        finder.find_latest(tmp_path, operator="A1", bsn_id="")
