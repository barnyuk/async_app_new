from domain.models.protocol_data import ProtocolData

from infrastructure.docx.common.constants import INDOR_AZIMUTHES


def get_frequencies(protocol: ProtocolData) -> list[str]:
    """Возвращает частоты в порядке их расположения в словаре."""

    result = []

    for frequency in protocol.freq:
        value = float(frequency)

        if value.is_integer():
            result.append(str(int(value)))
        else:
            result.append(str(value))

    return result


def get_azimuths(protocol: ProtocolData) -> list[float]:
    """Возвращает уникальные азимуты всех частот."""

    azimuths = []

    for values in protocol.freq.values():
        for azimuth in values:
            if azimuth not in azimuths:
                azimuths.append(azimuth)

    return azimuths


def has_frequency(
    protocol: ProtocolData,
    frequency: float,
) -> bool:
    """Проверяет наличие заданной частоты."""

    return any(
        float(value) == frequency
        for value in protocol.freq
    )


def is_indoor_layout(protocol: ProtocolData) -> bool:
    """Проверяет внутреннее расположение оборудования."""

    azimuths = get_azimuths(protocol)

    return (
        len(azimuths) == 1
        and set(azimuths).issubset(set(INDOR_AZIMUTHES))
    )