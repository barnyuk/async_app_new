from application.models.parsed_station import ParsedStation


def _prepare_station_data(
    station: ParsedStation,
    is_builders: bool,
) -> tuple[list[str], dict[str, list[float]]]:

    if not is_builders:
        return (
            station.standart_in_use.copy(),
            {frequency: azimuths.copy() for frequency, azimuths in station.freq_in_use.items()},
        )

    # Объединяем стандарты и удаляем дубликаты
    standart = sorted(set(station.standart_in_use) | set(station.standart_builders))

    # Объединяем частоты и азимуты
    merged_freq: dict[str, set[float]] = {}

    for freq_data in (
        station.freq_in_use,
        station.freq_builders,
    ):
        for frequency, azimuths in freq_data.items():
            merged_freq.setdefault(frequency, set()).update(azimuths)

    freq = {frequency: sorted(merged_freq[frequency]) for frequency in sorted(merged_freq)}

    return standart, freq
