from pathlib import Path


class PreviousProtocolFinder:

    def find_latest(
        self,
        directory: Path,
        operator: str,
        bsn_id: str,
    ) -> Path | None:

        if not operator:
            raise ValueError("operator must not be empty")

        if not bsn_id:
            raise ValueError("bsn_id must not be empty")

        if not directory.is_dir():
            raise ValueError(
                f"Previous-protocol directory does not exist "
                f"or is not a directory: {directory}"
            )

        latest: tuple[float, str, Path] | None = None

        try:
            for path in directory.iterdir():

                if path.suffix.lower() != ".docx":
                    continue

                # Сначала проверяем имя файла.
                if not self._matches_station(path, operator, bsn_id):
                    continue

                try:
                    if not path.is_file():
                        continue

                    modified_at = path.stat().st_mtime

                except OSError as exc:
                    raise ValueError(
                        f"Cannot inspect previous protocol "
                        f"{path}: {exc}"
                    ) from exc

                current = (modified_at, path.name, path)

                if latest is None or current[:2] > latest[:2]:
                    latest = current

        except OSError as exc:
            raise ValueError(
                f"Cannot read previous-protocol directory "
                f"{directory}: {exc}"
            ) from exc

        return latest[2] if latest is not None else None

    @staticmethod
    def _matches_station(
            path: Path,
            operator: str,
            bsn_id: str,
    ) -> bool:

        parts = path.stem.rsplit("_", maxsplit=2)

        if len(parts) != 3 or not parts[0]:
            return False

        first, second = parts[1], parts[2]

        return (
                (first == operator and second == bsn_id)
                or
                (first == bsn_id and second == operator)
        )
