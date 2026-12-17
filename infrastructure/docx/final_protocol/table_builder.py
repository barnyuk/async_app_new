from domain.models.protocol_data import ProtocolData
from infrastructure.docx.common.address_utils import is_minsk_address
from infrastructure.docx.common.protocol_utils import (
    get_azimuths,
    get_frequencies,
    has_frequency,
    is_indoor_layout,
)
from infrastructure.docx.common.table_utils import (
    fill_table,
    insert_table,
    set_table_borders,
)


def build_final_table(
    doc,
    protocol: ProtocolData,
    paragraph,
) -> None:

    frequencies = get_frequencies(protocol)
    azimuths = get_azimuths(protocol)
    is_minsk = is_minsk_address(protocol.address)

    header = [
        "Описание точек\nизмерения уровней ЭМП",
        "Ориентиро-\nвочное\nрасстояние, м",
        "Высота от\nопорной\nповерхности, м",
        "Частота\n(диапазон\nчастот), МГц",
        "ПДУ\nмкВт/\nсм2",
        "Измеряемая\nвеличина\nППЭ,\nмкВт/см2",
    ]

    under_header = ["1", "2", "3", "4", "5", "6"]

    table_matrix = [header, under_header]

    # Внутреннее расположение оборудования
    if is_indoor_layout(protocol):
        for _ in range(10):
            table_matrix.append(
                [
                    "Возле А",
                    "",
                    "2",
                    "/\n".join(frequencies),
                    "10",
                    "/\n".join("±" for _ in frequencies),
                ]
            )

    # Особый вариант для частоты 3600 МГц
    elif has_frequency(protocol, 3600):
        frequency_text = "/\n".join(frequencies)
        measurement_text = "/\n".join("±" for _ in frequencies)

        data = [
            [
                "Точка 1 территория,\nприлегающая к антеннам",
                "",
                "2",
                "1800",
                "10",
                "±",
            ],
            [
                "Точка 2 территория,\nприлегающая к антеннам",
                "",
                "2",
                frequency_text,
                "10",
                measurement_text,
            ],
            [
                "Точка 3 территория,\nприлегающая к антеннам",
                "",
                "2",
                "1800",
                "10",
                "±",
            ],
            [
                "Точка 4 территория,\nприлегающая к антеннам",
                "",
                "2",
                "1800",
                "10",
                "±",
            ],
            [
                "Точка 5 территория,\nприлегающая к антеннам",
                "",
                "2",
                frequency_text,
                "10",
                measurement_text,
            ],
            [
                "Точка 6 территория,\nприлегающая к антеннам",
                "",
                "2",
                "1800",
                "10",
                "±",
            ],
            [
                "Точка 7 территория,\nприлегающая к антеннам",
                "",
                "2",
                "1800",
                "10",
                "±",
            ],
            [
                "Точка 8 территория,\nприлегающая к антеннам",
                "",
                "2",
                frequency_text,
                "10",
                measurement_text,
            ],
            [
                "Точка 9 территория,\nприлегающая к антеннам",
                "",
                "2",
                "1800",
                "10",
                "±",
            ],
            [
                "Точка 10 внутри здания,\n",
                "",
                "1,7/1,0/0,5",
                frequency_text,
                "10",
                measurement_text,
            ],
        ]

        table_matrix.extend(data)

    # Обычный вариант
    else:
        outdoor_points = len(azimuths)

        total_points = outdoor_points + (2 if is_minsk else 1)

        for i in range(total_points):
            is_last_indoor_point = i == total_points - 1 and is_minsk

            table_matrix.append(
                [
                    (
                        f"Точка {i + 1} внутри здания,"
                        if is_last_indoor_point
                        else f"Точка {i + 1} территория,\nприлегающая к антеннам"
                    ),
                    "",
                    "1,7/1,0/0,5" if is_last_indoor_point else "2",
                    "/\n".join(frequencies),
                    "10",
                    "/\n".join("±" for _ in frequencies),
                ]
            )

    table = doc.add_table(
        rows=len(table_matrix),
        cols=6,
    )

    set_table_borders(table)

    fill_table(
        table,
        table_matrix,
        center_cols=(1, 2, 3, 4, 5),
    )

    insert_table(table, paragraph)
