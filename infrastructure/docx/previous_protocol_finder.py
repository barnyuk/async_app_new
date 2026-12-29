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

        directory = Path(directory)
        if not directory.is_dir():
            raise ValueError(
                "Previous-protocol directory does not exist or is not a directory: %s",
                directory,
            )

        candidates: list[tuple[float, str, Path]] = []

        try:
            files = directory.iterdir()
            for path in files:
                if path.suffix.lower() != ".docx":
                    continue

                try:
                    if not path.is_file():
                        continue
                except OSError as exc:
                    raise ValueError(
                        "Cannot inspect previous-protocol candidate %s: %s",
                        path,
                        exc,
                    )

                if not self._matches_station(path, operator, bsn_id):
                    continue

                try:
                    modified_at = path.stat().st_mtime
                except OSError as exc:
                    raise ValueError(
                        "Cannot read modification time for previous protocol %s: %s",
                        path,
                        exc,
                    )

                candidates.append((modified_at, path.name, path))
        except OSError as exc:
            raise ValueError(
                "Cannot read previous-protocol directory %s: %s",
                directory,
                exc,
            )

        if not candidates:
            raise ValueError(
                "No previous protocol found for operator=%s, bsn_id=%s in %s",
                operator,
                bsn_id,
                directory,
            )

        latest_path = max(candidates, key=lambda item: (item[0], item[1]))[2]

        return latest_path

    @staticmethod
    def _matches_station(path: Path, operator: str, bsn_id: str) -> bool:
        parts = path.stem.rsplit("_", maxsplit=2)
        return (
            len(parts) == 3
            and bool(parts[0])
            and parts[1] == operator
            and parts[2] == bsn_id
        )
