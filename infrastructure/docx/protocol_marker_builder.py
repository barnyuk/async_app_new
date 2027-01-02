from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal, InvalidOperation
import math
from numbers import Real


class ProtocolMarkerBuilder:
    """Prepare text replacements for the work and final protocol templates.

    This class deliberately does not depend on the application's concrete
    ``ProtocolData`` class. The application layer passes the already prepared
    values explicitly, keeping the DOCX infrastructure independent from
    application model locations and field naming decisions.

    Table markers (``{{work_table}}`` and ``{{final_table}}``) are not included
    here. They are handled by the corresponding table builders and
    ``DocumentInserter``.
    """

    WORK_STANDARDS_AND_AZIMUTHS_MARKER = "{{standart_azimuthes_freq}}"

    @classmethod
    def build_work_markers(
        cls,
        *,
        bsn_id: str,
        address: str,
        protocol_number: str | int,
        measurements_date: date,
        standarts: Sequence[str],
        freq: Mapping[str, Sequence[Real]],
    ) -> dict[str, str]:
        """Build text replacements used by the work-protocol template."""
        cls._validate_text("bsn_id", bsn_id)
        cls._validate_text("address", address)
        formatted_date = cls._format_date("measurements_date", measurements_date)
        normalized_standarts = cls._normalize_standarts(standarts)
        normalized_freq = cls._normalize_freq(freq)

        standards_text = ", ".join(normalized_standarts)
        permissions_text = "; ".join(
            f"{frequency}: {', '.join(cls._format_number(value) for value in azimuthes)}"
            for frequency, azimuthes in normalized_freq.items()
        )

        return {
            "{{bsn_id}}": bsn_id,
            "{{address}}": address,
            "{{protocol_number}}": str(protocol_number),
            "{{measurements_date}}": formatted_date,
            cls.WORK_STANDARDS_AND_AZIMUTHS_MARKER: (
                f"Стандарты: {standards_text}\n"
                f"Разрешения: {permissions_text}"
            ),
        }

    @classmethod
    def build_final_markers(
        cls,
        *,
        protocol_date: date,
        protocol_number: str | int,
        bsn_id: str,
        address: str,
        temperature: str | Real | None,
        humidity: str | Real | None,
        measurements_date: date,
        standarts: Sequence[str],
        freq: Mapping[str, Sequence[Real]],
    ) -> dict[str, str]:
        """Build text replacements used by the final measurement template."""
        cls._validate_text("bsn_id", bsn_id)
        cls._validate_text("address", address)
        if isinstance(protocol_number, bool) or not isinstance(protocol_number, (str, int)):
            raise TypeError("protocol_number must be a string or integer")
        if isinstance(protocol_number, str) and not protocol_number:
            raise ValueError("protocol_number must not be empty")

        normalized_standarts = cls._normalize_standarts(standarts)
        normalized_freq = cls._normalize_freq(freq)

        return {
            "{{protocol_date}}": cls._format_date("protocol_date", protocol_date),
            "{{protocol_number}}": str(protocol_number),
            "{{bsn_id}}": bsn_id,
            "{{address}}": address,
            "{{temperature}}": cls._format_optional_value("temperature", temperature),
            "{{humidity}}": cls._format_optional_value("humidity", humidity),
            "{{standart}}": ", ".join(normalized_standarts),
            "{{freq}}": ", ".join(normalized_freq),
            "{{measurements_date}}": cls._format_date(
                "measurements_date", measurements_date
            ),
        }

    @staticmethod
    def _validate_text(name: str, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError(f"{name} must be a string")

    @classmethod
    def _format_date(cls, name: str, value: date) -> str:
        if not isinstance(value, date):
            raise TypeError(f"{name} must be a datetime.date or datetime.datetime")
        return value.strftime("%d.%m.%Y")

    @staticmethod
    def _normalize_standarts(standarts: Sequence[str]) -> tuple[str, ...]:
        if isinstance(standarts, (str, bytes)) or not isinstance(standarts, Sequence):
            raise TypeError("standarts must be a sequence of strings")
        if not standarts:
            raise ValueError("standarts must contain at least one standard")

        normalized: list[str] = []
        for standard in standarts:
            if not isinstance(standard, str):
                raise TypeError("each standard must be a string")
            if not standard.strip():
                raise ValueError("standards must not be empty")
            normalized.append(standard)
        return tuple(normalized)

    @classmethod
    def _normalize_freq(
        cls,
        freq: Mapping[str, Sequence[Real]],
    ) -> dict[str, tuple[Real, ...]]:
        if not isinstance(freq, Mapping):
            raise TypeError("freq must be a mapping of frequencies to azimuths")
        if not freq:
            raise ValueError("freq must contain at least one frequency")

        normalized: dict[str, tuple[Real, ...]] = {}
        for frequency, azimuthes in freq.items():
            if not isinstance(frequency, str) or not frequency.strip():
                raise ValueError("frequency keys must be non-empty strings")
            if isinstance(azimuthes, (str, bytes)) or not isinstance(azimuthes, Sequence):
                raise TypeError(f"azimuths for {frequency!r} must be a sequence of numbers")
            if not azimuthes:
                raise ValueError(f"azimuths for {frequency!r} must not be empty")

            values: list[Real] = []
            for value in azimuthes:
                if isinstance(value, bool) or not isinstance(value, Real):
                    raise TypeError(f"azimuths for {frequency!r} must be numeric")
                if not math.isfinite(float(value)):
                    raise ValueError(f"azimuths for {frequency!r} must be finite")
                values.append(value)
            normalized[frequency] = tuple(values)

        return normalized

    @staticmethod
    def _format_number(value: Real) -> str:
        """Format integral floats without a redundant ``.0`` suffix."""
        try:
            number = Decimal(str(value))
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(f"Cannot format azimuth value {value!r}") from exc

        if not number.is_finite():
            raise ValueError("azimuth values must be finite")
        normalized = number.normalize()
        return format(normalized, "f")

    @staticmethod
    def _format_optional_value(name: str, value: str | Real | None) -> str:
        """Convert values without numeric rounding; ``None`` becomes blank."""
        if value is None:
            return ""
        if isinstance(value, bool) or not isinstance(value, (str, Real)):
            raise TypeError(f"{name} must be a string, number, or None")
        if isinstance(value, Real) and not math.isfinite(float(value)):
            raise ValueError(f"{name} must be finite")
        return str(value)
