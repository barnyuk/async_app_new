from dataclasses import dataclass
from pathlib import Path

from docx import Document

from application.models.protocol_generation_request import (
    ProtocolGenerationRequest,
)
from application.ports.docx_port import DocxPort
from domain.models.protocol_data import ProtocolData
from infrastructure.docx.document_inserter import DocumentInserter
from infrastructure.docx.final_table_builder import FinalTableBuilder
from infrastructure.docx.marker_replacer import MarkerReplacer
from infrastructure.docx.previous_protocol_extractor import (
    PreviousProtocolAssets,
    PreviousProtocolExtractor,
)
from infrastructure.docx.previous_protocol_finder import (
    PreviousProtocolFinder,
)
from infrastructure.docx.protocol_marker_builder import (
    ProtocolMarkerBuilder,
)
from infrastructure.docx.template_resolver import (
    ProtocolTemplateType,
    TemplateResolver,
)
from infrastructure.docx.work_table_builder import WorkTableBuilder


@dataclass(frozen=True)
class PreparedStationData:
    standarts: list[str]
    freq: dict[str, list[float]]


class DocxAdapter(DocxPort):

    def __init__(
        self,
        template_resolver: TemplateResolver,
        previous_protocol_finder: PreviousProtocolFinder,
        previous_protocol_extractor: PreviousProtocolExtractor,
        marker_replacer: MarkerReplacer,
        marker_builder: ProtocolMarkerBuilder,
        document_inserter: DocumentInserter,
        work_table_builder: WorkTableBuilder,
        final_table_builder: FinalTableBuilder,
    ) -> None:
        self._template_resolver = template_resolver
        self._previous_protocol_finder = previous_protocol_finder
        self._previous_protocol_extractor = previous_protocol_extractor
        self._marker_replacer = marker_replacer
        self._marker_builder = marker_builder
        self._document_inserter = document_inserter
        self._work_table_builder = work_table_builder
        self._final_table_builder = final_table_builder

    def generate_protocols(
        self,
        request: ProtocolGenerationRequest,
    ) -> None:
        """Создаёт рабочие и/или чистовые протоколы."""

        if not (
            request.generate_work_protocols
            or request.generate_final_protocols
        ):
            return

        for protocol in request.protocols:

            # Подготавливаем стандарты и частоты.
            station_data = self._prepare_station_data(
                protocol,
                request.is_builders,
            )

            # Ищем и извлекаем предыдущий протокол один раз.
            previous_assets = self._load_previous_assets(
                request,
                protocol,
            )

            # Создаём рабочий протокол.
            if request.generate_work_protocols:
                self._generate_work_protocol(
                    protocol=protocol,
                    station_data=station_data,
                    output_dir=request.output_dir,
                    previous_assets=previous_assets,
                )

            # Создаём чистовой протокол.
            if request.generate_final_protocols:
                self._generate_final_protocol(
                    protocol=protocol,
                    station_data=station_data,
                    output_dir=request.output_dir,
                    previous_assets=previous_assets,
                )

    @staticmethod
    def _prepare_station_data(
        protocol: ProtocolData,
        is_builders: bool,
    ) -> PreparedStationData:
        """Подготавливает стандарты и частоты для генерации."""

        if not is_builders:
            return PreparedStationData(
                standarts=list(protocol.standart_in_use),
                freq={
                    frequency: list(azimuthes)
                    for frequency, azimuthes
                    in protocol.freq_in_use.items()
                },
            )

        standarts = sorted(
            set(protocol.standart_in_use)
            | set(protocol.standart_builders)
        )

        merged_freq: dict[str, set[float]] = {}

        for freq_data in (
            protocol.freq_in_use,
            protocol.freq_builders,
        ):
            for frequency, azimuthes in freq_data.items():
                merged_freq.setdefault(frequency, set()).update(
                    azimuthes
                )

        freq = {
            frequency: sorted(azimuthes)
            for frequency, azimuthes in sorted(
                merged_freq.items(),
                key=lambda item: float(item[0]),
            )
        }

        return PreparedStationData(
            standarts=standarts,
            freq=freq,
        )

    def _load_previous_assets(
        self,
        request: ProtocolGenerationRequest,
        protocol: ProtocolData,
    ) -> PreviousProtocolAssets | None:
        """Находит предыдущий протокол и извлекает его ресурсы."""

        previous_path = self._previous_protocol_finder.find_latest(
            directory=request.prev_prot_dir,
            operator=protocol.operator,
            bsn_id=protocol.bsn_id,
        )

        if previous_path is None:
            return None

        return self._previous_protocol_extractor.extract(
            previous_path
        )

    def _generate_work_protocol(
        self,
        protocol: ProtocolData,
        station_data: PreparedStationData,
        output_dir: Path,
        previous_assets: PreviousProtocolAssets | None,
    ) -> None:
        """Создаёт рабочий протокол."""

        template_path = self._template_resolver.resolve(
            ProtocolTemplateType.WORK,
            operator=protocol.operator,
        )

        document = Document(template_path)

        # Заполняем текстовые маркеры.
        replacements = self._marker_builder.build_work_markers(
            bsn_id=protocol.bsn_id,
            address=protocol.address,
            protocol_number=protocol.protocol_number,
            measurements_date=protocol.measurements_date,
            standarts=station_data.standarts,
            freq=station_data.freq,
        )

        self._marker_replacer.replace_markers(
            document,
            replacements,
        )

        # Формируем собственную таблицу рабочего протокола.
        table_data = self._work_table_builder.build(
            freq=station_data.freq,
            address=protocol.address,
        )

        table_xml = self._work_table_builder.build_table_xml(
            table_data
        )

        self._document_inserter.replace_table_marker(
            document,
            "{{work_table}}",
            table_xml,
        )

        # Добавляем таблицу и изображение из предыдущего протокола.
        if previous_assets is not None:
            self._document_inserter.append_previous_assets(
                document,
                previous_assets,
            )

        output_path = self._get_output_path(
            output_dir=output_dir,
            protocol=protocol,
            protocol_type="work",
        )

        document.save(output_path)

    def _generate_final_protocol(
        self,
        protocol: ProtocolData,
        station_data: PreparedStationData,
        output_dir: Path,
        previous_assets: PreviousProtocolAssets | None,
    ) -> None:
        """Создаёт чистовой протокол измерений."""

        template_path = self._template_resolver.resolve(
            ProtocolTemplateType.FINAL,
            operator=protocol.operator,
        )

        document = Document(template_path)

        # Заполняем текстовые маркеры.
        replacements = self._marker_builder.build_final_markers(
            protocol_date=protocol.protocol_date,
            protocol_number=protocol.protocol_number,
            bsn_id=protocol.bsn_id,
            address=protocol.address,
            temperature=protocol.temperature,
            humidity=protocol.humidity,
            measurements_date=protocol.measurements_date,
            standarts=station_data.standarts,
            freq=station_data.freq,
        )

        self._marker_replacer.replace_markers(
            document,
            replacements,
        )

        # Используем таблицу предыдущего протокола,
        # если она существует.
        if (
            previous_assets is not None
            and previous_assets.table_xml is not None
        ):
            table_xml = previous_assets.table_xml

        else:
            # Иначе формируем новую таблицу.
            table_data = self._final_table_builder.build(
                freq=station_data.freq,
                address=protocol.address,
            )

            table_xml = self._final_table_builder.build_table_xml(
                table_data
            )

        self._document_inserter.replace_table_marker(
            document,
            "{{final_table}}",
            table_xml,
        )

        # Вставляем ситуационный план, если изображение найдено.
        if (
            previous_assets is not None
            and previous_assets.image is not None
        ):
            self._document_inserter.insert_image_after_paragraph(
                document,
                "Ситуационный план",
                previous_assets.image,
            )

        output_path = self._get_output_path(
            output_dir=output_dir,
            protocol=protocol,
            protocol_type="final_protocol",
        )

        document.save(output_path)

    @staticmethod
    def _get_output_path(
        output_dir: Path,
        protocol: ProtocolData,
        protocol_type: str,
    ) -> Path:
        """Формирует путь сохранения документа."""

        target_dir = output_dir / protocol_type
        target_dir.mkdir(parents=True, exist_ok=True)

        filename = (
            f"05-{protocol.protocol_number}_"
            f"{protocol.operator}_"
            f"{protocol.bsn_id}.docx"
        )

        return target_dir / filename
