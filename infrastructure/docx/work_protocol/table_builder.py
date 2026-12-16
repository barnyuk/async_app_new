from docx.shared import Cm

from domain.models.protocol_data import ProtocolData

from infrastructure.docx.common.address_utils import is_minsk_address
from infrastructure.docx.common.protocol_utils import (
    get_frequencies,
    get_azimuths,
    has_frequency,
    is_indoor_layout,
)
from infrastructure.docx.common.table_utils import (
    set_table_borders,
    fill_table,
    insert_table,
)


def build_work_table(
    doc,
    protocol: ProtocolData,
    paragraph,
) -> None:

    frequencies = get_frequencies(protocol)
    azimuths = get_azimuths(protocol)
    is_minsk = is_minsk_address(protocol.address)

    placeholder = "              /              /              "

    header = [
        "№п/п",
        "Наименование места\nизмерений\n(географические\nкоординаты)",
        "Ориентировочное\nрасстояние, м",
        "Частота,\nМГц\n(диапазон\nчастот)",
        "Измеряемая величина,\nразмерность\n(Напряжённость\nэлектромагнитного поля, дБмкВ (ППЭ, мкВт/см ²))",
    ]

    table_matrix = [header]

    # Внутреннее расположение оборудования
    if is_indoor_layout(protocol):

        row_count = 11

        for t_index in range(1, row_count):
            block = [
                ["", "", "", frequency, placeholder]
                for frequency in frequencies
            ]

            block[0][0] = str(t_index)
            block[0][1] = f"А{t_index}"

            table_matrix.extend(block)

    # Особый вариант для частоты 3600 МГц
    elif has_frequency(protocol, 3600):

        data = [
            ["1", "Т1", " ", "1800", placeholder],
            ["2", "Т2", " ", "1800", placeholder],
            ["", "", " ", "2600", placeholder],
            ["", "", " ", "3500", placeholder],
            ["3", "Т3", " ", "1800", placeholder],
            ["4", "Т4", " ", "1800", placeholder],
            ["5", "Т5", " ", "1800", placeholder],
            ["", "", " ", "2600", placeholder],
            ["", "", " ", "3600", placeholder],
            ["6", "Т6", " ", "1800", placeholder],
            ["7", "Т7", " ", "1800", placeholder],
            ["8", "Т8", " ", "1800", placeholder],
            ["", "", " ", "2600", placeholder],
            ["", "", " ", "3600", placeholder],
            ["9", "Т9", " ", "1800", placeholder],
            ["10", "Т10", " ", "1800", placeholder],
            ["", "", "", "2600", placeholder],
            ["", "", "", "3600", placeholder],
        ]

        table_matrix.extend(data)

    # Обычный вариант
    else:

        row_count = len(azimuths) + (
            3 if is_minsk else 2
        )

        for t_index in range(1, row_count):

            block = [
                ["", "", "", frequency, placeholder]
                for frequency in frequencies
            ]

            block[0][0] = str(t_index)
            block[0][1] = f"Т{t_index}"

            table_matrix.extend(block)

    table = doc.add_table(
        rows=len(table_matrix),
        cols=5,
    )

    set_table_borders(table)

    fill_table(
        table,
        table_matrix,
        col_widths=[
            Cm(1.5),
            Cm(4.5),
            Cm(3.5),
            Cm(2.3),
            Cm(5.8),
        ],
        center_cols=(3,),
    )

    insert_table(table, paragraph)